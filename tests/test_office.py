"""Exercise the public CLI and read the generated Office documents back."""
import json
import subprocess
import sys
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples" / "service.json"
LONG_LINE = "晚班交接前进入队列的客服工单未能在规定时间内分配到接手人员。" * 3
LEGACY = {
    "title": "华东客户服务中心年末旺季工单首响提速项目第六周进展及跨团队支持申请",
    "meta": {"author": "李晓峰", "department": "客户服务中心运营分析组"},
    "sections": [{"title": "现状", "content": LONG_LINE, "side": "left"},
                 {"title": "计算口径", "content": "=90/1200", "side": "right"}],
}


class OfficeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.sample = json.loads(SAMPLE.read_text(encoding="utf-8"))

    def export(self, fmt, source=SAMPLE, *, overflow=False):
        if isinstance(source, dict):
            path = self.folder / "输入.json"
            path.write_text(json.dumps(source, ensure_ascii=False), encoding="utf-8-sig")
            source = path
        out = self.folder / ("报告." + fmt)
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", ROOT / "scripts/a3_build.py", source,
             "--" + fmt, out], cwd=self.folder, capture_output=True, encoding="utf-8")
        if overflow:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("精简", result.stderr)
            self.assertFalse(out.exists())
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
        return out

    @unittest.skipUnless(find_spec("pptx"), "requires python-pptx")
    def test_pptx_sample(self):
        from pptx import Presentation
        from pptx.util import Mm

        doc = Presentation(self.export("pptx"))
        self.assertEqual((doc.slide_width, doc.slide_height), (Mm(420), Mm(297)))
        self.assertEqual(len(doc.slides), 1)
        shapes = doc.slides[0].shapes
        self.assertIn(self.sample["summary"], [s.text for s in shapes if s.has_text_frame])
        actual = [[[cell.text for cell in row.cells] for row in s.table.rows]
                  for s in shapes if s.has_table]
        expected = [s["table"] for s in self.sample["sections"] if "table" in s]
        self.assertEqual(actual, [[t["headers"], *t["rows"]] for t in expected])
        for shape in shapes:
            self.assertLessEqual(shape.top + shape.height, doc.slide_height)
            self.assertLessEqual(shape.left + shape.width, doc.slide_width)

    @unittest.skipUnless(find_spec("pptx"), "requires python-pptx")
    def test_pptx_legacy(self):
        from pptx import Presentation

        shapes = Presentation(self.export("pptx", LEGACY)).slides[0].shapes
        boxes = {s.text: s for s in shapes if s.has_text_frame}
        title = next(b for text, b in boxes.items() if LEGACY["title"] in text)
        meta = next(b for text, b in boxes.items() if LEGACY["meta"]["author"] in text)
        self.assertLessEqual(title.top + title.height, meta.top)
        self.assertTrue(boxes[LONG_LINE].text_frame.word_wrap)
        self.assertIn("=90/1200", boxes)

    @unittest.skipUnless(find_spec("openpyxl"), "requires openpyxl")
    def test_xlsx_sample(self):
        from openpyxl import load_workbook

        ws = load_workbook(self.export("xlsx")).active
        setup = ws.page_setup
        self.assertEqual((str(setup.paperSize), setup.orientation), ("8", "landscape"))
        self.assertTrue(ws.print_area and ws.sheet_properties.pageSetUpPr.fitToPage)
        self.assertEqual((setup.fitToWidth, setup.fitToHeight), (1, 1))
        rows = [[v for v in row if v is not None] for row in ws.values]
        self.assertIn([self.sample["summary"]], rows)
        for section in self.sample["sections"]:
            if "table" in section:
                table = section["table"]
                for fields in [table["headers"], *table["rows"]]:
                    candidates = (r[i:i + len(fields)] for r in rows for i in range(len(r)))
                    self.assertIn(fields, list(candidates))

    @unittest.skipUnless(find_spec("openpyxl"), "requires openpyxl")
    def test_xlsx_legacy(self):
        from openpyxl import load_workbook

        ws = load_workbook(self.export("xlsx", LEGACY)).active
        cells = {c.value: c for row in ws for c in row if c.value}
        self.assertEqual(cells["=90/1200"].data_type, "s")
        self.assertTrue(cells[LONG_LINE].alignment.wrap_text)
        self.assertGreater(ws.row_dimensions[cells[LONG_LINE].row].height, 40)

    def test_oversized_section(self):
        data = {"title": "超长报告", "sections": [{"title": "现状", "content": LONG_LINE * 100}]}
        for fmt, dependency in [("pptx", "pptx"), ("xlsx", "openpyxl")]:
            with self.subTest(fmt=fmt):
                if not find_spec(dependency):
                    self.skipTest("requires " + dependency)
                self.export(fmt, data, overflow=True)
