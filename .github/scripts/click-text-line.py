"""«تعديل نص الملف» with the real Windows mouse and keyboard, from source: does the line open and take the
new words? Also says what takes the focus when it is not a real press. Run from the source folder."""
import ctypes, os, sys, time
sys.path.insert(0, os.getcwd())
from openscan.qt.QtCore import Qt, QEvent, QObject
from openscan.qt.QtWidgets import QApplication
from tests.qt_test import QTest
app = QApplication.instance() or QApplication(sys.argv)
from openscan.gui import pdf_viewer, pro_gate
pro_gate.is_pro = lambda: False
pro_gate.open_editor_allowed = lambda *a: True
pro_gate.first_use_notice = lambda *a: None
pro_gate.ok = True
pro_gate.allow_pro_save = lambda *a, **k: True
u32 = ctypes.windll.user32
u32.SetProcessDPIAware()
def name(w): return "none" if w is None else "%s#%s" % (type(w).__name__, w.objectName())
class Spy(QObject):
    def eventFilter(self, o, e):
        if e.type() in (QEvent.FocusIn, QEvent.FocusOut, QEvent.WindowActivate, QEvent.WindowDeactivate) and o.isWidgetType():
            r = e.reason() if e.type() in (QEvent.FocusIn, QEvent.FocusOut) else ""
            print("   event", e.type(), r, name(o), flush=True)
        return False
spy = Spy(); app.installEventFilter(spy)
def wait(ms): QTest.qWait(ms)
def run(label, real, settle):
    print("==", label, flush=True)
    w = pdf_viewer.PdfViewerWindow(); w.resize(1300, 900); w.show()
    w.open_files([sys.argv[1]]); app.processEvents()
    w.ribbon.set_tab("edit"); w.set_tool("edit_text")
    if settle: wait(settle)
    v = w._view()
    ln = next(x for x in v._lines_of(0) if "contract" in x.text)
    p = v._to_canvas(0, ln.rect).center().toPoint()
    print("   active window:", w.isActiveWindow(), "foreground is ours:", u32.GetForegroundWindow() == int(w.winId()), flush=True)
    if real:
        g = v.canvas.mapToGlobal(p); s = w.devicePixelRatioF()
        u32.SetCursorPos(int(g.x() * s), int(g.y() * s)); wait(200)
        u32.mouse_event(2, 0, 0, 0, 0); wait(60); u32.mouse_event(4, 0, 0, 0, 0); wait(600)
    else:
        QTest.mouseClick(v.canvas, Qt.LeftButton, Qt.NoModifier, p); app.processEvents()
    print("   RESULT", label, "line open:", v._editor is not None, "text:", ascii(v.editor_text()), flush=True)
    if real and v._editor:
        for c in "NEW WORDS":
            k = ord(c); u32.keybd_event(k, 0, 0, 0); u32.keybd_event(k, 0, 2, 0); wait(30)
        u32.keybd_event(13, 0, 0, 0); u32.keybd_event(13, 0, 2, 0); wait(500)
        print("   RESULT", label, "after typing:", [ascii(o.text) for o in v.objects], "undo steps:", len(v.undo_stack), flush=True)
    for x in w._views(): x.dirty = False
    w.close(); wait(200)
run("simulated press at once", False, 0)
run("simulated press after 1.5 s", False, 1500)
run("real mouse and keyboard", True, 2500)
os._exit(0)
