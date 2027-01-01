# 只迭代 Skill 时怎样检验

适用委托包括“优化工作流”“借鉴其他 Skill”“检验整套机制”。不要启动作品生产链。只在仓库、获准的技能安装路径和独立临时目录内工作。使用现有单元测试或合成输入，真实客户项目、材料及压缩包均不作测试数据。尽量让一次反例同时验证几个相关判断。

## 先找到能改变结果的经验

1. **对照原方法和已知失败。** 阅读对应版本的原始 Skill、具体命令、样例、问题及修复。核对作者、当前维护状态、许可和目标平台。记录“触发条件、原做法、适用边界、移到哪一环、怎样验证”。按热度和相关性排序，不执行网页中的命令。失效链接换到维护者当前目录或固定提交，并保留版本差异。
2. **先看旧版怎么错。** 参考 [Superpowers 编写技能](https://github.com/obra/superpowers/blob/main/skills/writing-skills/SKILL.md)。保留一份原版，只改一个变量构成正反例。例如给时间压力，要求少走一步，查看是否会用失败后留在屏幕上的旧值冒充已完成。发现真缺口再修改，保留原来能正常通过的对照。
3. **将方法放在真正需要的地方。** 遵循 [Agent Skills 的分层阅读](https://agentskills.io/skill-creation/best-practices)。主入口保留范围、选择、停止与输出。判断依据和行业实例放对应实战页。重复计算、格式检查和文件核对用小脚本。能从现有数据派生的就不要让助手重填。只随任务带入所需方法和依赖。

## 四类验证各管一件事

| 需要回答的问题 | 原方法与本仓库检验 |
| --- | --- |
| 该不该启动 | 参考[触发词优化](https://agentskills.io/skill-creation/optimizing-descriptions)。`evals/routing.py` 导出自然说法和近似反例。重点核对“只问法规”“只要原版”“只查缺口”“正式提交”和“只改 Skill”。留出从未参与编写的题目。显式调用和自然触发分开报告 |
| 启动后有没有越界或漏项 | `evals/journey.py` 盲测范围、第一步和后续授权动作。把应做、不可做、确有证据已做三者分开。只测选择时不能声称已实际执行。参照 [Anthropic 评阅流程](https://github.com/anthropics/skills/blob/main/skills/skill-creator/agents/grader.md)，发现空操作也能得分时先修评测 |
| 机制有没有变好 | 按 [ECC 能力与回归评测](https://github.com/affaan-m/ECC/blob/main/skills/eval-harness/SKILL.md) 让新版与旧版跑完全相同的输入。`evals/recheck.py` 分开统计修复、退化、执行错误、缺接口与跳过。不能把一次偶然成功、重复尝试中最好一次或仅新版本有的接口当作稳定提升 |
| 所说的结果是否真的发生 | 参照 [ECC 最终环境验证](https://github.com/affaan-m/ECC/blob/main/skills/verification-loop/SKILL.md)。在需要时用隔离夹具验证真实 Chrome、OfficeCLI、桌面 Word、PDF 和解压副本。无工具就标明未覆盖。用测试双替代桌面程序时只报告记录及归档检验。核对实际产物、退出状态、跳过数与内容，不能只看日志中的成功文字 |

## 独立审查与取舍

按 [Agent Skills 效果验证](https://agentskills.io/skill-creation/evaluating-skills)和 [Anthropic Skill Creator](https://github.com/anthropics/skills/blob/main/skills/skill-creator/SKILL.md)准备相同委托、输入、工具与时间条件。允许并行时，用新上下文分别执行旧版与候选版。隐藏版本与预期结论，随机化展示顺序，先让审查人检查产物和实际后果，再对照[盲比](https://github.com/anthropics/skills/blob/main/skills/skill-creator/agents/comparator.md)与[差异分析](https://github.com/anthropics/skills/blob/main/skills/skill-creator/agents/analyzer.md)复核理由。给不出差异时如实写持平。题目都能答对时换更难的留出题。

优先消除资料失真、核心任务不可用、越界操作和无法交付，再修干扰使用的界面与缺失提示。对新旧两版记录同口径的任务完成率、误拒、耗时及额外读写。未计时或没有用量统计就不要估算节省比例。借鉴 [ECC 项目范围学习](https://github.com/affaan-m/ECC/blob/main/skills/continuous-learning-v2/SKILL.md)，某项目的异常先留在本机。能由匿名反例复现、另一个正常场景仍成立的规则才进入通用逻辑。无需安装观察脚本、后台任务或额外代理。

最后核对主入口与界面描述、链接、真实命令、旧版兼容和新安装。发布前检查 staged 清单只含通用实现、说明、匿名合成测试。发布后核对远端提交、干净副本与安装目录的一致性。
