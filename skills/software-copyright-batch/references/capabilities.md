# 从用户任务到可见结果

V4 新方向使用本页。助手在内部工作区整理，接收人无须填写。只改旧软件、补材料或核验时沿用项目原范围。

## 决定做什么

1. 先用同行手册、公开演示和用户故障复原一项真实任务。写出角色、输入、行业规则、结果去向和错误代价。在同一小样本上验证立项优势。例子见 [ERPNext 的库存重算](https://docs.frappe.io/erpnext/repost-item-valuation)，补录旧单会影响后续库存、估值及关联账目。只看到旧单保存成功，无法说明后续结果正确。
2. 按用户想获得的结果分组，每组挑出最关键的一项。分成至少三条能独立演示的业务流程。每条覆盖起点、变更、可交给下一人的结果和至少一个明确失败条件。先做最能推翻选题的一条，再决定是否继续。借鉴 [Spec Kit 的可独立验收故事](https://github.com/github/spec-kit/blob/main/templates/spec-template.md)和[跨文档检查](https://github.com/github/spec-kit/blob/main/templates/commands/analyze.md)。
3. 默认规划约 40 项。比例由同行和实际任务决定。每项应能回答“删掉后，用户哪件事办不成，如何看出结果有错”。同一件事的按钮、快捷键、列表入口、颜色、弹窗和同一结果的不同单位合并。不同业务规则产生可分别核对的结果时可分别计入。通用能力以真实用途取舍。审查者逐项挑战，防止把四十个字段当成四十项功能。R25 也会提示“安排班次成功”之类只复述操作的结果。改看具体哪班、何时生效以及接下来要用的检票口。
4. 每个核心规则先给出一笔可手算或按行业规则推导的预期，故意改错输入、取反条件或丢掉一次关联更新，确认检查能指出错误。修正后复测对应结果。沿用 [Superpowers 的先见失败再修正](https://github.com/obra/superpowers/blob/main/skills/test-driven-development/SKILL.md)。数据、业务口径或计量单位变动时先核预期，不能把当前软件的输出倒填为答案。

**怎样理解约 40 项。** [广州地铁时刻表分析系统](https://gzw.gz.gov.cn/qy/qydt/content/post_8281569.html)公开了三个模块，说明一项工作从 1–2 小时缩至 10–15 分钟。[海洋地质调查导航软件](https://kjj.gz.gov.cn/xwlb/yw/content/post_10800028.html)把前期准备、采集、质量管理连到班报，另列自动规划等专业能力。[克拉玛依教育平台](https://www.klmy.gov.cn/klmys/szyw/202601/835e25ff842a4fe69b38876ddc479817.shtml)公开了多类应用。公开介绍没有统一计算每个独立任务，也不能据此估计通过率。[登记办法第七至十一条](https://www.ncac.gov.cn/xxfb/flfg/bmgz/202410/t20241015_869486.html)未列出 40 项功能门槛。这里用它提醒助手把日常工作做完整。

## 一份规格，避免重复录入
在 `spec.json` 保留 `benchmarks` 数组，每项填 `flow / initial / action / expected / failure`。首项沿用同题任务。新建 V4.1 计划增加以下字段，先看最难的决定，再列功能。依据 [Cucumber 的规则与例子](https://cucumber.io/blog/bdd/example-mapping-introduction/)，用正例和最容易误判的反例说明规则。把未确定的口径回查到操作原文或真实输入，不让程序擅自决定政策。

| 字段 | 只写能改变实现的内容 |
| --- | --- |
| `rule` | 哪些输入、条件或前后状态改变结果，哪些对象必须保持原值。不能只重复动作、功能名或成功值 |
| `effect` | 当流程有多项能力时，指定由核心决定且接下来要用的另一项能力，写同一流程内的准确名称。确实只含一项就留空。至少一条有真实联动 |
| `preserve` | 可选。可能误改邻项时填一条应保持不变的完整可见值，带对象标识。复用四幕，不计入功能 |
| `factor` | 可选。另一个因素会改变下游结论时才用。可写前后两种输入条件，也可引用一项本就能独立验收的业务能力。和 `preserve` 都只用于同一条四幕流程 |

例如 `{"flow":"调整发车","initial":"早班在东侧","action":"调整为晚班","rule":"早班使用东侧检票口，晚班使用西侧，其他车次保持不变","expected":"晚班在西侧","failure":"时段冲突不能覆盖原安排","effect":"更新检票口","preserve":"B32 北侧"}`。`capabilities` 中相应片段如下。

```json
{
  "scope": "对照同行，改班后须同步检票口。单站作业无需跨站调拨。",
  "adjustment": "",
  "isolation": "演示和正式分别保存。重置只替换演示副本，正式区写入要另外选择。",
  "outcomes": {"调整发车": {"安排班次": "晚班", "更新检票口": "西侧"}},
  "core": {"调整发车": "安排班次"}
}
```

- 每条流程在 `outcomes` 登记“能力名 → 一笔样本的完整可见预期字符串”。数字也写成字符串。`core` 为每条流程指定一个属于它的核心能力。一个能力名只在一个流程计数，其他流程要复核相同结果时可用不带 `feature` 的辅助断言。跨项目不可按短编号合并任务，参见 [Spec Kit 的误去重报告](https://github.com/github/spec-kit/issues/4271)。
- `scope` 写清行业取舍。32–48 项以外还在 `adjustment` 写具体原因，例如独立任务已穷尽或额外的法规流程。脚本保留旧规格八项下限。明显不足先回到选题和行业任务，确实有依据才偏离目标。
- 选完[界面方案](visual-plan.md)，运行 `python -B scripts/flow.py design $W --id alpha`。从 `outcomes` 派生 `features`，列出每条流程的核心和下游能力，以及要分开验证的条件。先做首条流程，再扩展其余任务。后续只读核对不会自动修补手改清单。
- 若用脚本预先组装数据，在 `scripts` 目录按下列方式生成内存中的初稿。核实每一条路径再写入工作区，不覆盖已确认的记录。

```python
import capabilities

plan = spec["capabilities"]
spec["features"] = capabilities.features(plan)
capabilities.validate(spec)
for scene in scenes:
    scene["features"] = list(dict.fromkeys(
        q["feature"] for q in scene["checks"] if "feature" in q
    ))
capabilities.check(spec, scenes)
```

## 以少量样本验证全部能力

沿用[场景格式](lifecycle.md)。在真实结果断言增加 `feature`，如 `{"selector":"#gate","text":"西侧","feature":"更新检票口"}`。每个标注的功能至少一次在所属流程与规格预期完全相符。`text` 对齐 Playwright 折叠空白的行为，`value` 按原字符串匹配。不同字段可以同值。同一场景一个字段只认一份功能证据，同一字段同一结果不能改名复用。仅有输入回显、按钮可用、元素个数或子串不足以证明业务结果。图纸等可核对可见的尺寸、选区属性或输出摘要，另对照实图。导出还须[回读实际文件](export-review.md)。

**把正常完成和刻意制造的故障分开。** 上例同题任务在调整到晚班后完成。首条流程指定“晚班”和“西侧”为一组预期。核对页会把这两项指向同一次成功操作。即使起点恰好也显示目标值，`advantage` 也不能在操作前结束计步。下游还需要一次确认时，保留能看到两项实际成果的完成画面并计入这一步。跨画面交接时，已被后续操作改错的旧值不能用于计步。若同题本来只需一次操作，先实测那次操作和它的独立结果，四幕联动可用另一条适用流程。不要把故意触发的错误算成同行必须付出的成本。

V4 浏览器回放会核对实际 DOM 节点。比如 `#gate` 和 `output#gate` 指向同一个元素时，换选择器也不能重复申报。跨场景保留同一节点时，允许再次核对同一能力。逐个断言各自通过后，采集前再在同一时刻核对节点、位置和业务读数。若先看到正确的 A、后来看到正确的 B，但此时 A 又被异步刷新改错，本幕不能作为两项同时正确的证据。刷新或重新创建节点后，还要人工核对是否重复计算了同一项业务结果。

在字体和图片就绪后，回放核对功能结果、拒绝原因、指定的独立条件与未选对象。纯界面场景至少一处可见断言。若控件在视口外、全透明、被裁切或遮挡，先让结果在两个窗口内可读。长表可分场景定位具体行，再截图。真实文字对比度、浮层覆盖细节和读数含义仍要目检。

空工作区、说明弹窗等只有界面证据的场景，用 [`visual_only`](visual-plan.md#用已采集的场景复核) 和空的 `features` 数组，保留真实的操作和可见断言。它们不增加能力数，也不能代替业务流程的实际操作或同题优势证据。

用已有业务操作穿插下面两组检查，允许一幅图同时核对几项能力。各组按顺序在四个场景中观察同一个流程、能力、选择器和字段，每步有实际交互。无需为每一个功能跑四次。静态回放先按 [Playwright 可见行为](https://playwright.dev/docs/best-practices)和[可重试断言](https://playwright.dev/python/docs/test-assertions)选控件，用独立[浏览器上下文](https://playwright.dev/python/docs/browser-contexts)隔离不同运行。同组内按顺序保留状态。

| 在核心结果断言上加 `trial` | 操作和预期 |
| --- | --- |
| `baseline` | 合法输入，核对核心结果“早班”和另一项下游结果“东侧”，两项都标明自己的 `feature` |
| `changed` | 改输入，同一对结果分别变为“晚班”“西侧” |
| `rejected` | 制造冲突，核对已生效的“晚班”和下游“西侧”均未被改写。核心断言另加 `"reason":"#conflict"`，并添加独立辅助断言 `{"selector":"#conflict","text":"同一时段已有班车"}`，不计为新功能 |
| `recovered` | 改为合法输入，确认再次生效，逐一核对联动字段。网页回放会检查原 `reason` 控件不再显示旧错误，另存的历史日志可以保留 |

若只改一个因素，纠正后回到相同输入，联动结果也应回到原值。同一核心结果在另一个条件下允许有不同结论时，看下面的多因素用法。检查 `trial` 的 `changed` 或 `recovered` 中至少一次，主值与联动值须共同达到规格预期，不能从不同截图各取一个拼接。拒绝后保留的旧值和演示重置不算成功。

### 最容易漏掉的两种情况

**总数正确，改错对象。** 如上例的 `preserve`，在四幕同一控件加 `{"selector":"#trip-B32","text":"B32 北侧"}`。始终核对对象与值，不标 `feature`。不能使用业务断言正在占用的控件或刚输入的回显。参考 [OpenRefine 的误合并反馈](https://github.com/OpenRefine/OpenRefine/issues/105)和[发布版本里的回归例](https://github.com/OpenRefine/OpenRefine/blob/3.9.0/main/tests/cypress/cypress/e2e/project/grid/column/edit-cells/cluster-and-edit.cy.js#L168-L199)。A、B、C 同组，只允许改 A、B。若错改 A、C，改动数仍然是 2。固定 ID 读回三条记录就能区分。

**主值相同，另一个条件决定下游。** 按 [XState 并行状态](https://stately.ai/docs/parallel-states)与[有条件转换](https://stately.ai/docs/guards)分别列出影响结果的事实。比如早班改回后，站台不同会改变检票口。写 `"factor":{"before":"一号","recovered":"二号"}`，在四幕同一个独立控件上加普通 `text` 或 `value` 断言，依次观察一号、一号、一号、二号。操作 `#platform-input`，核对业务区的 `#effective-platform`。刚填写或刚选择的输入框不能证明结果生效。这组试验保持主结果前后都为“早班”。只改变站台，应能看到检票口从“东侧”变成“南侧”。同时改了班次就无法分清原因。若站台根本不改变结论，用普通断言核对，不声明 `factor`。输入事实不计功能。若“分配站台”确实可以独立操作与验收，也可写 `"factor":"分配站台"`，在同流程指定第三项能力，用它自己的 `feature` 断言。两种方式都须在 `recovered` 验证最终组合符合计划。此变体与上面的“晚班／西侧”是两组独立验收。变体要同步填写自己的 `rule`、`expected` 及 `outcomes`（早班、南侧，若需独立核对站台则另有二号）。可以把它放到正常任务后的另一条流程，勿让故障操作混入计步。

如[文献合并](https://www.zotero.org/support/duplicate_detection#merging_duplicates)，应区分合并后的条目与保留的批注。[维护者场景](https://github.com/zotero/zotero/blob/main/test/tests/mergeItemsTest.js#L791-L885)分别检查一份和两份匹配 PDF 含有内嵌批注时的附件保留。父条目都只有一个。若两种输入根本不改变主结果，就在普通场景核对附件和引用，把四幕留给确有联动的路径。

### 演示与正式工作区

演示区使用少量虚构数据。参考 [Stripe 的环境隔离](https://docs.stripe.com/sandboxes)和 [Xero 用户误进演示区的实际反馈](https://productideas.xero.com/forums/967121-users-setup/suggestions/44960761-organisation-setting-ability-to-hide-delete-the)。在标题区持续显示当前工作区，分别保存记录、附件、临时状态和最近路径。重置仅替换演示存储，不能全局清空。演示屏蔽真实外发和写入正式系统。验收只在隔离的测试副本中进行，“正式”也用虚构数据。

| 在同一业务结果断言上加 `workspace` | 操作和预期 |
| --- | --- |
| `formal` | 在正式区保存可辨识的虚构记录 A，核对保存后的实际字段 |
| `demo` | 切换演示区并修改对应记录，观察 B |
| `reset` | 重置演示，确认回到原始样本 C。A、B、C 三者须能区分 |
| `restored` | 切回正式区，含一次 `reload` 后仍看到 A。重置后到本步之间不得靠输入或导入还原 |

桌面应用按实际平台驱动或人工执行，使用稳定的控件标识代替 CSS 选择器，`reload` 对应关掉再打开。保留实测截图、实际结果与环境记录，不套用静态浏览器回执。`capabilities.check` 只核对计划及结果映射，无法证明操作真的发生、控件语义正确或数据底层完全隔离。最后从交付副本复核。若有真实错误，先修复再给结果。
