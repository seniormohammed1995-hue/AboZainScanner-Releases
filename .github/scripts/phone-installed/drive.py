"""CI only: uses the app like a user. Opens «من الموبايل», answers the Windows firewall question with
«Allow», then a phone-size browser sends two photos with the QR code read from the screen.
usage: drive.py <container network address> <photo> <photo> -- <program> [arguments]
The "phone" that tests the firewall is a container: its traffic really comes in from outside."""
import base64
import io
import os
import subprocess
import sys
import time

import cv2
import numpy as np
import psutil
from PIL import ImageGrab
from pywinauto import Desktop, mouse

cut = sys.argv.index("--")
want, photos, command = sys.argv[1], sys.argv[2:cut], sys.argv[cut + 1:]
NAV, PHONE = ("مسح المستندات", "Scan documents"), ("من الموبايل", "From phone")
desk = Desktop(backend="uia")


def say(*a):
    print("::", *a, flush=True)


def pic(name):
    im = ImageGrab.grab().convert("RGB")
    full = im.copy()
    im.thumbnail((1000, 1000))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=60)
    print("PIC", name, base64.b64encode(b.getvalue()).decode(), flush=True)
    return full


def stop(why):
    pic("stopped")
    say("STOPPED:", why)
    sys.exit(1)


def pids():
    try:
        p = psutil.Process(app.pid)
        return {app.pid} | {c.pid for c in p.children(recursive=True)}
    except psutil.Error:
        return {app.pid}


def windows():
    mine = pids()
    return [w for w in desk.windows() if w.process_id() in mine]


def controls(kind):
    for w in windows():
        try:
            yield from w.descendants(control_type=kind)
        except Exception as exc:          # a window that closed meanwhile
            say("skipped a window:", type(exc).__name__)


def listening():
    return sorted({(c.laddr.ip, c.laddr.port) for c in psutil.net_connections("tcp")
                   if c.pid in pids() and c.status == "LISTEN" and c.laddr.ip != "127.0.0.1"})


def container(step):
    for ip, port in listening():
        code = subprocess.run(["docker", "run", "--rm", os.environ["PHONE_IMAGE"], "curl.exe", "-s", "-o", "NUL", "-m", "8",
                               "-w", "%{http_code}", f"http://{ip}:{port}/"], capture_output=True, text=True).stdout
        say(f"{step}: outside phone gets {code} (200 = opens, 000 = blocked, 403 = reached, other network); "
            f"container network: {ip == want}")


def rules(step):
    exe = psutil.Process(app.pid).exe()
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        f"Get-NetFirewallApplicationFilter -Program '{exe}' -EA SilentlyContinue | Get-NetFirewallRule |"
                        " ForEach-Object { \"$($_.Direction) $($_.Action) $($_.Profile)\" }"], capture_output=True, text=True)
    say(f"{step}: firewall rules:", r.stdout.split("\n")[:-1] or "none")


def question(im):
    """The Windows question is a white box in the middle, over the dimmed screen."""
    w = im.width / 1000
    return min(im.getpixel((round(400 * w), round(450 * w)))) > 245 and max(im.getpixel((round(150 * w), round(20 * w)))) < 190


def qr():
    img = cv2.cvtColor(np.array(ImageGrab.grab().convert("RGB")), cv2.COLOR_RGB2BGR)
    for f in (1, 2, 1.5, 3):
        t = cv2.QRCodeDetector().detectAndDecode(cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC))[0]
        if t.startswith("http://"):
            return t
    return ""


app = subprocess.Popen(command)
for _ in range(60):
    if windows():
        break
    time.sleep(1)
time.sleep(12)
pic("start")
found = None
for _ in range(10):
    buttons = [(b.window_text().strip(), b) for kind in ("Button", "CheckBox", "RadioButton") for b in controls(kind)]
    found = next((b for t, b in buttons if t in PHONE and b.is_visible()), None)
    if found:
        break
    nav = next((b for t, b in buttons if t in NAV), None)
    if nav:
        nav.click_input()
    time.sleep(2)
if not found:
    say("buttons:", [t for t, _b in buttons][:40])
    stop("no phone button")
found.click_input()
time.sleep(6)
shot = pic("phone-window")
say("Windows firewall question on the screen:", question(shot))
rules("before the answer")
container("before the answer")
if question(shot):
    k = shot.width / 1000
    mouse.click(coords=(round(404 * k), round(515 * k)))
    time.sleep(4)
    pic("after-allow")
rules("after «Allow»")
container("after «Allow»")
for _ in range(6):
    if any(ip == want for ip, _p in listening()):
        break
    box = next((c for c in controls("ComboBox") if "." in " ".join(c.texts() or [])), None) \
        or next(iter(controls("ComboBox")), None)
    if box is None:
        stop("no list of networks")
    box.set_focus()
    box.type_keys("{DOWN}")
    time.sleep(2)
else:
    say("listening on", len(listening()), "address(es), container network not chosen")
container("after choosing the network")
url = ""
for _ in range(10):
    url = qr()
    if url:
        break
    time.sleep(2)
if not url:
    stop("QR code not read")
work = os.path.abspath("work")
os.makedirs(work, exist_ok=True)
for name, text in (("closed", "x"), ("url", url)):
    with open(os.path.join(work, name), "w") as f:
        f.write(text)
r = subprocess.run(["node", "phone.js", work, "chromium", *photos], capture_output=True, text=True, encoding="utf-8")
say("photos:", r.stdout.strip().replace("\n", " | "), "| exit", r.returncode)
time.sleep(6)
pic("photos-in-the-app")
for w in windows():
    try:
        w.close()
        time.sleep(1)
    except Exception as exc:
        say("closing:", type(exc).__name__)
try:
    say("app closed, exit code", app.wait(30))
except subprocess.TimeoutExpired:
    pic("still-open")
    say("app still open after closing its window")
say("still listening after closing:", bool(listening()))
sys.exit(r.returncode)
