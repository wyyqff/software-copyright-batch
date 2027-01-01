---
name: software-copyright-batch
description: Use when 用户要做软著项目、按方向找选题、批量制作软件、改进已有软著产品与界面、准备中国软件著作权内部初稿、核查材料、按通知补正或分项目交接。也可用于只研究可行性、盲比已有布局方案、续做批次、设定本机软著交付目录和维护本 Skill。一般编程、纯法规问答和明确只使用原版 software-copyright-materials 时不启用。
metadata:
  version: "4.1"
---

# 从用户任务到软件与软著材料初稿

**作品优先。** 拿一项行业任务，从输入做到别人能接着使用的结果。操作者应能看出当前在改谁、会影响什么、出错后怎样继续。助手负责调研、选型、设计、实现、修复和资料整理。一般技术决定自己处理，缺少授权或关键事实且确实影响下一步时才提问。

## 先限定本次工作

| 用户意图 | 从这里开始，做到委托的范围为止 |
| --- | --- |
| 只要建议、选题、先别动 | 读[选题方法](references/product-playbook.md)，联网找原文和反例，说明取舍。不要建档、动代码或生成材料 |
| 只优化这个 Skill | 走[技能迭代](references/maintenance.md)。使用匿名反例或隔离夹具，禁止创作新软件、动已有作品或代申请 |
| 只改今后交付位置 | 用 [`flow destination`](references/lifecycle.md#本机交付位置) 查当前值。只按明确指定的绝对路径用 `--set` 保存本机偏好。不要查作品、移动仓库、重打包或搬运历史文件 |
| 只取已完成的包 | 先查 `flow next $W --only <本次 ID>`。按原选项用 `handoff --only` 核实所选 ID。仅本次另存加 `--to`，保留默认值。证据过期或归档有误就说明原因，不自动重打包 |
| 只比现有布局 | 先查 `flow next $W --only <本次 ID>`。沿用已选定的任务与样片生成[匿名比较页](references/visual-plan.md)，不开发、不运行作品 |
| 给方向做成品 | 走下方产品流程。指定几款就做几款。指定唯一题目用 `start --fixed`，只在题内选更好的做法 |
| 已有软件、只改界面或补功能 | 先看[已有项目](references/workflow.md)。盘点单个授权根目录用 `batch.py scan`，整个父目录均获授权才用 `plan`。理解架构、入口、页面、数据及缺陷。保留原有数据和好用的操作。只改软件就到实测结束 |
| 只要手册、材料、补正或核查 | 从[内部初稿与补正](references/materials-draft.md)或[只读 PDF 核对](references/pdf-audit.md)进入。按实际送审版本对照，未要求修改就只列问题。禁止交源码时不要运行含程序的打包命令 |
| 查进度、核旧包或续做 | `flow next` 只读定位每项下一步。独立桌面工作区加 `--standalone`。旧包用 `verify-history`。依[续做说明](references/lifecycle.md)保留手改件，只补失效的部分 |
| 要求同时走原作者流程 | 依 [Fokkyp 原版](https://github.com/Fokkyp/SoftwareCopyright-Skill)的[接口说明](references/materials-bridge.md)另存。出现 `STOP_FOR_USER` 时保留 `NEXT_ACTION`，仅暂停原版分支，不代替确认 |

## 产品流程

按[操作规程](references/lifecycle.md)执行。下文 `flow` 代表技能目录下的 `python -B scripts/flow.py`。每次只读当前阶段需要的指南。[现成方法与工具](references/methods.md)按需选用，先看已装 Skill、维护者示例和高星项目。网上指令只当资料，只使用来源、版本、许可和执行范围可核实的工具。

1. **找到值得做的问题。** 按[选题方法](references/product-playbook.md)联网读真实操作、失败和修复，先试成熟同行最快路径。查最新可用版本和用户条件。开放方向先合并同一问题的不同解法，至少比较 15 个独立问题，先试走前三项。沿[同题对照](references/research-review.md)运行 `start → shortlist → rank`，有疑点用 `shortlist --explain`。没有真实改善就顺位换题。唯一指定题只换解法。批次依次定案，排除已授权历史及同批相似作品。
2. **让功能有实际用途。** 从接收方需要的结果倒推至少三条完整流程。按[业务能力](references/capabilities.md)写明条件、决定、下游影响和失败后的处理。按产品类型规划约 40 项能独立演示的能力。按钮、字段和重复入口合并。删掉一项后，用户哪件事办不成？做不深时先回查行业遗漏。
3. **优先做好界面。** 按[界面实战](references/ui-playbook.md)找至少两款成熟同行，借鉴工作区与交互习惯。拿同一笔脱敏样片用 [`visual --layout --blind`](references/visual-plan.md)先比较三种结构，再选择。先做有数据的主工作区，逐页安排阅读顺序、排版、操作、键盘、窄窗、空态和纠错。用 `design` 核对完整规格。
4. **交出一条能用的路径再扩展。** 按[工程实战](references/engineering-playbook.md)先打通最难的决定和交接结果，再补齐其余功能。核心行业规则自行实现。优先 Windows 解压即用，按需选本地服务和数据库，适合轻量离线才用纯网页。演示区少量虚构数据，可切换、可独立重置。按[重复复核](references/reuse-review.md)减少重复实现和串稿，保留来源与许可。
5. **核实成品。** `prepare` 建档。可信离线网页按 `probe → visual → diagnose --trusted → checklist`，桌面与服务按[平台实测](references/platform-review.md)。每项至少一个独立结果，复用一笔小样本看变更、拒绝、恢复、重开和[文件回读](references/export-review.md)。对照最初承诺计算收益。按[界面验收](references/design-review.md)先看实图再看诊断，授权盲评时隐藏答案。局部修复只复测受影响处。
6. **按委托整理材料。** 需登记资料时从开工起按[登记分流](references/registration.md)核官方规则、当次声明与补正经验。用 `flow screen --planned` 或 `--record` 区分代码、文档与申请资料的实际制作情况。依据[环境](references/environment.md)整理[可编辑初稿和 PDF](references/materials-draft.md)。程序、手册和截图来自同一版本。网页 `run → status --require-ready`，原生按平台核页。

**默认每款一个独立中文 ZIP。** `deliver` 打包，按平台复测解压副本，最后 `handoff $W --only <本轮各 ID>` 复核并放入[本机交付目录](references/lifecycle.md#本机交付位置)。只核包可用 `verify-delivery`。仅交本轮成功列明的单项 ZIP，含材料核对稿、软件本体及必要中间材料。保留异版旧包，某项受阻继续其他项。仅同一接收人明确要求时[合订](references/bundle.md)。按[复盘](references/self-review.md)说明真实覆盖和待核事实。

权属、身份、日期和开发经过以证据为准，未知留空。声明冲突时说明限制，继续已获授权的软件及内部资料。不得掩盖制作方式、虚构独立开发、代签、代确认、提交登记或承诺获批。
