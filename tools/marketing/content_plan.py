#!/usr/bin/env python3
"""يولّد جدول المحتوى (21 يوم افتراضياً) في ملف CSV واحد يتفتح في Excel أو يترفع على Google Sheets.

    python tools/marketing/content_plan.py                         # من 2026-12-12 لمدة 21 يوم
    python tools/marketing/content_plan.py --start 2027-01-02 --days 21 --phase 2

الأعمدة: التاريخ، اليوم، الساعة، رقم الفيديو، المنصة، نوع الفيديو، الجملة الأولى، الكابشن، الهاشتاجات، اللينك، مكان اللينك، ملاحظات.
- نفس الفيديو بيتنشر على 5 منصات (صف لكل منصة) عشان كل منصة لها لينك بيتعدّ لوحده.
- 4 فيديوهات في الأسبوع: السبت والاتنين والأربع والخميس. فيسبوك والحالة 8:30 ص، تيك توك/ريلز/شورتس 9 م (القاهرة).
- الكابشن: فيسبوك أطول (fb_text)، الباقي قصير (short)، الحالة من غير هاشتاجات.
- كل كابشن فيه status_line («النسخة المكتبية شغالة دلوقتي، والأندرويد في الاختبار»). الدعوة: أول فيديو cta_phase1 (متابعة)، والباقي cta_after (التحميل على الكمبيوتر).
- اللينك = صفحة الهبوط start.html?src=<المنصة> (فيها التحميل، وكل زرار بيتحسب بالمصدر). واتساب wa.html للأسئلة بس.
- الأفكار من content_bank.json، واللينكات من docs/config.js + wa-sources.json (عن طريق make_links).
"""
import argparse
import csv
import datetime as dt
import json
import sys
from urllib.parse import quote
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make_links import read_config  # noqa: E402

POST_DAYS = {5: "السبت", 0: "الاتنين", 2: "الأربع", 3: "الخميس"}  # weekday() -> اسم
ALL_DAYS = ["الاتنين", "التلات", "الأربع", "الخميس", "الجمعة", "السبت", "الحد"]
PHASE1_END = dt.date(2026, 12, 31)

# المنصة -> (src، مكان اللينك، هاشتاجات زيادة، أقصى عدد هاشتاجات، ملاحظة، الساعة، نوع الكابشن)
# التوقيت متقسم عشان تقارن بعد أسبوعين: فيسبوك والحالة الصبح، تيك توك والريلز والشورتس بالليل.
PLATFORMS = [
    ("تيك توك", "tiktok", "لينك البايو", ["#تيك_توك_مصر"], 5, "لينك البايو بيتطلب حساب Business أو 1000 متابع؛ لو مش متاح اكتب «الرقم في البايو».", "9:00 م", "short"),
    ("يوتيوب شورتس", "shorts", "لينكات القناة (الملف الشخصي)", ["#shorts"], 5, "اللينكات في وصف الشورتس مش بتتضغط؛ حط اللينك في لينكات القناة.", "9:00 م", "short"),
    ("ريلز إنستجرام", "reels", "لينك البايو", [], 5, "من غير ستيكر لينك على الريل.", "9:00 م", "short"),
    ("فيسبوك", "facebook", "أول كومنت", [], 3, "اللينك في أول كومنت مش في البوست. من غير زرار CTA ومن غير ستيكر لينك.", "8:30 ص", "long"),
    ("حالة واتساب", "status", "نص الحالة", [], 0, "من غير هاشتاجات. الناس بترد على الحالة مباشرة؛ اللينك للأسئلة.", "8:30 ص", "short"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2026-12-12")
    ap.add_argument("--days", type=int, default=21)
    ap.add_argument("--phase", type=int, default=0, help="0 = حسب التاريخ (لحد 31 ديسمبر = 1)")
    ap.add_argument("--out", default=str(HERE / "out" / "content-plan-21d-v4.csv"))
    a = ap.parse_args()

    bank = json.loads((HERE / "content_bank.json").read_text(encoding="utf-8"))
    number, site = read_config()
    texts = json.loads((HERE.parents[1] / "docs" / "wa-sources.json").read_text(encoding="utf-8"))
    start = dt.date.fromisoformat(a.start)
    rows, n = [], 0
    for i in range(a.days):
        d = start + dt.timedelta(days=i)
        if d.weekday() not in POST_DAYS:
            continue
        phase = a.phase or (1 if d <= PHASE1_END else 2)
        by_id = {x["id"]: x for x in bank["videos"]}
        order = bank.get("order") or [x["id"] for x in bank["videos"]]
        v = by_id[order[n % len(order)]]
        n += 1
        for name, src, where, extra, maxtags, note, time_, kind in PLATFORMS:
            tags = (bank["hashtags_base"] + v["tags"] + extra)[:maxtags] if maxtags else []
            # أول فيديو: دعوة المتابعة، والباقي: التحميل على الكمبيوتر
            cta = (bank.get("cta_phase1", "") if n == 1 else bank.get("cta_after", bank.get("cta_phase1", ""))).strip()
            body = v["fb_text"] if kind == "long" else v["short"]
            line = bank.get("status_line", "").strip()
            caption = body + (f"\n{line}" if line else "") + (f"\n{cta}" if cta else "")
            rows.append({
                "التاريخ": d.isoformat(),
                "اليوم": ALL_DAYS[d.weekday()],
                "الساعة": time_,
                "ترتيب النشر": n,
                "رقم الفكرة": v["id"],
                "المنصة": name,
                "نوع الفيديو": v["type"],
                "الجملة الأولى": v["first_line"],
                "الكابشن": caption,
                "الدعوة (CTA)": cta or "لسه متحددتش",
                "الهاشتاجات": " ".join(tags),
                "اللينك": f"{site}start.html?src={src}",
                "لينك واتساب للأسئلة": f"{site}wa.html?src={src}",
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
