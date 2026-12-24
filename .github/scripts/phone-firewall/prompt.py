"""CI only: answers the Windows firewall question like a user. usage: prompt.py <look|allow|cancel>

The question belongs to PickerHost and is not listed among the top-level UIA windows, so it is
pressed by its place on the screen (seen in the pictures of the first run, 1000 px wide)."""
import base64
import io
import sys
import time

from PIL import ImageGrab
from pywinauto import mouse


def pic(name):
    b = io.BytesIO()
    im = ImageGrab.grab().convert("RGB")
    size = im.size
    im.thumbnail((1000, 1000))
    im.save(b, "JPEG", quality=60)
    print("PIC", name, base64.b64encode(b.getvalue()).decode(), flush=True)
    white = min(im.getpixel((400, 450))) > 245 and min(im.getpixel((650, 330))) > 245
    print("firewall question on the screen:", white, flush=True)
    return size


what = sys.argv[1]
w, _h = pic(what + "-screen")
if what != "look":
    x = {"allow": 404, "cancel": 593}[what]
    mouse.click(coords=(round(x * w / 1000), round(515 * w / 1000)))
    time.sleep(4)
    print("pressed", what, flush=True)
    pic(what + "-after")
