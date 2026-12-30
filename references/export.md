# 从同一份内容生成文件

先整理对话中已经得到的材料。仅做文字稿时直接输出 Markdown。需要文件时把内容写到工作目录的 `a3.json`，改稿也改这份数据，再重新生成对应格式。如果用户在导出后手改了报告，先核对改动，避免覆盖。模板和脚本都相对技能目录定位。将报告放在用户的交付目录，避免写进技能包。

按用户需要选栏目和标题，脚本不要求凑齐七区。例如用户只要“事实、解释、决定、下一步”，就把原始记录和核算放在事实栏，证据边界放在解释栏，已采纳与拟议分开，下一步保留验证方法。若对方提供了自己的版式，优先在原模板上工作。脚本提供的是可选布局，不能保证复刻任意模板。

## 数据格式

下面是可运行的最小草稿，数字、观点及执行承诺一律来自当前用户或其材料。完整的七区模拟案例见 [service.json](../examples/service.json)，只用于了解写法。

```json
{
  "type": "problem-solving",
  "title": "报价单退回分析",
  "meta": {"stage": "草稿 · 待取证", "version": "v0.1"},
  "summary": "已发现旧税率，需确认最早在哪一步出现。",
  "sections": [
    {
      "title": "1. 现状",
      "side": "left",
      "content": "上周退回的 6 份中，4 份涉及旧税率。\n缺少全部报价数，尚不能计算退回率。"
    },
    {
      "title": "2. 下一步验证",
      "side": "right",
      "table": {
        "headers": ["观察", "要区分的情况"],
        "rows": [["记录复制、刷新和发送时的税率", "最初取值错误或后续发生变化"]]
      }
    }
  ]
}
```

- `type` 取 `problem-solving`（默认）、`proposal` 或 `status`，按 [三种报告](a3-types.md) 选择。给出非空 `title` 和 `sections`。一页的 `summary` 写读者最关心的判断和下一步。
- `meta` 可写 `stage`、`author`、`coach`、`department`、`date`、`version`。缺项省略，不推断作者、确认状态或日期。各字段值都用字符串。
- 每区含 `title` 和 `content` 或 `table`，可两者并用。按左栏 `left` 到右栏 `right` 排列，同栏按输入顺序读取，省略 `side` 时放左栏。标题自带所需序号。
- 输入纯文本，用换行分段。表格用 2–6 个表头，行与表头等宽。数字也用字符串，带上必要单位。HTML 可用 `table.bar_column` 指定一个唯一的百分比列名，仅适用于同口径的 0%–100% 值，条长相对于本列最大值。各格式保留原数字。

## 运行与核对

若 Agent 能读取技能目录并运行 Python，可直接请它按下面的说明导出。若 Agent 只能输出文字，可以请它按上面的结构整理出 JSON，再在本地运行脚本。只需文字报告时跳过本节。

在技能包根目录可以先用自带示例试一次。第一条仅需 Python 3.8 或更高版本，生成 Office 文件时再按需安装依赖。

```bash
python scripts/a3_build.py examples/service.json --md demo/report.md --html demo/report.html

python -m pip install python-pptx openpyxl
python scripts/a3_build.py examples/service.json --pptx demo/report.pptx --xlsx demo/report.xlsx
```

生成自己的报告时，使用整理好的 `a3.json`，按需保留输出选项。若在别处运行，用实际脚本路径替换 `scripts/a3_build.py`。

```bash
python scripts/a3_build.py a3.json --md report.md --html report.html --pptx report.pptx --xlsx report.xlsx
```

- JSON 使用 UTF-8，可带 BOM。Markdown 和 HTML 只依赖 Python 标准库。PPTX 需 `python-pptx`，Excel 需 `openpyxl`。输出目录自动创建。各文件使用不同路径。
- 生成器校验结构，无法判定业务结论真伪。打开文件核对标题、关键数字、表格首末行、证据限制和负责人。检查 HTML 的打印预览。默认 A3 横向，建议关闭浏览器页眉和页脚。过长时保留多页并提示，不截掉末行。
- PPTX 为单页，空间不足会指明需精简的分区。Excel 设置为一张 A3 横向打印，检查缩放后可读性。系统字体和打印驱动可能改变换行，无法预览时明确说明。
- 脚本若报错，先核对报错指向的字段或安装依赖。多格式依次生成，核实成功项后再交付。不要把上一次生成的旧文件当作本次成果。

## 开发测试

在仓库根目录运行 `python -m unittest discover -s tests -v`。Office 测试使用上述导出依赖，网页打印测试另需 Chrome、`playwright` 和 `PyMuPDF`。缺少相应依赖时会跳过该组测试。对话行为请参照 [教练试用题](../tests/coaching.md) 单独检查。
