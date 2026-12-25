"""Make the load-test files: gen.py OUTDIR [pages] [photos]. Works on Linux and Windows."""
import os, sys
import numpy as np, cv2
sys.path.insert(0, os.getcwd())
out = sys.argv[1]; pages = int(sys.argv[2]) if len(sys.argv) > 2 else 400; photos = int(sys.argv[3]) if len(sys.argv) > 3 else 25
os.makedirs(out, exist_ok=True)
from openscan.qt.QtWidgets import QApplication
from openscan.qt.QtGui import QPainter, QPdfWriter, QPageSize, QFont
app = QApplication.instance() or QApplication([])
# 1) typed text, `pages` pages, with private data on every page
w = QPdfWriter(os.path.join(out, "typed.pdf")); w.setPageSize(QPageSize(QPageSize.A4)); w.setResolution(72)
p = QPainter(w); p.setFont(QFont("DejaVu Sans", 11))
for i in range(pages):
    if i: w.newPage()
    p.drawText(60, 80, "Contract page %d" % (i + 1))
    p.drawText(60, 110, "National ID 2%02d0101%07d and mobile 010%08d" % (90 + i % 10, 1234567 + i, 10000000 + i))
    p.drawText(60, 130, "IBAN EG38 0019 0005 0000 0000 2631 8000 %d mail user%d@example.com" % (i % 10, i))
    for k in range(30):
        p.drawText(60, 170 + k * 18, "Line %d of ordinary text that must stay readable and searchable after the work." % k)
p.end()
# 2) phone photos: 4000 x 3000 colour JPEGs with detail
rng = np.random.default_rng(7)
for i in range(photos):
    img = np.full((3000, 4000, 3), 235, np.uint8)
    img[:] = (np.linspace(150, 245, 4000, dtype=np.uint8)[None, :, None])
    img = cv2.add(img, rng.integers(0, 28, img.shape, dtype=np.uint8))
    for k in range(40):
        cv2.putText(img, "Receipt %d line %d total 1,250.00 EGP" % (i + 1, k), (200, 200 + k * 68), cv2.FONT_HERSHEY_SIMPLEX, 1.8, (20, 20, 20), 4)
    cv2.imwrite(os.path.join(out, "photo-%02d.jpg" % (i + 1)), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
# 3) a scan: 120 picture-only pages
from openscan.core import pdfdoc, pdf_ops
d = pdfdoc.Document()
for i in range(120):
    pdf_ops.add_image_page(d, os.path.join(out, "photo-%02d.jpg" % (i % photos + 1)))
open(os.path.join(out, "scan.pdf"), "wb").write(d.tobytes(compact=True)); d.close()
# 4) damaged and locked
data = open(os.path.join(out, "typed.pdf"), "rb").read()
open(os.path.join(out, "damaged.pdf"), "wb").write(data[:len(data) // 3])
open(os.path.join(out, "garbage.pdf"), "wb").write(b"%PDF-1.4\n" + bytes(rng.integers(0, 255, 50000, dtype=np.uint8)))
import pikepdf
with pikepdf.open(os.path.join(out, "typed.pdf")) as pdf:
    pdf.save(os.path.join(out, "locked.pdf"), encryption=pikepdf.Encryption(user="secret", owner="owner"))
for f in sorted(os.listdir(out)):
    print("%-14s %8.1f KB" % (f, os.path.getsize(os.path.join(out, f)) / 1024))
