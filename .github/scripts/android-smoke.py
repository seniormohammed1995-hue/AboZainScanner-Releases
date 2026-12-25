"""Tries the minified release APK on the emulator by its screen only (no test code inside the app)."""
import base64, os, re, subprocess, sys, time
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont

ADB = os.environ["ANDROID_HOME"] + "/platform-tools/adb"
P = "com.zaindev.zainscanner"
bad = []


def sh(*a, raw=False):
    r = subprocess.run([ADB, *a], capture_output=True)
    return r.stdout if raw else (r.stdout + r.stderr).decode("utf-8", "replace")


def nodes():
    for _ in range(4):
        sh("shell", "uiautomator dump /sdcard/u.xml")
        try:
            return [n for n in ET.fromstring(sh("exec-out", "cat /sdcard/u.xml", raw=True)).iter("node")]
        except ET.ParseError:
            time.sleep(1)
    return []


def label(n):
    return n.get("text") or n.get("content-desc") or ""


def texts():
    return [label(n) for n in nodes() if label(n)]


def shot(name):
    open(f"shots/{name}.png", "wb").write(sh("exec-out", "screencap -p", raw=True))


def wait(rx, seconds=25):
    end = time.time() + seconds
    while time.time() < end:
        for n in nodes():
            if re.search(rx, label(n), re.I):
                return n
        time.sleep(1)


def tap(rx, seconds=25):
    n = wait(rx, seconds)
    if n is None:
        return False
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", n.get("bounds")))
    sh("shell", f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
    time.sleep(2)
    return True


def check(name, ok):
    print("RESULT", name, "PASS" if ok else "FAIL", "" if ok else "| " + " | ".join(texts())[:500], flush=True)
    shot(name)
    if not ok:
        bad.append(name)


def media(name):
    out = sh("shell", "content query --uri content://media/external/file --projection _id:_display_name")
    return re.findall(rf"_id=(\d+), _display_name={re.escape(name)}", out)[-1]


def view(name, mime, what="file"):
    sh("shell", f"am start -a android.intent.action.VIEW -t {mime} -d content://media/external/{what}/{media(name)} --grant-read-uri-permission -n {P}/.MainActivity")


im = Image.new("RGB", (1600, 2200), (90, 90, 90))
d = ImageDraw.Draw(im)
d.polygon([(190, 210), (1400, 170), (1440, 2010), (160, 2040)], fill="white")
f = ImageFont.load_default(size=80)
for i, t in enumerate(["INVOICE 2026", "Total amount 4500", "Thank you"]):
    d.text((330, 480 + i * 260), t, fill="black", font=f)
im.save("paper.jpg", quality=92)
open("contract.pdf", "wb").write(base64.b64decode(os.environ["PDF"]))
print(sh("install", "-r", sys.argv[1]).strip())
print(re.findall(r"versionName=\S+|versionCode=\d+|flags=\[.*DEBUGGABLE.*", sh("shell", f"dumpsys package {P}")))
for x in ("paper.jpg", "contract.pdf"):
    sh("push", x, f"/sdcard/Download/{x}")
sh("shell", "content call --uri content://media --method scan_volume --arg external_primary")
time.sleep(5)
sh("logcat", "-b", "crash", "-c")

sh("shell", f"am start -n {P}/.MainActivity"); time.sleep(10)
print("home:", texts())
check("home", wait(r"^Settings$") is not None)
check("no-tester-screen", not any(re.search("tester|trial version", t, re.I) for t in texts()))

view("contract.pdf", "application/pdf"); check("open-pdf", wait(r"contract") is not None and wait("^Print$") is not None)
sh("shell", "cmd uimode night yes"); time.sleep(6); check("dark-mode-keeps-pdf", wait(r"contract") is not None)
sh("shell", "cmd uimode night no"); time.sleep(5)
sh("shell", "input keyevent HOME"); time.sleep(3); sh("shell", f"am kill {P}"); time.sleep(3)
print("pid after kill:", repr(sh("shell", f"pidof {P}").strip()))
view_before = time.time()
sh("shell", "input keyevent APP_SWITCH"); time.sleep(4); sh("shell", "input tap 540 1000"); time.sleep(8)
check("killed-keeps-pdf", wait(r"contract") is not None)
tap("^Print$"); check("print-screen", wait(r"printer", 20) is not None)
print("print:", texts())

sh("shell", f"am force-stop {P}")
view("paper.jpg", "image/jpeg", "images/media"); check("open-photo", wait(r"paper") is not None)
tap("^Edit$"); time.sleep(8); print("pages:", texts()); check("photo-to-document", wait(r"1 page|page 1|Enhance|Save|Add", 20) is not None)

sh("shell", f"am force-stop {P}"); sh("shell", f"am start -n {P}/.MainActivity"); time.sleep(8)
print("home with a document:", texts())
# reading text (Tesseract) from the saved document
tap("^paper$"); time.sleep(4); tap("more|⋮", 3) or sh("shell", "input tap 1010 190"); time.sleep(2); print("menu:", texts())
tap("text", 5); time.sleep(3); print("ocr screen:", texts())
if wait("INVOICE|4500", 5) is None:
    tap("read|extract|start|text", 5)
check("read-text", wait("INVOICE.*2026|4500", 60) is not None); print("ocr:", texts())
# the camera: one shot becomes a page
sh("shell", f"pm grant {P} android.permission.CAMERA"); sh("shell", f"am force-stop {P}"); sh("shell", f"am start -n {P}/.MainActivity"); time.sleep(8)
tap("^Scan paper$"); time.sleep(8); print("camera:", texts()); shot("camera")
sh("shell", "input tap 540 1709"); time.sleep(12); print("after the shot:", texts()); shot("camera-after")
for step in ("^Next$|^Done$|^Continue$|^Confirm$|^Save$|^OK$|^1$",) * 2:
    if any(re.search("Save & share|Add page|^Page$", t) for t in texts()):
        break
    tap(step, 5); time.sleep(4); print("then:", texts())
check("camera-shot-to-page", wait("Save & share|^Page$|Page 1 of 1", 15) is not None)
sh("shell", f"am force-stop {P}"); sh("shell", f"am start -n {P}/.MainActivity"); time.sleep(8)
tap("^Tools$"); print("tools:", texts()); check("tools", len(texts()) > 8)

print("crash log:", sh("logcat", "-b", "crash", "-d")[-3000:] or "empty")
check("no-crash", P not in sh("logcat", "-b", "crash", "-d"))
sys.exit(bool(bad))
