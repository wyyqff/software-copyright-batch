# 从一笔真实任务设计工作区

Windows 先读[小工具的首屏与贴靠](windows-utility.md)。用手边的对象决定打开方式、主视图和离开路径。同行参考用相邻任务，若发现同一核心任务已有成熟工具完成，回到[选题](demand.md)。升级已有应用时保留用户熟悉的入口。

新产品从最难判断的一步开始。改版先找出原界面让人犹豫或误操作的位置。只修一处，就复用现有样式，检查相邻操作和返回路径。需要查本机可用方法时，在技能目录运行 `python -B scripts/flow.py methods design --platform web`，桌面或服务将末尾换成 `windows` 或 `service`。

## 读懂初稿，选取同行经验

**已有界面。** 打开获准使用的初稿、成品截图或组件库，找到同类操作最成熟的一页，连同弹窗和错误态一起看。先沿着一个对象读完页面，再对照主题和控件实现。辨认对齐线、正文与数值字阶、行距、选中标记、按键和返回位置。沿用用户熟悉的习惯。若委托整体重做，保留行之有效的操作关系，重新安排视觉重心。只有一张图时，把不可见的行为留待实测。参见 [OpenAI 的设计上下文](https://github.com/openai/plugins/blob/main/plugins/product-design/skills/get-context/SKILL.md)和 [Stitch 的设计语言提取](https://github.com/google-labs-code/stitch-skills/blob/main/plugins/stitch-utilities/skills/design-md/SKILL.md)。

**新工作区。** 拿[同题样本](research-review.md)查两款成熟同行。直接看厂商帮助里的操作图、公开演示或开源程序工作画面，追到一次修改、一次失败和完成结果。借鉴 [Taste Skill](https://github.com/Leonxlnx/taste-skill/blob/main/skills/taste-skill/SKILL.md) 的做法，关掉参考页，用自己的材料重排。每条 `visual.peers` 留原文链接和一条能改变设计的观察，例如“同行折叠时间轴让出阅读空间。本题频繁复听，折叠后仍留下轨名、时码和返回入口”。区分看图推断与亲手操作，另核字体、图标和素材许可。

**确定第一眼。** 按 [frontend-design](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md) 从行业本身选择表现手法。试着遮住产品名和导航，看还能否认出正在处理的材料、这次操作影响谁、结果在哪。若只剩四个计数、几张等大的卡片和“开始处理”，先把具体样本放回首屏。样式可以鲜明，也可以克制，辨识度来自对业务的表达。

## 先试两种表达，再比较布局

先用 [art 的任务分支](art.md#在排位置之前先比操作)取两种办法。**同一行材料，同一个失误，两条不同的修正路径。** 在使用导览「操作比选」中选择最接近的操作，勾选一次改动再撤回。换成本题最容易看错的一个值，照此画两个局部草图。先遮住解释，看能否找到变化、说对受影响范围，再看能否原路恢复。把选中和舍弃各自的理由写进 `visual.interaction.trials`。导览是示意，不能充当本题的实测证据。

**让窄窗参与比选。** [PowerRename 的窄窗反馈](https://github.com/microsoft/PowerToys/issues/14164)提示，固定操作区可能挤掉关键文件名。先在示意里切换「模拟窄窗」，再把新草图收窄。按 [Windows 的列表与详情](https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/list-details)试一次从并排切到逐项返回。若每次修改都要回列表确认另一行，优先保留成对信息。若只修少数失败项，可逐个展示未解决项，保留原行入口。批量操作按 [Carbon 的数据表规则](https://carbondesignsystem.com/components/data-table/usage/)随选中范围出现，避免逐行重复。

**先删掉通用外壳看任务。** 对照 [Impeccable 的工具模式](https://github.com/pbakaus/impeccable/blob/main/skill/reference/operate.md)，先问用户为什么要换页。没有跨任务切换需求时去掉常驻深色导航。把计数放回对象、筛选结果或列表页脚。只有确实需要逐一点击的条件才做成筛选标签。常规状态靠文字和位置区分，强调色留给选择、下一步或例外。保留一处能让人辨认对象的细节，例如真实行差、版面标尺或时间刻度。不要为每条数据虚构插图。

**换到中文长句和错误态。** 标签、数字和命令不要共用一种排列。按 [Semi 表单布局](https://semi.design/design/zh-CN/input/form)在空间紧张或标签很长时改用顶部标签。按 [Ant Design 字体建议](https://ant.design/docs/spec/font-cn/)核实数字对齐。对照[数据展示](https://ant.design/docs/spec/data-display-cn/)让日期、状态词和行内操作保持完整。列宽不足时先移出低频操作，再考虑折行。失败提示放在可修正处，既有结果是否仍有效要写清楚。

先拿同一行或一小块材料，换一种让人看见差异的办法。借鉴 [Shape Up 的草图法](https://basecamp.com/shapeup/1.3-chapter-04)，只花工夫画决定成败的那一处。原始表格已足够明确时就保留它。拿不准时用[评审页的原表对照](visual-plan.md)切换，遮住提示，试着找出一次容易弄反的对象。

| 单靠通用控件容易漏掉什么 | 借用成熟工具的手法 | 看哪一笔才能决定 |
| --- | --- | --- |
| 余料总长相同，下一单却只有一种能切 | 借用时间轴的连续区间，用同一比例画未切段，虚线标出这次需求的长度 | 420 毫米的一段改成两段 280 毫米，哪条建议会跟着变 |
| 同名标题只有末尾一个字不同 | 借校样的行间批注，明确标注哪行是原文、哪行是待核稿 | 两行开头完全相同、末尾换行时还能不能找对字 |
| 自动更新波及一组已完成记录 | 借电子表格的从属关系，选中原项时只标出将变动的位置 | 插入一条已经锁定的记录，用户能否看清它不会被覆盖 |

**为这款产品定一条贯穿各页的排版关系。** 例如校样工具把行号、原句、争议字和证据按阅读顺序并置。同一关系延伸到搜索结果、窄窗详情、导出前复核，不能只在首页成立。把它落在 `type / spacing / feedback` 和实际组件里。评审工具自身的外观不作为待做软件的默认主题。

### 从同行的强项画到本题最难的一帧

第一款同行看它怎样减少操作，第二款看它怎样阻止误改。如果都在成功画面停下，继续找一条具体失败反馈和后来的修复。用同一笔材料想清楚同行各自省掉了什么，以及省掉它在本题会造成什么后果。例如果断自动连接能补全草图，却会在有留白的图上留下误笔。把原笔迹、留白区、拟接线分别画出来，再决定是直接接续、先预览还是阻止。只有在后果有区别时才加确认。

像 [Storybook 的交互故事](https://storybook.js.org/docs/writing-tests/interaction-testing)那样，从相同起点只变一个条件。让画面同时回答三个问题。手里正在改哪一笔？动作会影响哪里？现在能否撤回？把注意力成本最高的答案直接画在对象旁。给未选中、选中、选中且有错各留一种不用辨色也认得出的标记。窄窗先挪走辅助解释，保留判断所需的对象、依据和修正入口。

## 按操作选一个相近的例子

以下是虚构的设计练习。取用合适的方法，另选本题的样本和同行。

### 批量处理，先让例外露出来

把同目录的 `样片-A.tif`、`样片-B.tif` 去掉末尾编号，两项都将变成 `样片.tif`。借用 [PowerRename 的改名前后预览](https://learn.microsoft.com/en-us/windows/powertoys/powerrename)和 [Advanced Renamer 的重名处理](https://www.advancedrenamer.com/user_guide/name_collision_rules)。

- 常调规则时，左边改规则，右边逐行对齐原名和拟用名。文件名特别长时，把规则移到上方，中间全宽对照，底部汇总异常。主要处理异常时，左侧列出冲突组，右上对照双方，右下就地修正。
- 只强调发生变化的字符。窄窗上下对齐同一文件的新旧名，保住区别所在的尾部。选择“查看冲突”应定位到这两项。提示“两个文件会变成同名，请保留编号或添加序号”。修改规则后重新核对执行范围。
- 反例是只报“失败 2 项”。在隔离副本验证预览没有改文件，冲突时没有覆盖，修正后读回两个文件名和内容。

### 字幕校对，让文字和声音指向同一处

[Descript](https://help.descript.com/timeline/timeline-overview) 把大部分编辑留给文稿，精调时再展开时间轴。[Kdenlive](https://docs.kdenlive.org/en/effects_and_filters/subtitles.html) 支持在字幕轨或独立窗口编辑。先看这次工作是通读文字，还是反复听辨一小段。

- 通读时，字幕按语句排，时码另列，批注靠近有争议的字。复听时，沿同一时间标尺排轨道，标清当前播放位置与所选范围。只有入点就按时码画点，有起止才画区间，有实际采样才画波形。参照 [Audacity 的点与区间](https://manual.audacityteam.org/man/label_tracks.html)。
- 原声和补录都含 `00:12`。选中补录中的“转运”，切到批注再返回，检查轨名、字幕行和续听位置。只改这句，核实原声未变。若两个同刻片段一起被改，先修关联标识。把字幕、批注与音轨各画成同样的表格，很难看清时间关系。

### 看图和定位，把判断依据留在画面上

质检员比较两份样张时，像 [darktable 选片](https://docs.darktable.org/usermanual/development/en/lighttable/lighttable-modes/culling/) 那样同步放大相同位置，允许单独平移校准。用中性衬底、等大画面和清楚的版本名，标记可暂时隐藏，避免覆盖缺陷。不同裁剪比例时先校准对应部位，再比较细节。

若任务改为从清单定位地块，参照 [QGIS 属性表](https://docs.qgis.org/3.40/en/docs/user_manual/working_with_vector/attribute_table.html)，让地图连续可见。区分移到某地块和选中待编辑地块。收起属性栏后仍能辨认编号、轮廓和比例尺。重新排序后尝试编辑，确认作用对象没变。

## Windows 先把工作对象做得可辨认

在设计首屏时先遮掉产品名、说明句、侧栏和统计区。只剩工作区时，用户应能认出当前材料、看出关键差别、知道继续会改动哪些内容。如果不同领域的两张首屏互换标题也成立，先换表达，再定配色。借鉴 [frontend-design](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md) 对独特视觉方向的要求与 [Impeccable](https://github.com/pbakaus/impeccable) 对层级和密度的拆分。桌面端保留系统字体、原生键盘语义、可见焦点和熟悉的窗口行为。

| 要辨认的差别 | 占用主要画面的内容 | 缩窄时先移走什么 | 仍须同屏的判断依据 |
| --- | --- | --- | --- |
| 来源容易混淆 | 把同名对象按稳定顺序成对列出，路径只显最短可区分段，省略共同前缀 | 次要列、全局汇总 | 原名、区分段、处理状态、当前范围 |
| 原件与输出不同 | 同一标尺或基线上的前后两份实物，差异处才用强调色 | 低频工具、冗长说明 | 同一位置的旧值、新值、单位和影响 |
| 一处改动牵动多处 | 主对象旁放可编辑标注，变更直接反映到预览，受保护对象保持原位 | 常驻参数栏、装饰图例 | 选择位置、最近有效结果、纠正入口 |
| 连续处理小件 | 稳定输入区、当前条目和上一条收据。重复字段沿用时写明来源 | 较早记录、偏好设置 | 当前写入对象、单位、上次是否成功 |

**定一次视觉方向，给一个具体理由。** 例如需要迅速辨别版本时，保留原件的比例和页边，正文以原件为主，细线对齐差异行，强调色只标出此次更改。若要在高速录入时看清进度，则把光标、字段名与回执排在一条视线上。导览里的展位图只用来展示这些选择，不把图纸风格带进无关项目。

1. 采用 [Windows 字阶](https://learn.microsoft.com/en-us/windows/apps/design/signature-experiences/typography)，先对齐中文基线、数字小数位、单位、时间与图标光学中心。第二行文字要能帮助排除另一项。移除重复标题和角标，解决中文末尾孤字。把颜色关掉，仍须分得清选中、已完成、冲突和无效。
2. 按 [CommandBar](https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/command-bar) 将低频项让到溢出菜单。常用动作紧挨其作用对象，批量动作显示范围。没有足够证据时不给出确定结论，允许比较、跳过和返回。重算时原位更新，不让主按钮、滚动位置和活动行漂移。
3. 按 [列表和详情](https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/list-details) 在内容放不下时切到单栏，返回按对象标识定位。套用 [break-ui](https://github.com/emilkowalski/skills/blob/main/skills/break-ui/SKILL.md) 的压力场景时只挑一项能暴露实际风险的变化。参照[中间宽度的重叠问题](https://github.com/microsoft/PowerToys/issues/41951)，用同一对同名长中文、不同尾号，在布局切换点两侧查一次。看到断点两侧都稳定就停，不做大规模矩阵。

## 盲选之后，先做一段能用的主流程

1. **在线框里排除误读。** 用同一份脱敏材料按[布局比选](visual-plan.md)比较三种结构及其窄窗形式。按内容选条目、属性、时码轨或表格。用 `visual --layout --blind` 先独立找对象、依据和下一步。对会反转的决定，试着[切换一项业务条件](visual-plan.md#用一个变化检验布局)，核对受到影响的值和应该保持不变的值。写下每案最费力的一步，再填 `tradeoff / choice / reason`。三案都看不清时回到结构上改。
   **给相同的结构两种阅读节奏。** 基于真实内容，选一处读错会造成返工的细节。例如核对报价，紧排让人容易跨行串读，宽排又可能让原价、改价不能同屏。定好结构与初始 `identity` 后，在 `visual $W --id $id --layout --tune` 中[试排项目](art.md#在项目内容上试排)。只调整这处的关键变量，再看同一对象和邻行。恢复原值仍同样清楚，就不引入额外样式。把选定的参数应用到实际控件后看焦点、溢出和错误态。完成规格并用 `design` 核对。
2. **先做选中方案的主任务。** 先算出正确结果，再确定一次应被拒绝的输入。在目标平台打通真实入口、选择、修改、关联结果、出错与恢复。在运行中的窗口实际操作，看标准和窄窗实图。检查修改前后什么抢走了视线、指针要来回移多远、焦点是否跳走。若多份同名对象来自不同位置，先突出能区分它们的最短标识。两个上级目录也重名时，再补无隐私的区别项，让列表、详情与交接结果都能认出同一份。窄窗优先保留当前对象、原值、选值和结果，再把低频队列收入抽屉。缺陷影响判断时先修这一段，再铺开其他功能。线框和效果图都无法证明联动有效。
3. **把有效的设计带到下一页。** 像 [Linear 的多页改版](https://linear.app/now/how-we-redesigned-the-linear-ui) 一样，把相邻流程连起来看。保留对象名称、选中标记和命令位置。列表要便于扫读，编辑时留出输入空间，核对页并置依据与变化，结果页能查失败项并回去修。只在已有的 `visual.pages / dialogs` 记录实际页面与弹窗。单页工具沿用它的真实结构。

## 审一对实图，找出模板抢走的位置

借鉴 [Anthropic 的结构取舍](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md)和 [Impeccable 的实图评审](https://github.com/pbakaus/impeccable/blob/main/skill/reference/critique.md)。取同一对象在两个不同决策点的现有截图。先忽略页名、品牌和引导语，只看最显眼的区域。它能让人说出下一步该判断什么吗？需要判断的内容已经改变，最显眼的却始终是同一排总数或一组等高卡片，就把那块空间交还给本步需要核对的内容。同类操作仍沿用熟悉的位置和控件。

例如修改报价时，材料数量、单位和单价要对得上。提交复核时，改动前后的差价和未计入的条目最值得看。两页可以共享表格，第二页应当在相应行露出差价和原因。换卡片颜色无法说明哪一笔被漏算。改后拿原样本复看一次，只记录画面中确实可见的改进。

再看布局变化前后，原位置能不能触发正确命令。原生应用有现成控件表时用 [window-fit 的交叠定位](windows-utility.md)，离线网页用 [U26 的命中路径](ui-review.md)。检查底栏、弹层和展开区域，尤其是看得见但点不到的操作。工具提示只能定位疑点，不能用来判定作者、风格来源或设计水平。

## 把外观和手感落到细节

- **文字。** Windows 简体中文可从 [Microsoft YaHei UI](https://learn.microsoft.com/en-us/windows/apps/design/globalizing/loc-international-fonts) 和[正文 14/20 有效像素](https://learn.microsoft.com/en-us/windows/apps/design/signature-experiences/typography)试排。选可用的后备字体。用最长中文名称、负数、单位、前导零和相似后缀试一行，核对[标点断行](https://www.w3.org/TR/clreq/)。时码用等宽数字，数量同精度右对齐，编号按标识读。
- **层级。** 把几条有代表性的脱敏数据排在一起，按 [Carbon 表格密度](https://www.carbondesignsystem.com/building-blocks/core/components/data-table/guidelines)试单行和双行。让同一对象的标记、文字、操作靠近，组间拉开。图标统一线宽和视觉大小，行业命令带上动词和对象。检查选中、键盘焦点和报错同时出现时，能否靠文字、轮廓和颜色各自辨认。
- **换位。** 确认正文、数值及主要动作需要的最小空间。拉出侧栏，找出哪组并排内容最先读不全。先让它换位，保留当前对象和返回位置。等宽网格可[按各区实测内容推算断点](art.md#按内容决定何时换布局)。
- **响应。** 依 [Impeccable 操作界面指南](https://github.com/pbakaus/impeccable/blob/main/skill/reference/operate.md) 逐项处理可用、禁用、忙碌和失败。按 [Emil 的动效取舍](https://github.com/emilkowalski/skills/blob/main/skills/emil-design-eng/SKILL.md) 让高频切换即时响应。展开或移动需要解释去向时才加过渡，减少动态时仍能看出结果。

把实际采用的决定写回 `visual.type / color / spacing / feedback`。例如字幕校对可试用“两行正文共用一个时码，时码顶端对齐首行。蓝底表示选段，竖线表示播放位置，错误文字留在待改句下。暂停后竖线原地保留”。若多个页面都要辨认数值或状态，用 [`visual.roles`](art.md) 统一字号、行高、颜色和非颜色标记。允许校对页突出差额、交接页突出标题和依据。浮层、暗色与系统高对比度按实际支持情况单独看，检查局部覆盖有没有丢失。跨页复用时可用 [`art` 导出 DESIGN.md 和平台样式](art.md)。再按[双轮验收](design-review.md)修复最弱的一页，复看整条路径。
