"""Every link and picture inside the site leads to something that exists.

    python tools/test_site_links.py
"""
import os
import sys
import unittest
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

DOCS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs")
SITE = "https://seniormohammed1995-hue.github.io/AboZainScanner-Releases/"
# addresses the desktop app opens (openscan/gui/help_window.py): never rename or remove these pages
APP_PAGES = ("guide.html", "activate.html")


class _Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links, self.ids = [], set()
        with open(path, encoding="utf-8") as f:
            self.feed(f.read())

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name == "id":
                self.ids.add(value)
            elif name in ("href", "src") and value:
                self.links.append(value)


def pages():
    return {n: _Page(os.path.join(DOCS, n)) for n in sorted(os.listdir(DOCS)) if n.endswith(".html")}


def broken(all_pages):
    bad = []
    for name, page in all_pages.items():
        for link in page.links:
            url = link[len(SITE):] if link.startswith(SITE) else link
            parts = urlsplit(url)
            if parts.scheme or parts.netloc:
                continue                                    # another site
            target = unquote(parts.path)
            target = name if not target else "index.html" if target in ("./", "/") else target
            if not os.path.isfile(os.path.join(DOCS, target)):
                bad.append(f"{name}: {link}")
            elif parts.fragment and target in all_pages and parts.fragment not in all_pages[target].ids:
                bad.append(f"{name}: {link} (no such place in the page)")
    return bad


class SiteLinks(unittest.TestCase):
    def test_nothing_is_broken(self):
        self.assertEqual(broken(pages()), [])

    def test_pages_the_app_opens(self):
        for name in APP_PAGES:
            self.assertTrue(os.path.isfile(os.path.join(DOCS, name)), name)

    def test_guide_is_linked(self):
        p = pages()
        self.assertIn("guide.html", p["index.html"].links)
        self.assertIn("activate.html", p["guide.html"].links)
        self.assertIn("guide.html", p["activate.html"].links)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    unittest.main()
