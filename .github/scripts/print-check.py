"""Five printing / scanning faults, tried through the app's own print screen on real Windows."""
import os, struct, sys, threading, time
tag = sys.argv[1]; PDF = os.path.join(os.environ["OUT_DIR"], "copy.pdf")
import numpy as np, pypdfium2 as pdfium
from openscan.qt.QtCore import QTimer
from openscan.qt.QtWidgets import QApplication, QMessageBox
app = QApplication.instance() or QApplication(sys.argv)
from openscan.gui import printing as P
import openscan
print("==== %s: app %s, python %s %d bit" % (tag, openscan.__version__, sys.version.split()[0], struct.calcsize("P") * 8))
def spin(s):
    e = time.time() + s
    while time.time() < e: app.processEvents(); time.sleep(0.01)
def page(i):
    a = np.full((1170, 827), 255, np.uint8)
    for k in range(i + 1): a[900:940, 100 + 60 * k:140 + 60 * k] = 0
    return a
def result(wait=40):
    end, last = time.time() + wait, None
    while time.time() < end:
        spin(1)
        try:
            s = os.path.getsize(PDF)
            if s and s == last:
                p = pdfium.PdfDocument(PDF); out = []
                for q in range(len(p)):
                    im = np.asarray(p[q].render(scale=1).to_numpy())[..., 0] < 128
                    r = im[int(im.shape[0] * 920 / 1170)]
                    out.append(int(((r[1:] == 1) & (r[:-1] == 0)).sum()))
                p.close(); os.remove(PDF); return out
            last = s
        except Exception: last = None
    return "nothing printed"
def screen(n, copies=1, duplex="none", collate=True, get=page, wait=40):
    """Open the print screen, set it as a user does, press Print."""
    if os.path.exists(PDF): os.remove(PDF)
    def drive():
        d = app.activeModalWidget()
        if not isinstance(d, P.PrintDialog): return QTimer.singleShot(200, drive)
        try:
            d.printer_combo.setCurrentIndex(d.printer_combo.findData("CopyTest"))
            if d.paper.findData("A4") >= 0: d.paper.setCurrentIndex(d.paper.findData("A4"))
            d.duplex.setCurrentIndex(d.duplex.findData(duplex)); d.collate.setChecked(collate); d.copies.setValue(copies)
            if d.duplex.currentData() != duplex: print("   duplex not taken:", d.duplex.currentData())
            d.print_btn.click()
        except Exception as e:
            print("   screen:", type(e).__name__, e); d.reject()
    QTimer.singleShot(200, drive)
    try: P.print_pages(None, n, get, "t")
    except Exception as e: print("   app reported:", type(e).__name__, str(e)[:100])
    return result(wait)
def say(no, text, got, good): print("[%s] %s | %s -> %s" % (no, "ok   " if good else "FAULT", text, got))
P.save_pinned("doc", None)
print("plain job of 2 pages:", screen(2))
r = screen(1, 5, "manual"); say(1, "1 page x 5, manual two-sided", r, r == [1] * 5)
def broken(i):
    if i == 2 and threading.current_thread() is threading.main_thread() and app.activeModalWidget() is None or broken.on and i == 2: raise MemoryError("page 3")
    return page(i)
broken.on = False
real_plan = P.print_plan
def plan(*a, **k):
    broken.on = True
    try: return real_plan(*a, **k)
    finally: broken.on = False
P.print_plan = plan
r = screen(4, get=broken, wait=20); say(2, "4 pages, page 3 cannot be made", r, r == "nothing printed")
def cancel(i):
    if i == 2 and broken.on:
        from openscan.qt.QtWidgets import QProgressDialog
        for w in app.topLevelWidgets():
            if isinstance(w, QProgressDialog): w.cancel()
    return page(i)
r = screen(6, get=cancel, wait=20); say("2b", "6 pages, Cancel pressed on page 3", r, r == "nothing printed")
r = screen(2); say("2c", "a normal job right after", r, r == [1, 2])
P.print_plan = real_plan
r = screen(3, 2, collate=False); say(3, "3 pages x 2, page by page", r, r == [1, 1, 2, 2, 3, 3])
r = screen(3, 2); say("3b", "3 pages x 2, in sets", r, r == [1, 2, 3, 1, 2, 3])
src = P._Source(1, page)
try:
    d = P.PrintDialog(None, src, "t"); d._pin_default(); r = "pinned"
except Exception as e: r = "pin: %s %s" % (type(e).__name__, e)
try: P.PrintDialog(None, src, "t"); r += ", the print screen opens again"
except Exception as e: r += ", the print screen DOES NOT OPEN any more: %s %s" % (type(e).__name__, e)
P.save_pinned("doc", None)
say(4, "pin the settings", r, "Error" not in r)
from openscan.core import scanner_device as S
try: S.scan_with_wia(); r = "no error"
except Exception as e: r = str(e)
say(5, "scan button, no scanner", repr(r), "Exception" not in r)
sys.stdout.flush(); os._exit(0)
