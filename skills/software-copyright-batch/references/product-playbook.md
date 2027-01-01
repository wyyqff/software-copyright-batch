# 把行业问题拆成可交付的任务

有大方向时先读前两节，入围后查最能推翻方案的事实，开发时读任务拆分。有软件时围绕真实缺陷进入对应步骤。沿用[选题记录](research-review.md)和[能力规格](capabilities.md)，不另设报告。参考 [BMad 分段工作流](https://docs.bmad-method.org/start/how-bmad-works/)，已经查实的环节直接复用。

## 先从现实里找方向

**先找人已经付出的代价。** 读一份实际交接物、一条最近的返工记录和一款同行的操作手册。借用 [PM Skills 三个视角](https://github.com/phuryn/pm-skills/blob/main/pm-product-discovery/skills/brainstorm-ideas-new/SKILL.md)各提出五条机会。业务上谁在替别人补录或承担差错，界面上谁在反复切换对看，工程上哪次转换或离线操作会丢失劳动成果。合并解决同一问题的做法，补足独立问题。只深入入围项。指定单题时只比较题内解法。

**从证词查到今天能用的版本。** 在手册、Issue、维护者讨论和发布记录中找“每次都得”“导出后还要”“批量不行”“workaround”“manual steps”。沿[用户旅程](https://github.com/phuryn/pm-skills/blob/main/pm-market-research/skills/customer-journey-map/SKILL.md)补查首次设置、隔天再次打开、发生错误和最终交接。按[用户反馈归纳](https://github.com/deanpeters/Product-Manager-Skills/blob/222e27f4101d38146583874a92720593679dd809/skills/voice-of-customer-miner/SKILL.md)分开独立用户的重复行为和同一故障的转发。一条报告只证明有人在该条件下反映过问题。不要编造频率、损失、用户访谈或市场规模。

**主动寻找不用开发的理由。** 按[问题界定](https://github.com/deanpeters/Product-Manager-Skills/blob/main/skills/problem-framing-canvas/SKILL.md)先找不受影响的人，比较版本、角色、设备、输入和完成条件。把最容易推翻猜想的一个差异放回原样本。以下仅示范取舍，不作待开发题库。

| 找到的线索 | 下一步取舍 |
| --- | --- |
| [PowerToys 用户想直接粘贴进表格](https://github.com/microsoft/PowerToys/issues/31100#issuecomment-1906188315)，回复指出已有表格模式 | 先试已有入口，再查 [Excel 图片取数的适用条件](https://support.microsoft.com/en-us/excel/insert-data-from-picture)。目标语言、版式与授权条件都适用就淘汰这个卖点。仅仅找不到入口时，改善现有路径可能更合适 |
| [OBS Hybrid MP4 按时分段故障](https://github.com/obsproject/obs-studio/issues/14051)有[合并修复](https://github.com/obsproject/obs-studio/pull/14052)，[正式版 33.1.0 的实现](https://github.com/obsproject/obs-studio/blob/33.1.0/plugins/obs-outputs/mp4-output.c#L355)已包含相关逻辑 | 能使用该版本的环境先验证升级，取消“补上定时分段”这条机会。另有精确到秒的要求时，需独立证据 |
| [LocalSend 的反馈](https://github.com/localsend/localsend/issues/3741)涉及分享状态丢失。[续传提案](https://github.com/localsend/localsend/pull/3762)说明了适用范围 | 分开比较“会话有效时继续”与“分享端重启、重新授权后继续”。查现行发布版与替代工具能否接续同一文件。未证实前只记假设，不能依据 PR 标题声称缺失或已解决 |
| [旧图尺寸引用错误](https://github.com/FreeCAD/FreeCAD/issues/21540)已有[修复工具](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/TechDraw_DimensionRepair.md) | 转查如何发现数值看似没变而对象已错的旧图。若没有可信对照，不能承诺自动判对。没有可验证的任务就换题 |

把已知事实写进 `sources[].finding`，把当前损失归纳为 `topics[].opportunity`，再写 `reason`。用[研究归纳与反证](https://github.com/deanpeters/Product-Manager-Skills/blob/222e27f4101d38146583874a92720593679dd809/skills/research-synthesis/SKILL.md)保留最有力的反例。不能把星数、已关闭的 Issue 或路线图直接当作用户仍然需要一款新软件的证明。

## 先确定用户为什么会换工具

- **复原现场。** 参照 [gstack 立项判断](https://github.com/garrytan/gstack/blob/463445f9aaa5d4779911790e3e5fbe747966e26b/office-hours/SKILL.md)，假设软件已经做完，找出人仍然不会换用的原因。按 [Intercom 的迁移分析](https://www.intercom.com/blog/four-forces-user-onboarding/)查历史数据能否带走、同事是否还能接收、出错能否退回。首次迁入和日常处理分开记录。一次性任务须计入所有准备，不凭想象的高频使用摊薄成本。
- **重做同行最强的一条路径。** 按 [PM Skills 竞品分析](https://github.com/phuryn/pm-skills/blob/9af7bfd0bc47fdad43c2eaa7a43cd13918e7aaef/pm-market-research/commands/competitive-analysis.md)同时考察直接同类和现有替代法。查清对方版本、批量入口、快捷方式和现成模板。区分行业必需项、值得改进的缺口、与目标角色无关的功能。若对方现有入口已经解决痛点，删掉这条优势。换名和换行业名的同一任务合并后再筛选。
- **把解法与痛点分开。** 借鉴[机会树](https://github.com/phuryn/pm-skills/blob/9af7bfd0bc47fdad43c2eaa7a43cd13918e7aaef/pm-product-discovery/skills/opportunity-solution-tree/SKILL.md)，从一个预期收益倒推障碍，再试不同机制。例如漏发可从拣货前校验、分批时保留未发项、交接时核差三处解决。用 `topics[].reason` 说明哪处最能防错。相同机会的不同解法只作对照，不能占用多个选题名额。

**对照接手人。** 按 [PM Skills 价值主张](https://github.com/phuryn/pm-skills/blob/main/pm-product-strategy/skills/value-proposition/SKILL.md)和 [GOV.UK 完整任务原则](https://www.gov.uk/service-manual/service-standard/point-2-solve-a-whole-problem)，让同一笔样本走到下一位使用者。举例，原流程 6 步能发出可回填的交接表，新方案 3 步导出，却需要对方花 2 步修列名、1 步重建编号，收益为零。先试沿用对方模板和稳定编号，仍需返工才考虑换题。实际计算写进 `trials[题名].evidence`，下游损失纳入 `before/after`，不得一边计全程、一边只计本软件里的操作。

**分清一次性迁移与重复任务。** 举例，改用新模板要先映射 8 个字段，此后每单从 6 步减为 4 步。处理 4 单才抵平，处理第 5 单才开始净省步骤。若这批工作只有 2 单，旧方法共花 12 步，新方法要花 16 步。先试沿用现有列名，消除映射再比较。不要推测下月还会有订单。以上只是算例，实际批次的设置和处理放在同一个任务边界，立项和成品都依据它计步。

## 用成熟做法产生产品差异

按 [Anthropic 产品构思](https://github.com/anthropics/knowledge-work-plugins/blob/main/product-management/skills/product-brainstorming/SKILL.md)、[IDEO 类比法](https://www.designkit.org/methods/analogous-inspiration.html)和 [Shape Up 的边界取舍](https://basecamp.com/shapeup/3.5-chapter-14)，在最费事的一个决定上比较三种路子。

| 路子 | 怎样想 | 如何选择 |
| --- | --- | --- |
| 沿用成熟方案 | 找人们已经会用的最短流程，优先试自带功能、现成模板或许可合适的组件 | 若现成办法已满足，继续找真实缺口。已指定项目则直接沿用能解决问题的部分 |
| 删去一次人工转交 | 从接收人的终稿倒推。去掉一次重复输入、格式转换、上下文切换或事后核对 | 保留必要复核、可追溯性和撤销能力。减少的工作没有转嫁给下一人再采用 |
| 借另一行业的操作 | 抽取任务关系。批改可借版本差异比较，资源冲突可借排期轨道，现场断网可借离线队列 | 只迁移解决问题的机制。用相同输入对比，若更难解释或更易误用就退回熟悉的方案 |

例如批量调整一张清单，现成工具已能预览新值，再补一个预览页没有意义。若公开证据显示接收人还要逐行找差异，可让清单直接标出会变的行、受影响的下游项和需要人判断的冲突，确认后只交变更结果。这个例子拿来思考，不能据此声称市场已有该需求。

在 `switch_if` 留下具体的放弃条件。比如“同行最短路径只需三步，且无需事后修表，就不做这一方案”。在 `tradeoff` 写本方案丢掉的能力、迁入成本或额外风险。两者分开。优先保留能直接减少实际返工、又不损害可恢复性的路径。

## 让最危险的假设先接受检验

按[假设排序](https://github.com/phuryn/pm-skills/blob/9af7bfd0bc47fdad43c2eaa7a43cd13918e7aaef/pm-product-discovery/skills/prioritize-assumptions/SKILL.md)优先验证“判断一旦错，产品就没有价值”的未知项。选一笔足以推翻它的样本，固定起点、完成条件和最低改善量。按[原型选择](https://github.com/mattpocock/skills/blob/558baad362af1352fb24c7998d758ba15ed8d581/skills/engineering/prototype/SKILL.md)，规则问题先用状态表或手算，操作问题先用同题线框试走。无需预先开发三款软件。

| 观察 | 取舍与记录 |
| --- | --- |
| 省下的操作被设置、补录或下游返工抵消 | 把遗漏的步骤计回 `trials`，在 `tradeoff` 说明代价。改善消失就重选 |
| 关键数据拿不到，或只能从营销文案猜当前步骤 | 继续找操作原文和可验证样例。确有阻碍时记录 `exclude`，不要虚构对照数值 |
| 有优势且基本功能未退步 | 在 `evidence` 记下实际路径和证据类型。先实现最能推翻判断的一条完整流程，最终以 `review.advantage` 复查 |

运行 `shortlist --explain` 看是哪项评分决定名次，哪些试走刚好达标。先查容易漏算的准备、交接和错误修复。只追查能反转选择的因素。开放题可顺位换题，指定题保留范围，先换解法。纸面走查与成品实测分开报告。

## 怎样拆出约 40 项真正有用的能力

借鉴[用户故事地图](https://github.com/deanpeters/Product-Manager-Skills/blob/main/skills/user-story-mapping/SKILL.md)和[按业务规则拆分](https://github.com/deanpeters/Product-Manager-Skills/blob/main/skills/user-story-splitting/SKILL.md)。先沿时间顺序画出操作者从拿到原件到交接结果的路径，再向每一步追问“谁有权改变什么，什么情况下要走另一条路”。先贯通一条能被接收人使用的路径，再补齐独立的决定。技术试通只能说明路径可行。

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

`R21` 提醒核实编号系列，`R24` 提醒核实不同入口与换算单位。网页 `R22` 对同一画面的静态同值结果成组提示。保留能独立反驳的任务，例如一条变更只影响续发单，另一条影响可分配量。若只能证明显示了多个值，合并后到同行的异常处理、部分完成和后续交接中找遗漏，避免继续拆字段。

交付前按 [OpenSpec 的变更范围](https://github.com/Fission-AI/OpenSpec/blob/44db134422e9a8e730e00a5c789a6b7d23a57027/schemas/spec-driven/schema.yaml)区分新增、修改、移除及应保留的行为。按 [Spec Kit 的实现复查](https://github.com/github/spec-kit/blob/571736d35db0f0611f2faf90bc0703f2eb632670/templates/commands/converge.md)逐项反查现有结果、源码、画面和手册。缺失、只做一半、与约定冲突就修复并复测。发现额外行为先查范围和副作用。没有缺口时结束，避免重写已通过的材料。
