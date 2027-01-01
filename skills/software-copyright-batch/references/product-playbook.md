# 把行业问题拆成可交付的任务

新方向在 `shortlist` 前看第一节，入围后用第二节，`design` 和实测时看后两节。已有软件只核这次要改的行为。沿用[选题记录](research-review.md)和[能力规格](capabilities.md)，不另建表格、工单或材料。参考 [BMad 的分段工作流](https://docs.bmad-method.org/start/how-bmad-works/)，已经有可信结论的环节直接复用。

## 先从现实里找方向

**开放方向只做一轮发散。** 借用 [PM Skills 三个视角](https://github.com/phuryn/pm-skills/blob/main/pm-product-discovery/skills/brainstorm-ideas-new/SKILL.md)。先看一份真实交接物、一种反复出现的返工和一款同行的完整操作。产品视角从有损失的决定找题，设计视角从反复切换和比对找题，工程视角从格式、设备、批处理或离线限制找题。每个视角先出五条简短机会，合并同一业务的不同叫法，缺的用其他证据补齐。只有入围项才值得深入。单一指定题目跳过发散，在题内比较解法。

**先查现在是否还能复现。** 对照官方手册与最新版本，在公开讨论里找“每次都得”“导出后还要”“单独可以，批量不行”“workaround”“manual steps”等原句线索。顺着问题找到维护者回复、修复提交、发布版和用户实际使用条件。复现已消失、现成功能已解决或同一条消息多处转载时不计新机会。借鉴 [PM Skills 的用户旅程图](https://github.com/phuryn/pm-skills/blob/main/pm-market-research/skills/customer-journey-map/SKILL.md)，优先追查首次使用、隔天接续、异常后恢复和最后交接。不要把抱怨数量当市场规模。

**辨认真正的机会。** 按 [Jobs to Be Done](https://github.com/deanpeters/Product-Manager-Skills/blob/main/skills/jobs-to-be-done/SKILL.md)寻找人已付出的代价。看到“退回旧版、手动搬数据、两边重新录入”时，问是哪项已经做完的工作要重做，哪个关系断掉。下面是取舍方法，不能直接当作新题库。

- [Actual Budget 合并诉求](https://github.com/actualbudget/actual/issues/669)已有[合并功能](https://github.com/actualbudget/actual/pull/4739)，[转账关系问题](https://github.com/actualbudget/actual/issues/5000)后续也有[修复](https://github.com/actualbudget/actual/pull/7600)。同版本同条件下能直接处理就淘汰这个卖点。
- [Immich 外部库迁移反馈](https://github.com/immich-app/immich/issues/5629)与[官方说明](https://docs.immich.app/features/libraries/)提示，移动外部库内的文件后重新扫描可能丢失相册归属和说明。[底层改动](https://github.com/immich-app/immich/pull/26573)仍须对照当前操作验证。更值得查的是谁需要提前看到将损失哪些人工整理成果、哪些冲突需自行决定。未验证时仍属假设。
- [FreeCAD 旧图反馈](https://github.com/FreeCAD/FreeCAD/issues/21540)提到尺寸丢失或引用错误。已有[拓扑命名改进](https://www.freecad.org/news/freecad-version-1-0-released/)和[尺寸引用修复工具](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/TechDraw_DimensionRepair.md)。沿着修复再往前问，谁来发现几百页里哪些需要修？有没有旧版签发图能辨认数值还在、引用对象却变了的情况？没有可信基准就不能承诺自动判对。

**把调查停在可以做决定的地方。** 先看现成办法能否解决，能就沿用。仍有损失时，按变更前、变更时、变更后分别看能否提前指出受影响的内容、保留人的判断、只对冲突项返工。选成本最小且能改变结果的一步。已有事实记在 `finding`，剩下的假设与放弃条件写回 `reason`，不用再做一份报告。

## 先确定用户为什么会换工具

- **复原现场。** 从同行手册、公开问题及解决记录里找一件重复发生或出错代价高的事。谁在什么情况下重新操作、手抄、返工，谁受影响？把可定位的事实写进 `sources[].finding`。参考 [gstack 立项判断](https://github.com/garrytan/gstack/blob/463445f9aaa5d4779911790e3e5fbe747966e26b/office-hours/SKILL.md)，假设软件已经做完，再找一个仍会让它没人用的原因。没有证据的频率、费用、访谈不填。
- **重做同行最强的一条路径。** 按 [PM Skills 竞品分析](https://github.com/phuryn/pm-skills/blob/9af7bfd0bc47fdad43c2eaa7a43cd13918e7aaef/pm-market-research/commands/competitive-analysis.md)同时考察直接同类和现有替代法。查清对方版本、批量入口、快捷方式和现成模板。区分行业必需项、值得改进的缺口、与目标角色无关的功能。若对方现有入口已经解决痛点，删掉这条优势。换名和换行业名的同一任务合并后再筛选。
- **把解法与痛点分开。** 借鉴[机会树](https://github.com/phuryn/pm-skills/blob/9af7bfd0bc47fdad43c2eaa7a43cd13918e7aaef/pm-product-discovery/skills/opportunity-solution-tree/SKILL.md)，从一个预期收益倒推障碍，再试不同机制。例如漏发可从拣货前校验、分批时保留未发项、交接时核差三处解决。用 `topics[].reason` 说明哪处最能防错。相同机会的不同解法只作对照，不能占用多个选题名额。

## 用成熟做法产生产品差异

按 [Anthropic 产品构思](https://github.com/anthropics/knowledge-work-plugins/blob/main/product-management/skills/product-brainstorming/SKILL.md)、[IDEO 类比法](https://www.designkit.org/methods/analogous-inspiration.html)和 [Shape Up 的边界取舍](https://basecamp.com/shapeup/3.5-chapter-14)，在最费事的一个决定上比较三种路子。

| 路子 | 怎样想 | 如何选择 |
| --- | --- | --- |
| 沿用成熟方案 | 找人们已经会用的最短流程，优先试自带功能、现成模板或许可合适的组件 | 若现成办法已满足，继续找真实缺口。已指定项目则直接沿用能解决问题的部分 |
| 删去一次人工转交 | 从接收人的终稿倒推。去掉一次重复输入、格式转换、上下文切换或事后核对 | 保留必要复核、可追溯性和撤销能力。减少的工作没有转嫁给下一人再采用 |
| 借另一行业的操作 | 抽取任务关系。批改可借版本差异比较，资源冲突可借排期轨道，现场断网可借离线队列 | 只迁移解决问题的机制。用相同输入对比，若更难解释或更易误用就退回熟悉的方案 |

例如批量调整一张清单，现成工具已能预览新值，再补一个预览页没有意义。若公开证据显示接收人还要逐行找差异，可让清单直接标出会变的行、受影响的下游项和需要人判断的冲突，确认后只交变更结果。这个例子拿来思考，不能据此声称市场已有该需求。

每次选题在原有 `topics.reason` 或 `spec.difference` 留一句可反驳的判断。说明哪类用户以前在哪一步要做什么，现在能省掉什么或避免什么错误，什么观察会推翻它。只保留胜出方案，不写新的调研报告。

## 让最危险的假设先接受检验

按[假设排序](https://github.com/phuryn/pm-skills/blob/9af7bfd0bc47fdad43c2eaa7a43cd13918e7aaef/pm-product-discovery/skills/prioritize-assumptions/SKILL.md)优先验证“判断一旦错，产品就没有价值”的未知项。选一笔足以推翻它的样本，固定起点、完成条件和最低改善量。按[原型选择](https://github.com/mattpocock/skills/blob/558baad362af1352fb24c7998d758ba15ed8d581/skills/engineering/prototype/SKILL.md)，规则问题先用状态表或手算，操作问题先用同题线框试走。无需预先开发三款软件。

| 观察 | 取舍与记录 |
| --- | --- |
| 省下的操作被设置、补录或下游返工抵消 | 把遗漏的步骤计回 `trials`，在 `tradeoff` 说明代价。改善消失就重选 |
| 关键数据拿不到，或只能从营销文案猜当前步骤 | 继续找操作原文和可验证样例。确有阻碍时记录 `exclude`，不要虚构对照数值 |
| 有优势且基本功能未退步 | 在 `evidence` 记下实际路径和证据类型。先实现最能推翻判断的一条完整流程，最终以 `review.advantage` 复查 |

开放选题验证下一项，唯一指定题目保留范围，先找替代实现。纸面走查与成品实测分开报告。

## 怎样拆出约 40 项真正有用的能力

1. [统一术语](https://github.com/mattpocock/skills/blob/558baad362af1352fb24c7998d758ba15ed8d581/skills/engineering/domain-modeling/SKILL.md)。按真实单据区分“计划出库”“已出库”“可分配”，明确单位、起算点和状态转换。把关键关系写进 `spec.data`，范围和舍弃原因写进 `capabilities.scope`。界面、代码和手册用词一致。
2. [按角色和任务拆分](https://github.com/phuryn/pm-skills/blob/9af7bfd0bc47fdad43c2eaa7a43cd13918e7aaef/pm-execution/skills/user-stories/SKILL.md)。从收到输入到下游使用结果，逐段找需要独立决策的动作。再看部分完成、发生变更、冲突、撤回、重开时谁还需要什么。把至少三条完整流程放入 `benchmarks`。每条选择一个 `core`，在 `outcomes` 写各项可见预期。功能少就回访缺失的行业步骤。调整目标数量要有业务理由。
3. [按能单独演示的路径开发](https://github.com/mattpocock/skills/blob/558baad362af1352fb24c7998d758ba15ed8d581/skills/engineering/to-tickets/SKILL.md)。每项都能说明“改变哪一条规则或输入，哪个用户会看到什么差异”。同一判断的列、按钮、快捷键和不同单位合并。一次操作触发多个规则时，只有能分别构造失败并影响不同任务的结果才分计。数据表、接口和界面等开发层次不计功能。
4. **沿使用者读回。** 授权分工时给每条关键流程指定一位执行者，负责从输入追到最后一个实际使用结果的页面或文件。参见 [Matt Pocock 的任务衔接反馈](https://github.com/mattpocock/skills/issues/310)和[验收遗漏实例](https://github.com/mattpocock/skills/issues/924)。实例中写入有记录、接口能响应，读出页面仍为空。各环节分别通过后，再把同一笔数据贯穿一次。

## 用一笔数据分清独立功能与重复读数

[ERPNext 分批交货](https://docs.frappe.io/erpnext/delivery-note)展示了如何处理未发部分。[退回后遗漏可处理条目的报告](https://github.com/frappe/erpnext/issues/59730)和[对应修复](https://github.com/frappe/erpnext/pull/59947)提醒我们核对下一张单据能否读到应处理的行，以及处理完会不会重复出现。下面仅用虚构的发货草稿说明测试方法。

订单 5 件，可用 8 件，暂未实际出库。草稿中计划发出 3 件，续发单应列 2 件，计划后可分配 5 件。按[场景设计](https://github.com/phuryn/pm-skills/blob/9af7bfd0bc47fdad43c2eaa7a43cd13918e7aaef/pm-execution/commands/test-scenarios.md)复用这张草稿。

| 改动 | 续发单 | 可分配 | 还要看什么 |
| --- | --- | --- | --- |
| 计划改为 4 件 | 1 件 | 4 件 | 重新打开续发入口，仍能找到这行 |
| 试填 6 件，超过订单量 | 1 件 | 4 件 | 指明超量，保留上次有效计划 |
| 纠正为 2 件 | 3 件 | 6 件 | 旧错误消失，后续操作可用 |

若两列都只是发货摘要，合为一项。若要分计，固定计划 2 件，把订单改为 6 件，核实续发单改成 4 件而可分配仍为 6 件。再让另一张订单尝试占用 7 件，确认超量被拦截。这样分别验到了续发任务生成和跨单占用限制。

网页复核项 `R22` 只看场景中写下的断言。若同一画面有三项或更多业务结果相同，超过本画面业务结果的一半、多于有效操作数，且在该流程里没见它们各自变化，每条流程合并提示一次。主结果和下游结果碰巧同值很常见，两项不会触发。优先改一处输入，核对哪些结果该变、哪些应保持。真实同值可以保留并说明依据，不能靠改名、换截图或修改预期消除提示。

交付前按 [OpenSpec 的变更范围](https://github.com/Fission-AI/OpenSpec/blob/44db134422e9a8e730e00a5c789a6b7d23a57027/schemas/spec-driven/schema.yaml)区分新增、修改、移除及应保留的行为。按 [Spec Kit 的实现复查](https://github.com/github/spec-kit/blob/571736d35db0f0611f2faf90bc0703f2eb632670/templates/commands/converge.md)逐项反查现有结果、源码、画面和手册。缺失、只做一半、与约定冲突就修复并复测。发现额外行为先查范围和副作用。没有缺口时结束，避免重写已通过的材料。
