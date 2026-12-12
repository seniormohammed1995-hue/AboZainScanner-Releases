#!/usr/bin/env python3
"""يولّد جدول المحتوى (21 يوم افتراضياً) في ملف CSV واحد يتفتح في Excel أو يترفع على Google Sheets.

    python tools/marketing/content_plan.py                         # من 2026-12-12 لمدة 21 يوم
    python tools/marketing/content_plan.py --start 2027-01-02 --days 21 --phase 2

الأعمدة: التاريخ، اليوم، الساعة، رقم الفيديو، المنصة، نوع الفيديو، الجملة الأولى، الكابشن، الهاشتاجات، اللينك، مكان اللينك، ملاحظات.
- نفس الفيديو بيتنشر على 5 منصات (صف لكل منصة) عشان كل منصة لها لينك بيتعدّ لوحده.
- 4 فيديوهات في الأسبوع: السبت والاتنين والأربع والخميس، 9 مساءً بتوقيت القاهرة.
- المرحلة 1 (لحد 31 ديسمبر): مفيش أي دعوة للتحميل. الدعوة نفسها في cta_phase1 جوه content_bank.json (حالياً: متابعة). اللينك = واتساب للأسئلة بس.
- الأفكار من content_bank.json، واللينكات من docs/config.js + wa-sources.json (عن طريق make_links).
"""
import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make_links import read_config  # noqa: E402

POST_DAYS = {5: "السبت", 0: "الاتنين", 2: "الأربع", 3: "الخميس"}  # weekday() -> اسم
ALL_DAYS = ["الاتنين", "التلات", "الأربع", "الخميس", "الجمعة", "السبت", "الحد"]
TIME = "9:00 م"
PHASE1_END = dt.date(2026, 12, 31)

# المنصة -> (src، مكان اللينك، هاشتاجات زيادة، أقصى عدد هاشتاجات، ملاحظة)
PLATFORMS = [
    ("تيك توك", "tiktok", "لينك البايو", ["#تيك_توك_مصر"], 5, "لينك البايو بيتطلب حساب Business أو 1000 متابع؛ لو مش متاح اكتب «الرقم في البايو»."),
    ("يوتيوب شورتس", "shorts", "لينكات القناة (الملف الشخصي)", ["#shorts"], 5, "اللينكات في وصف الشورتس مش بتتضغط؛ حط اللينك في لينكات القناة."),
    ("ريلز إنستجرام", "reels", "لينك البايو", [], 5, "من غير ستيكر لينك على الريل."),
    ("فيسبوك", "facebook", "أول كومنت", [], 3, "اللينك في أول كومنت مش في البوست. من غير زرار CTA ومن غير ستيكر لينك."),
    ("حالة واتساب", "status", "نص الحالة", [], 0, "الناس بترد على الحالة مباشرة؛ اللينك للي عايز يبعت ورقة جديدة."),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2026-12-12")
    ap.add_argument("--days", type=int, default=21)
    ap.add_argument("--phase", type=int, default=0, help="0 = حسب التاريخ (لحد 31 ديسمبر = 1)")
    ap.add_argument("--out", default=str(HERE / "out" / "content-plan-21d-v2.csv"))
    a = ap.parse_args()

    bank = json.loads((HERE / "content_bank.json").read_text(encoding="utf-8"))
    _, site = read_config()
    start = dt.date.fromisoformat(a.start)
    rows, n = [], 0
    for i in range(a.days):
        d = start + dt.timedelta(days=i)
        if d.weekday() not in POST_DAYS:
            continue
        phase = a.phase or (1 if d <= PHASE1_END else 2)
        if phase != 1:
            sys.exit(f"{d}: المرحلة 2 لسه مش متحددة (الدعوة للتحميل). عدّل السكريبت لما تقرر.")
        by_id = {x["id"]: x for x in bank["videos"]}
        order = bank.get("order") or [x["id"] for x in bank["videos"]]
        v = by_id[order[n % len(order)]]
        n += 1
        for name, src, where, extra, maxtags, note in PLATFORMS:
            tags = (bank["hashtags_base"] + v["tags"] + extra)[:maxtags] if maxtags else []
            cta = bank.get("cta_phase1", "").strip()
            caption = v["caption"] + (f"\n{cta}" if cta else "")
            rows.append({
                "التاريخ": d.isoformat(),
                "اليوم": ALL_DAYS[d.weekday()],
                "الساعة": TIME,
                "ترتيب النشر": n,
                "رقم الفكرة": v["id"],
                "المنصة": name,
                "نوع الفيديو": v["type"],
                "الجملة الأولى": v["first_line"],
                "الكابشن": caption,
                "الدعوة (CTA)": cta or "لسه متحددتش",
                "الهاشتاجات": " ".join(tags),
                "اللينك": f"{site}wa.html?src={src}",
                "مكان اللينك": where,
                "ملاحظة المحتوى": v.get("content_note", ""),
                "ملاحظات المنصة": note,
            })
    out = Path(a.out)
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"{n} فيديو × {len(PLATFORMS)} منصات = {len(rows)} صف -> {out}")


if __name__ == "__main__":
    main()
