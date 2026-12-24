"""CI only: opens «من الموبايل» in the INSTALLED test copy like a user (UI Automation), picks the
network card of the container "phone", and writes the address from the QR on the screen.
usage: drive.py <exe> <out dir> <address wanted>"""
import subprocess
import sys
import time

import cv2
import numpy as np
from PIL import ImageGrab
from pywinauto import Desktop

exe, out, want = sys.argv[1:4]


def shot(name):
    ImageGrab.grab(all_screens=True).save(f"{out}\\{name}.png")


def code():
    img = cv2.cvtColor(np.array(ImageGrab.grab(all_screens=True)), cv2.COLOR_RGB2BGR)
    for f in (1, 2, 1.5):
        text = cv2.QRCodeDetector().detectAndDecode(cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC))[0]
        if text.startswith("http://"):
            return text
    return ""


app = subprocess.Popen([exe])
desk = Desktop(backend="uia")
time.sleep(20)
shot("installed-0-start")
button = None
for _ in range(20):
    for w in [w for w in desk.windows() if w.process_id() == app.pid]:
        names = [b for b in w.descendants(control_type="Button") if b.window_text().strip() in ("من الموبايل", "From phone")]
        if names:
            button = names[0]
            break
        for t in w.descendants(control_type="Button"):       # «مسح المستندات» in the side bar
            if t.window_text().strip() in ("مسح المستندات", "Scan documents"):
                t.click_input()
    if button:
        break
    time.sleep(1)
print("windows", [w.window_text() for w in desk.windows() if w.process_id() == app.pid], flush=True)
if button is None:
    sys.exit("no phone button")
button.click_input()
time.sleep(4)
shot("installed-1-window")
url = code()
for _ in range(6):
    if want in url:
        break
    boxes = [c for w in desk.windows() if w.process_id() == app.pid for c in w.descendants(control_type="ComboBox")
             if want in " ".join(c.texts()) or "(" in " ".join(c.texts())]
    if not boxes:
        break
    boxes[0].set_focus()
    boxes[0].type_keys("{DOWN}")
    time.sleep(2)
    url = code()
print("address", url.split("#")[0], flush=True)
with open(f"{out}\\url", "w") as f:
    f.write(url)
sys.exit(0 if want in url else 1)
