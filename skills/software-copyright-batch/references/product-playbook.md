# 先找到仍未解决、值得投入的任务

新选题先做[同题淘汰](demand.md)。下面的例子用来学习怎么追查，一旦现有工具能完成核心任务就结束这一题。只有仍需使用者实质性判断、反复手工弥补的任务才算剩余需求。

先把软件名遮住，试着讲清一次真实选择。**谁在什么时候必须决定什么，手里的办法还差哪条信息或哪种操作，错了谁得重来？** 只要建议时，可直接在对话里[算一批要做几笔](research-review.md#本批要做几笔)，交代推荐理由、最强替代法和还缺哪条事实，不建档。比较时包括已有工具的快捷方式。每个现成做法分别计入自身准备量与逐笔开销，不能只挑新方案显得省事的一条。若同时评估功能和界面，按需看[独立结果](capabilities.md)与[同条件布局对照](visual-plan.md)。制作成品时才写入正式的立项记录。已有项目从已授权的具体缺陷切入。

## 从国内常见任务挑，别从稀有组合反推用户

沿 [PM Skills 的用户分群](https://github.com/phuryn/pm-skills/blob/main/pm-market-research/skills/market-segments/SKILL.md)，先把候选按**哪里拿到输入、什么事让人再次打开、结果回到哪一步**分组。开放方向可并行查三条线，例如办公材料收发、个人设备与照片整理、门店或学校的日常交接。先去掉已经有人解决的部分。哪个方向只有工具作者自荐、缺少当事人，就换一条线。

1. **从最近一次行动往回看。** 借 [gstack 的复用追问](https://github.com/garrytan/gstack/blob/main/office-hours/SKILL.md.tmpl)，找下次独立触发和已经付出的实际成本。关掉本次数据后，同一个人下一批还会回来吗？别把一场事故的工作量当成多次使用。
2. **沿着结果找第二种使用场景。** 按[机会树](https://github.com/deanpeters/Product-Manager-Skills/blob/main/skills/opportunity-solution-tree/SKILL.md)先固定结果，再找不同角色必须做同一个决定的实际证据。两类工作若只共享表格格式，分别调查。交接双方提到同一事故时合并为一次。
3. **扣掉拿不到输入的人。** 把必需的账号、权限或私有导出逐个拿掉。任务仍成立，按放宽后的条件重查现有解法。缺一项就办不成，拿[同一人重复使用与两端输入的反例](demand.md#先查最容易误判的两个事实)复核。只找到各自的用户规模或两个小平台的交集，就换方向。

同分时，V8 先试同时有多个独立渠道和多种工作场景的候选。证据层次相同仍沿用原顺序。渠道、场景数量不计分，也不代表用户规模。用[换批试算](journey.md#换一份原件再开工)核实开工条件。若多开一次就不省步骤，先查第二批能否沿用设置，再考虑补功能。将事实写入[市场范围和复用证据](demand.md#新档市场范围)，再用原七项评分比较已合格的候选。评分不能抵消同题证据和使用面缺口。

## 先尝试让最吸引人的功能失去意义

只在现有调研里做一次短复核。借鉴 [PM Skills 的发现流程](https://github.com/phuryn/pm-skills/blob/main/pm-product-discovery/commands/discover.md)和 [Research Synthesis 的原始依据追踪](https://github.com/deanpeters/Product-Manager-Skills/blob/main/skills/research-synthesis/SKILL.md)，把会改变立项结论的假设放在功能规划前核实。

1. **拿走提案者准备的样本。** 只看第一位当事人当时实际持有的材料。缺哪个输入就无法工作？切换到第二人，不从第一人借数据、权限或需求。两人各自还成立，才按[原帖逐项对照](demand.md#新档只摘两个短语)继续。
2. **拿走我们的特色。** 让最强现成办法直接交给接收人。如果对方已经能办完，淘汰。若只因少某个格式办不成，查下游系统是否真的拒收其他格式。例见 [PowerToys 文件名时间戳请求](https://github.com/microsoft/PowerToys/issues/51302)，作者列出了源时间、目标文件名和导入系统需要的秒或毫秒。可借鉴其输入与接收条件的写法，这则建议本身仍不足以证明某个市场会反复使用。
3. **换一位审阅者。** 多智能体时让另一位先只读原帖和最终回复，独立说出输入、动作和结果，再与提案对照。单人时先遮住方案，用相同方式复原。若一方说“断开链接”，另一方说“辨别版本”，先拆题。只把影响结论的事实放回原有记录，不新增评审表。

## 先找被迫采取的办法

[Basecamp 收到“加个日历”的请求](https://basecamp.com/shapeup/1.2-chapter-03)，追到提出请求的那一刻，发现用户正在找能安排活动的空档。[他们用圆点显示每天的忙闲](https://basecamp.com/shapeup/1.1-chapter-02)。照这个思路，把“要一个什么系统”改写为“上一次决定前，他不得不把哪两样东西摆在一起看”。这两样东西常常就该出现在主工作区。

联网从一份实际交接物或操作手册顺着查。用原文里的对象名加“导出后还要”“只能逐个”“workaround”“lost after reopen”找当事人怎样补救，再去维护者回复、补丁、发布记录和目标机可用版本查今天还剩什么。优先读高星项目的具体操作和失败分支。相同事件的转发只算一条。

借 [gstack 的立项追问](https://github.com/garrytan/gstack/blob/main/office-hours/SKILL.md.tmpl)，把最难的技术问题假定为已解决，再看谁仍不会用。换用需要谁配合，旧成果能否接着用？[Buffer 关停 Reply](https://buffer.com/resources/sunsetting-reply/)时说明，大企业的社交客服工作与其小企业客户的日常需求相差很远。遇到“行业都有这个问题”，去找一个使用同类工具却不受影响的人。差在工作量、交接角色还是所处阶段？据此缩小服务对象。

## 开放方向用少量原文找不同问题

借 [PM Skills 的产品、设计、工程三个视角](https://github.com/phuryn/pm-skills/blob/main/pm-product-discovery/skills/brainstorm-ideas-new/SKILL.md)，沿同一次工作向前追到输入来源，向后追到第二天再次使用。原方法从三种视角各想五个功能。这里借它找不同的损失，线索多的一侧可以多挖。

| 从哪里读 | 从线索追到独立问题 |
| --- | --- |
| 业务交接 | 成果被退回时谁得补做？再看相反方向，有哪种以前不敢接的任务，在现有输入下其实能完成？ |
| 人的操作 | 哪一步要记住上一屏的值、拿两张图比、拖一次又手算一遍？弄清他到底在判什么。 |
| 数据与工具 | 哪次转换丢了标识、单位、顺序或关联？隔天补件、撤回一部分或换设备时，哪份成果会失效？ |

把每条线索压成一句 `topics[].opportunity`，写触发条件、受影响的人和损失。用 `reason` 写依据、尚缺的证据与取舍。**同一位操作者在同一环节遭遇同一损失，就合并。** 同一问题的解法共用同一句 `opportunity`。线索不足就换一份交接物或追另一位接手人，别把一个故障按文件类型复制。开放方向只试走有证据的合格任务，每轮最多三个，少于三个不补位。唯一指定题目用 `--fixed`，同样排除已有解法。

**排除旧作换皮。** 对同批和已授权的匿名历史，先用旧做法解释新任务。若换掉几个名词、表头和配色，原来的判断与交付物照样够用，开放题换方向，指定题说明现有工具即可解决。真有区别时给一个会使旧判断出错的新输入，指出新规则要保护的对象、交出去的东西和主界面必须改变的操作。例如同样叫“排期”，找连续空档要在时间轴上圈区间，跨场地转场还须扣掉路程并指出赶不上的那一段。仅多一列地址解决不了后者。在 `trials[题名]` 简述 `object / rule / output`，定案后把差别写进 `spec.difference`。没有授权历史就只说明比过哪些范围。

## 同一题怎么从普通工具变成值得追查的方案

[一位剪辑师的原帖](https://community.adobe.com/questions-729/help-relinking-hundreds-of-files-with-identical-names-1410741)说，自己一直在一台机器上工作，交给另一位使用不同系统的人时，几百个重名文件可能接错。逐个改名代价大。这里有具体对象、交接时刻和已有办法。**原帖只证明这位用户的经历。** “软件只看文件名”是发帖人的理解，不能当现行产品事实。

| 同一道题的变化 | 下一步怎样选 |
| --- | --- |
| 弱化成“素材管理中心” | 扫盘、分类、缩略图和数量图表都能做。若两个同名镜头对调，已连接数仍是满的。删掉这些外壳后，谁来发现接错？ |
| 追到“一键按属性重连” | [Adobe 已支持多属性匹配](https://helpx.adobe.com/premiere/desktop/organize-media/file-organization/locate-and-link-offline-files.html)，还可在交出前[归集素材并复制项目](https://helpx.adobe.com/premiere/desktop/organize-media/create-projects/copy-project.html)。先试这些办法。原盘可用且归集已解决，就淘汰该题。 |
| 再追到“项目已经交出，哪些看似正常的剪辑点要复核” | **待证设想**。若原盘暂不可得，手头确有可靠的旧版参考画面和剪辑点对应关系，可把同一剪辑点的参考帧与候选帧并排，点一个候选预览所有受影响的片段。由接手人确认，未定项保留待核位置。先不直接改写工程。 |

借[机会树的同题比较](https://www.producttalk.org/opportunity-solution-trees/)，分别在**交出前改变输入、处理中改变决定、交出后定位后果**三处找解法。只保留用户原帖能证明且仍未解决的独立任务。例中若用户只有一份已损坏的项目，拿不到任何可信参照，第三种也可能不成立。若目标是交出可直接续剪的项目，仅列待核位置仍没做完。把重连及接收方重开确认都算进比较。

**向别的行业借一个动作，再反过来查同行。** 按 [IDEO 的类比法](https://www.designkit.org/methods/analogous-inspiration.html)，将“一个源片段被多处引用”类比为 [Excel 追踪从属单元格](https://support.microsoft.com/en-us/excel/display-the-relationships-between-formulas-and-cells)。但 Premiere 已能[定位所有引用的时码](https://helpx.adobe.com/premiere/desktop/edit-projects/change-clip-sequence/find-clips-in-a-sequence.html)和[并排比较画面](https://helpx.adobe.com/premiere/desktop/get-started/source-and-program-monitor-adjustments/compare-edits-to-clips-in-the-program-monitor.html)。再删掉“能跳转”和“能对看”这两条优势。只追一个问题，接手人能否在改动前一次看清换源对所有切入点的影响，减少反复定位和试换？若熟手用原工具组合操作同样方便，就放弃这条路线。

**让设计先遇上最难的一笔。** 虚构两条同名、同起始时码的素材，首帧都是黑场。一个源片段用在片头和片尾，两个候选在片头切入点都显示舞台，片尾切入点分别是谢幕和空台。旧版参考画面是谢幕。只核首帧或只核片头都会漏掉差别。若片尾参考也缺失，两条都保留为候选并指出缺哪一帧，别承诺自动判对。这个样本只用于推演，不能证明行业频率或实测收益。

## 把最容易推翻的假设先算清

借 [PM Skills 的假设排序](https://github.com/phuryn/pm-skills/blob/main/pm-product-discovery/skills/prioritize-assumptions/SKILL.md)，优先核实“一旦错就没人需要换”的未知项。上例先核实交接后还有没有可对齐的参照，再考虑怎样比较画面。规则问题可先手算，操作问题可按 [Shape Up 的流程草图](https://basecamp.com/shapeup/1.3-chapter-04)只画所在位置、可做动作、到达结果。无需先做三套产品。

复用 `brief.json`，把已知与推测分开写。下列是写法示意，没有试走过的值不填。

- **原文所见**放进 `sources[].finding`。当事人报告的条件、维护者确认的原因、目标版本能做的事分别归给各自原文。`need_url` 指向 `demand.signals` 中仍未解决的当事人原帖，`peer / url` 原样沿用同一条原帖中的 `workaround / url`。优先用同条件下损失最小的手工方法。
- **尚待推翻的判断**写进 `trials[题名]`。例如 `tradeoff` 写“需要接手人准备与当前剪辑一致的参考片”，`switch_if` 写“用现有属性和旧路径就能把冲突组全部正确接回，且无需追加核对”。前者是代价，后者是放弃条件。
- **实际走过的路径**写进 `evidence`，注明手算、线框试走或实际操作。先固定 `task / sample / metric / gain` 和完成标准，再记 `before / after`。手工仍可完成就别记为受阻。若用错误数，把错误、遗漏和未处理项的判法先定好，不能靠全部留待核对取胜。基线拿不到就补查或说明 `exclude`，不得用理想操作数充当观察。

## 换过去，眼前这批就能受益吗

沿 [Moesta 对换用经历的追问](https://www.intercom.com/blog/podcasts/podcast-bob-moesta-on-jobs-to-be-done)，找出旧数据怎样带过去、谁愿意再用一次。[NN/g 的备份向导反例](https://www.nngroup.com/articles/measure-learnability/)说明，初次容易上手的逐屏指导也可能让熟手每次都得走完相同步骤。按[完整任务原则](https://www.gov.uk/service-manual/service-standard/point-2-solve-a-whole-problem)把准备、交接和接手方补救都算进去。先确认某个设置到底能沿用多久。每换一份表都要重新映射，就把映射算进每单。

**算出值得改哪一步。** 假设旧路径每单 6 步，新路径先映射 8 个字段，以后每单 4 步。做 4 单才抵平，第 5 单开始节省。若这批只有 2 单，新路径要 16 步，旧路径只用 12 步。保持每单 4 步，首次准备最多只能用 **3 步** 才能净省。先试直接读现有模板，让人只确认歧义列。拿缺列、同名异义的表核实能否守住 3 步且不误配。做不到就沿用旧办法或换解法，别拿想象中的后续订单摊销。

新计划用步数比较时，必须用[`switching` 对照](research-review.md#本批要做几笔)让这个判断进入排序。只有一笔可靠记录就按这一笔从头算。步数只能说明操作量，不能推断节约了多少时间或用户一定会换。

制作委托按[操作规程](lifecycle.md)走 `start → scout → shortlist --explain → rank`。遇到接近或可疑的结果，用 `shortlist --explain` 只追查能反转选择的一项。已核任务失败就换下一项，全部失败就换问题来源。唯一指定题没有合格解法时说明阻碍。选定后沿用这笔样本，把**为什么选它、哪项决定最容易错、结果由谁接着用**带到[功能规划](capabilities.md)和[界面设计](ui-playbook.md)。成品按原口径复核，纸面优势不等于实际改善。
