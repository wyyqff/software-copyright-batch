# 从真实操作做出有辨识度的界面

新产品按顺序使用。已有软件从出问题的一步进入。只把取舍写回 [visual 现有字段](visual-plan.md)，无需另装工具、另存设计文档或把这些例子做成软件。

## 一　先确定用户要同时看见什么

从最难的一条业务流程选取小样本，找出操作时必须同时看见的两样东西。看两款同行的操作中段、异常和结果页，观察选择怎样保持、哪里会误读、失败后得重做几步。将可借鉴的关系写进 `peers`，关掉参考页再布置自己的工作区。按 [Taste Skill 的工具界面路径](https://github.com/Leonxlnx/taste-skill/blob/main/skills/taste-skill/SKILL.md)从正在工作的状态开始。按 [Anthropic 前端设计](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md)让用户最熟悉的行业对象成为第一眼能认出的部分。

- 校对型产品要同时读原件和差异。保持同一行、时间点或选段联动，缩小时仍能找到原位置。
- 操作型产品要同时见输入和生效范围。连续录入保持光标，批量操作显示实际勾选数量，筛选后重算并说明隐藏选项。
- 空间工具要同时见对象和边界。把比例尺、约束和吸附反馈放在受影响处，次要属性可折叠。
- 分析工具要同时见结论和依据。数值带单位和范围，比例给出分母，选中异常可追到贡献记录。只有摘要本身能指导下一步时才占首屏。

**反查**　遮住标题与品牌，能否从第一屏辨认用户在处理什么、下一步在哪里、会影响哪些对象？如果换个行业仍然一模一样，先改操作关系。小修已成型产品时保留其原有设计语言。

## 二　同一任务试三种结构

先按 [OpenAI 产品设计上下文](https://github.com/openai/plugins/blob/main/plugins/product-design/skills/get-context/SKILL.md)查现有主题、控件、授权素材和典型内容。用 [Google Stitch 的界面变体](https://github.com/google-labs-code/stitch-skills/blob/main/plugins/stitch-design/skills/generate-design/SKILL.md)比较**保留熟悉路径、调整信息结构、重想核心动作**三种方案。每次用同一任务与记录，比较需要来回切换的位置，哪个方案能让关键证据一直可见。只做小修时保留既有结构。

先完成有数据的核心工作区。借鉴 [Stitch 设计规范](https://github.com/google-labs-code/stitch-skills/blob/main/plugins/stitch-utilities/skills/design-md/SKILL.md)与[前端应用构建](https://github.com/openai/plugins/blob/main/plugins/build-web-apps/skills/frontend-app-builder/SKILL.md)，从胜出方案提取语义色、层级、尺寸、留白和选中关系，存入项目已有主题和 `visual`。其他页面沿用这些规则。主表应能扫读并保持选中行，编辑器保留画布和当前对象，排程保留事件跨度和时间刻度。先从实际内容决定哪些元素该露出，不能把全部页面都排成卡片。无需开通外部设计服务或上传工作资料。


以下为虚构的批量改名练习。先看 [PowerRename 的原名与新名预览](https://learn.microsoft.com/en-us/windows/powertoys/powerrename)以及 [Advanced Renamer 的规则与预览](https://advancedrenamer.com/user_guide/gettingstarted)和[重名处理](https://advancedrenamer.com/user_guide/name_collision_rules)。拿两个同目录文件 `样片-A.tif`、`样片-B.tif`，尝试去掉末尾编号，两者都将变成 `样片.tif`。观察改规则时能否发现碰撞、定位双方和安全返回。

| `options.grid` 举例 | 主区里看什么 | 判断得失 |
| --- | --- | --- |
| `规则 主区` | 左侧调整规则，右侧逐行对照原名和新名 | 连续调规则很快。若两列长名称遮住不同后缀，先改折行与列宽 |
| `规则 / 主区 / 结果` | 规则压成一行，主区全宽展开两列，底部集中提示冲突 | 文件名更完整。多条规则或短窗口可能把当前行挤出屏幕 |
| `队列 主区 / 队列 修正` | 左侧按冲突分组，主区逐组比较，下面就地修正 | 适合频繁排错。若用户只是快速扫完整批，逐组切换会增加操作 |

**改前**　首页四张统计卡，规则藏在弹窗里，点“确定”后只出现“处理失败”。

**改后**　若高频任务是连续调规则，优先试第一种。把变化片段对齐，重名行同时给出文字和标记，点击“查看冲突”定位这两行，提示“2 个文件会变成同名，请保留编号或添加序号”。明确执行范围，冲突未解决时避免覆盖。窄窗将低频选项收起，长名上下对照，保留区别所在的后缀、当前行和冲突入口。线框试走后写入 `choice` 与 `reason`，实现主任务后再用宽窄窗口实测。其他产品另选三种关系。

## 三　统一阅读习惯，各页按任务排版

借鉴 [UI UX Pro Max 的全局规则与页面差异](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/main/src/ui-ux-pro-max/templates/base/skill-content.md)。全局约定写入 `type / color / spacing / feedback`，局部变化写在 `pages` 的任务说明。单个控件出错时先查具体行为，再找对应平台的实现，例如先查“焦点被顶部工具栏遮挡”，再查当前技术栈的滚动定位。

| 范围 | 实际改法 | 怎么复查 |
| --- | --- | --- |
| 全局 | Windows 可从[正文 14/20 有效像素](https://learn.microsoft.com/en-us/windows/apps/design/signature-experiences/typography)、[按钮间 8、内容区间 12、边沿 16](https://learn.microsoft.com/en-us/windows/apps/design/basics/content-basics)试排。选本机可用的中文字体。标题、正文、辅助文字分层。强调色提示当前动作，状态另有形状或文字 | 用真实长度的中文、英语缩写、负数和小数核字形、基线、列对齐与截断。减少多层边框、重复阴影、同权重卡片对主任务的干扰 |
| 列表与详情 | 固定识别列，数值同精度右对齐。宽窗并排，窄窗按[列表与详情](https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/list-details)切换。高频命令就近，次要项进[更多操作](https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/command-bar) | 排序或返回后仍是原对象、筛选和滚动位置。只缩到内容开始碰撞的位置再决定断点。需要双向滚动的表格独立滚动 |
| 编辑与弹窗 | 标签常驻，单位和限制贴近输入。按[操作文案](https://github.com/Leonxlnx/taste-skill/blob/main/skills/taste-skill/references/writing.md)给出动词和对象。错误说明受影响项与最小修正。未保存退出给明确选择 | 连按、取消、修正、提交各走一次。保存等待时防重复写入，失败保留输入，关闭后焦点回到起点或合理下一项 |
| 首次使用、设置与结果 | 空白区给一条开始路径，筛选无结果提供清空筛选，演示区持续标识。设置按影响对象成组。完成页说明实际变化和后续去向 | 进入每个二级页，检查加载、失败、空白、无权限等真实可达状态。慢操作可以中止时验证再次进入，减少动态时直接展示结果 |

## 四　把真实故障变成几次短测试

- **中文输入。** [候选框挡住末行](https://github.com/microsoft/terminal/issues/20318)和[选词回车触发发送](https://github.com/getpaseo/paseo/issues/312)都曾被报告。对靠近底栏、带快捷提交的输入框，用真实输入法选词再提交。网页检查[组合输入状态](https://developer.mozilla.org/en-US/docs/Web/API/KeyboardEvent/isComposing)。直接填入字符串只能证明字段接收文字。
- **键盘与拖动。** 参考 [FluentDialog 关闭后焦点丢失](https://github.com/microsoft/fluentui-blazor/issues/4094)和 [Vercel 的控件检查表](https://github.com/vercel-labs/agent-skills/blob/main/skills/web-design-guidelines/references/command.md)，从键盘打开、退出后再按 Tab，看焦点是否被吸顶栏遮住。拖动中途取消或切窗，确认位置与选择可恢复。适合点击或键盘完成的动作保留对应入口。
- **独立观察。** 采用 [PowerToys 的验证方法](https://github.com/microsoft/PowerToys/blob/main/.github/skills/powertoys-verification/SKILL.md)和 [PowerRename 的入口与实测区分](https://github.com/microsoft/PowerToys/blob/main/.github/skills/powertoys-verification/references/modules/power-rename.md)。从真实入口走进任务，另核落盘结果。上例先用隔离副本确认预览未改原文件，冲突时无覆盖，调整后检查文件名和内容。程序若承诺资源管理器右键入口或撤销，另从实际菜单进入或逐项验证还原。记录未测条件。

## 五　先挑最弱的一页修

用 `flow visual` 切到总览，先看全套页面里谁偏离了阅读顺序、密度和控件习惯。切回逐场模式确认触发点，点开原图查看对齐、字号和裁切。在实际程序里改变窗口、切换焦点和打断动作。按 [Impeccable 评审](https://github.com/pbakaus/impeccable/blob/main/skill/reference/critique-rubric.md)分别从首次使用和高频操作者的角度试一次，优先消除依赖记忆、错误上下文和不可恢复的操作。

按 [适配](https://github.com/pbakaus/impeccable/blob/main/skill/reference/adapt.md)、[异常边界](https://github.com/pbakaus/impeccable/blob/main/skill/reference/harden.md)与[细节精修](https://github.com/pbakaus/impeccable/blob/main/skill/reference/polish.md)定位原因。多页同错先修共享组件，单页错位只改该处。用原样本复查改动和关联页，把具体观察、决定和复测写回 `critique`。截图能说明排版，真实输入、触控手势和文件写入需要各自的实测依据。最后按[双轮验收](design-review.md)核对再交付。
