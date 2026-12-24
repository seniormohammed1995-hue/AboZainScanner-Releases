"""Translates made-up scanned contracts and checks names, numbers and amounts.

    scanned-translation.py <source checkout> make <folder>               write the scans
    scanned-translation.py <source checkout> check <folder> <models>     translate and compare

Runs against any version of the source, so that two versions can read the same scans on one computer.
The log is public: only words of these invented documents are printed, never code.
"""
import os
import re
import sys
import time
from collections import Counter

src, what, folder = sys.argv[1:4]
sys.path[:0] = [src, os.path.join(src, "tools")]
sys.stdout.reconfigure(encoding="utf-8")
import translate_sample as sample  # noqa: E402

WORDS = """قيمة العقد خمسة آلاف جنيه مصري.
يلتزم المقاول بتسليم الأعمال خلال خمسة عشر يوما من تاريخ التوقيع.
تبلغ القيمة الإجمالية للعقد مليون ومائتان وخمسون ألف جنيه مصري.
مدة الضمان سنتين من تاريخ الاستلام الابتدائي.
يتم خصم عشرة في المائة من قيمة كل مستخلص.
غرامة التأخير خمسمائة جنيه عن كل يوم.
يسدد المبلغ على أربعة أقساط متساوية.
مدة العقد ثلاثة أشهر تبدأ من 15/03/2026.
يحق للطرفين فسخ العقد بعد إنذار مدته ستون يوما.
المبلغ المستحق ثلاثمائة وخمسة وستون ألف جنيه.
يسدد المقاول ألفين وخمسمائة جنيه خلال أسبوعين.
غرامة قدرها خمسة وعشرون ألف جنيه.
يلتزم المقاول بسداد مبلغ ثلاثة ملايين وأربعمائة ألف جنيه.""".splitlines()
VALUES = [5000, 15, 1250000, 2, 10, 500, 4, 3, 60, 365000, 2500, 25000, 3400000]
NAMES = {"ar": ["محمد أحمد عبد الرحمن", "خالد إبراهيم السيد", "النور للاستثمار العقاري", "النيل للمقاولات العامة"],
         "en": ["Delta Investment Company", "John Smith", "Nile Construction Co. Ltd.", "Khaled Ibrahim"]}
NUMBER = re.compile(r"\d[\d,./]*\d|\d")
WESTERN = {0x660 + d: str(d) for d in range(10)} | {0x66C: ",", 0x66B: ".", 0x66A: "%"}


def plain(t):
    return re.sub(r"[\u200e\u200f\u061c\u2066-\u2069]", "", t).translate(WESTERN)


def numbers(t):
    return Counter(NUMBER.findall(plain(t)))


def text_of(html):
    return re.sub(r"<[^>]+>", " ", re.sub(r"<(style|head).*?</\1>", "", html, flags=re.S))


def make():
    os.makedirs(folder, exist_ok=True)
    from openscan.qt.QtGui import QFontDatabase
    from openscan.qt.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(sys.argv[:1])  # noqa: F841
    fonts = os.path.join(src, "openscan", "fonts")
    for f in sorted(os.listdir(fonts)):
        if f.endswith(".ttf"):
            QFontDatabase.addApplicationFont(os.path.join(fonts, f))
    office = "Arial" if sys.platform == "win32" else "Amiri"
    words = "".join(f"<p>{s}</p>" for s in WORDS)
    for name, html, family, rtl, pages in (
            ("ar", sample.AR, office, True, 0), ("ar-book", sample.AR, "Amiri", True, 0), ("en", sample.EN, "Tinos", False, 0),
            ("ar-10", sample.AR * 9, office, True, 10), ("en-10", sample.EN * 9, "Tinos", False, 10), ("ar-words", words, office, True, 0)):
        typed = os.path.join(folder, name + ".typed.pdf")
        sample.write_pdf(html, typed, family, rtl)
        sample.as_scan(typed, os.path.join(folder, name + ".pdf"), pages)
        os.remove(typed)
    print("made", sorted(os.listdir(folder)))


def check(models):
    from openscan.core.ocr import available_languages, recognize_lines
    from openscan.core.translate import document, engine
    try:
        from openscan.core import ocr_tess
        print("second reading engine:", ocr_tess.available())
    except ImportError:
        print("second reading engine: not in this version")
    tags = available_languages()
    print("reading languages:", tags)
    if not any(t.startswith("ar") for t in tags) or not any(t.startswith("en") for t in tags):
        sys.exit("Arabic or English reading is missing")
    read, done = [], []
    build = document.build_segments

    def keep_segments(*a, **k):
        segs = build(*a, **k)
        read.append(segs)
        return segs
    document.build_segments = keep_segments

    class Keep(engine.Engine):
        def translate(self, paragraphs, *a, **k):
            res = super().translate(paragraphs, *a, **k)
            done.extend(zip(paragraphs, res))
            return res
    for name in ("ar", "ar-book", "en", "ar-words", "ar-10", "en-10"):
        read.clear(), done.clear()
        with open(os.path.join(folder, name + ".pdf"), "rb") as f:
            data = f.read()
        t0 = time.perf_counter()
        _out, rep = document.translate_pdf(data, lambda d: Keep(os.path.join(models, d), d), recognize_lines, tags)
        spent = time.perf_counter() - t0
        print(f"\n== {name}: {rep.pages} pages, {spent:.1f} s, {rep.direction}, asked to review {len(rep.review)}, "
              f"doubtful numbers {[t for _p, t in rep.doubtful]}, numbers in words to check {len(rep.in_words)}")
        source = " \n ".join(s.text for segs in read for s in segs)
        result = " \n ".join(r.text for _s, r in done)
        moved = " \n ".join(s for s, _r in done)
        if name == "ar-words":
            from openscan.core.translate import numwords
            got = [(s, r) for s, r in done]
            ok = 0
            for s, v in zip(WORDS, VALUES):
                # the sentence of the page that is nearest to it
                import difflib
                near = max(got, key=lambda g: difflib.SequenceMatcher(None, g[0], s).ratio())
                vals = [float(x) for x in numwords.values(near[1].text, False)] + \
                       [float(n.replace(",", "")) for n in numbers(near[1].text) if n.replace(",", "").isdigit()]
                good = v in vals
                ok += good
                if not good or near[1].numbers:
                    print(f"  {'ok' if good else 'LOOK'} {v} flagged={near[1].numbers}: {near[0]} => {near[1].text}")
            print(f"  numbers in words right: {ok} of {len(WORDS)}")
            continue
        kind = name[:2]
        truth = numbers(text_of(sample.AR if kind == "ar" else sample.EN))
        now = numbers(source)
        if name.endswith("-10"):                            # the last page is cut: only what is wrong can be told
            print(f"  numbers read {sum(now.values())}, not in the contract: {dict(now - Counter({k: 10**6 for k in truth}))}")
        else:
            print(f"  numbers right on reading {sum((now & truth).values())} of {sum(truth.values())}, "
                  f"missing {dict(truth - now)}, extra {dict(now - truth)}")
        lost = [(s, r.text) for s, r in done if numbers(s) != numbers(r.text)]
        print(f"  numbers changed by the translation: {len(lost)} of {len(done)} paragraphs")
        for s, r in lost[:12]:
            print("   ", s, "=>", r)
        for n in NAMES[kind]:
            a, b = plain(moved).count(n), plain(result).count(n)
            print(f"  name «{n}»: read {a}, in the translation {b}")
        print("  paragraphs with names:")
        for s, r in done:
            if any(w in s for w in ("السيد", "المهندس/", "Mr.", "Eng.")) and name in ("ar", "ar-book", "en"):
                print("   ", s, "=>", r.text)


make() if what == "make" else check(sys.argv[4])
