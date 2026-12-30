"""Generate consistent Markdown, HTML, PowerPoint and Excel from one A3 JSON."""
import argparse
import json
import re
from html import escape
from pathlib import Path

if __package__:
    from .a3_office import build_pptx, build_xlsx
else:
    from a3_office import build_pptx, build_xlsx

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "a3-template.html"
TYPES = {
    "problem-solving": ("问题解决型", "问题与证据", "对策与验证"),
    "proposal": ("提案型", "决策与选择", "投入与回报"),
    "status": ("状态汇报型", "目标与进展", "风险与支持"),
}
META = (("stage", "阶段"), ("author", "实践人"), ("coach", "教练"),
        ("department", "部门"), ("date", "日期"), ("version", "版本"))


def text(value, field, *, required=True):
    if not isinstance(value, str) or (required and not value.strip()):
        raise ValueError(f"{field} 应为{'非空' if required else ''}字符串")
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]", value):
        raise ValueError(f"{field} 含无法导出的字符")
    return value.replace("\r\n", "\n").replace("\r", "\n").strip()


def check_table(table, at):
    if not isinstance(table, dict):
        raise ValueError(f"{at} 应包含 headers 和 rows")
    headers, rows = table.get("headers"), table.get("rows")
    if not isinstance(headers, list) or not 2 <= len(headers) <= 6:
        raise ValueError(f"{at}.headers 应有 2 到 6 列")
    headers = [text(h, f"{at}.headers") for h in headers]
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{at}.rows 至少需要一行数据")
    result = {"headers": headers, "rows": []}
    for i, row in enumerate(rows):
        if not isinstance(row, list) or len(row) != len(headers):
            raise ValueError(f"{at}.rows[{i}] 应有 {len(headers)} 列，与表头一致")
        result["rows"].append([text(v, f"{at}.rows[{i}]", required=False) for v in row])
    if "bar_column" in table:
        name = text(table["bar_column"], f"{at}.bar_column")
        if headers.count(name) != 1:
            raise ValueError(f"{at}.bar_column 必须对应一个唯一的列名")
        for row in result["rows"]:
            val = row[headers.index(name)]
            if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?%", val) or float(val[:-1]) > 100:
                raise ValueError(f"{at} 的图表列需要 0% 到 100% 之间的百分数")
        result["bar_column"] = name
    return result


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("请提供一个 JSON 对象")
    data["title"] = text(data.get("title"), "title")
    kind = text(data.get("type", "problem-solving"), "type")
    if kind not in TYPES:
        raise ValueError("type 可选 problem-solving、proposal 或 status")
    data["type"], data["type_label"] = kind, TYPES[kind][0]
    data["summary"] = text(data.get("summary", ""), "summary", required=False)
    meta = data.get("meta", {})
    if not isinstance(meta, dict):
        raise ValueError("meta 应为对象")
    data["meta_parts"] = [
        label + "  " + text(meta[k], "meta." + k)
        for k, label in META if meta.get(k) not in (None, "")
    ]
    data["meta_line"] = "    ".join(data["meta_parts"])
    sections = data.get("sections")
    if not isinstance(sections, list) or not sections:
        raise ValueError("sections 至少需要一个有效分区")
    for i, s in enumerate(sections):
        at = f"sections[{i}]"
        if not isinstance(s, dict):
            raise ValueError(f"{at} 应为对象")
        s["title"] = text(s.get("title"), at + ".title")
        s["side"] = text(s.get("side", "left"), at + ".side").lower()
        if s["side"] not in ("left", "right"):
            raise ValueError(f"{at}.side 仅支持 left 和 right")
        s["content"] = text(s.get("content", ""), at + ".content", required=False)
        if "table" in s:
            s["table"] = check_table(s["table"], at + ".table")
        elif not s["content"]:
            raise ValueError(f"{at} 请提供 content 或 table，缺证据时写明要核实什么")
    sections.sort(key=lambda s: s["side"])
    return data


def markdown(value):
    # Inputs are plain text, not markup. Keep pipes and line breaks inside cells.
    value = escape(value, quote=False)
    value = re.sub(r"([\\|*_$\x60\[\]~])", r"\\\1", value)
    value = re.sub(r"(?m)^([#+-])(?=\s)", r"\\\1", value)
    return value.replace("\n", "<br>")


def build_md(data, out_path):
    lines = [f"# {markdown(data['title'])} · {data['type_label']}"]
    if data["meta_parts"]:
        lines.append(" · ".join(map(markdown, data["meta_parts"])))
    if data["summary"]:
        lines.append(f"> **{markdown(data['summary'])}**")
    for s in data["sections"]:
        lines.append("## " + markdown(s["title"]))
        if s["content"]:
            body = re.sub(r"^(\d+)([.)])(?=\s)", r"\1\\\2", markdown(s["content"]))
            lines.append(body)
        if "table" in s:
            t = s["table"]
            rows = [t["headers"], ["---"] * len(t["headers"]), *t["rows"]]
            lines.append("\n".join("| " + " | ".join(map(markdown, row)) + " |" for row in rows))
    Path(out_path).write_text("\n\n".join(lines) + "\n", encoding="utf-8")


def html_table(table):
    headers = table["headers"]
    head = "".join(f'<th scope="col">{escape(h)}</th>' for h in headers)
    bars = table.get("bar_column")
    if bars:
        series = [float(r[headers.index(bars)][:-1]) for r in table["rows"]]
        peak = max(series) or 1
    rows = []
    for i, row in enumerate(table["rows"]):
        cells = []
        for h, val in zip(headers, row):
            value = escape(val)
            if h == bars:
                width = series[i] / peak * 100
                value = (f'<div class="measure"><span aria-hidden="true">'
                         f'<i style="width:{width:.2f}%"></i></span>{value}</div>')
            cells.append(f"<td>{value}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return (f'<div class="scroll"><table><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def build_html(data, out_path):
    _, left, right = TYPES[data["type"]]
    cols = {"left": [], "right": []}
    links = []
    for i, s in enumerate(data["sections"], 1):
        title = escape(s["title"])
        links.append(f'<a href="#sec-{i}">{title}</a>')
        content = "".join(f"<p>{escape(v)}</p>" for v in s["content"].splitlines() if v)
        if "table" in s:
            content += html_table(s["table"])
        cols[s["side"]].append(
            f'<section id="sec-{i}"><h2><button aria-expanded="true" '
            f'aria-controls="body-{i}">{title}</button></h2>'
            f'<div class="body" id="body-{i}">{content}</div></section>'
        )
    body = "".join(
        f'<div class="col {side}"><div class="label">{label}</div>{"".join(cols[side])}</div>'
        for side, label in [("left", left), ("right", right)] if cols[side]
    )
    values = {
        "TITLE": escape(data["title"]), "TYPE": data["type_label"],
        "META": "".join(f"<span>{escape(part)}</span>" for part in data["meta_parts"]),
        "SUMMARY": escape(data["summary"]),
        "NAV": "".join(links), "COLUMNS": body,
    }
    # Substitute only template tokens, never tokens within user input.
    template = TEMPLATE.read_text(encoding="utf-8")
    html = re.sub(r"{{([A-Z]+)}}", lambda m: values[m[1]], template)
    Path(out_path).write_text(html, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("json_file", type=Path)
    formats = {"md": build_md, "html": build_html, "pptx": build_pptx, "xlsx": build_xlsx}
    for fmt in formats:
        ap.add_argument("--" + fmt, type=Path, metavar="FILE")
    args = ap.parse_args()
    outputs = [(fmt, getattr(args, fmt)) for fmt in formats if getattr(args, fmt)]
    if not outputs:
        ap.error("请指定至少一种输出 --md、--html、--pptx 或 --xlsx")
    paths = {args.json_file.resolve(), TEMPLATE.resolve()}
    try:
        data = load(args.json_file)
        for fmt, path in outputs:
            if path.resolve() in paths:
                raise ValueError(f"输入、模板和各输出文件须使用不同路径，重复路径为 {path}")
            paths.add(path.resolve())
        for fmt, path in outputs:
            path.parent.mkdir(parents=True, exist_ok=True)
            formats[fmt](data, path)
            print(f"OK  {fmt.upper()}  {path}")
    except ModuleNotFoundError as exc:
        package = "python-pptx" if exc.name == "pptx" else exc.name
        ap.error(f"缺少依赖，请执行 python -m pip install {package}")
    except (OSError, ValueError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    main()
