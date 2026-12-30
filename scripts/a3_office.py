"""Editable A3 exports. All measurements are in points unless otherwise noted."""
import math
import unicodedata
import warnings


INK, TEAL, CLAY = "15334A", "006F67", "A14A21"
PAPER, WASH, MINT = "FFFFFF", "F0F4F6", "E4F4F0"
FONT = "Microsoft YaHei"
GRID = 18  # Equal-width Excel columns per side, combined to fit each table.


def _width(text):
    return sum(1 if unicodedata.east_asian_width(c) in "FWA" else .63
               for c in text.expandtabs(4))


def _height(text, width, size):
    # Reserve room for cell padding and line wrapping at word boundaries.
    capacity = max(1, (width - 14) * .9 / size)
    lines = sum(max(1, math.ceil(_width(s) / capacity)) for s in text.split("\n"))
    return math.ceil(lines * size * 1.55 + 9)


def _spans(rows, units):
    """Allocate at least two grid columns per field, then favor longer text."""
    weights = []
    for col in zip(*rows):
        longest = max(_width(line) for cell in col for line in cell.split("\n"))
        weights.append(math.sqrt(max(1, longest)))
    spans = [2] * len(weights)
    for _ in range(units - sum(spans)):
        index = max(range(len(weights)), key=lambda i: weights[i] / (spans[i] + .5))
        spans[index] += 1
    return spans


def _columns(data):
    return [(side, sections) for side in ("left", "right")
            if (sections := [s for s in data["sections"] if s.get("side", "left") == side])]


def _heading(data):
    label = data.get("type_label", "")
    return data["title"] + (f"   ·   {label}" if label else "")


def _rows(section):
    table = section.get("table")
    return [table["headers"], *table["rows"]] if table else []


def build_pptx(data, out_path):
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE
    from pptx.oxml.xmlchemy import OxmlElement
    from pptx.util import Mm, Pt

    prs = Presentation()
    prs.slide_width, prs.slide_height = Mm(420), Mm(297)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    margin, gutter = 26, 18
    width, bottom = prs.slide_width.pt - margin * 2, prs.slide_height.pt - margin

    def style(target, text, size, fg, bg, bold, *, cell=False):
        target.fill.solid()
        target.fill.fore_color.rgb = RGBColor.from_string(bg)
        frame = target.text_frame
        # A table cell stores its own text margins while shapes use the frame.
        area = target if cell else frame
        area.margin_left = area.margin_right = Pt(6)
        area.margin_top = area.margin_bottom = Pt(2)
        area.vertical_anchor = MSO_ANCHOR.MIDDLE
        frame.word_wrap = True
        frame.text = text
        for p in frame.paragraphs:
            p.space_before = p.space_after = Pt(0)
            p.line_spacing = 1.0
            p.font.name, p.font.size, p.font.bold = FONT, Pt(size), bold
            p.font.color.rgb = RGBColor.from_string(fg)
            # python-pptx's font.name sets only the Latin typeface.
            ea = OxmlElement("a:ea")
            ea.set("typeface", FONT)
            p._p.get_or_add_pPr().get_or_add_defRPr().append(ea)

    def box(x, y, w, h, text, size, fg, bg, bold):
        shape = slide.shapes.add_textbox(Pt(x), Pt(y), Pt(w), Pt(h))
        shape.text_frame.auto_size = MSO_AUTO_SIZE.NONE
        style(shape, text, size, fg, bg, bold)

    y0 = margin
    for value, size, fg, bg, bold in (
        (_heading(data), 23, PAPER, INK, True),
        (data.get("meta_line"), 11, INK, WASH, False),
        (data.get("summary"), 14, TEAL, MINT, True),
    ):
        if value:
            h = _height(value, width, size)
            if h > 110:
                raise ValueError("PPTX 页眉过长，请精简标题、署名或摘要。")
            box(margin, y0, width, h, value, size, fg, bg, bold)
            y0 += h
    y0 += 14
    columns = _columns(data)
    w = (width - gutter * (len(columns) - 1)) / len(columns)

    def layout(sections, size):
        result = []
        for s in sections:
            head = _height(s["title"], w, size + 2)
            body = _height(s["content"], w, size) if s.get("content") else 0
            rows = _rows(s)
            widths = [n * w / GRID for n in _spans(rows, GRID)] if rows else []
            heights = [max(_height(v, cw, size - 1) for v, cw in zip(row, widths))
                       for row in rows]
            result.append((s, head, body, widths, heights))
        return result

    def required(blocks):
        return sum(head + body + sum(heights) + 10
                   for _, head, body, _, heights in blocks) - 10

    for size in (14, 13, 12, 11):
        plans = [layout(sections, size) for _, sections in columns]
        if all(required(plan) <= bottom - y0 for plan in plans):
            break
    else:
        largest = max(plans, key=required)
        title = max(largest, key=lambda b: b[1] + b[2] + sum(b[4]))[0]["title"]
        raise ValueError(f"PPTX 单页空间不足，请精简「{title}」所在栏的文字或表格。")

    for i, plan in enumerate(plans):
        x, y = margin + i * (w + gutter), y0
        accent = TEAL if columns[i][0] == "left" else CLAY
        gap = 10 + min(18, (bottom - y0 - required(plan)) / max(1, len(plan) - 1))
        for s, head, body, widths, heights in plan:
            box(x, y, w, head, s["title"], size + 2, PAPER, accent, True)
            y += head
            if body:
                box(x, y, w, body, s["content"], size, INK, WASH, False)
                y += body
            if widths:
                table = slide.shapes.add_table(len(heights), len(widths), Pt(x), Pt(y),
                                               Pt(w), Pt(sum(heights))).table
                table.first_row = table.horz_banding = False
                for c, cw in enumerate(widths):
                    table.columns[c].width = Pt(cw)
                for r, row in enumerate(_rows(s)):
                    table.rows[r].height = Pt(heights[r])
                    for c, text in enumerate(row):
                        bg = INK if r == 0 else (WASH if r % 2 else MINT)
                        style(table.cell(r, c), text, size - 1, PAPER if not r else INK,
                              bg, r == 0, cell=True)
                y += sum(heights)
            y += gap
    prs.save(out_path)


def build_xlsx(data, out_path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.page import PageMargins

    wb = Workbook()
    ws = wb.active
    ws.title = "A3报告"
    ws.sheet_view.showGridLines = False
    columns = _columns(data)
    total = GRID * 2 + 1
    units = GRID if len(columns) == 2 else total
    for col in range(1, total + 1):
        ws.column_dimensions[get_column_letter(col)].width = 5.7

    def write(row, col, span, text, size, fg, bg, bold=False):
        height = _height(text, span * 29, size)
        if height > 405 or len(text) > 32767:
            raise ValueError(f"Excel 第 {row} 行过长，请精简或分成多行后重试。")
        ws.merge_cells(start_row=row, end_row=row, start_column=col, end_column=col + span - 1)
        cell = ws.cell(row, col)
        cell.value = text
        cell.data_type = "s"  # User text may begin with '=' or resemble an Excel error.
        cell.font = Font(name=FONT, size=size, color=fg, bold=bold)
        cell.fill = PatternFill("solid", fgColor=bg)
        cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
        ws.row_dimensions[row].height = max(height, ws.row_dimensions[row].height or 0)

    write(1, 1, total, _heading(data), 19, PAPER, INK, True)
    top = 2
    if data.get("meta_line"):
        write(top, 1, total, data["meta_line"], 10, INK, WASH)
        top += 1
    if data.get("summary"):
        write(top, 1, total, data["summary"], 13, TEAL, MINT, True)
        top += 1
    ws.freeze_panes = f"A{top}"
    ws.row_dimensions[top].height = 9

    for i, (side, sections) in enumerate(columns):
        col, row = 1 + i * (GRID + 1), top + 1
        accent = TEAL if side == "left" else CLAY
        for s in sections:
            write(row, col, units, s["title"], 13, PAPER, accent, True)
            row += 1
            if s.get("content"):
                for line in s["content"].split("\n"):
                    write(row, col, units, line, 11, INK, WASH)
                    row += 1
            rows = _rows(s)
            if rows:
                spans = _spans(rows, units)
                for r, values in enumerate(rows):
                    start = col
                    for value, span in zip(values, spans):
                        bg = INK if r == 0 else (WASH if r % 2 else MINT)
                        write(row, start, span, value, 10, PAPER if not r else INK, bg, r == 0)
                        start += span
                    row += 1
            ws.row_dimensions[row].height = ws.row_dimensions[row].height or 8
            row += 1

    ws.print_area = ws.dimensions
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.paperSize = ws.PAPERSIZE_A3
    ws.page_setup.fitToWidth = ws.page_setup.fitToHeight = 1
    ws.page_margins = PageMargins(left=.3, right=.3, top=.3, bottom=.3, header=.1, footer=.1)
    ws.print_options.horizontalCentered = True
    if sum(row.height or 15 for row in ws.row_dimensions.values()) > 1000:
        warnings.warn("Excel 内容较多，缩为 A3 单页后字号可能过小，请检查打印预览。")
    wb.save(out_path)
