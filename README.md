# A3 改善教练

**用一段教练式对话，带你从“我觉得原因是……”走到“我知道下一步怎么验证”。**

`a3-report` 是一个给 AI 助手使用的精益 A3 技能。你带来一件工作中反复发生的事，AI 每次只追问一个关键点，帮你核对事实、找出偏差从哪一步开始、验证根因。**你来解释现场、选择对策、决定是否推广。** 需要汇报时，再把已经查清的内容整理成你想要的版本。

[安装到项目](#安装到项目) · [看完整教练对话](examples/coaching.md) · [看一页报告](docs/preview.png) · [下载 ZIP](https://github.com/ChengYueCode/a3-report/archive/refs/heads/main.zip)

## 第一次怎么用

只要能说出最近发生的一件事，就可以开始。不用先学会填 A3，也不用提前准备好完整数据。

**已经安装技能**，在 Codex 对话里直接发下面这句话。在 Qoder CLI 中把开头换成 `/a3-report`。

```text
$a3-report 最近客服回复总是超时，我想给新人做培训。请做我的 A3 教练，
先带我查清楚问题，一次问一个问题，暂时不用写报告。
```

**还没安装**，可下载并解压仓库，用能读取文件的 AI 助手打开解压后的目录，直接发送下面这段话。

```text
请读取当前目录的 SKILL.md 和它引用的教练指南，做我的 A3 改善教练。
最近客户总在催进度，我还没想清楚问题出在哪。请带我从最近一次催单开始分析。
```

接下来只需回答你知道的部分。说“我不知道”也可以，教练会示范怎样查一条记录，或者帮你设计一次小范围观察。只做对话和文字稿无需安装 Python 依赖。

## 教练怎样帮你找到问题

下面是一段模拟对话。留意哪条证据改变了当事人的想法。

> **你**　上周 200 单里有 30 单超过 10 分钟才首次回复，规定超时率不能超过 5%。其中 21 单是新人接的，我想先给新人培训。
>
> **教练**　上周超时率是 15%，高出标准 10 个百分点。要判断新人是否更容易超时，还得看他们一共接了多少单。新人上周接了多少？
>
> **你**　新人 150 单，老员工 50 单。
>
> **教练**　新人是 21/150，也就是 14%。老员工是 9/50，也就是 18%。这会怎样改变你对培训的判断？
>
> **你**　我之前只看了超时单数。我想先查查，客户的时间到底等在了哪一步。
>
> **教练**　从客户进线到首次回复，系统里能看到哪些时间记录？
>
> **你**　有进线、派单和首次回复时间。我查了那 30 单，有 19 单在派给客服之前就已经超时了。

问题由此变得具体了。**工单还没到客服手里，为什么客户已经等了十分钟？**

接下来，组长把交接表和派单日志对起来，发现换班遗漏和高峰积压都有可能。她选了一个小试验，先约定什么变化才算有效，一周后再带着结果回来。局部指标达到预期，全组仍差 2 单达标。

[读完这次跨两周的教练对话](examples/coaching.md) · [对照最后交给主管的报告](docs/preview.png)

## 一次改善可以分几次聊

| 你现在想做什么 | 接着这样说 |
| --- | --- |
| 找到最值得先解决的部分 | “这里是上月退货记录。带我看看问题集中在哪，先别给方案。” |
| 验证根因 | “可能是换班漏单，也可能是高峰太忙。怎样的记录能分清这两种解释？” |
| 设计小试验 | “我想先在晚班试一周。帮我想清楚，哪一步应该先变化，还要留意什么代价？” |
| 暂停，回现场取证 | “请把我们已经确认的事实、还没证实的判断和接下来要查的记录整理成一段小结。” |
| 带着新证据回来 | “这是上次的小结和试行数据。按原目标和预测复盘，哪些判断需要修正？” |
| 按自己的模板交稿 | “直接按我们例会的事实、解释、决定、下一步四栏出稿。没有证据的地方标清楚。” |

换新会话时，把上次的小结或原报告和新数据一起发来。赶时间可以随时要求直接出讨论稿。即使报告已经写完，尚未验证的原因也会保留为假设。

## 安装到项目

在你日常工作的项目根目录，根据使用的工具选择一条命令。

**[Codex](https://learn.chatgpt.com/docs/build-skills)**

```bash
git clone https://github.com/ChengYueCode/a3-report.git .agents/skills/a3-report
```

打开项目会话，输入 `$a3-report 带我分析最近一次交付延期`。

**[Qoder CLI](https://docs.qoder.com/cli/Skills)**

```bash
git clone https://github.com/ChengYueCode/a3-report.git .qoder/skills/a3-report
```

新开会话或执行 `/skills reload`，输入 `/a3-report 带我分析最近一次交付延期`。

**其他安装方式**

- 希望所有项目都能使用时，将整个 `a3-report` 文件夹放进用户级技能目录。Codex 使用 `~/.agents/skills/`，Qoder CLI 使用 `~/.qoder/skills/`。
- 使用 ZIP 安装时，将解压出的 `a3-report-main` 改名为 `a3-report`。如果技能未出现，检查路径是否为 `…/skills/a3-report/SKILL.md`，并保留同级的 `references`、`scripts`、`assets` 和 `examples`。
- 使用只能接收附件的 AI 助手时，可附上 [技能指令](SKILL.md)、[教练现场指南](references/a3-coaching.md) 和 [报告结构](references/a3-types.md)，请它按这些材料辅导你。能否生成文件取决于助手的执行能力。

## 需要报告时怎么做

直接告诉 AI 报告给谁看、希望对方做什么决定，以及需要的格式。默认可以得到 Markdown 文字稿，也可按你的栏目、现有模板或以下三种用途整理。

| 用途 | 读者最关心什么 | 示例数据 |
| --- | --- | --- |
| 问题解决 | 哪个原因有证据，试行后还差多少 | [客服首次回复超时](examples/service.json) |
| 改善提案 | 需要批准什么，投入与收益怎样验证 | [知识库试点](examples/proposal.json) |
| 进展汇报 | 相对原计划有何变化，需要什么支持 | [门店验收周报](examples/status.json) |

![客服首次回复超时改善的 A3 报告，含现状、原因证据、试行预测和实测对比。人物与数据均为虚构。](docs/preview.png)

<details>
<summary>手动生成 Markdown、HTML、PowerPoint 和 Excel</summary>

在本仓库根目录运行以下命令。第一条仅需 Python 3.8 或更高版本。生成 Office 文件时再安装相应依赖。

```bash
python scripts/a3_build.py examples/service.json --md demo/report.md --html demo/report.html

python -m pip install python-pptx openpyxl
python scripts/a3_build.py examples/service.json --pptx demo/report.pptx --xlsx demo/report.xlsx
```

生成的文件在 `demo/` 目录。HTML 支持离线浏览和打印，PowerPoint 表格可编辑，Excel 按 A3 横向单页设置。四种格式共用同一份数据。替换成自己的材料时，请参考 [数据格式与交付检查](references/export.md)。

</details>

## 方法与测试

- 教练通过真实工作帮助当事人独立判断。参见 John Shook 的《Managing to Learn》和精益企业研究所关于 [教练角色](https://www.lean.org/lexicon-terms/coaching/)、[从问题发生点追问原因](https://www.lean.org/the-lean-post/articles/five-whys-animation/) 和 [倒读 A3 检查推理](https://www.lean.org/the-lean-post/articles/test-your-pdca-thinking-by-reading-your-a3-backwards/) 的说明。
- 小范围试行、先预测再对照实测、确认适用条件后推广的设计参考 IHI 的 [测试改变](https://www.ihi.org/library/model-for-improvement/testing-changes) 和 [纳入日常工作](https://www.ihi.org/library/model-for-improvement/implementing-changes) 指南。
- 用 [十组教练试用题](tests/coaching.md) 检查对话行为。文件测试在仓库根目录运行 `python -m unittest discover -s tests -v`。Office 测试使用上述导出依赖，网页打印测试另需 Chrome、`playwright` 和 `PyMuPDF`。缺少相应依赖时会跳过该组测试。

[MIT 许可证](LICENSE)
