# 从界面上的具体问题查设计资料

先写下“谁会把什么认错，下一步会造成什么后果”。只读能影响这一决定的几篇。选择一条当前平台的规范和一篇解释取舍的文章，对照版本、窗口尺寸、操作频率和出错代价。在现有 `visual.interaction.trials` 中留下采用或放弃的理由，样例见[动作试排](art.md)。不要把索引逐篇塞进上下文。

从技能目录运行。结果附原文链接、建议改变的地方和一项验证动作。检索和交互页都在本地运行，打开链接才联网。

```powershell
python -B scripts/flow.py library 按钮
python -B scripts/flow.py library 表格 --source "Ant Design"
python -B scripts/flow.py library 布局 --source Windows --limit 4
python -B scripts/flow.py library 中文 --json
python -B scripts/flow.py art --study queue
```

## 先看业务内容，再决定形式

| 发现的问题 | 参考和取舍 | 对照时看哪里 |
| --- | --- | --- |
| 换掉标题就能当另一个软件 | [Anthropic 前端设计](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md)提炼一个与任务相关的特点。[Impeccable](https://github.com/pbakaus/impeccable)先批评再做减法。给最需要判断的原件留出完整面积 | 临时去掉品牌和皮肤，能不能凭对象和变化说出当前操作。工作区缺关键量就先补依据 |
| 侧栏、四个总数和欢迎语占满第一屏 | [Windows 命令栏](https://learn.microsoft.com/zh-cn/windows/apps/develop/ui/controls/command-bar)和 [Files](https://github.com/files-community/Files)把命令靠近对象。单次操作省去常驻导航，连续处理才保留队列 | 文件名相同时，能在操作前看到目标路径和作用范围。若移走队列反而找不到上一项，就保留 |
| 卡片看似清楚，却要反复在两页找差额 | 对照 [Carbon 数据表](https://carbondesignsystem.com/components/data-table/usage/)。同类数字共用单位与零线。不同比例分开标。同一组原值、改值和依据一起走 | 总数不变而两项对调时，能定位两项和未动的邻项。原件有空间关系才用平面图 |
| 中文看起来松散或显得过重 | [优设的中文界面误区](https://www.uisdc.com/ai-interface-mistakes)。以中文系统字体、真实长名、两行表头、括号与小数做首轮试排。行高留给字形和焦点，不照搬英文大写字距 | 在窄窗观察单位、负号和后缀。列太挤时先减装饰和次要字段，保留影响决定的信息 |
| 满屏都是同样醒目的操作 | 参照 [Ant Design 按钮](https://ant.design/docs/spec/buttons-cn/)和 [Smashing 的按钮实践](https://www.smashingmagazine.com/2016/11/a-quick-guide-for-designing-better-buttons/)。一组只强调主要结果。危险命令单列，写清影响对象。重复入口不重复计功能 | 无选择、可执行、执行中、失败和完成各看一次。失败时保留原输入，只重试失败项。撤销后数量和选中项一起复原 |
| 用户不知按钮为什么不可用 | [GOV.UK 按钮](https://design-system.service.gov.uk/components/button/)提醒慎用禁用。缺前置条件时就近说明条件和补救入口。可安全尝试时可让人提交后就地纠正 | 去掉鼠标悬停提示和强调色，仍能理解下一步。防止执行中重复写入 |
| 颜色、动效掩盖状态变化 | 在 [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) 按问题查模式和避坑项。参考 [Taste Skill](https://github.com/tasteskill/tasteskill) 对模板感的批评。只保留能解释状态的动效 | 减弱动效后仍能定位变更。高密度列表排序时焦点跟随对象。评审主题切换不得修改底图颜色 |

审阅时把两个版本摆到同样大的窗口，使用同一批数据。先判断哪一个少一次切换、避开一次误写或保留更多原始上下文，再调颜色和字重。两版如果只差皮肤，就回到动作试排。把适用的规则带到下一个页面和错误状态。网页规范与 Windows 行为冲突时，先核对系统控件和技术栈。操作与验证用[隔离方式](windows-offscreen.md)，未验证的系统交互单列。

## 索引覆盖范围

[设计索引](../assets/design-sources.json)每行按主题、出处、短题名、链接排列。刊物原文可能改题或更新，条目按主题精简或翻译，需到原页核实。六套组件指南保留对应版本的 GitHub 文件链接。引用现行 API 前另查当前版本。

| 类别 | 条目 | 用途 |
| --- | ---: | --- |
| 优设 211、Smashing Magazine 129 | 340 | 按公开标题与栏目筛选的设计文章。用于找经验和反例 |
| Carbon 152、Windows 107、Ant Design 81、GOV.UK 65、Semi Design 36、Arco Design 36 | 477 | 从公开设计文档正文筛选的指南。用于查控件边界和交互约定 |

文章和指南分开统计。索引只收录元数据。收录不代表逐篇精读或推荐照搬。每个链接只归一个主主题。按钮与命令 76 条，表单与反馈 221 条，列表与表格 106 条，布局与导航 148 条，文字与层级 62 条，色彩与图标 50 条，动态与可达性 90 条，设计流程 64 条。

维护时比对原始页面、去掉镜像和重复链接，保留平台差异。新增来源先在 `scripts/design_library.py` 登记来源范围，再更新条目、分类、使用示例与数字。检索无结果时换成短词或由助手重新联网查证，禁止编造出处。
