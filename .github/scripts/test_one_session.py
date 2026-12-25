"""One window, as a user has it: files opened and closed as tabs, a page sent to be enhanced and saved, again and again."""
import os

from openscan.qt.QtWidgets import QApplication

from tests.pdf_fixtures import workspace_pdf
from tests.test_one_window import win  # noqa: F401 - fixture


def test_session(win, monkeypatch, tmp_path):  # noqa: F811
    from openscan.gui import app_settings as prefs
    monkeypatch.setattr(prefs, "output_dir", lambda create=True: str(tmp_path))
    for n in range(6):
        a = workspace_pdf(str(tmp_path), 3, "a%d.pdf" % n)
        b = workspace_pdf(str(tmp_path), 2, "b%d.pdf" % n)
        win.open_viewer([a])
        win.open_viewer([b])
        win.viewer.close_tab(len(win._views()) - 1)
        win.viewer.enhance_pages()
        win.scan_tab.open_in_workspace()
        for v in win._views():
            v.dirty = False
        while win._views():
            win.viewer.close_tab(0)
        if n % 2:
            for _ in range(10):
                QApplication.processEvents()
        print("round", n, flush=True)
