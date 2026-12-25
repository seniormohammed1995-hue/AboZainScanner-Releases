"""Redacts and saves with the app's own buttons, pressed from inside the process. Run from the source folder."""
import sys,os,glob; sys.path.insert(0, os.getcwd())
from openscan.qt import API
from openscan.qt.QtWidgets import *
from openscan.qt.QtCore import QTimer
a=QApplication([]); a.setQuitOnLastWindowClosed(False); print("INSIDE", API, flush=True)
from openscan.gui import pdf_viewer as pv, pro_gate, auto_redact_ui as U
pro_gate.is_pro=lambda:True
w=pv.PdfViewerWindow(); w.show(); w.open_files([sys.argv[1]]); a.processEvents()
v=w._view(); d=U.AutoRedactDialog(w,v); d.find(); print("INSIDE hits",d.list.topLevelItemCount() if hasattr(d.list,'topLevelItemCount') else d.list.count(), flush=True)
def press():
    b=QApplication.activeModalWidget(); print("INSIDE modal",type(b).__name__, b.text()[:60].encode('ascii','replace') if hasattr(b,'text') else '',flush=True)
    b.buttons()[0].click() if hasattr(b,'buttons') else None

o=pv.QMessageBox
QTimer.singleShot(400,press); d.pick_all.click(); d.apply() if hasattr(d,"apply") else d.redact()
QTimer.singleShot(300,press); r=w.save(); print("INSIDE save ->", r, len(glob.glob(os.path.dirname(sys.argv[1])+"/*.pdf")), "files", flush=True)
os._exit(0)
