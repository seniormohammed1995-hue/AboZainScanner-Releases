"""CI only: the link with the Android app in the INSTALLED private test copy, used like a user.
Opens «الموبايل», answers the Windows firewall question with «Allow», reads the code from the screen and
plays the phone (pair, wrong number, right number, send), then loses the phone's data and pairs again.
usage: link.py <program>"""
import base64
import hashlib
import http.client
import io
import json
import os
import re
import ssl
import subprocess
import sys
import time
from urllib.parse import parse_qs, quote, urlsplit

import cv2
import numpy as np
import psutil
from PIL import Image, ImageGrab
from pywinauto import Desktop, mouse

desk = Desktop(backend="uia")
NAV, PAIR = ("الموبايل", "Phone"), ("اربط موبايل", "Connect a phone")
YES, AGAIN = ("موافق", "Approve"), ("اربط من جديد", "Pair again")
SURE = ("نعم", "&Yes", "Yes")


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
    say("RESULT link installed FAIL:", why)
    sys.exit(1)


def controls(*kinds):
    for w in [w for w in desk.windows() if w.process_id() == app.pid]:
        for kind in kinds:
            try:
                yield from w.descendants(control_type=kind)
            except Exception as exc:          # a window that closed meanwhile
                say("skipped a window:", type(exc).__name__)


def press(names, seconds=30):
    end = time.time() + seconds
    seen = []
    while time.time() < end:
        seen = [(b.window_text().strip(), b) for b in controls("Button", "CheckBox", "RadioButton")]
        for text, b in seen:
            if re.sub(r"\s*\(\d+\)$", "", text) in names and b.is_visible():
                b.click_input()
                return
        time.sleep(1)
    say("buttons:", [t for t, _b in seen][:50])
    stop(f"no button {names[0]}")


def texts():
    return [t.window_text().strip() for t in controls("Text")]


def until(what, seconds, get):
    end = time.time() + seconds
    while time.time() < end:
        v = get()
        if v:
            return v
        time.sleep(1)
    stop(what)


def code(old=""):
    img = cv2.cvtColor(np.array(ImageGrab.grab().convert("RGB")), cv2.COLOR_RGB2BGR)
    for f in (1, 2, 1.5, 3):
        t = cv2.QRCodeDetector().detectAndDecode(cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC))[0]
        if t.startswith("zainscanner://pair") and t != old:
            return t
    return ""


def question(im):
    """The Windows question is a white box in the middle, over the dimmed screen."""
    w = im.width / 1000
    return min(im.getpixel((round(400 * w), round(450 * w)))) > 245 and max(im.getpixel((round(150 * w), round(20 * w)))) < 190


def rules():
    exe = psutil.Process(app.pid).exe()
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        f"Get-NetFirewallApplicationFilter -Program '{exe}' -EA SilentlyContinue | Get-NetFirewallRule |"
                        " ForEach-Object { \"$($_.Direction) $($_.Action) $($_.Profile)\" }"], capture_output=True, text=True)
    return r.stdout.split("\n")[:-1]


class Phone:
    def __init__(self, qr):
        q = {k: v[0] for k, v in parse_qs(urlsplit(qr).query).items()}
        self.host, self.port, self.word = q["h"], int(q["p"]), q["t"]
        self.mark, self.auth = base64.urlsafe_b64decode(q["f"] + "="), {}

    def ask(self, method, path, body=b"", headers=None):
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE
        c = http.client.HTTPSConnection(self.host, self.port, timeout=15, context=ctx)
        try:
            c.connect()
            if hashlib.sha256(c.sock.getpeercert(True)).digest() != self.mark:
                stop("the certificate is not the one in the code")
            c.request(method, path, json.dumps(body).encode() if isinstance(body, dict) else body, {**self.auth, **(headers or {})})
            r = c.getresponse()
            return r.status, json.loads(r.read() or b"{}")
        finally:
            c.close()

    def pair(self, name, wrong=False):
        s, d = self.ask("POST", "/pair", {"code": self.word, "name": name})
        if s != 202 or "number" in d:
            stop(f"/pair {s} {sorted(d)}")
        number = until("no number on the screen", 20, lambda: next((t for t in texts() if re.fullmatch(r"\d{4}", t)), ""))
        pic("number")
        if wrong:
            say("wrong number:", self.ask("POST", "/pair/number", {"id": d["id"], "number": "0000" if number != "0000" else "1111"}))
        s, _ = self.ask("POST", "/pair/number", {"id": d["id"], "number": number})
        if s != 200:
            stop(f"/pair/number {s}")
        time.sleep(2)
        pic("approve")
        press(YES)
        s, g = until("no key after the approval", 20, lambda: (lambda r: r if r[0] == 200 else None)(self.ask("POST", "/pair/wait", {"id": d["id"]})))
        self.auth = {"Authorization": f"Zain {g['device']}.{g['key']}"}

    def send(self, fid, name):
        b = io.BytesIO()
        Image.new("RGB", (1240, 1754), "white").save(b, "PDF")
        data = b.getvalue()
        s, _ = self.ask("PUT", f"/file/{fid}", data, {"X-Name": quote(name), "X-Rev": "1", "X-Sha256": hashlib.sha256(data).hexdigest()})
        say("sent", name, s)
        return data


def arrived(name, data):
    for root, _d, files in os.walk(os.path.expanduser("~\\Documents")):
        if name + ".pdf" in files:
            with open(os.path.join(root, name + ".pdf"), "rb") as f:
                same = f.read() == data
            say("arrived in", root.replace(os.path.expanduser("~"), "~"), "same bytes:", same)
            return same
    return False


app = subprocess.Popen(sys.argv[1:])
until("the app did not open", 60, lambda: [w for w in desk.windows() if w.process_id() == app.pid])
time.sleep(12)
say("firewall rules before:", rules() or "none")
press(NAV)
time.sleep(1)
press(PAIR)
time.sleep(6)
shot = pic("pairing")
say("Windows firewall question on the screen:", question(shot))
if question(shot):
    k = shot.width / 1000
    mouse.click(coords=(round(404 * k), round(515 * k)))
    time.sleep(4)
say("firewall rules after «Allow»:", rules() or "none")
first = until("the code can't be read from the screen", 30, code)
p = Phone(first)
p.pair("Galaxy A54", wrong=True)
data = p.send("1" * 32, "فاتورة حديد")
until("the file is not in the folder", 20, lambda: arrived("فاتورة حديد", data))
time.sleep(3)
pic("received")

# the phone app was deleted and installed again: it knows nothing, and the old pairing goes quiet
say("waiting for the phone to look away…")
time.sleep(85)
pic("offline")
press(AGAIN)
time.sleep(2)
pic("sure")
press(SURE)
second = until("no new code", 30, lambda: code(first))
old = p.auth
p = Phone(second)
p.auth = old
s, _ = p.ask("POST", "/hello", {})
say("the old key after pairing again:", s)
if s == 200:
    stop("the old key still opens the computer")
p.auth = {}
p.pair("Galaxy A54")
data = p.send("2" * 32, "بعد التثبيت")
until("the second file is not in the folder", 20, lambda: arrived("بعد التثبيت", data))
time.sleep(3)
pic("again")
for w in [w for w in desk.windows() if w.process_id() == app.pid]:
    w.close()
try:
    say("app closed, exit code", app.wait(30))
except subprocess.TimeoutExpired:
    stop("still open after closing its window")
say("RESULT link installed PASS")
