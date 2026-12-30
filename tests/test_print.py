"""Optional rendering checks with Playwright, Chrome and PyMuPDF."""
import re
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path

from scripts.a3_build import build_html, load

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
HAS_BROWSER_TOOLS = find_spec("playwright") and find_spec("fitz")


@unittest.skipUnless(HAS_BROWSER_TOOLS, "requires playwright, Chrome and PyMuPDF")
class PrintTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import Error, sync_playwright

        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        try:
            cls.browser = pw.chromium.launch(channel="chrome", headless=True)
        except Error as exc:
            if "not found" in str(exc) or "doesn't exist" in str(exc):
                raise unittest.SkipTest("Chrome is not installed") from exc
            raise
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / "report.html"
        self.page = self.browser.new_page(viewport={"width": 390, "height": 844})
        self.addCleanup(self.page.close)

    def open_report(self, data):
        build_html(data, self.file)
        self.page.goto(self.file.as_uri())

    def print_report(self):
        import fitz

        raw = self.page.pdf(prefer_css_page_size=True, print_background=True)
        with fitz.open(stream=raw, filetype="pdf") as doc:
            self.assertAlmostEqual(doc[0].rect.width * 25.4 / 72, 420, delta=1)
            self.assertAlmostEqual(doc[0].rect.height * 25.4 / 72, 297, delta=1)
            return len(doc), re.sub(r"\s+", "", "".join(p.get_text() for p in doc))

    def test_single_sheet_after_mobile_interaction(self):
        for stem in ("service", "proposal", "status"):
            with self.subTest(stem=stem):
                data = load(EXAMPLES / f"{stem}.json")
                self.open_report(data)
                page = self.page
                self.assertEqual(page.evaluate("document.body.scrollWidth"), 390)
                page.locator("#toggle").click()
                page.locator('nav a[href="#sec-4"]').click()
                self.assertTrue(page.locator("#body-4").is_visible())
                self.assertGreaterEqual(page.locator("#sec-4").bounding_box()["y"],
                                        page.locator(".toolbar").bounding_box()["height"])
                page.locator("#toggle").click()
                self.assertEqual(page.locator(".body:visible").count(), 0)
                for _ in range(4):
                    page.locator("#larger").click()
                pages, text = self.print_report()
                self.assertEqual(pages, 1)
                for s in data["sections"]:
                    fields = [s["title"], s["content"]]
                    for row in s.get("table", {}).get("rows", []):
                        fields.extend(row)
                    for field in fields:
                        self.assertIn(re.sub(r"\s+", "", field), text)

    def test_long_report_keeps_last_line(self):
        data = load(EXAMPLES / "status.json")
        data["sections"][-1]["content"] = "逐店确认验收时间。\n" * 90 + "最后一条记录"
        self.open_report(data)
        self.assertTrue(self.page.locator(".notice").is_visible())
        pages, text = self.print_report()
        self.assertGreater(pages, 1)
        self.assertIn("最后一条记录", text)
