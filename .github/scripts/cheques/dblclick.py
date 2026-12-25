"""Does a double click on a row open the cheque on real Windows? Source run, made-up data."""
import ctypes, os, sys, tempfile, threading, time
from datetime import date
sys.path.insert(0, os.getcwd())
from openscan.qt.QtCore import QEvent, QObject, QTimer
from openscan.qt.QtWidgets import QApplication
a = QApplication([])
from openscan.core import cheque_book as B
from openscan.gui import cheques_ui as U
b = B.ChequeBook(tempfile.mkdtemp() + "/r"); k = b.add_bank("x"); b.add("out", k, "451", "n", 100, date(2027, 1, 10))
w = U.ChequesWindow(None, b); w.show(); w.activateWindow(); w.tabs.setCurrentIndex(1)
t = [t for t in w.findChildren(U.Table) if t.on_open and t.isVisible()][0]
seen = []
class Spy(QObject):
    def eventFilter(self, o, e):
        if e.type() in (QEvent.MouseButtonPress, QEvent.MouseButtonDblClick, QEvent.MouseButtonRelease):
            seen.append((type(o).__name__, str(e.type()).split(".")[-1]))
        return False
spy = Spy(); a.installEventFilter(spy)
U.ChequePage.exec = lambda s: seen.append("PAGE OPENED")
u = ctypes.windll.user32
print("double click time", u.GetDoubleClickTime())
def at():
    p = t.viewport().mapToGlobal(t.visualItemRect(t.item(0, 1)).center()); r = w.devicePixelRatioF()
    return int(p.x() * r), int(p.y() * r)
def raw(gap):
    def go():
        x, y = pos; u.SetCursorPos(x, y); time.sleep(.3)
        for _ in range(2):
            u.mouse_event(2, 0, 0, 0, 0); time.sleep(.01); u.mouse_event(4, 0, 0, 0, 0); time.sleep(gap)
    return go
def pwa():
    from pywinauto import mouse
    mouse.double_click(coords=pos)
for name, fn in (("raw 80ms", raw(.08)), ("raw 200ms", raw(.2)), ("pywinauto", pwa), ("raw 80ms again", raw(.08))):
    seen.clear(); pos = at(); th = threading.Thread(target=fn); th.start()
    end = time.time() + 3
    while time.time() < end: a.processEvents(); time.sleep(.005)
    print(name, pos, seen, flush=True)
