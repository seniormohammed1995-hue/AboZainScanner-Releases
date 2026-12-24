"""CI only: opens the real app window (from source) with the phone window on, for ci_phone.js and
firewall.py. usage: app.py <work dir> <expected pages> [address to listen on]"""
import os
import sys
import time

work, pages = sys.argv[1], int(sys.argv[2])
want = sys.argv[3] if len(sys.argv) > 3 else ""
sys.path[:0] = [os.getcwd(), os.path.join(os.getcwd(), "tests")]
import conftest  # noqa: F401,E402  settings go to a temporary file
from openscan.qt.QtWidgets import QApplication  # noqa: E402
from openscan import i18n  # noqa: E402

i18n.set_language_for_this_run("ar")
app = QApplication([])
app.setLayoutDirection(i18n.layout_direction())
from openscan.gui import app_settings as prefs, theme  # noqa: E402

for k in ("check_updates", "dev_messages", "usage_counter"):
    prefs.set(k, False)
app.setStyleSheet(theme.stylesheet())
from openscan.gui import phone_dialog  # noqa: E402
from openscan.gui.main_window import MainWindow  # noqa: E402


def spin(seconds, until=lambda: False):
    end = time.time() + seconds
    while time.time() < end and not until():
        app.processEvents()
        time.sleep(0.005)


def note(name, text="x"):
    with open(os.path.join(work, name + ".tmp"), "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(os.path.join(work, name + ".tmp"), os.path.join(work, name))


found = phone_dialog.local_addresses()
print("addresses", found, flush=True)
if want:
    phone_dialog.local_addresses = lambda: [a for a in found if a[0] == want]
w = MainWindow()
w.resize(1280, 800)
w.show()
w._switch(0)
w.scan_tab.receive_from_phone()
d = w.scan_tab._phone_dlg
spin(1)
print("status", d.status.text(), flush=True)
d.grab().save(os.path.join(work, "window-1.png"))
note("url", d.link.url)
spin(150, lambda: os.path.exists(os.path.join(work, "sent")))
print("pages", [(p.name, p.image.shape) for p in w.scan_tab.pages], flush=True)
d.grab().save(os.path.join(work, "window-2.png"))
ok = len(w.scan_tab.pages) == pages
w.close()
spin(1)
print("server after closing the app window:", d.link, flush=True)
ok = ok and d.link is None
note("closed")
spin(3)
os._exit(0 if ok else 1)
