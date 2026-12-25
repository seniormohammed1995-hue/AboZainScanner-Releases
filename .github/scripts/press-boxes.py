"""Real mouse presses on message boxes made the ways the app makes them: does the program know which button
was pressed? Run from the source folder."""
import ctypes, os, sys
sys.path.insert(0, os.getcwd())
from openscan.qt import API
from openscan.qt.QtCore import QTimer
from openscan.qt.QtWidgets import QApplication, QMessageBox, QMainWindow, QCheckBox
u = ctypes.windll.user32
a = QApplication([]); a.setQuitOnLastWindowClosed(False)
from openscan.gui import wheel_guard; wheel_guard.install(a)      # like the app
w = QMainWindow(); w.resize(900, 600); w.show()
A, D, R, X = QMessageBox.AcceptRole, QMessageBox.DestructiveRole, QMessageBox.RejectRole, QMessageBox.ActionRole
def plain(roles):
    b = QMessageBox(w); b.setText("?"); return b, [b.addButton("b%d" % i, r) for i, r in enumerate(roles)]
def made(roles):
    b = QMessageBox(QMessageBox.Warning, "t", "?", QMessageBox.NoButton, w); return b, [b.addButton("b%d" % i, r) for i, r in enumerate(roles)]
def check(roles):
    b, k = plain(roles); b.setCheckBox(QCheckBox("again")); return b, k
def default(roles):
    b, k = plain(roles); b.setDefaultButton(k[0]); return b, k
bad = 0
for name, make, roles in (("save/drop/cancel", plain, (A, D, R)), ("go/cancel", plain, (A, R)), ("warning go/cancel", made, (A, R)),
                          ("with a check box", check, (A, R)), ("with a default", default, (A, D, R)), ("two accepts", plain, (A, A, R)),
                          ("accept/action/reject", plain, (A, X, R))):
    for n in range(len(roles)):
        b, keep = make(roles)
        def press():
            g = keep[n].mapToGlobal(keep[n].rect().center()); s = b.devicePixelRatioF()
            u.SetCursorPos(int(g.x() * s), int(g.y() * s))
            QTimer.singleShot(150, lambda: (u.mouse_event(2, 0, 0, 0, 0), u.mouse_event(4, 0, 0, 0, 0)))
        QTimer.singleShot(250, press)
        b.exec()
        got = b.clickedButton()
        same = got is keep[n]; bad += not same
        print("PRESS", API, name, "button", n, "known" if same else "NOT known (%s)" % (got and got.text()), flush=True)
print("PRESS total not known:", bad, flush=True)
os._exit(0)
