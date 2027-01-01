# 从真实操作做出有辨识度的界面

新产品按顺序使用。已有软件从出问题的一步进入。只把取舍写回 [visual 现有字段](visual-plan.md)，无需另装工具、另存设计文档或把这些例子做成软件。

## 一　先确定用户要同时看见什么

拿最难的一条业务决定和一份小样本。按 [Taste Skill 的工具界面路径](https://github.com/Leonxlnx/taste-skill/blob/main/skills/taste-skill/SKILL.md)从有人在工作的画面开始。先看两款成熟同行的操作中段、失败和完成页。只记录值得保留的习惯与易误判处，关掉参考页再布局。用 [Interface Design](https://github.com/Dammyjay93/interface-design/blob/main/.claude/skills/interface-design/SKILL.md) 的做法，找出这个行业真实的物件、尺度、材料与惯用标记。选一种能直接帮助判断的视觉表达。对照页的改动位置、排程里的占用跨度、地图上被选中的轮廓都比装饰插画更能说明软件在做什么。

**先选工作区。** 只读与你的任务最相近的一行，沿用操作者习惯。窄窗首先保障作决定所需的信息。操作焦点、已选集合和临时高亮各有含义。

| 用户任务 | 主界面应当保留 | 缩窄时怎样变，怎样确认 |
| --- | --- | --- |
| 找出两个版本差在哪里 | 宽窗让原件与修订稿按同一对象对齐。只标真实改变的片段，标明增删方向、来源与当前冲突 | 参照 [VS Code 的对比布局](https://github.com/microsoft/vscode-docs/blob/main/docs/sourcecontrol/staging-commits.md)在宽度不足时改用单列行内差异。收起低频导航，返回仍到原差异。防止[五栏挤压](https://github.com/microsoft/vscode/issues/330855) |
| 听、看和调整连续片段 | 区分源片位置和成品播放头。当前轨道、时间码和作用对象靠近播放控制，时间跨度决定尺寸 | [Kdenlive 的两个监视器](https://docs.kdenlive.org/en/user_interface/monitors.html)可按标签切换。调整画质再按播放，观察焦点是否跳到另一段素材，参照[焦点修复记录](https://kdenlive.org/news/releases/21.08.0/) |
| 从列表或另一张图定位空间对象 | 画布占主区，旁边显示对象编号、位置、尺度或约束。分开临时定位、选择和编辑。见 [QGIS 属性表](https://github.com/qgis/QGIS-Documentation/blob/master/docs/user_manual/working_with_vector/attribute_table.rst)和 [KiCad 跨图定位](https://docs.kicad.org/10.0/en/eeschema/eeschema.html) | 折叠属性时保留对象编号。按稳定 ID 关联。切图后保留各自的缩放和落点，返回仍能继续编辑。看[切图缩放故障](https://gitlab.com/kicad/code/kicad/-/issues/19515)与[处理办法](https://github.com/KiCad/kicad-source-mirror/commit/1eab0914) |
| 连续录入或批量处理 | 可编辑行保持光标，选择数量、作用范围和新旧值就近呈现。处理前能查例外，部分失败时保留成功项 | 缩小时低频命令收进菜单。排序、过滤、刷新后仍能指出要改的是哪几条。参考 [AG Grid 有无行标识的对照](https://www.ag-grid.com/javascript-data-grid/data-update-row-data/) |
| 分析、解释并交付结果 | 先回答用户要作哪项决定。结论连到来源、单位、分母和时间范围。点异常能看到构成记录 | 保住对照基线与当前选择，窄窗把解释移到图下。能直接查到异常并回到原筛选，再考虑加第二张图 |

**去掉软件名再看。** 目标人群能否从第一屏认出工作对象、下一步和影响范围？换成另一个行业仍然说得通时，回到任务本身重排。只改成熟产品的一处时尊重已有设计。

## 二　同一任务试三种结构

先按 [OpenAI 设计上下文](https://github.com/openai/plugins/blob/main/plugins/product-design/skills/get-context/SKILL.md)查项目主题、控件、授权素材与实际内容。借鉴 [Stitch 的界面变体](https://github.com/google-labs-code/stitch-skills/blob/main/plugins/stitch-design/skills/generate-design/SKILL.md)和 [Product Design 的方案探索](https://github.com/openai/plugins/blob/main/plugins/product-design/skills/ideate/SKILL.md)，分别尝试保留熟悉路径、调整信息关系和改变核心动作。按[线框比选](visual-plan.md)使用同一份脱敏内容，独立判断哪一案少切换、少记忆，出现错误时哪一案能迅速发现原因。只做小修时不重复三案。

先把有数据的主工作区做好，再提取[全局规范](https://github.com/google-labs-code/stitch-skills/blob/main/plugins/stitch-utilities/skills/design-md/SKILL.md)。只把能帮助操作的视觉特征带到各页。例如差异比较中的改色标记应在导出前核对页延续，设置页只沿用其文字、控件和状态语言。无需开通在线设计服务或上传工作资料。

以下为虚构的批量改名练习。先看 [PowerRename 的原名与新名预览](https://learn.microsoft.com/en-us/windows/powertoys/powerrename)以及 [Advanced Renamer 的规则与预览](https://advancedrenamer.com/user_guide/gettingstarted)和[重名处理](https://advancedrenamer.com/user_guide/name_collision_rules)。拿两个同目录文件 `样片-A.tif`、`样片-B.tif`，尝试去掉末尾编号，两者都将变成 `样片.tif`。观察改规则时能否发现碰撞、定位双方和安全返回。

| `options.grid` 举例 | 主区里看什么 | 判断得失 |
| --- | --- | --- |
| `规则 主区` | 左侧调整规则，右侧逐行对照原名和新名 | 连续调规则很快。若两列长名称遮住不同后缀，先改折行与列宽 |
| `规则 / 主区 / 结果` | 规则压成一行，主区全宽展开两列，底部集中提示冲突 | 文件名更完整。多条规则或短窗口可能把当前行挤出屏幕 |
| `队列 主区 / 队列 修正` | 左侧按冲突分组，主区逐组比较，下面就地修正 | 适合频繁排错。若用户只是快速扫完整批，逐组切换会增加操作 |

**改前**　首页四张统计卡，规则藏在弹窗里，点“确定”后只出现“处理失败”。

**改后**　若高频任务是连续调规则，优先试第一种。把变化片段对齐，重名行同时给出文字和标记，点击“查看冲突”定位这两行，提示“2 个文件会变成同名，请保留编号或添加序号”。明确执行范围，冲突未解决时避免覆盖。窄窗将低频选项收起，长名上下对照，保留区别所在的后缀、当前行和冲突入口。线框试走后写入 `choice` 与 `reason`，实现主任务后再用宽窄窗口实测。其他产品另选三种关系。

## 三　统一阅读习惯，各页按任务排版

借鉴 [Impeccable 的操作型界面模式](https://github.com/pbakaus/impeccable/blob/main/skill/reference/operate.md)和 [UI UX Pro Max 的全局与页面规范](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/main/src/ui-ux-pro-max/templates/base/skill-content.md)。全局只定正文与辅助字阶、主色与状态、间距与控件高度、键盘和动作反馈。记录在 `type / color / spacing / feedback`。`pages` 写各页最重要的对象和一项局部差别。列表重扫读，编辑页重连续操作，核对页重差异，结果页重下一步。只有同等地位的对象才放成等大的块。

| 范围 | 实际改法 | 怎么复查 |
| --- | --- | --- |
| 全局 | Windows 可从[正文 14/20 有效像素](https://learn.microsoft.com/en-us/windows/apps/design/signature-experiences/typography)、[按钮间 8、内容区间 12、边沿 16](https://learn.microsoft.com/en-us/windows/apps/design/basics/content-basics)试排。选本机可用的中文字体。标题、正文、辅助文字分层。强调色提示当前动作，状态另有形状或文字 | 用真实长度的中文、英语缩写、负数和小数核字形、基线、列对齐与截断。减少多层边框、重复阴影、同权重卡片对主任务的干扰 |
| 列表与详情 | 固定识别列，数值同精度右对齐。宽窗并排，窄窗按[列表与详情](https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/list-details)切换。高频命令就近，次要项进[更多操作](https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/command-bar) | 排序或返回后仍是原对象、筛选和滚动位置。只缩到内容开始碰撞的位置再决定断点。需要双向滚动的表格独立滚动 |
| 编辑与弹窗 | 标签常驻，单位和限制贴近输入。按[操作文案](https://github.com/Leonxlnx/taste-skill/blob/main/skills/taste-skill/references/writing.md)给出动词和对象。错误说明受影响项与最小修正。未保存退出给明确选择 | 连按、取消、修正、提交各走一次。保存等待时防重复写入，失败保留输入，关闭后焦点回到起点或合理下一项 |
| 首次使用、设置与结果 | 空白区给一条开始路径，筛选无结果提供清空筛选，演示区持续标识。设置按影响对象成组。完成页说明实际变化和后续去向 | 进入每个二级页，检查加载、失败、空白、无权限等真实可达状态。慢操作可以中止时验证再次进入，减少动态时直接展示结果 |

### Windows 工作区

按 [Microsoft 的专业应用指南](https://learn.microsoft.com/en-us/windows/apps/get-started/line-of-business/design-for-lob)分清三个问题。用户要去哪一类工作，用稳定的模块导航。要同时处理哪几份记录，才考虑可关闭的文档页签。要对当前对象做什么，优先在对象附近给出主操作。WinUI 可分别考虑 `NavigationView`、`TabView` 与菜单、命令栏。单文档小工具不必同时摆三套控件。多个入口应共用禁用条件、快捷键与撤销结果。

试窄窗时按[重排方法](https://learn.microsoft.com/en-us/windows/apps/design/layout/responsive-design)先挪位置，再缩放可伸缩内容，最后把低频命令移入更多菜单。检查同名的两份记录同时打开，切换后界面能否看清“焦点在哪、命令发给谁、哪份没保存”。切到单栏后返回，列表位置、当前对象和未提交值应保留。不能靠把整窗字号调小来容纳更多列。

### 中文界面精修

- **长短与错位。** 先试最长的真实按钮、最后一列、两项只差末尾的编号、负数、无数据与零。依照 [Ant Design 字体](https://github.com/ant-design/ant-design/blob/master/docs/spec/font.zh-CN.md)和[对齐](https://github.com/ant-design/ant-design/blob/master/docs/spec/alignment.zh-CN.md)保持中文阅读起点和数字比较基线。金额同精度右对齐，编号保留前导零，时间码使用等宽数字。按[中文排版需求](https://www.w3.org/TR/clreq/)检查标点与中西文断行。关键的单位、负号、编号后缀不能藏进省略号。
- **信息密度。** 参考 [Carbon 表格密度](https://www.carbondesignsystem.com/building-blocks/core/components/data-table/guidelines)。同一张表的表头和单行内容协调，出现第二行说明时重新分配高度。文字很长先改内容层次或展开详情。要同时显示表头说明与排序提示时，给两个动作不同的命中区域，参照[提示重叠案例](https://github.com/ant-design/ant-design/issues/47046)。
- **动作与图标。** 使用一套许可合适的[平台图标](https://learn.microsoft.com/en-us/windows/apps/design/style/icons)，让视图尺寸、线宽和视觉中心一致。行业操作加短动词和对象。以界面真实术语命名“仅重试 2 条失败记录”。按[中文文案规范](https://github.com/ant-design/ant-design/blob/master/docs/spec/copywriting.zh-CN.md)保证按钮、结果、撤销与手册使用同一称呼。
- **色彩和动作反馈。** 遵循[平台颜色习惯](https://learn.microsoft.com/en-us/windows/apps/design/style/color)，一个当前主动作最醒目，焦点轮廓、选中背景、错误图标与文字彼此可分辨。按[运动连续性](https://learn.microsoft.com/en-us/windows/apps/design/motion/)让展开、返回和对象移动解释去向。进度只报告真实状态，操作失败保留输入，动画关闭后仍能理解发生了什么。

## 四　把真实故障变成几次短测试

- **中文输入。** [候选框挡住末行](https://github.com/microsoft/terminal/issues/20318)和[选词回车触发发送](https://github.com/getpaseo/paseo/issues/312)都曾被报告。对靠近底栏、带快捷提交的输入框，用真实输入法选词再提交。网页检查[组合输入状态](https://developer.mozilla.org/en-US/docs/Web/API/KeyboardEvent/isComposing)。直接填入字符串只能证明字段接收文字。
- **键盘与拖动。** 参考 [FluentDialog 关闭后焦点丢失](https://github.com/microsoft/fluentui-blazor/issues/4094)和 [Vercel 的控件检查表](https://github.com/vercel-labs/agent-skills/blob/main/skills/web-design-guidelines/references/command.md)，从键盘打开、退出后再按 Tab，看焦点是否被吸顶栏遮住。拖动中途取消或切窗，确认位置与选择可恢复。适合点击或键盘完成的动作保留对应入口。
- **独立观察。** 采用 [PowerToys 的验证方法](https://github.com/microsoft/PowerToys/blob/main/.github/skills/powertoys-verification/SKILL.md)和 [PowerRename 的入口与实测区分](https://github.com/microsoft/PowerToys/blob/main/.github/skills/powertoys-verification/references/modules/power-rename.md)。从真实入口走进任务，另核落盘结果。上例先用隔离副本确认预览未改原文件，冲突时无覆盖，调整后检查文件名和内容。程序若承诺资源管理器右键入口或撤销，另从实际菜单进入或逐项验证还原。记录未测条件。

## 五　先挑最弱的一页修

先区分评审目标。[产品体验评审](https://github.com/openai/plugins/blob/main/plugins/product-design/skills/audit/SKILL.md)从实际路径和实图找误判。只有存在已确认的目标效果图，才按[设计还原核对](https://github.com/openai/plugins/blob/main/plugins/product-design/skills/design-qa/SKILL.md)在相同窗口对比偏差。线框只用来核对布局意图。

用 `flow visual` 切到总览，找出最难读的页面，再逐场看原图。拿同一幕按 [Impeccable 评审](https://github.com/pbakaus/impeccable/blob/main/skill/reference/critique-rubric.md)分别考虑初次用户会点哪里，熟练用户能否连续完成。优先解决错对象、丢数据和不可恢复的操作，其次解决主次、遮挡和最弱一页的版式。最后再精修细节。

按 [适配](https://github.com/pbakaus/impeccable/blob/main/skill/reference/adapt.md)、[异常边界](https://github.com/pbakaus/impeccable/blob/main/skill/reference/harden.md)与[细节精修](https://github.com/pbakaus/impeccable/blob/main/skill/reference/polish.md)定位原因。多页同错先修共享组件，单页错位只改该处。用原样本复查改动和关联页，把具体观察、决定和复测写回 `critique`。截图能说明排版，真实输入、触控手势和文件写入需要各自的实测依据。最后按[双轮验收](design-review.md)核对再交付。
