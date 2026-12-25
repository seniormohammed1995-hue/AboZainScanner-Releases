"""Load trial of the automatic redaction on a long file: run_redact.py FILESDIR.
The saved file is then read with two other PDF readers (pypdf, pdfminer) and as raw unpacked
bytes: none of the private values may be found, the ordinary text must still be there."""
import io, os, re, sys, time, threading, faulthandler
faulthandler.dump_traceback_later(1800, exit=True)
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
    peak[0] = rss(); t = time.time(); r = fn(); time.sleep(0.06)
    print("%-44s %7.1f s  peak %6.0f MB  %s" % (name, time.time() - t, peak[0], "" if r is None else r), flush=True)
    return r
from openscan.core import auto_redact as R, pdfdoc
src = os.path.join(D, "typed.pdf"); out = os.path.join(D, "redacted.pdf")
doc = pdfdoc.Document(open(src, "rb").read())
n = doc.page_count
res = {}
def scan():
    res["hits"], res["no_text"], res["unreadable"] = R.scan(doc, list(range(n)), R.DEFAULT_KINDS, [])
    kinds = {}
    for h in res["hits"]: kinds[h.kind] = kinds.get(h.kind, 0) + 1
    return "%d pages, %d hits %s, no_text=%d unreadable=%d" % (n, len(res["hits"]), kinds, len(res["no_text"]), len(res["unreadable"]))
step("scan", scan)
step("apply", lambda: len(R.apply(doc, res["hits"])))
def save():
    data = doc.tobytes(); open(out, "wb").write(data); return "%.0f KB" % (len(data) / 1024)
step("save", save)
doc.close()
ID = re.compile(r"2\d{2}0101\d{7}"); MOB = re.compile(r"010\d{8}"); MAIL = re.compile(r"user\d+@example\.com"); IBAN = re.compile(r"EG38\s?0019")
def judge(name, text):
    t = re.sub(r"[ \t]+", " ", text)
    found = {"id": len(ID.findall(t)), "mobile": len(MOB.findall(t)), "mail": len(MAIL.findall(t)), "iban": len(IBAN.findall(t))}
    kept = t.count("ordinary text that must stay readable")
    ok = not any(found.values()) and kept >= n * 25
    print("%-44s private left %s, ordinary lines kept %d  -> %s" % (name, found, kept, "CLEAN" if ok else "FAIL"), flush=True)
    return ok
oks = []
def with_pypdf():
    from pypdf import PdfReader
    return "\n".join((p.extract_text() or "") for p in PdfReader(out).pages)
def with_pdfminer():
    from pdfminer.high_level import extract_text
    return extract_text(out)
def raw():
    import pikepdf
    b = io.BytesIO()
    with pikepdf.open(out) as pdf:
        pdf.save(b, qdf=True, compress_streams=False, stream_decode_level=pikepdf.StreamDecodeLevel.generalized,
                 object_stream_mode=pikepdf.ObjectStreamMode.disable)
    return b.getvalue().decode("latin-1")
def before():
    from pypdf import PdfReader
    return "\n".join((p.extract_text() or "") for p in PdfReader(src).pages)
t0 = before()
print("before (pypdf reads the source): ids %d mobiles %d mails %d ibans %d" % (len(ID.findall(t0)), len(MOB.findall(t0)), len(MAIL.findall(t0)), len(IBAN.findall(t0))), flush=True)
for name, fn in (("second reader: pypdf", with_pypdf), ("third reader: pdfminer", with_pdfminer)):
    t = time.time(); text = fn(); oks.append(judge(name + " (%.0f s)" % (time.time() - t), text))
r = raw()
left = {"id": len(ID.findall(r)), "mobile": len(MOB.findall(r)), "mail": len(MAIL.findall(r))}
print("%-44s private left %s -> %s" % ("raw unpacked bytes", left, "CLEAN" if not any(left.values()) else "LOOK"), flush=True)
stop[0] = True
print("RESULT:", "PASS" if all(oks) and not any(left.values()) else "FAIL")
sys.exit(0 if all(oks) and not any(left.values()) else 1)
