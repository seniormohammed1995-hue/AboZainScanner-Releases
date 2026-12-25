"""Opens the photocopier window on real Windows and prints with the real print system to a file.
No scanner is attached: a drawn page stands in for the scan where a print is measured."""
import os, struct, sys, time, traceback

out = os.environ["OUT_DIR"]
PDF = os.path.join(out, "copy.pdf")
import cv2, numpy as np, pypdfium2 as pdfium
from openscan.qt.QtCore import QTimer
from openscan.qt.QtWidgets import QApplication, QMessageBox
from openscan.core import wia_direct as W
from openscan.gui import copier as G, printing as P

app = QApplication.instance() or QApplication(sys.argv)
try:
    from openscan import i18n
    from openscan.gui import theme
    from openscan.qt.QtGui import QFont
    app.setFont(QFont("Segoe UI", 10)); app.setLayoutDirection(i18n.layout_direction())
    app.setStyleSheet(theme.stylesheet())
except Exception as e:
    print("theme:", type(e).__name__)
print("python", sys.version.split()[0], struct.calcsize("P") * 8, "bit, platform", app.platformName())
bad = []

def spin(sec):
    end = time.time() + sec
    while time.time() < end:
        app.processEvents(); time.sleep(0.01)

boxes = []
def answer(press=0):
    """Reads and presses the message box that opens next."""
    def look():
        w = app.activeModalWidget()
        if isinstance(w, QMessageBox):
            boxes.append(w.text()); shot(w, "box%d" % len(boxes))
            w.buttons()[press].click()
        else:
            QTimer.singleShot(150, look)
    QTimer.singleShot(150, look)

def shot(w, name):
    w.grab().save(os.path.join(out, name + ".png"))

def step(name):
    def deco(f):
        try:
            print("[%s]" % name, f())
        except Exception as e:
            bad.append(name); print("[%s] FAILED" % name, type(e).__name__, str(e)[:300])
            print("   at", [(os.path.basename(t.filename), t.lineno) for t in traceback.extract_tb(e.__traceback__)][-4:])
    return deco

print("printers:", P.printer_names(), "default:", P.default_printer())
d = G.CopierDialog(); d.show()
for _ in range(400):
    spin(0.05)
    if d.scanner.count() and not d._busy: break
shot(d, "window")
print("window", d.width(), "x", d.height(), "| says:", d.status.text())
print("scanner list:", [d.scanner.itemText(i) for i in range(d.scanner.count())])

def cut_texts():
    """Buttons and labels whose words do not fit in the space they got."""
    from openscan.qt.QtWidgets import QLabel, QPushButton
    out = []
    for w in d.findChildren(QPushButton) + d.findChildren(QLabel):
        if w.isVisible() and w.text() and not (isinstance(w, QLabel) and w.wordWrap()):
            if w.width() < w.minimumSizeHint().width() or w.height() < w.minimumSizeHint().height():
                out.append(w.text())
    return out
print("cut texts:", cut_texts())
d.resize(d.minimumSizeHint()); spin(0.3); print("smallest", d.width(), "x", d.height(), "cut texts:", cut_texts()); d.resize(1160, 760); spin(0.3)

@step("press with no scanner")
def _():
    n = len(boxes); answer(); QTimer.singleShot(20000, lambda: [w.close() for w in app.topLevelWidgets() if w is not d and w.isVisible()])
    d.go_btn.click()
    if any("Exception" in b for b in boxes): bad.append("raw error text")
    return "message: %r | bar: %r | pages %d" % (boxes[n:], d.status.text(), len(d.pages))

try:
    W.scan_glass("nothing-here"); bad.append("ghost scanner")
except Exception as e:
    print("[unplugged scanner]", type(e).__name__, repr(str(e)))

# ------------------------------------------------------------------ printing
def drawn(n, dpi=300):
    k = dpi / 25.4
    a = np.full((int(297 * k), int(210 * k), 3), 255, np.uint8)
    a[int(40 * k):int(190 * k), int(30 * k):int(130 * k)] = 0         # 100 x 150 mm box
    for i in range(n):                                                # n marks = page number
        a[int(220 * k):int(230 * k), int((30 + 15 * i) * k):int((40 + 15 * i) * k)] = 0
    return a
feed = [1]
def fake(sid, color, dpi, size):
    img = drawn(feed[0], dpi); feed[0] += 1
    return W.Scan(img, float(dpi), float(dpi))
W.scan_glass = fake
W.list_scanners = lambda: [W.Scanner("x", "Drawn page")]
d.find_scanners()
i = d.printer.findData("CopyTest")
print("test printer:", i, "two-sided:", P.duplex_supported("CopyTest"))
try:
    import win32print
    h = win32print.OpenPrinter("CopyTest"); info = win32print.GetPrinter(h, 2); win32print.ClosePrinter(h)
    print("driver says max copies:", win32print.DeviceCapabilities("CopyTest", info["pPortName"], 18))
except Exception as e:
    print("driver copies:", type(e).__name__, e)
d.printer.setCurrentIndex(i); d.content.buttons["photo"].click()
if d.paper.findData("A4") >= 0: d.paper.setCurrentIndex(d.paper.findData("A4"))
print("paper:", d.paper.currentText())

def result():
    end, last = time.time() + 60, None
    while time.time() < end:
        spin(1)
        try:
            s = os.path.getsize(PDF)
            if s and s == last:
                p = pdfium.PdfDocument(PDF); break
            last = s
        except Exception:
            last = None
    else:
        raise RuntimeError("no file came out; bar: " + d.status.text())
    order, boxmm = [], None
    for q in range(len(p)):
        im = np.asarray(p[q].render(scale=200 / 72).to_numpy())[..., 0] < 128
        mm = 25.4 / 200
        r = im[int(224 / mm)]
        order.append(int(((r[1:] == 1) & (r[:-1] == 0)).sum()))
        part = im[:int(205 / mm)]
        if part.any() and boxmm is None:
            ys, xs = np.where(part)
            boxmm = [round(float(v) * mm, 1) for v in (xs.min(), ys.min(), xs.max() - xs.min(), ys.max() - ys.min())]
    size = [round(v / 72 * 25.4, 1) for v in p[0].get_size()]
    p.close(); os.remove(PDF)
    return order, boxmm, size

firsts = []
def turn():
    """At «turn the paper over»: read the first sides, then go on."""
    def look():
        w = app.activeModalWidget()
        if isinstance(w, QMessageBox):
            firsts.append(result()[0]); w.buttons()[0].click()
        else:
            QTimer.singleShot(150, look)
    QTimer.singleShot(150, look)

def job(name, papers, copies, want, collate=True, duplex="none"):
    @step(name)
    def _():
        if os.path.exists(PDF): os.remove(PDF)
        feed[0] = 1; d._printed = True; n = len(boxes)
        d.batch.buttons["many" if papers > 1 else "one"].click()
        k = d.duplex.findData(duplex); d.duplex.setCurrentIndex(k)
        d.collate.setChecked(collate); d.copies.setValue(copies)
        if duplex == "manual" and papers > 1:
            pass
        for _i in range(papers): d.go_btn.click()
        if duplex == "manual" and papers > 1: turn()
        if papers > 1: d.print_btn.click()
        order, boxmm, size = result()
        if order != want: bad.append(name)
        ok = boxmm and all(abs(a - b) <= 0.6 for a, b in zip(boxmm, (30, 40, 100, 150)))
        if not ok: bad.append(name + " size")
        return "%s pages %s (asked %s) | box x,y,w,h mm %s | sheet mm %s | %s" % (
            "OK" if order == want and ok else "WRONG", order, want, boxmm, size, d.status.text()) + (" | first sides %s" % firsts if duplex == "manual" else "")

if i >= 0:
    job("1 paper x 3", 1, 3, [1, 1, 1])
    job("1 paper x 3, manual two-sided", 1, 3, [1, 1, 1], duplex="manual")
    job("3 papers x 2, in sets", 3, 2, [1, 2, 3, 1, 2, 3])
    job("3 papers x 2, page by page", 3, 2, [1, 1, 2, 2, 3, 3], collate=False)
    job("3 papers x 2, manual two-sided", 3, 2, [2, 0, 2, 0], duplex="manual")

@step("600 dpi colour page")
def _():
    from openscan.core import copier as C
    t = time.time(); pg = C.CopyPage(drawn(1, 600), 600, 600, (210, 297))
    im = pg.full(C.CopyOptions(color=True, dpi=600))
    q = P._to_qimage(im, False)
    return "ok %s in %.1f s" % (im.shape, time.time() - t)

d._printed = True; d.close()
print("RESULT", "OK" if not bad else "PROBLEMS: %s" % bad)
sys.stdout.flush(); os._exit(1 if bad else 0)
