# 申请经验如何变成可复验的规则

核对日期为 2026 年 12 月 31 日。[逐篇索引](reading-index.md)保留 230 项资料的出处、主题和发现，来自 150 个主机名。它们包括法律规范、登记指南、高校流程、案例、个人经验和商业服务说明，不能当作 230 篇同行评议论文，也不能用来估计成功率。

## 取样与限度

从约千条检索线索筛到 252 份候选笔记，剔除 22 份同稿、关联弱项和开发工具说明。多页合读按一项计。对可提取正文的资料比较连续字符片段重合，另看出处、附件、截图、发布时间和转载关系。来源地址、标题、发现、行动各做重复检查。地址不同不等于事实独立，机构互引或共用一张表单时只算一条证据链。全文受限、只见摘要、登录后才能看的材料不能作为已核事实。动态原文可能变化，办件前应重新核对。

**取信顺序**　现行法规决定一般依据，登记机构业务指南和当次表单决定办理细节，司法个案说明证据如何起作用。校内指引仅限相应单位。个人与服务商记录用来设计反例。工具阈值另列，不能推成官方要求。

## 十二项取舍

| 问题 | 证据与本次处理 |
|---|---|
| 一句方向能否直接获证 | [中心公告](https://www.ccopyright.com.cn/index.php?optionid=999&method=view&optionid=999&auto_id=1524)确认表单更新。具体文字另查[行业协会对照](https://www.ssia.org.cn/page65?article_id=2588)。代码、文档、申请材料分别记录制作经过。签章页未核实就标缺项，不能代签。 |
| 使用辅助功能能否统一豁免 | [湖南省工信厅答复](https://hunan.gov.cn/hnszf/hdjl/wxszsjh/xjgs/202612/t20261216_1110143998.html)没有给出通用豁免。[个人经历](https://linux.do/t/topic/2756623?tl=zh_CN)中手写范围与整页承诺应分开看。辅助情况另核使用方式，生成后复核不能改成纯人工。 |
| 使用生成技术是否一定不享有权利 | [最高法答记者问](https://ipc.court.gov.cn/zh-cn/news/view-6032.html)没有一概界定相关内容的可版权性。声明冲突、权利产生和登记结果分别处理。 |
| 怎样判断选题有价值 | [中心对异常申请的工作部署](https://www.ccopyright.com.cn/index.php?optionid=999&method=view&optionid=999&auto_id=1508)未给出选题通过率。按真实使用需求、差异、可验证结果和开发条件选题。 |
| 同类软件可否只换题名 | [最高法知民终 1647 号](https://ipc.court.gov.cn/zh-cn/news/view-4884.html)提示常规功能描述的证明力有限。对比实际业务规则、数据结构、程序与界面，重合同源内容触发复核，不自动定性侵权。 |
| 必须三千行吗 | [登记办法第十至十三条](https://www.ncac.gov.cn/xxfb/flfg/bmgz/202410/t20241015_869486.html)与[所需文件](https://www.ccopyright.com.cn/index.php?optionid=1080)分别对程序和一种文档核范围。普通交存不足 60 页交全部，不能从常规行数反推出最低开发行数。例外交存另核。 |
| 手册截图能否替代程序核验 | [公开补正整理](https://help.aliyun.com/zh/copyright-and-patent-service/software-copyright-registration/support/amendments-of-software-copyright-registration/)涉及框架代码、语言漏列及文档错位。程序按交存范围核对，设计说明追到源码，图解手册保持与当版截图一致。 |
| 版本号能否随意改 | 查[填表说明](https://www.ccopyright.com.cn/index.php?optionid=1081)和[变更须知](https://www.ccopyright.com.cn/index.php?optionid=1099)。区别实质修改、前缀 V 调整、原登记后首次发表等事项。先查旧版号和实际变更。 |
| 交包、付款等于取得权利吗 | [职务开发与合作补正实例](https://www.swpu.edu.cn/kyc/info/1110/18650.htm)及[中心问答](https://www.ccopyright.com.cn/index.php?optionid=1087&page=3)提示要核关系和合同。交接权限只解决本次允许交给谁，不据此认定著作权。 |
| 可以直接复用开源模块吗 | [开源协议适用范围案例](https://ipc.court.gov.cn/upload/file/2025/12/01/14/54/20251201145452_96349.pdf)需要结合实际模块关系。逐项核版本、复用文件、许可、声明与随附义务。星数不能代替许可。 |
| 批次怎样补正 | [多件补正复盘](https://www.yeyulingfeng.com/269031.html)和[新旧版本并行经历](https://shangjixin.com/archives/ruanzhu-and-theme.html)显示错案风险。单独保留当次副本与回执，按[申请须知](https://www.ccopyright.com.cn/index.php?optionid=1057)核通知时限，关联页一并复查。 |
| 能否试填撤回 | [撤回须知](https://www.ccopyright.com.cn/index.php?optionid=1121)提示填报本身即可影响原流水号。不进入在线流程测试。按[登记前分流](../skills/software-copyright-batch/references/registration.md)区分补正、批准前撤回及登记后撤销。 |

## 与开源工具和 Skill 编写方法的对照

本轮单独复查以下 20 个公开仓库的说明或技能正文。仓库优先看实现是否契合任务，包含热门框架与小众同类。上一轮的[35 个项目记录](research-v2.md)保留原时点口径。不同轮次有重叠，不相加。以下链接为方法参考，原版 2.5 独立安装，未将其他工具的生成逻辑作为登记依据。

| 看了哪些公开实现 | 采用的办法与保留的边界 |
|---|---|
| [Fokkyp](https://github.com/Fokkyp/SoftwareCopyright-Skill)、[suling-fun](https://github.com/suling-fun/software-copyright-materials-skill)、[IvanCodesDev](https://github.com/IvanCodesDev/software-certificate-skill) | 从项目证据形成业务理解，人工确认与自动检查分轨。固定实际安装版并保留原版等待语义。 |
| [na57](https://github.com/na57/chinese-copyright-application-skill)、[ruanzhu-kit](https://github.com/CatCatUncle/ruanzhu-kit)、[dyz-patent-copyright-skills](https://github.com/duyunzhoudyz/dyz-patent-copyright-skills) | 小入口按需加载，按选题、补正、手册、原版或交接分流，缺事实不自动假设。 |
| [CodeSucker](https://github.com/littleben803/CodeSucker)、[RuanZhu](https://github.com/suzuka61/RuanZhu) | 参考源码整理、信息核对与导出体验。程序清单、实际页数、最终包再验分开。 |
| [Spec Kit](https://github.com/github/spec-kit)、[OpenSpec](https://github.com/Fission-AI/OpenSpec)、[Conductor](https://github.com/gemini-cli-extensions/conductor)、[Agent OS](https://github.com/buildermethods/agent-os) | 在开发前写出用户、输入、任务、预期和失败条件。变更后按受影响的环节补验。 |
| [spec-workflow-mcp](https://github.com/Pimzino/spec-workflow-mcp)、[GSD 2](https://github.com/gsd-build/gsd-2) | 将持久状态绑定到项目、阶段和实际文件，续跑不依赖上一次会话的口头结论。 |
| [OpenAI](https://github.com/openai/skills/tree/main/skills/.system/skill-creator)、[Anthropic](https://github.com/anthropics/skills/tree/main/skills/skill-creator)、[Superpowers](https://github.com/obra/superpowers/tree/main/skills/writing-skills) | 清晰描述何时用，避免一次加载所有细则。先让缺陷复现，再改技能或脚本，并保存正向对照。 |
| [Waza](https://github.com/microsoft/waza)、[SkillEvaluator](https://github.com/NVIDIA/SkillEvaluator)、[evals-skills](https://github.com/ai-evals-course/evals-skills) | 区分触发判断、执行行为、产物和证据。报告未观察、失败、执行错误、跳过与通过，防止只统计成功样本。 |

评测设计还参考 [OpenAI 的技能评估](https://developers.openai.com/blog/eval-skills)、[工作流复盘](https://developers.openai.com/cookbook/examples/codex/workflow_review/readme)、[Agent Skills 的对照方法](https://agentskills.io/skill-creation/evaluating-skills)、[编写实践](https://agentskills.io/skill-creation/best-practices)和 [Anthropic 的评测说明](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)。实际效果见[版本对照与局限](iteration-v3.md)。
