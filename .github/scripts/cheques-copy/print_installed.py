"""CI only: the INSTALLED cheque copy used like a user: open the register, open a cheque, print it on A4 through a
printer that writes a PDF, then measure on that paper (in mm) where every word landed. Made-up data only.
usage: print_installed.py <source folder>; CHEQUES_EXE = the installed program"""
import base64
import hashlib
import io
import os
import re
import subprocess
import sys
import time
from datetime import date

src = os.path.abspath(sys.argv[1])
sys.path.insert(0, src)
import numpy as np
import pypdfium2 as pdfium
import win32print
from PIL import ImageGrab
from pywinauto import Desktop, keyboard, mouse

from openscan.core import cheque_book as B, form_print as F  # noqa: E402

DATA = os.path.join(os.environ["LOCALAPPDATA"], "ZainScanner Cheques Test")
OUT = r"C:\cheque-out\cheque.pdf"
KEY = hashlib.sha256(open(os.path.join(src, "openscan/core/cheque_book.py"), "rb").read().replace(b"\r\n", b"\n")).hexdigest()
desk = Desktop(backend="uia")


def say(*a):
    print("::", *a, flush=True)


def pic(name):
    """The log is public and the feature is not: pictures go out encrypted."""
    im = ImageGrab.grab().convert("RGB")
    im.thumbnail((1400, 1400))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=60)
    r = subprocess.run([r"C:\Program Files\Git\usr\bin\openssl.exe", "enc", "-aes-256-cbc", "-pbkdf2", "-pass", "env:KEY"],
                       input=b.getvalue(), capture_output=True, env=dict(os.environ, KEY=KEY))
    print("PIC", name, base64.b64encode(r.stdout).decode(), flush=True)


def stop(why):
    pic("stopped")
    sys.exit(f"FAIL: {why}")


def controls(*kinds):
    for w in [w for w in desk.windows() if w.process_id() == app.pid]:
        for kind in kinds:
            try:
                yield from w.descendants(control_type=kind)
            except Exception as exc:  # a window that closed meanwhile
                say("skipped a window:", type(exc).__name__)


def find(want, *kinds, seconds=40):
    end, seen = time.time() + seconds, []
    while time.time() < end:
        seen = [(c.window_text().strip(), c) for c in controls(*kinds)]
        for text, c in seen:
            if (want(text) if callable(want) else text == want) and c.is_visible():
                return c
        time.sleep(1)
    say(kinds, [t for t, _c in seen][:60])
    stop(f"not found: {want}")


# ---- one bank, one cheque book, one cheque, and a template of a 175 x 80 mm cheque
book = B.ChequeBook(os.path.join(DATA, "cheques"))
bank = book.add_bank("بنك التجربة")
book.add_book(bank, "000451", "000460")
cheque = book.add("out", bank, "451", "شركة النور للتوريدات", 1500_75, date(date.today().year + 1, 1, 10))
book.close()
t = F.Template(name="شيك تجربة", width=175, height=80)
for name, kind, x, y, w, h in (("المستفيد", "text", 30, 25, 100, 9), ("المبلغ بالحروف", "words", 20, 38, 110, 14),
                               ("المبلغ", "amount", 132, 38, 38, 9), ("التاريخ", "date", 120, 8, 45, 8)):
    t.fields.append(F.Field(name=name, kind=kind, x=x, y=y, w=w, h=h, source="المبلغ" if kind == "words" else ""))
F.save(t, os.path.join(DATA, "forms"))
win32print.SetDefaultPrinter("ChequePrinter")

app = subprocess.Popen([os.environ["CHEQUES_EXE"]])
time.sleep(20)
pic("open")
if app.poll() is not None:
    sys.exit(f"FAIL: the app closed by itself, code {app.returncode}")
find(lambda s: s.startswith("ملف"), "MenuItem").click_input()
time.sleep(1)
find(lambda s: s.startswith("سجل الشيكات"), "MenuItem").click_input()
time.sleep(4)
pic("register")
find("الشيكات", "TabItem").click_input()
time.sleep(1)
def opened(seconds=6):
    end = time.time() + seconds
    while time.time() < end:
        if any(c.window_text().strip() == "اطبع الشيك" for c in controls("Button")):
            return True
        time.sleep(.5)
    return False


for how in ("double click", "slow double click", "Enter"):
    r = find(lambda s: "451" in s, "DataItem").rectangle().mid_point()
    say("cell at", r)
    if how == "Enter":
        keyboard.send_keys("{ENTER}")
    else:
        for _ in range(2):
            mouse.click(coords=(r.x, r.y))
            time.sleep(.12 if how.startswith("slow") else .02)
    if opened():
        say("the cheque opened with:", how)
        break
find("اطبع الشيك", "Button").click_input()
time.sleep(3)
paper = None
for combo in controls("ComboBox"):
    try:
        value = combo.legacy_properties().get("Value", "") or combo.window_text()
    except Exception:
        value = combo.window_text()
    say("combo:", value)
    if "مقاس النموذج" in value:
        paper = combo
if paper is None:
    stop("no paper list")
paper.click_input()
time.sleep(1)
keyboard.send_keys("{DOWN}{ENTER}")
time.sleep(1)
pic("print-window")
find("اطبع", "Button").click_input()
end = time.time() + 40
while time.time() < end and not (os.path.exists(OUT) and os.path.getsize(OUT) > 1000):
    time.sleep(1)
time.sleep(3)
pic("printed")
if not os.path.exists(OUT):
    stop("nothing was printed")

# ---- the millimetres
page = pdfium.PdfDocument(OUT)[0]
wmm, hmm = (v / 72 * 25.4 for v in page.get_size())
ink = np.asarray(page.render(scale=600 / 72).to_numpy())[:, :, :3].min(axis=2) < 128
mm = lambda px: px / 600 * 25.4
say(f"paper {wmm:.1f} x {hmm:.1f} mm")
bad = [] if abs(wmm - 210) < 1 and abs(hmm - 297) < 1 else ["the paper is not A4"]
left = ink.copy()
for f in t.fields:
    a, b, c, d = (int(round(v / 25.4 * 600)) for v in (f.y, f.y + f.h, f.x, f.x + f.w))
    ys, xs = np.nonzero(ink[a:b, c:d])
    left[a:b, c:d] = False
    if not len(xs):
        bad.append(f"{f.name}: nothing printed")
        continue
    right, centre = mm(d - c - 1 - xs.max()), (mm(ys.min()) + mm(ys.max())) / 2 - f.h / 2
    say(f"{f.name}: {right:.2f} mm from the box's right edge, {centre:+.2f} mm from its middle line")
    if right > 1.0 or abs(centre) > 1.5:
        bad.append(f"{f.name}: out of place")
if left.any():
    ys, xs = np.nonzero(left)
    bad.append(f"ink outside the boxes, e.g. at {mm(xs[0]):.1f}, {mm(ys[0]):.1f} mm")

subprocess.run(["taskkill", "/PID", str(app.pid)], capture_output=True)      # asks it to close, like the X
try:
    app.wait(10)
except subprocess.TimeoutExpired:
    app.kill()
    app.wait(20)
book = B.ChequeBook(os.path.join(DATA, "cheques"))
log = book.print_log(cheque)
say("print log:", len(log), "row(s), cheque status", book.cheque(cheque).status, "| months to present", book.present_months)
book.close()
if len(log) != 1:
    bad.append("the register did not log the print")
sys.exit("FAIL: " + "; ".join(bad) if bad else "" or 0)
