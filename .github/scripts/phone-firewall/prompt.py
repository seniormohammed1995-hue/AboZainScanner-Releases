"""CI only: answers the Windows firewall question like a user. usage: prompt.py <look|allow|cancel>"""
import base64
import io
import sys
import time

from PIL import ImageGrab
from pywinauto import Desktop


def pic(name, box=None):
    b = io.BytesIO()
    im = ImageGrab.grab(bbox=box, all_screens=True).convert("RGB")
    im.thumbnail((1000, 1000))
    im.save(b, "JPEG", quality=60)
    print("PIC", name, base64.b64encode(b.getvalue()).decode(), flush=True)


what = sys.argv[1]
pic(what + "-screen")
found = [w for w in Desktop(backend="uia").windows() if "Windows Security" in w.window_text()]
print("firewall question on the screen:", bool(found))
if not found:
    sys.exit(0)
w = found[0]
r = w.rectangle()
for c in w.descendants():
    t = c.window_text().strip()
    if t:
        print("  ", c.element_info.control_type, "|", t)
if what != "look":
    for b in w.descendants(control_type="Button"):
        if b.window_text().strip().lower().startswith(what):
            b.click_input()
            time.sleep(3)
            print("pressed", what)
            break
    pic(what + "-after")
