"""Black-box tests for input handling and dependency-free exports."""
import json
import subprocess
import sys
import tempfile
import unittest
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class BuilderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.src = self.folder / "数据.json"
        self.html = self.folder / "out/report.html"
        self.md = self.folder / "out/report.md"

    def run_cli(self, data, *options, ok=True):
        self.src.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8-sig")
        args = options or ("--md", self.md, "--html", self.html)
        result = subprocess.run(
            [sys.executable, "-B", "-S", "-X", "utf8", ROOT / "scripts/a3_build.py",
             self.src, *args], cwd=self.folder, capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0 if ok else 2, result.stderr)
        if ok:
            return self.md.read_text(encoding="utf-8"), self.html.read_text(encoding="utf-8")
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def test_examples_keep_all_evidence(self):
        for stem, label in [("service", "问题解决型"), ("proposal", "提案型"), ("status", "状态汇报型")]:
            with self.subTest(stem=stem):
                data = json.loads((ROOT / f"examples/{stem}.json").read_text(encoding="utf-8"))
                md, html = self.run_cli(data)
                expected = [label, data["title"], data["summary"]]
                for s in data["sections"]:
                    expected.extend(s.get("content", "").splitlines())
                    self.assertIn("## " + s["title"], md)
                    self.assertIn(s["title"], html)
                    if "table" in s:
                        expected.extend(s["table"]["headers"])
                        for row in s["table"]["rows"]:
                            expected.extend(row)
                for value in expected:
                    self.assertIn(value, unescape(html))
                    self.assertIn(value, unescape(md))
                self.assertNotIn("{{", html)

    def test_legacy_and_special_characters(self):
        md, html = self.run_cli({
            "title": "差距 < 10% & {{NAV}}",
            "meta": {"author": "R&D"},
            "sections": [
                {"title": "跟进", "side": "RIGHT", "content": "复测\n<script>demo()</script>"},
                {"title": "现状", "table": {"headers": ["来源", "值"],
                                          "rows": [["a|b", "A\nB"]]}}]})
        self.assertIn("差距 &lt; 10% &amp; {{NAV}}", html)
        self.assertIn("R&amp;D", html)
        self.assertIn("&lt;script&gt;demo()&lt;/script&gt;", html)
        self.assertNotIn("<script>demo()", html)
        self.assertIn(r"| a\|b | A<br>B |", md)
        for out in (md, html):
            self.assertLess(out.index("现状"), out.index("跟进"))

    def test_reject_bad_structure(self):
        for section, field in [
            (None, "sections"), ({"title": "空白"}, "content"),
            ({"title": "错栏", "side": "other", "content": "数据"}, "side"),
            ({"title": "错行", "table": {"headers": ["a", "b"], "rows": [["值"]]}}, "rows"),
            ({"title": "单位", "table": {"headers": ["a", "b"], "bar_column": "b",
                                       "rows": [["值", "120%"]]}}, "0%")]:
            with self.subTest(field=field):
                data = {"title": "检查", "sections": [section] if section else []}
                self.assertIn(field, self.run_cli(data, ok=False))
                self.assertFalse(self.html.exists())
                self.assertFalse(self.md.exists())

    def test_reject_duplicate_output_or_input(self):
        data = {"title": "数据", "sections": [{"title": "现状", "content": "原始数据"}]}
        self.run_cli(data, "--md", self.src, ok=False)
        self.assertEqual(json.loads(self.src.read_text(encoding="utf-8-sig")), data)
        self.run_cli(data, "--md", self.md, "--html", self.md, ok=False)
        self.assertFalse(self.md.exists())
