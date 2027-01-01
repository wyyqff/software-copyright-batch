# V6.0　换工具值得吗，关键规则生效了吗，用户看得见吗

用同一批输入回答这三个问题。给助手一个方向即可，下面的命令仅供查看实现。所有配图和数字示例均为虚构教学数据。没有把真实项目、源程序或申请材料放入仓库。

[打开离线导览的方法](../README.md#先看怎么做) · [主流程](../skills/software-copyright-batch/SKILL.md) · [V5.1 回退分支](https://github.com/wyyqff/software-copyright-batch/tree/backup/v5.1-before-v6)

## 一　哪一个事实能推翻选题

旧做法选了一条熟悉的基线，后来才发现同行还有免设置的快捷入口。现在先看同一批任务在每条路径上的总成本。以省步骤为目标时，连换工具的首次准备也要计算。

| 做法 | 计算规则 | 做 2 笔 | 做 3 笔 |
| --- | --- | ---: | ---: |
| 原流程 | 先配置 15 步，每笔 6 步 | 27 | 33 |
| 现成捷径 | 无需准备，每笔 8 步 | **16** | 24 |
| 拟做工具 | 先配置 8 步，每笔 4 步 | **16** | **20** |

两笔时，用原流程作对照会算出省了 11 步。实际打平，这批先用现成捷径。三笔时才省 4 步。如果别人确实有现成模板，改用他们的准备成本再算。没有订单依据就不增加笔数。

- `shortlist --explain` 会显示可核实的最快路径、什么时候开始省事、是否有上限。准备量未知时，找出多少步以内会改变选择。优先查这个数，未核实的部分保留不确定性。产品做好后按原批量代入单笔实测，用同一口径看结果。涉及错误、受阻时用原来的实际指标。
- 曾有两项落选记录互换了对应题名，赢家恰好没变。现在连被淘汰的试走也会交叉比对。R27 提醒回看哪两条记录，无法自动证明归属或替人交换原件。

依据来自 [PM Skills 的假设排序](https://github.com/phuryn/pm-skills/blob/main/pm-product-discovery/skills/prioritize-assumptions/SKILL.md)与 [Spec Kit 的一致性分析](https://github.com/github/spec-kit/blob/main/templates/commands/analyze.md)。批量比较和题名提示在本仓库实现。见[同题对照](../skills/software-copyright-batch/references/research-review.md)和[正反例](../tests/test_discovery_comparison.py)。

## 二　删掉一条规则，旧验收还能通过吗

一次设置多个条件，页面会显示所有新值。若最严格的条件已排除全部记录，另一条规则即使失效，合计仍对。在导览中选择“只做软件”，把展墙增费从“封顶 450 元”切到“取消封顶”。漏扣门洞的错误算法，原来和正确结果相同，取消封顶就相差 900 元。

同一个思路也能用于其他行业。

**每箱 10 件，库存 30 件。** 保留 0 件能发 3 整箱，保留 1 件只能发 2 整箱。若车上只剩 2 个箱位，两次都是 2。先给足箱位，单改保留数，再检查一笔不相干的订单。这样一对输入就能证明保留数影响了本次结果。随后恢复运输限制，验证该限制的独立作用。

在 [`benchmarks` 的 `contrast`](../skills/software-copyright-batch/references/capabilities.md) 中可引用已有场景，指出哪个条件改变、哪个结果受影响，或哪次操作应被拒绝。设计阶段先定位可能互相掩盖的条件。有网页场景后，`probe $W --id alpha --plan-only` 可只读核对，提示可能只回显输入或只读过新文件的地方。直接运行 `probe` 也会给提示。提示不增加能力数，不改旧版验收记录。没有提示仍需看实际业务结果。

**接收方打开了，交出去的内容还对吗？** [Wanderer 的导出问题](https://github.com/open-wanderer/wanderer/issues/1354)和[修复中的再编辑反馈](https://github.com/open-wanderer/wanderer/pull/1370)揭示了两种需求。连续段合并后接收方便了，回到编辑器却可能丢掉中间可修改的节点。现在按[分享、复核、再编辑](../skills/software-copyright-batch/references/export-review.md)分别决定怎么验。只承诺分享的副本按允许交出的内容查，承诺可再编辑才需要重新打开并试改中间一项。目标软件未实测时，把接收推演单列。

参考 [Anthropic 的评审方法](https://github.com/anthropics/skills/blob/main/skills/skill-creator/agents/grader.md)追问薄弱的检查能放过什么错误，按 [Matt Pocock 的任务拆分](https://github.com/mattpocock/skills/blob/main/skills/engineering/to-tickets/SKILL.md)先交出一段可以操作和验收的业务。见[功能对照实现](../skills/software-copyright-batch/scripts/depth.py)。

## 三　用户能从画面直接看出后果吗

![虚构笔迹样片。左侧可换布局，画布上有两段真实笔迹与留白圆，橙色虚线表示假设连接，右侧跟随 A3。](path-v6.png)

在导览中打开“笔迹与留白”，选 A3，来回切换“抬笔留空”和“连接两端”。若缩放随条件改变、虚线像已画出的笔迹，或右侧仍讲别的点，就很难看准风险。原表也保留，便于确认图形到底帮了什么忙。

| 设计问题 | 本版做法 | 方法出处 |
| --- | --- | --- |
| 换个题材还是同一套卡片 | 先比较哪种表现能读出行业差异，再比较工作区结构。字幕看争议字与时间，费用看增减和排名，空间任务看形状与间断 | [Frontend Design](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md) · [Impeccable](https://github.com/pbakaus/impeccable/blob/main/skill/reference/operate.md) |
| 主页做完，次页、弹窗和异常提示各像一款软件 | `visual.roles` 为标题、数值、选中和警告等指定共用样式。局部覆盖按页面合并验证。非盲评可试排，`art` 输出 DESIGN.md、CSS 或 WinUI 资源 | [Google DESIGN.md](https://github.com/google-labs-code/design.md/blob/main/docs/spec.md) · [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) |
| 改了条件，怎么判断界面是否跟着变 | 复用同一对象和操作，标明哪几处要动、哪一处必须不动。标准与窄窗各看一次 | [Storybook 交互](https://storybook.js.org/docs/writing-tests/interaction-testing) · [视口对照](https://storybook.js.org/docs/essentials/viewport) |
| 逐张打开截图，找不到焦点跳走的瞬间 | 在现有 `visual` 页筛选场景，设定参照，按左右键逐帧看。焦点在图上时按空格对照同尺寸原图，换窗口自动清掉参照。原图始终可直接打开 | [Playwright 逐步回看](https://playwright.dev/docs/trace-viewer) · [面向使用行为的检查](https://playwright.dev/docs/best-practices) |

[设计指南](../skills/software-copyright-batch/references/ui-playbook.md) · [交互样片](../skills/software-copyright-batch/references/visual-plan.md) · [样式导出](../skills/software-copyright-batch/references/art.md) · [实机复核](../skills/software-copyright-batch/references/design-review.md)

## 升级范围

- 继续读取原计划格式。已有工作区先用 `next` 找进度。明确记录了替代办法的准备量后，新选题会锁定这组比较，不能在验收前悄悄换掉基线。旧工作区无需补录可选字段。
- 软件、内部稿与单项 ZIP 的交付边界不变。身份、开发经过和日期按已核事实，未核实留空。仅做产品时不进入材料链。
- 本次用隔离数据和离线浏览器评审。预演图说明设计意图，逐帧查看只呈现已有截图。WinUI 资源检查不代表原生窗口已实机验收。所列上游为方法参考，不要求全部安装，也不自动运行外部代码。
