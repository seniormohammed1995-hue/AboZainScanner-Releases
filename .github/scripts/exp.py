"""pytest plugin: switches off one part of the app at a time, to find which one stops the 32-bit run."""
import os

import pytest

V = os.environ.get("EXP", "")


@pytest.fixture(autouse=True)
def _variant(monkeypatch):
    from openscan.qt.QtWidgets import QApplication
    from openscan.gui import mascot, scan_tab, qt_utils
    if V == "nomascot":
        monkeypatch.setattr(mascot, "ENABLED", False)
    if V == "nopaint":
        monkeypatch.setattr(mascot.Mascot, "_paint", lambda *a, **k: None)
    if V == "noanalysis":
        monkeypatch.setattr(scan_tab.AnalysisWorker, "run", lambda self: None)
    if V == "nofull":
        monkeypatch.setattr(scan_tab.FullRenderWorker, "run", lambda self: None)
    if V == "nothreads":
        monkeypatch.setattr(scan_tab.AnalysisWorker, "run", lambda self: None)
        monkeypatch.setattr(scan_tab.FullRenderWorker, "run", lambda self: None)
    if V in ("pump", "nodialog"):
        real = scan_tab.ScanTab.open_in_workspace

        def first(self, *a):
            for _ in range(20):
                QApplication.processEvents()
            print("pumped", flush=True)
            return real(self, *a)
        monkeypatch.setattr(scan_tab.ScanTab, "open_in_workspace", first)
    if V == "nodialog":
        class Quiet:
            def __getattr__(self, name):
                return lambda *a, **k: False
        for mod in (scan_tab, qt_utils):
            monkeypatch.setattr(mod, "make_progress", lambda *a, **k: Quiet(), raising=False)
    if V == "nogc":
        import gc
        gc.disable()
    yield
