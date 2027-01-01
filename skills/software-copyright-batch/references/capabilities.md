# 从用户任务到可见结果

V4 新方向使用本页。助手在内部工作区整理，接收人无须填写。只改旧软件、补材料或核验时沿用项目原范围。

## 决定做什么

1. 先用同行手册、公开演示和用户故障复原一项真实任务。写出角色、输入、行业规则、结果去向和错误代价。在同一小样本上验证立项优势。例子见 [ERPNext 的库存重算](https://docs.frappe.io/erpnext/repost-item-valuation)，补录旧单会影响后续库存、估值及关联账目。只看到旧单保存成功，无法说明后续结果正确。
2. 按用户想获得的结果分组，每组挑出最关键的一项。分成至少三条能独立演示的业务流程。每条覆盖起点、变更、可交给下一人的结果和至少一个明确失败条件。先做最能推翻选题的一条，再决定是否继续。借鉴 [Spec Kit 的可独立验收故事](https://github.com/github/spec-kit/blob/main/templates/spec-template.md)和[跨文档检查](https://github.com/github/spec-kit/blob/main/templates/commands/analyze.md)。
3. 默认规划约 40 项。比例由同行和实际任务决定。每项应能回答“删掉后，用户哪件事办不成，如何看出结果有错”。同一件事的按钮、快捷键、列表入口、颜色、弹窗和同一结果的不同单位合并。不同业务规则产生可分别核对的结果时可分别计入。通用能力以真实用途取舍。审查者逐项挑战，防止把四十个字段当成四十项功能。
4. 每个核心规则先给出一笔可手算或按行业规则推导的预期，故意改错输入、取反条件或丢掉一次关联更新，确认检查能指出错误。修正后复测对应结果。沿用 [Superpowers 的先见失败再修正](https://github.com/obra/superpowers/blob/main/skills/test-driven-development/SKILL.md)。数据、业务口径或计量单位变动时先核预期，不能把当前软件的输出倒填为答案。

**数量的依据。** [广州地铁获证实例](https://gzw.gz.gov.cn/qy/qydt/content/post_8281569.html)描述时刻表分析系统 V1.3 的三大模块，并报告一项工作从 1–2 小时缩至 10–15 分钟。[克拉玛依市教育平台 V1.0](https://www.klmy.gov.cn/klmys/szyw/202601/835e25ff842a4fe69b38876ddc479817.shtml)列举了六类已上线模块，未给出全部细分任务。按这两个案例无法推算获证软件的平均功能数或通过率。[登记办法第七至十一条](https://www.ncac.gov.cn/xxfb/flfg/bmgz/202410/t20241015_869486.html)未列出 40 项功能门槛。这里的数字仅用于产品范围规划。

## 一份规格，避免重复录入

在 `spec.json` 保留 `benchmarks` 数组。每项填 `flow`、`initial`、`action`、`expected`、`failure`。`capabilities` 结构如下。示例只展示其中一条流程。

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
- 完成[界面方案](visual-plan.md)和其余规格后，运行 `python scripts/flow.py design $W --id alpha`。它先核对规划并从 `outcomes` 派生 `features`。后续只读核对不会自动修补被手改的任务名单。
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

首条流程的核心预期填写同题任务完成时的值。上例要求改到晚班，`baseline` 的“早班”只能证明起点正确。`advantage` 必须落在真正达到“晚班”的有效场景，拒绝后保留的旧值和演示重置均不计。

V4 浏览器回放会核对实际 DOM 节点。比如 `#gate` 和 `output#gate` 指向同一个元素时，换选择器也不能重复申报。跨场景保留同一节点时，允许再次核对同一能力。刷新或重新创建节点后，还要人工核对是否重复计算了同一项业务结果。

在字体和图片就绪后，回放核对功能结果、拒绝原因和纯界面场景中至少一处可见断言。若控件在视口外、全透明、被裁切或遮挡，先让结果在两个窗口内可读。长表可分场景定位具体行，再截图。真实文字对比度、浮层覆盖细节和读数含义仍要目检。

空工作区、说明弹窗等只有界面证据的场景，用 [`visual_only`](visual-plan.md#用已采集的场景复核) 和空的 `features` 数组，保留真实的操作和可见断言。它们不增加能力数，也不能代替业务流程的实际操作或同题优势证据。

用已有业务操作穿插下面两组检查，允许一幅图同时核对几项能力。各组按顺序在四个场景中观察同一个流程、能力、选择器和字段，每步有实际交互。无需为每一个功能跑四次。静态回放先按 [Playwright 可见行为](https://playwright.dev/docs/best-practices)和[可重试断言](https://playwright.dev/python/docs/test-assertions)选控件，用独立[浏览器上下文](https://playwright.dev/python/docs/browser-contexts)隔离不同运行。同组内按顺序保留状态。

| 在核心结果断言上加 `trial` | 操作和预期 |
| --- | --- |
| `baseline` | 合法输入，核对核心结果“早班”和另一项下游结果“东侧”，两项都标明自己的 `feature` |
| `changed` | 改输入，同一对结果分别变为“晚班”“西侧” |
| `rejected` | 制造冲突，核对已生效的“晚班”和下游“西侧”均未被改写。核心断言另加 `"reason":"#conflict"`，并添加独立辅助断言 `{"selector":"#conflict","text":"同一时段已有班车"}`，不计为新功能 |
| `recovered` | 改为合法输入，确认再次生效，逐一核对联动字段。网页回放会检查原 `reason` 控件不再显示旧错误，另存的历史日志可以保留 |

例如改班次同时改变了检票口和站台，拒绝冲突时要核对两者都保持改班后的值。若纠正后班次回到最初的“早班”，两者也应恢复最初的值。若纠正后选了第三个班次，按该班次的规则核实各项预期。

演示区使用少量虚构数据。参考 [Stripe 的环境隔离](https://docs.stripe.com/sandboxes)和 [Xero 用户误进演示区的实际反馈](https://productideas.xero.com/forums/967121-users-setup/suggestions/44960761-organisation-setting-ability-to-hide-delete-the)。在标题区持续显示当前工作区，分别保存记录、附件、临时状态和最近路径。重置仅替换演示存储，不能全局清空。演示屏蔽真实外发和写入正式系统。验收只在隔离的测试副本中进行，“正式”也用虚构数据。

| 在同一业务结果断言上加 `workspace` | 操作和预期 |
| --- | --- |
| `formal` | 在正式区保存可辨识的虚构记录 A，核对保存后的实际字段 |
| `demo` | 切换演示区并修改对应记录，观察 B |
| `reset` | 重置演示，确认回到原始样本 C。A、B、C 三者须能区分 |
| `restored` | 切回正式区，含一次 `reload` 后仍看到 A。重置后到本步之间不得靠输入或导入还原 |

桌面应用按实际平台驱动或人工执行，使用稳定的控件标识代替 CSS 选择器，`reload` 对应关掉再打开。保留实测截图、实际结果与环境记录，不套用静态浏览器回执。`capabilities.check` 只核对计划及结果映射，无法证明操作真的发生、控件语义正确或数据底层完全隔离。最后从交付副本复核。若有真实错误，先修复再给结果。
