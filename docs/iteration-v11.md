# V11.0　从一条求助到可以复核的工作结果

本轮只维护 Skill。旧版有三处容易做出过强的判断。几个人在讨论同一类文件，想要的结果却不同。多项功能同时出现在一张图，读到的可能只是同一个按钮。两个同名对象在宽窗里很好区分，贴靠后却只剩两行相同的文件名。

对应的新入口都能单独使用。升级旧作品时保留原有范围，旧计划无需补写新版字段。仅做核稿就按原委托核稿。

## 先读当事人究竟想得到什么

![切换最小结果，核对支持它的公开原文](demand-v11.png)

下面三篇是历史案例，用于说明如何判断依据，不作为当前候选的需求统计。

| 原文 | 能直接读到的诉求 | 还缺什么 |
| --- | --- | --- |
| [WPS 社区，分发前去掉外部依赖](https://bbs.wps.cn/topic/90113) | 希望成批处理，减少逐份打开和保存 | 需要核实回复中的办法是否适合其引用类型。文中还提到源文件可能丢失 |
| [查找具体单元格](https://bbs.wps.cn/topic/49703) | 找到位置，决定是否要更新 | 未说明持有多个版本，也未要求确定来源 |
| [从超链接打开后的更新提示](https://bbs.wps.cn/topic/42305) | 确保看到的数据确实刷新 | 需查后续修复、版本和实际触发条件 |

只凭这些帖子就做“判定使用了哪版底表”，会为每个用户额外假设一套他们未必持有的原件。先查[宿主内置路径](https://support.microsoft.com/zh-cn/excel/manage-workbook-links)，再分别核对输入与最终用途。把记录拆到人和事件，参考 [PM Skills 的发现流程](https://github.com/phuryn/pm-skills/blob/main/pm-product-discovery/commands/discover.md)与[产品研究归纳](https://github.com/deanpeters/Product-Manager-Skills/blob/main/skills/research-synthesis/SKILL.md)。

- 新计划的 `direct-1` 让 `demand.core.input` 和 `output` 分别指向必要输入与最小结果。每位当事人都要有同一任务的记录，再核对独立流程、现成解法及试走时新加的限制。[字段与例外](../skills/software-copyright-batch/references/demand.md)
- 短语检查只能查记录中的缺项和错配。不能据此推定有人愿意使用，更不能把目标短语抄进每条记录来换取通过。原帖语义不同就拆题。找不到常见且未被覆盖的任务可以零立项。
- 先从常见来件算到接收人能直接使用。选择一个已整理的文件夹和跨目录找出几份相近版本要分别计步。查[谁在准备这些输入](../skills/software-copyright-batch/references/journey.md#先去掉演示样本的便利)。只有演示环境中省事就重新设计或放弃。
- 已有计划用下列第一条命令对照原规则和最新规则。替换序号与两个来自该项的具体短语。它只读旧记录，不能代替联网核实。

```powershell
$flow = 'skills/software-copyright-batch/scripts/flow.py'
python -B $flow scout $brief --recheck 1 --core $source $outcome --json
python -B $flow challenge --task "筛选同名人员的更正条目，分批交给接收人"
python -B $flow challenge $spec --observed $record --controls $shots
```

## 用一个会做错的例子找功能缺口

[Spec Kit](https://github.com/github/spec-kit/blob/main/templates/commands/checklist.md) 区分要求写得是否清楚和实现能否通过实测。[Anthropic 编写规格的方法](https://github.com/anthropics/knowledge-work-plugins/blob/main/product-management/skills/write-spec/SKILL.md)和[评阅规则](https://github.com/anthropics/skills/blob/main/skills/skill-creator/agents/grader.md)提醒评审人回到能观察到的产物。这里把它们用于三个时点。

| 时点 | 原先会漏过的错误 | 现在怎样判断 |
| --- | --- | --- |
| 定结构前 | 同名时总取第一条，导入总数仍然正确 | 选第二条再调换顺序。无法区分就要提供来源和纠正入口 |
| 扩展前 | 按钮变成选中态，列表仍显示所有对象 | 用一个可见值命中、一个仅内部字段命中、一个完全无关的样本，核对留下和排除的对象 |
| 交接前 | 输出名字正确，里面仍为旧值 | 保持文件名不变，改一个决定性条件。从解压副本读回修改项和保护项，再据此核手册 |

[功能反例](../skills/software-copyright-batch/references/challenge.md)可从一句话工作，也能读取现有规格、实录和控件表。输出只提示值得回看的序号和行号。允许同一画面证明多件事。两件事无法分别失败时，先判断是否只是两个入口。实际内容太薄就回到选题。约 40 项是产品规划参考，不能据此评价登记结果。

## 让桌面工作区保留判断依据

![四步交互复盘，展示模型与读数间的关系](studio-v11.png)

导览的展位示意用一个例子讲清四个状态。把入口从 1.2 米改到 2.4 米时，墙面少用 2.4 平方米饰面，费用减少 240 元。输入 7 米应被拒绝，改为 1.8 米后重新计价。地面一直保持 24 平方米。它只演示推理，不能作为产品截图。

| 设计决定 | 参考的做法 | 进入 Skill 的位置 |
| --- | --- | --- |
| 先画清业务对象，压低无关装饰的层级 | [frontend-design](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md)、[Impeccable](https://github.com/pbakaus/impeccable)、[Windows 字阶](https://learn.microsoft.com/en-us/windows/apps/design/signature-experiences/typography) | [工作台设计](../skills/software-copyright-batch/references/ui-playbook.md#Windows-先把工作对象做得可辨认)按版本、对照、局部联动、连续录入分别重排 |
| 操作前知道影响范围，操作后检查真实结果 | [PowerRename 的预览](https://learn.microsoft.com/en-us/windows/powertoys/powerrename)与[模块核验 Skill](https://github.com/microsoft/PowerToys/blob/main/.github/skills/powertoys-verification/references/modules/power-rename.md) | [交互复盘](../skills/software-copyright-batch/references/windows-offscreen.md#在一页上定位四次操作)把主值、下游和邻项映射回原图 |
| 窄窗仍能分清同名对象，恢复后留在原项 | [列表与详情](https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/list-details)、[Files 长文件名案例](https://github.com/files-community/Files/issues/16873)、[Zed 同名预览案例](https://github.com/zed-industries/zed/issues/65584) | [队列定位](../skills/software-copyright-batch/references/windows-utility.md#列表里两项同名还能选对吗)在窗口、滚动视口、行框三者的交集查文字和状态 |
| 在最容易压坏的位置看一次 | [break-ui](https://github.com/emilkowalski/skills/blob/main/skills/break-ui/SKILL.md)、[PowerToys 中间宽度重叠](https://github.com/microsoft/PowerToys/issues/41951)、[WinUI Gallery 大字号](https://github.com/microsoft/WinUI-Gallery/issues/1957) | [窗口诊断](../skills/software-copyright-batch/references/windows-offscreen.md)检查贴靠、断点和恢复，避免只看最宽和最窄两端 |

## 哪些资料会留在本机

- [WPF 采集辅助代码](../skills/software-copyright-batch/assets/OffscreenReview.cs)按微软的[视图位图渲染](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/graphics-multimedia/how-to-create-a-bitmap-from-a-visual)与[滚动内容容器](https://learn.microsoft.com/en-us/dotnet/api/system.windows.controls.scrollcontentpresenter)处理未显示的视图，供隔离工程使用。只接已获准的数据。窗口真实焦点、系统缩放、用户操作与目标程序能否使用产物，仍要分别说明实测范围。
- `transition` 默认只比读数。显式给出 `--board` 才嵌入四张完整 PNG。只在本地评审区保存，提交和交付目录都不收录。控件表、原图、复盘页和辅助代码不作为申请材料。手册和源程序仍按[同版核稿流程](../skills/software-copyright-batch/references/materials-draft.md)处理。
- 实施检查用分离的合成 WPF 控件、无头本地页面和小型反例。没有创建软件或改动旧交付物。历史流程按建档版本恢复。需要回退时保留当前安装副本，使用[升级前的 V10.1](https://github.com/wyyqff/software-copyright-batch/tree/backup/v10.1-before-v11)。
