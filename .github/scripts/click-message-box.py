import sys
try:
    from PySide2 import QtWidgets as W, QtCore as C; API="PySide2"
except ImportError:
    from PySide6 import QtWidgets as W, QtCore as C; API="PySide6"
a=W.QApplication([]); print("CLICK", API, flush=True)
for label in ("held",):
    b=W.QMessageBox(); c=b.addButton("x",W.QMessageBox.AcceptRole); r=b.addButton("y",W.QMessageBox.DestructiveRole)
    C.QTimer.singleShot(200,c.click); b.exec() if hasattr(b,'exec') else b.exec_()
    k=b.clickedButton(); print("CLICK is:",k is c,"==",k==c,type(k),type(c))
box = W.QMessageBox(); keep = box.addButton("copy", W.QMessageBox.AcceptRole); box.addButton("no", W.QMessageBox.RejectRole)
C.QTimer.singleShot(200, keep.click)
def ask():
    box.exec_() if hasattr(box, "exec_") else box.exec()
    clicked = box.clickedButton()
    return "copy" if clicked is keep else "none"
print("CLICK like the app:", ask(), flush=True)
