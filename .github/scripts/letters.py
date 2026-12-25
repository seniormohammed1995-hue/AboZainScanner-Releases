"""Which code points come back for Arabic text written into a PDF with this computer's font."""
import io
import sys
sys.path.insert(0, ".")
from openscan.core import pdf_ops, pdfdoc

LETTERS = [chr(c) for c in list(range(0x621, 0x63b)) + list(range(0x641, 0x64b)) + list(range(0x660, 0x66a))
           + [0x66a, 0x66b, 0x66c, 0x60c, 0x61b, 0x61f] + list(range(0x64b, 0x653))]
other = {}
for c in LETTERS:
    spec = {"w": 595.0, "h": 842.0, "image": None, "rect": (0, 0, 595.0, 842.0), "words": [(c + c, 100.0, 100.0, 18.0)]}
    doc = pdfdoc.Document(pdfdoc.build_text_layer_pdf([spec], pdf_ops.ARABIC_FONT))
    back = doc[0].get_text().strip()
    doc.close()
    if back != c + c:
        other["%04X" % ord(c)] = " ".join("%04X" % ord(b) for b in back) or "nothing"
print("letters that come back as others:", other)
