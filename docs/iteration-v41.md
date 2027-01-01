# V4.1　怎样让作品值得做、用得上

本轮改的是生产软件的 Skill。先读[三分钟入口](../skills/software-copyright-batch/SKILL.md)了解分工。实际制作按[操作规程](../skills/software-copyright-batch/references/lifecycle.md)执行。本页说明哪些经验改变了流程，便于核查和继续迭代。

## 一　哪些情况会改变决定

| 工作环节 | 常见误判 | 现在怎样处理 |
| --- | --- | --- |
| [选题](../skills/software-copyright-batch/references/product-playbook.md) | 把旧版故障当作新机会 | 从反馈追到补丁与发布版本。[OBS 分段录制问题](https://github.com/obsproject/obs-studio/issues/14051)要查[已发布实现](https://github.com/obsproject/obs-studio/blob/33.1.0/plugins/obs-outputs/mp4-output.c#L355)。[LocalSend 续传提案](https://github.com/localsend/localsend/pull/3762)要分清分享是否仍然有效。现成方案已够用就换方向 |
| [同题对照](../skills/software-copyright-batch/references/research-review.md) | 三个名字实际在解决同一问题，或者故意挑了慢的同行做比较 | 先比至少 15 个独立问题，只深入前三项。同题只占一席，查已知的最强可行基线。指定唯一项目时只在题内挑做法 |
| [业务深度](../skills/software-copyright-batch/references/capabilities.md) | 三个入口、四个读数、两种单位被报成九项功能 | 每项都要有可独立核对的业务结果。约 40 项是内部规划目标。`design` 显示每条流程要先实现的核心决定和下游任务 |
| [结果验证](../skills/software-copyright-batch/references/engineering-playbook.md) | 总数正确却改错一行，或刚打开页面就看到了目标值 | 用一笔小样本观察合法变更、拒绝与恢复。按风险同时盯住未选对象，或保持主值相同，只变第二个条件。过期值不能冒充完成 |
| [界面](../skills/software-copyright-batch/references/visual-plan.md) | 第一屏看起来齐整，实际分不清两条相似记录 | 先拿同一份脱敏样片盲比三种结构。缩窄后看哪些区域收起，能否继续操作。实现后按现有宽窄实图对照四幕，定位焦点、遮挡、误读和反馈 |
| [交付](../skills/software-copyright-batch/references/lifecycle.md#本机交付位置) | 交付目录混入上一版、临时记录或其他项目 | 每款独立打包，按平台复核解压版本，再用 `handoff` 交到本机指定位置。重复交接复用同一文件，同名异版保留原件。未完成的发布先恢复 |

### 一个能推翻错误选择的例子

假设接收方原来需要 6 步整理一份可回填表格，最低目标是省 2 步。新方案 3 步导出，接收方还要 2 步修正列名，实际是 5 步，只省了 1 步。若现有模板本来就只需 4 步，改用模板后，新方案至少要做到 2 步才达标。这些数字是假设，用来说明计量边界。

- `shortlist --explain` 会给出未完成项、尚未合并的近似问题、已知最好基线、目标是否还能达到、与同一件历史作品相近的维度，以及忽略某一项评分时是否会改变选择。只补能改变决定的证据。
- `rank` 保留同题约定。重新调研不能偷换目标。脚本无法代替助手判断一项产物是否真能交给下一人使用。
- `design` 报 R24–R26 时，先查重复入口、空泛回执和从别题带来的规格或画面。术语提示可能误报，尤其是缩写和多语言界面。
- `next --json` 给出每个项目实际所在阶段和 `guide`。从技能根目录读对应一页即可，避免把整套资料带到每一步。

[查看本次用文档样例实际生成的布局比选图](layout-review-v41.png)。比较页只帮助决定结构。真实程序做完后，仍要核对实际窗口和用户操作。

## 二　借鉴了哪些方法

以下是本轮重点阅读的原文。括号内为 2027 年 1 月 1 日查阅时 GitHub 仓库页面显示的约数，单位为千星。星数用于寻找候选资料，同一仓库下的单个文件没有单独按星数排名。更多方法按任务见[工具选择与执行](../skills/software-copyright-batch/references/methods.md)和[前期索引](sources-v4.md)。

| 方法原文与仓库热度 | 实际采用的做法 | 保留的边界 |
| --- | --- | --- |
| [PM Skills · 假设优先级](https://github.com/phuryn/pm-skills/blob/main/pm-product-discovery/skills/prioritize-assumptions/SKILL.md)（29.2）与 [gstack · 立项判断](https://github.com/garrytan/gstack/blob/main/office-hours/SKILL.md)（146.7） | 从上次真实返工和最危险假设开始。先写什么证据能推翻立项 | 不伪造访谈，不把投票或星数当需求 |
| [Product Manager Skills · 故事地图](https://github.com/deanpeters/Product-Manager-Skills/blob/main/skills/user-story-mapping/SKILL.md)（8.5）与 [Addy Osmani · 规格](https://github.com/addyosmani/agent-skills/blob/main/skills/spec-driven-development/SKILL.md)（127.7） | 先列从原件到交接的连续工作，沿真实依赖分清独立决定 | 复用现有规格，避免为每个按钮新建任务单 |
| [Matt Pocock · 纵向验证](https://github.com/mattpocock/skills/blob/main/skills/engineering/tdd/SKILL.md)（363.8）与 [XState · 条件转换](https://stately.ai/docs/guards)（[仓库](https://github.com/statelyai/xstate) 30.7） | 先实现一项可观察操作，再检查不同条件下的下游结果 | 没有状态机依赖的产品也能使用这套判断 |
| [Impeccable · 专业界面](https://github.com/pbakaus/impeccable/blob/main/skill/reference/operate.md)（134.7）、[Taste Skill](https://github.com/Leonxlnx/taste-skill/blob/main/skills/taste-skill/SKILL.md)（136.0）与 [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/main/src/ui-ux-pro-max/templates/base/skill-content.md)（177.4） | 先做有真实内容的工作区。按任务选择密度与重心，分别处理校对、时间线、空间操作、批处理与分析 | 不照搬素材或把一套风格用于所有产品 |
| [Stitch · 方案变体](https://github.com/google-labs-code/stitch-skills/blob/main/plugins/stitch-design/skills/generate-design/SKILL.md)（19.2）与 [OpenAI Product Design · 设计复核](https://github.com/openai/plugins/blob/main/plugins/product-design/skills/design-qa/SKILL.md)（13.8） | 同一任务比较信息关系和操作路径，实图复验最弱的一页 | 线框只能帮助选择，须另核实机。无需上传项目或开通设计服务 |
| [Awesome Copilot · 防错](https://github.com/github/awesome-copilot/blob/main/skills/poka-yoke/SKILL.md)（42.6） | 回执、文件、选项与当前任务不一致时不转交。核验后再落成 ZIP | 不改变原仓库位置和接收人改过的文件 |
| [Every · 可移植技能](https://github.com/EveryInc/compound-engineering-plugin/blob/main/docs/solutions/skill-design/portable-agent-skill-authoring.md)（26.6）与 [Anthropic · 技能评阅](https://github.com/anthropics/skills/blob/main/skills/skill-creator/agents/grader.md)（214.1） | 区分入口、阶段指南、脚本和本机偏好。先举旧版会做错的例子，再核查修正与正常对照 | 仅迭代 Skill 时用隔离夹具与匿名数据，不启动作品生产 |

另查了 [Windows 业务界面](https://learn.microsoft.com/en-us/windows/apps/get-started/line-of-business/design-for-lob)、[中文排版](https://www.w3.org/TR/clreq/)、[列表活动项滚动](https://www.w3.org/WAI/ARIA/apg/patterns/listbox/examples/listbox-scrollable/)与[焦点遮挡](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html)。落实到[界面实战](../skills/software-copyright-batch/references/ui-playbook.md)与[诊断 U21–U25](../skills/software-copyright-batch/references/ui-review.md)。单次扫描只覆盖当时状态，不能替代审美判断和实际操作。

## 三　升级与核查范围

- V3 与 V4.0 计划继续沿用原格式。新建计划写入 `edition: 4`、`method: "4.1"`。不要手改版本标识。回放或打包依据变动时，按 `next` 提示复核受影响项，旧成品沿用历史回执。
- 个人交付目录只在本机配置。仓库、软件工作区、交付位置互相独立。配置缺失时保留已核实的工作区文件，明确没有另存副本。
- 从仓库根目录运行 `python -B evals/journey.py --suite product --split dev --seed 41` 可导出十道盲题。开发题和保留题各五对，区分改 Skill 与改作品、换题与题内改法、核对功能与只看进度、评布局与一般咨询、今后改位置与本次另存。两边都做对才算一对通过。[计分方式](../skills/software-copyright-batch/references/maintenance.md#用相近的两句话查范围)区分计划与实测。
- [材料流程](../skills/software-copyright-batch/references/materials-bridge.md)保留原版接口范围与确认边界。开发经过和声明依据事实填写，本轮没有申请登记或评估通过率。

### 这次实际验证了什么

截至 2027 年 1 月 1 日，本次版本开发中按用例名去重共通过 217 项定向检查。首次发现一处旧文档仍引用已改名的用例，已修复。后续只检查改动相关的范围。主要结果可以直接对照下列样例。

| 检查点 | 足以改变结果的例子 |
| --- | --- |
| [选题](../tests/test_discovery.py)和[续做](../tests/test_resume.py) | 三份对照都不达标时先试下一项。只查指定项目不打开相邻方案，正式立项与开发前仍校验同批差异 |
| [业务结果](../tests/test_capabilities.py)和[真实 Chrome 回放](../tests/test_replay_real.py) | 若甲先通过，等乙出现时甲已经变错，不能拼成成功的画面。可在同一小样本上核实无关记录未被改动 |
| [界面方案](../tests/test_visual_report.py)和[界面诊断](../tests/test_ui_review.py) | 只改作者意向时盲评内容保持一致。定位标识只按完整数据格匹配。对照宽窄窗口、键盘焦点和四个联动场景 |
| [独立交付](../tests/test_delivery.py)和[原生应用记录](../tests/test_v4_runtime.py) | 配置未来位置不移动旧件。回执过期、发布中断、交付目录已存在异版包时保护原件。单项失败不阻断其他项目 |
| [委托范围评测](../tests/test_journeys.py) | 用模拟决策验证计分。同一轮里若正确识别了维护请求却仍去开发作品，该对不能通过。仅导出题目不会调用模型 |

验证使用隔离样本，浏览器部分使用实际渲染。桌面应用和打印部分只验证记录及归档逻辑。本轮未制作新产品、运行客户软件、启动 Word 核页或提交申请。以上数字只代表所列范围内的机制验证，不能用于推断正式登记通过率或模型答题正确率。
