"""make <pdf>: a one-page PDF with made-up private data.  check <pdf>: is it gone from the redacted copy?"""
import glob, os, sys
import pikepdf, pypdfium2

PRIVATE = ["29001011234567", "01012345678", "someone@example.com", "EG380019000500000000263180002"]
KEEP = ["Supply contract", "128,450", "14/06/2026"]
mode, path = sys.argv[1:3]
if mode == "make":
    lines = ["Supply contract dated 14/06/2026, value 128,450 EGP", "National ID: " + PRIVATE[0],
             "Mobile: " + PRIVATE[1], "E-mail: " + PRIVATE[2], "Account: " + PRIVATE[3]]
    body = "BT /F1 16 Tf 60 760 Td 30 TL " + " ".join(f"({l}) Tj T*" for l in lines) + " ET"
    pdf = pikepdf.new()
    font = pikepdf.Dictionary(Type=pikepdf.Name.Font, Subtype=pikepdf.Name.Type1, BaseFont=pikepdf.Name.Helvetica)
    page = pikepdf.Dictionary(Type=pikepdf.Name.Page, MediaBox=[0, 0, 595, 842],
                              Resources=pikepdf.Dictionary(Font=pikepdf.Dictionary(F1=font)),
                              Contents=pdf.make_stream(body.encode()))
    pdf.pages.append(pikepdf.Page(pdf.make_indirect(page)))
    pdf.save(path)
else:
    copies = [p for p in glob.glob(os.path.join(os.path.dirname(path), "*.pdf")) if p != path]
    assert len(copies) == 1, copies
    text = pypdfium2.PdfDocument(copies[0])[0].get_textpage().get_text_range()
    print("text left in the copy:", ascii(text))
    raw = b""
    with pikepdf.open(copies[0]) as pdf:
        for o in pdf.objects:
            if isinstance(o, pikepdf.Stream):
                try:
                    raw += o.read_bytes()
                except Exception:
                    pass
    raw += open(copies[0], "rb").read()
    left = [p for p in PRIVATE if p in text or p.encode() in raw]
    lost = [k for k in KEEP if k not in text]
    print("private data left:", left, " ordinary text lost:", lost)
    sys.exit(bool(left or lost))
