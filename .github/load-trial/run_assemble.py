"""Load trial of «جمع ورتب واضغط»: run_assemble.py FILESDIR. Prints one line per step."""
import os, sys, time, threading, faulthandler
faulthandler.dump_traceback_later(1800, exit=True)      # a hang ends with every thread's place, not silence
sys.path.insert(0, os.getcwd())
D = sys.argv[1]
def rss():
    try:
        import psutil
        return psutil.Process().memory_info().rss / 1e6
    except Exception:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e3
peak = [0.0]; stop = [False]
def watch():
    while not stop[0]:
        peak[0] = max(peak[0], rss()); time.sleep(0.05)
threading.Thread(target=watch, daemon=True).start()
def step(name, fn):
    peak[0] = rss(); t = time.time()
    try:
        r = fn(); note = "" if r is None else str(r)
    except BaseException as e:
        note = "RAISED %s: %s" % (type(e).__name__, str(e)[:150])
    time.sleep(0.06)
    print("%-46s %7.1f s  peak %6.0f MB  %s" % (name, time.time() - t, peak[0], note), flush=True)
from openscan.qt.QtWidgets import QApplication
app = QApplication.instance() or QApplication([])
from openscan.gui import assemble_ui as U, qt_utils
from openscan.core import assemble as A
errors = []
if hasattr(A, "free_memory"):
    import struct
    free = A.free_memory()
    print("python %d-bit, free memory %s MB, budget %d MB" % (struct.calcsize("P") * 8, free and free // 2 ** 20, A.memory_budget() // 2 ** 20), flush=True)
    mb = 2 ** 20
    scan = A.Sources().pages_of(os.path.join(D, "scan.pdf")) if os.path.exists(os.path.join(D, "scan.pdf")) else []
    for label, fr, b32 in (("this PC", None, None), ("32-bit build, 16 GB PC", 16000 * mb, True), ("64-bit, 4 GB free", 4000 * mb, False), ("64-bit, 2 GB free", 2000 * mb, False)):
        o = A.over_memory(scan, True, fr, b32)
        print("   450 MB scan on %-24s %s" % (label + ":", "fits" if o is None else "REFUSED need %d MB, budget %d MB, split in %d" % (o[0] // mb, o[1] // mb, o[2])), flush=True)
U.show_error = lambda parent, text, exc=None: errors.append((text.replace("\n", " | "), repr(exc)[:160] if exc else ""))
P = lambda *n: [os.path.join(D, x) for x in n]
photos = sorted(x for x in os.listdir(D) if x.startswith("photo"))
def fresh():
    p = U.AssemblePanel(); p.resize(1200, 760); p.show(); p.use_target.setChecked(True); p.gray.setChecked(False); p.pictures.setChecked(False); return p
def kb(fit): return "%s reached=%s method=%s dpi=%s text_kept=%s size=%.0f KB before=%.0f KB" % (
    fit.pages, fit.reached, fit.method, fit.dpi, fit.text_kept, fit.size / 1024, fit.before / 1024)

p = fresh()
step("add typed.pdf (400 pages)", lambda: p.add_files(P("typed.pdf")))
step("  move last 50 pages to the front", lambda: p.pages.move_rows(list(range(350, 400)), 0))
step("  prepare, target 500 KB", lambda: (p.amount.setValue(500), p.unit.setCurrentIndex(p.unit.findData("KB")), p.prepare(threaded=False), kb(p.fit))[-1])
step("  prepare, target 100 KB (cannot)", lambda: (p.amount.setValue(100), p.prepare(threaded=False), kb(p.fit))[-1])
step("  save", lambda: p.save(os.path.join(D, "out-typed.pdf")))
p.sources.close(); p.deleteLater()

p = fresh()
step("add 25 phone photos", lambda: p.add_files(P(*photos)))
step("  turn all 25", lambda: (p.pages.selectAll(), p.turn_selected())[-1])
step("  prepare, target 5 MB", lambda: (p.unit.setCurrentIndex(p.unit.findData("MB")), p.amount.setValue(5), p.prepare(threaded=False), kb(p.fit))[-1])
step("  prepare, target 1 MB", lambda: (p.amount.setValue(1), p.prepare(threaded=False), kb(p.fit))[-1])
def cancel_trial():
    from openscan.qt.QtCore import QTimer
    p.amount.setValue(1)
    QTimer.singleShot(2000, lambda: p._busy.cancel())
    ok = p.prepare(threaded=True)
    return "prepare returned %s, result kept: %s, screen says: %s" % (ok, p.fit is not None, p.result.text())
step("  cancel 2 s into preparing (target 1 MB)", cancel_trial)
step("  prepare, no target", lambda: (p.use_target.setChecked(False), p.prepare(threaded=False), kb(p.fit))[-1])
p.use_target.setChecked(True); p.sources.close(); p.deleteLater()

p = fresh()
step("add damaged + garbage + locked + typed", lambda: p.add_files(P("damaged.pdf", "garbage.pdf", "locked.pdf", "typed.pdf")))
print("   told the user:", errors[-1] if errors else "NOTHING", flush=True)
p.sources.close(); p.deleteLater()

if "--big" in sys.argv:
    p = fresh()
    step("add scan.pdf (120 photo pages, 450 MB) + typed", lambda: p.add_files(P("scan.pdf", "typed.pdf")))
    step("  prepare, target 20 MB", lambda: (p.unit.setCurrentIndex(p.unit.findData("MB")), p.amount.setValue(20), p.prepare(threaded=False), kb(p.fit))[-1])
    p.sources.close(); p.deleteLater()
stop[0] = True
print("errors shown:", len(errors))
for e in errors: print("  ", e)
