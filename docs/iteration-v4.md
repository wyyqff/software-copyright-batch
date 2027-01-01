# 从选题、业务深度和界面改进批量制作

2027-01-01 · V4.0　[使用入口](../README.md) · [28 个参考项目与失败案例](sources-v4.md) · [V3 的三件样本](iteration-v3.md)

## 本轮最重要的取舍

**一款产品要先回答“用户为什么换工具”。** 上一轮已能把网页、截图、文档与压缩包串起来。完整的材料很难弥补选题相似、业务太浅、界面雷同。V4 把决定时间放在立项前、第一条业务路径和主界面上。这一轮只升级 Skill，沿用匿名反例和隔离输入，没有制作新的软著作品。

| 容易出现的问题 | 现在怎样处理 | 用到的入口 |
| --- | --- | --- |
| 先定名字，再拼常见管理功能 | 对照行业操作、用户失败、维护者修复和最新版。开放方向先广选，再用相同样本试走前三名。用户指定题目则只在题内选方法 | [选题](../skills/software-copyright-batch/references/research-review.md) |
| 高分选题仍不如现成工具 | 先固定对象、规则、结果和对照条件。实测重新核算承诺，没有实质改善就换解法或顺位换题 | [产品方法](../skills/software-copyright-batch/references/product-playbook.md) |
| 换行业名又做一遍 | 在同一授权范围内带入匿名历史。先判断任务是否同类，再用脚本筛近似表达。只保留业务对象、规则与输出 | [导出与复用](../skills/software-copyright-batch/references/lifecycle.md) |
| 拆按钮凑数量 | 以约 40 项独立用户结果规划产品。最少三条完整流程，反向追到每个结果的动作、业务规则和可观察变化 | [能力规格](../skills/software-copyright-batch/references/capabilities.md) |
| 所有页面一套卡片 | 看两款成熟同行。比较三种结构的选择、联动、出错与恢复，用离线对照页隐藏预设偏好。只实现胜出的方案 | [布局比选](../skills/software-copyright-batch/references/visual-plan.md) |
| 首屏漂亮，内页和弹窗失控 | 逐页看实图，在总览与单页之间切换。对比两种真实窗宽，核对窄窗、焦点、遮挡、空态和失败后的数据 | [界面实战](../skills/software-copyright-batch/references/ui-playbook.md) |
| 一开始就重写基础工具 | 先查已装 Skill、现有依赖、平台示例和许可。遇到格式兼容、桌面控件等成熟问题时，优先接入已维护方案 | [工具选择](../skills/software-copyright-batch/references/methods.md) |
| 修一处又改坏另一处 | 用一份样本覆盖变化、拒绝、恢复和重开，查接收人实际读到的内容。复用可保留的证据，只重做失效步骤 | [工程实战](../skills/software-copyright-batch/references/engineering-playbook.md) |
| 代码、手册和旧作品串稿 | 提示重复段、近似输出和布局复用，按业务含义复核。将同一规则收拢到一处，保留来源与许可 | [重复复核](../skills/software-copyright-batch/references/reuse-review.md) |
| 截图存在但内容或版次错了 | 对照实际程序、源码和手册章节，回看印刷 PDF 中真正显示的图。补正逐条保留原稿和回应 | [材料初稿](../skills/software-copyright-batch/references/materials-draft.md) |
| 运行时只能选纯网页 | 区分可信离线网页、Windows 应用和本地服务。保留本机实际操作证据，桌面程序须复测解压副本 | [平台实测](../skills/software-copyright-batch/references/platform-review.md) |
| 一款卡住全批重来 | `flow next` 只读定位每款缺口。`deliver` 和 `verify-delivery` 逐项生成并核对本次可转交的副本。默认一款一个包 | [操作规程](../skills/software-copyright-batch/references/lifecycle.md) |

### 同一笔输入可以说明多少事

以一条包含 20 件物品的虚构记录为例，每箱 2 件。预留 6 箱后保存并导出，改成 9 箱后应只剩 2 件。录入 11 箱时应被拒绝，原记录和剩余量保持不变。再改为 10 箱，重新打开应显示可用量为 0。最后恢复之前导出的副本，剩余量应回到 8 件。整套过程同时暴露单位错误、编辑追加、超量覆盖、零值丢失和恢复不完整。各项判断看不同结果，无需灌入大批数据。

### 能自动核实什么

脚本能找出规格缺口、失效的对照、重复结果、缺图、版本变化和过期副本等问题。任务是否真的不同、行业需求是否成立、页面是否容易使用仍要看真实场景。近似检索会漏掉同义改写，也可能误报合理复用。仅凭工具生成的列表无法证明独创性。

## 如何理解本轮结果

- 开发期间使用[同一组定向反例](../evals/recheck.py)对照 V3.0 和 V4.0 候选版。选题组 14 项，V3 通过 4 项，候选版通过 14 项，其中 4 项是两版均能通过的正常对照。上一轮保留的 16 项两版均通过。两组均无跳过和执行错误。这是针对已知缺陷的规则对照。
- [十道选择题](../evals/product-prompts.md)在无 Skill 与新版条件下各做五轮，都答对了 50 项。题目没有区分能力，因此没有据此声称产品质量或判断能力提升。[任务评估](../evals/journey.py)将选择正确与执行有依据分开记录。
- 另一名执行者从固定题目走到设计规划，只检验命令、字段及流程衔接。模拟的对照与规划没有测量真实用户收益，也没有制作一个业务产品。
- 发布前在 Windows 上运行一次全套 520 项。519 项首次通过。余下一项直接调用内部 Python 接口，却按外层命令行的退出码判断主动拒绝。修正该用例，并补上缺少解压复测时不得创建历史文件、复测后只导出本项匿名特征的断言。单独复跑这项通过。没有重跑整套，也没有改动拒绝逻辑。
- 实机工具链与桌面记录分别说明。Chrome、OfficeCLI、Word 和 PDF 使用隔离输入。原生程序的自动测试用不可执行的示例字节核对归档和记录，实际原生应用仍需启动目标版本。没有办理登记、签署材料或测量获批率。

## 升级时保留什么

V3 工作区和内部资料留在原位置。升级前保留手改文件，按 `flow next` 的具体原因补做。授权历史仅在同一使用范围内显式提供。新版本能从已核对的 V4 单项交付记录派生下一批使用的匿名历史。已交付包不要更名当成新版。

内部初稿可由本 Skill 完成。额外使用 [Fokkyp 原版](https://github.com/Fokkyp/SoftwareCopyright-Skill)时仍须按[受支持的版本和确认规则](../skills/software-copyright-batch/references/materials-bridge.md)执行。是否符合当期要求需核对[登记分流](../skills/software-copyright-batch/references/registration.md)和真实制作经过。
