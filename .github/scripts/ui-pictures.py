# Opens the app's main window and a PDF from source and saves pictures: python probe.py <source> <out dir> <lang>
import os, sys, base64, io
src, out, lang = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
os.chdir(src); sys.path.insert(0, src); os.makedirs(out, exist_ok=True)
exec(open("tests/conftest.py", encoding="utf-8").read())
from openscan import i18n; i18n.set_language_for_this_run(lang)
from openscan.qt.QtWidgets import QApplication, QToolButton
from openscan.qt.QtGui import QFont
from openscan.qt.QtCore import Qt
QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.Round)
a = QApplication([]); a.setStyle("Fusion"); a.setFont(QFont("Segoe UI", 10))
from openscan.gui import theme
a.setLayoutDirection(i18n.layout_direction()); a.setStyleSheet(theme.stylesheet())
from openscan.gui.main_window import MainWindow
from openscan.core import pdfdoc
from tests.qt_test import QTest
d = pdfdoc.Document(); d.new_page(); pdf = os.path.join(out, "x.pdf"); d.save(pdf); d.close()
w = MainWindow(); w.show()
def snap(name, crop=None):
    QTest.qWait(400); p = w.grab()
    p.save(os.path.join(out, name + ".png"))
for W, H in ((1366, 728), (1920, 1040)):
    w.resize(W, H); w._switch(0); w.tabs.setCurrentIndex(0) if hasattr(w, "tabs") else None
    snap(f"{lang}_{H}_home")
    navs = [b for b in w.findChildren(QToolButton) if b.objectName() == "nav" and b.isVisible()]
    print(lang, w.width(), w.height(), "nav height", sorted({b.height() for b in navs}), "wanted", sorted({b.sizeHint().height() for b in navs}), "font line", navs[0].fontMetrics().height(), flush=True)
w.resize(1366, 728); w._switch(w.pages.index(w.ocr_tab))
w.ocr_tab.text.setLayoutDirection(Qt.RightToLeft)       # an Arabic page
w.ocr_tab.text.setPlainText("نسبة الخصم ١٥% من قيمة الفاتورة\nالدفعة المقدمة 32,175 جنيه عند التوقيع\nPayment terms: 45 days\n120   185   22,200")
snap(f"{lang}_text")
w.open_viewer([pdf]); snap(f"{lang}_pdf")
v = w.findChild(__import__("openscan.gui.pdf_viewer", fromlist=["x"]).PdfViewerWindow)
v.ribbon.set_tab("edit"); snap(f"{lang}_pdf_edit")
b = v.ribbon.findChildren(__import__("openscan.gui.ribbon", fromlist=["x"]).RibbonButton)[0]
fm = b.fontMetrics(); print("ribbon font", fm.height(), fm.ascent(), fm.descent(), "step", b._step(), "button", b.height(), flush=True)
sys.stdout.flush(); os._exit(0)
