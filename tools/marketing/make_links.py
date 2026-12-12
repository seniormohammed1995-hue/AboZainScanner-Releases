#!/usr/bin/env python3
"""يولّد لينكات واتساب لكل مصدر (تيك توك، ريلز، شورتس، فيسبوك، حالة واتساب).

مصادر البيانات (مفيش أي رقم أو نص متكرر هنا):
  - رقم الواتساب ولينك الموقع: docs/config.js
  - نص الرسالة لكل مصدر:      docs/wa-sources.json

التشغيل:
    python tools/marketing/make_links.py            # يطبع الجدول ويكتب tools/marketing/out/whatsapp-links.csv و .md

لكل مصدر 3 لينكات:
  1) counted  = wa.html?src=X   -> يتحسب في GoatCounter (go/wa/X) وبعدين يفتح واتساب بالنص بتاع X.  (ده اللي يتحط في البايو)
  2) direct   = wa.me/...?text  -> مش بيتحسب في GoatCounter، بس النص نفسه بيقولك الرسالة جاية منين.
  3) landing  = start.html?src=X -> صفحة الهبوط؛ كل زرار فيها يتحسب باسم X (lp/click/whatsapp/X، lp/download/win64/X ...).
"""
import csv
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
OUT = Path(__file__).resolve().parent / "out"
SOURCES = ["tiktok", "reels", "shorts", "facebook", "status"]


def read_config():
    js = (DOCS / "config.js").read_text(encoding="utf-8")
    m = re.search(r'^\s*whatsapp:\s*"(\d+)"', js, re.M)
    if not m:
        sys.exit("مش لاقي رقم الواتساب في docs/config.js")
    r = re.search(r'^\s*repo:\s*"([^/"]+)/([^"]+)"', js, re.M)
    site = f"https://{r.group(1).lower()}.github.io/{r.group(2)}/" if r else ""
    return m.group(1), site


def main():
    number, site = read_config()
    texts = json.loads((DOCS / "wa-sources.json").read_text(encoding="utf-8"))
    rows = []
    for src in SOURCES:
        e = texts.get(src)
        if not e:
            sys.exit(f"المصدر {src} مش موجود في docs/wa-sources.json")
        rows.append({
            "source": src,
            "label": e["label_ar"],
            "text": e["text"],
            "counted": f"{site}wa.html?src={src}",
            "direct": f"https://wa.me/{number}?text={quote(e['text'])}",
            "landing": f"{site}start.html?src={src}",
            "goatcounter_events": f"go/wa/{src} | lp/click/whatsapp/{src} | lp/download/win64/{src} | lp/click/android-soon/{src}",
        })
    OUT.mkdir(exist_ok=True)
    with open(OUT / "whatsapp-links.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    md = ["# لينكات واتساب لكل مصدر", "",
          "حط لينك **counted** في البايو/أول كومنت (بيتحسب). الزرار ده للتواصل والأسئلة بس. لو المنصة مش بتسمح غير بـ wa.me استخدم **direct** (النص بيعرّفك المصدر).", ""]
    for r in rows:
        md += [f"## {r['label']} ({r['source']})", "",
               f"- الرسالة: {r['text']}",
               f"- counted: {r['counted']}",
               f"- direct: {r['direct']}",
               f"- landing: {r['landing']}",
               f"- أحداث GoatCounter: {r['goatcounter_events']}", ""]
    (OUT / "whatsapp-links.md").write_text("\n".join(md), encoding="utf-8")
    for r in rows:
        print(f"{r['source']:9} {r['counted']}")
    print(f"\n-> {OUT / 'whatsapp-links.csv'}\n-> {OUT / 'whatsapp-links.md'}")


if __name__ == "__main__":
    main()
