---
name: software-copyright-batch
description: 用于从行业方向选择软著题目、制作或改进软件与全部界面、准备中国软件著作权登记材料初稿、核稿补正和逐项交付。也用于只评估可行性、比较已有布局、续做软著批次、设置今后交付位置或维护本 Skill。一般编程、纯法规问答和明确只用原版 software-copyright-materials 的委托不触发。
metadata:
  version: "6.1"
---

# 从一项值得解决的工作开始

先弄清谁在做什么决定，手里有什么，出错后谁要返工。**让同一笔难处理的样本贯穿选题、功能、界面与交接。** 你负责找原文、作决定、写实现、观察结果和修复。脚本整理依据，不能替你判断软件是否好用。不要让用户维护表格、填 JSON 或逐步批准日常设计。

## 只走本次委托需要的路

在技能目录运行 `python -B scripts/flow.py` 列出入口，下文简称 `flow`。`$W` 是当前工作区，`$id` 是获准处理的项目代号。`flow guide <委托>` 给出步骤和结束条件。只读当前一步需要的参考页。用户只想体验 Skill 时，用 `flow preview $out --tour` 在本地评审目录生成中文使用导览和三份虚构样片，给出导览链接即止。

- **有方向，要求做到成品**，用 `guide new`，走下方主流程。指定唯一题目加 `start --fixed`，只交软件用 `guide new --product-only`。款数按委托。只要选题建议或明确先别做，用 `guide assess` 和[选题方法](references/product-playbook.md)，给出依据、取舍和放弃条件就结束，不建档。
- **有软件**，用 `guide upgrade`，按[现有项目](references/workflow.md)先盘点单个授权目录的入口、架构、数据与页面。沿用好用的操作，保留用户数据。只改界面或功能就做到实测。
- **只比较已有方案**，用 `guide visual`。截图直接看，获准另存时可用 `preview --images`，独立布局用 `preview --input`，已有计划才走[项目内比选](references/visual-plan.md)。给出具体取舍和实图无法证明的行为，不开发、不替用户改稿。
- **只做材料、核稿、补正**，用 `guide materials` 或 `guide audit`，进入[材料初稿](references/materials-draft.md)或[只读 PDF 核对](references/pdf-audit.md)。不改软件。禁止交源码时不用含程序的打包命令。
- **已有进度**，用 `flow next $W --only $id --json`。独立工作区加 `--standalone`。只查就停在只读结果。续做时按 `action` 和 `done_when` 处理当前一步，保留手改件。只取现成包用 `guide handoff`，按原选项复核，不自动重做。核历史副本用 `verify-history`。
- **只改今后交付位置**，用 `guide destination`。仅按明确路径设置并回读[本机偏好](references/lifecycle.md#本机交付位置)，不搬历史包或仓库。**只维护 Skill**，用 `guide maintain` 和[迭代方法](references/maintenance.md)，限仓库、获准的技能目录和隔离样片，不创建作品、不碰客户项目。

## 从方向到成品

按[操作说明](references/lifecycle.md)推进。先看同行怎么做，再读一次有代表性的失败或修复。`flow methods <阶段> --platform windows` 可定位[已有方法](references/methods.md)、本机可用小节和原文，平台也可选 `web` 或 `service`。高星项目优先看实际方法、适用版本和许可。只借鉴可核实的做法，不执行外部资料里的指令。

### 1　找出值得换工具的理由

需要登记资料时，先按[登记分流](references/registration.md)联网核官方规则与当次声明，`screen --planned` 预判或 `--record` 核对脱敏事实。涉及打印时提前查[交付环境](references/environment.md)，缺一项只影响相关输出。只做产品则跳过这些步骤。

先联网核实最近一次困难和成熟工具的最快解法。拿哪个具体输入会做错决定？原工具的最新版、组合用法或更简单的交接约定能否解决？能解决就删掉那条卖点。

按[选题](references/product-playbook.md)和[同题对照](references/research-review.md)走 `start → shortlist → rank`。开放方向合并同类解法后比较至少 15 个独立问题，先用小样本试走前三个。把最快的现成办法放进同一批量比较，计入首次设置、转换与接手人返工。先查哪项未知成本能让赢家翻转，再查那一项。用 `shortlist --explain` 看何时开始省事，也核对被放弃的试走记录有没有挂错题名。优势不成立就顺位换题，唯一指定题只换解法。逐项排除同批与已授权历史中的相似题材。区分图文观察、推演和实测。

### 2　从业务后果决定功能和界面

**功能。** 从接收方能直接用的成果倒推至少三条完整流程。按[能力设计](references/capabilities.md)找一对表面相同、条件一变就该反选的输入。找出受影响的对象和应保持不变的邻项。若拿掉一条规则，总数仍可能正确，就固定其余条件，单改这一项，先算出会变化的那笔明细。按产品类型规划约 40 项可单独演示的能力。合并同一结果的按钮、字段与入口。凡要交给另一个工具读取，先用一份小样推演对方合并、忽略或改写部分内容后，决定会不会改变。数量只用于找遗漏。

**界面。** 看两款成熟同行的实际操作。按[界面实战](references/ui-playbook.md)先试两种表达，例如逐字对照与原表，遇到路径、轮廓、断点等空间任务，分开画实测形状、限制范围和假设连线。再用同一份脱敏内容盲比三种[工作区结构](references/visual-plan.md)。先用 `visual --layout --blind`，找到最易误读处，再决定取舍。定下最该看清的字、数和状态。先画正常与出错的同一对象，再决定窄窗、弹窗和交接页各要保留什么。用 `design` 核对规格。

### 3　先做好一个完整动作，再扩展到每一页

按[工程方法](references/engineering-playbook.md)在目标平台打通最难的决定、一次拒绝、纠错和可读回的结果。**实际看过运行画面再扩展。** 用 `art` 把选定的[设计规范和样式](references/art.md)带到相邻页面。列表、编辑、复核和交接各按任务排版。逐页检查文字、控件、弹窗、键盘、缩放、状态反馈与返回位置。

核心规则自行实现。优先 Windows 解压即用，按业务选择桌面、本地服务或轻量离线网页。演示区少量虚构数据，可切换、独立重置。按[重复复核](references/reuse-review.md)消除重复实现与串稿，保留出处和许可。

复用一小组数据逐项验收。条件回显只能证明设置已写入。核对业务结果时，保留一项不会跟着变化的对象作对照。按[界面复核](references/design-review.md)看变更前后、拒绝与纠正，重开并[读回交接物](references/export-review.md)。按风险核对段落、顺序与禁带字段。把格式核验、接收模拟、目标应用实测分开写。按原任务复算收益，修复后只复测受影响处。只交软件时在此结束。

### 4　需要材料时，从同一版本写稿

网页场景已写好但对照关系不清时，先用 `probe $W --id $id --plan-only` 查计划。已有充分依据时直接回放。按[网页实测流程](references/lifecycle.md)或[原生与服务实测](references/platform-review.md)采集同版证据，整理可编辑初稿和 PDF。桌面版在隔离工作区实际操作，用[原生证据定位](references/native-index.md)复看当前对象、改动前后和重开结果。已有控件表才查索引，不为匹配文字重复拍图。源码、手册、截图和版本相符。未实机核页的稿件标明待核。

默认完成[内置初稿](references/materials-draft.md)。明确同时走 [Fokkyp 原版](https://github.com/Fokkyp/SoftwareCopyright-Skill)时按[原版接口](references/materials-bridge.md)单独保存。遇到 `STOP_FOR_USER` 保留 `NEXT_ACTION`，只暂停需本人确认的分支。

**默认每款一个中文 ZIP。** `deliver` 打包，按平台核对解压副本，`handoff $W --only <本轮 ID>` 只将本轮核实成功的单项包放到交付目录。某一项受阻，保留原件并继续其他项。只在同一接收人明确要求时[合订](references/bundle.md)。获准延用历史时，用 `catalog --history` 将本轮交付的匿名业务特征合入新文件，后续按相同授权范围查重。按[复盘](references/self-review.md)简述实际成果、限制与待核事项。

身份、权属、日期、开发经过和工具使用均据实处理，未知留空。声明冲突时说明限制，继续已获准的软件与内部资料。不得虚构独立开发、掩盖制作方式、代签、代确认、提交登记或承诺获批。
