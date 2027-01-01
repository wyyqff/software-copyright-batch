# 从验收记录整理内部初稿

只调用本 Skill 即可。助手完成阅读、填表、配图、排版和复核，不把配置交给接收人填写。按[原作者业务研判方法](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/947d5963194bfda8ce57b8b454b486f13359dee4/software-copyright-materials/references/business_understanding_rules.md)先理解业务。仅在明确委托原版流程时，再走[原版桥接](materials-bridge.md)。只要求核查现有文件时走[只读 PDF 核对](pdf-audit.md)，保留原稿。

## 先锁定一个版本

1. 从已验收的解压副本或对应构建确定软件全称、版本、入口、运行文件和源码。核对[当期登记条件](registration.md)。记录能核实的产品事实与仍须当事人确认的事项。只获准做材料时不要改程序来迎合手册。
2. 读 README、真实需求或设计记录、界面、数据流和关键源码。遇到文档打不开、只有录屏、缺后端、没有运行授权等情况，列明缺口。不要把竞品具备的功能写到本项目。
3. 沿一项实际任务核对“输入 → 业务规则 → 可见结果 → 截图 → 源码位置”。复用规格、测试断言、导出结果和 `project.json` 的 `manual.chapters`。每章的 `image` 指向本版实机截图，`evidence` 指向实现该行为的源文件。失败与恢复共用同一份样本，避免额外编造操作或重复抄表。

例如，测试发现第 8 行的单位不兼容。核实程序究竟拒绝整批还是仅跳过该行，检查存储结果，再写怎样找到、改正并重新导入。若只看到报错，仍无法断言其他行均已保存。示例仅说明核对方法。

## 同一份事实分别写给谁

| 产物 | 助手如何整理 | 哪些地方易错 |
|---|---|---|
| 填表参考 | 按[字段说明](commands.md)写目标用户要解决的任务、输入、规则、结果及限制。技术特点落在实际实现，环境取实测事实。按[名称和版本规则](registration.md)全文比对 | 不把测试机当作原始开发机，不从文件时间猜完成日期。工具按 `source` 清单统计行数。清单不全时标明待核，不能把节选量当作软件总量 |
| 源程序 | 对照[原作者选材方法](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/947d5963194bfda8ce57b8b454b486f13359dee4/software-copyright-materials/references/code_selection_rules.md)核实清单。选定真实完整文件和可复核的先后顺序，核对入口、核心规则、数据处理和结果输出，记录适用的许可。抽查首、中、末段能否回到对应文件 | 排除构建产物、密钥和无关样板。程序首尾应按确定的源程序顺序连续取页，不拼贴零散代码，不凑行数。源码交付另核授权，未获准时不用含源码的交付命令 |
| 图解操作手册 | 参考[原作者手册结构](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/ae8575086fc5bc3370328d93452c20903a2cce5a/software-copyright-materials/references/manual_structure.md)写使用场景、功能特点、运行条件和真实操作。每章从当前任务进入，沿屏幕上的实际控件名称交代输入限制、结果及纠错。图文用同一组脱敏样本。常见问题取自真实异常，术语取自产品界面 | 无账号的程序不添加登录章节。使用演示区的图须说明数据来源及切换方式，不展示身份或真实业务数据。未取得真实图时标记待补，不能用示意图冒充实测 |
| 待核事项 | 使用包内 `权属与经办变量.json`，保留结构和空值。另在本机脱敏记录中区分代码、文档、申请材料的实际制作方式 | 不把接收人推断为作者、申请人或受让人。版本、主体、日期与开发方式按证据复核，不代填声明。证件、签章、表单账号和原始协议不进包 |

## 补正和规则变化怎样处理

参考 [Copyright Forge 的补正分流](https://github.com/Rodert/copyright-forge-skill/blob/main/skills/copyright-forge/prompts/correction/workflow.md)和[规则变化核查](https://github.com/Rodert/copyright-forge-skill/blob/main/skills/copyright-forge/prompts/rules-update/workflow.md)。先固定送审副本，按[登记前分流](registration.md)核通知类型和状态。逐条对应到原句或页码、当期依据、软件事实和需联动修改的文件。更名同步核界面、手册、页眉、填表参考与版本。跨版本变更先找对应构建。缺证列待核项，只要建议时不改副本。

[经办人反馈的 AIGC 检出率高](https://github.com/Fokkyp/SoftwareCopyright-Skill/issues/47)和[另附 Git 记录的个人经验](https://github.com/Fokkyp/SoftwareCopyright-Skill/issues/34#issuecomment-8177473878)均属个案，不能据此设定通过阈值或必交附件。先核通知指向程序、文档还是两者，分别对照该版制作记录。只按本件要求补证，不默认索要完整仓库或开发日志，不外传材料测分，不凭分数改写制作经过。

规则变动要分清发布日期、实际生效日和适用项目。将旧口径、新证据和受影响环节放在同一条记录。出现冲突优先核实登记机构当次说明。原作者工具更新后先查[接口差异](materials-bridge.md)，不让第三方模板代替当次表单。

## 检查与交付

先用 `python -B scripts/manual_review.py "$C"` 对照[手册复核表](manual-review.md)。已有同版桌面或服务实测记录且获准读取时，加 `--platform` 和实测时所用的 `--spec`，核对同图读数与疑似对调的章节。只审底稿沿用默认范围。再按[重复复核](reuse-review.md)查是否混用其他项目的说明。检查有无未实现功能、无关名称、图文错配、残留占位文字和虚构附件。参考[上游的手册修复](https://github.com/Fokkyp/SoftwareCopyright-Skill/pull/41)，只引用确实存在且随本次交付的文档。行业术语看上下文，例如设计软件中的“模型”可能正是用户操作对象，避免机械替换。

按[操作规程](lifecycle.md)执行已授权的阶段。可信离线项目的 `run --mode native` 核页通过后，默认 `deliver` 每款单独一个中文 ZIP，核对可编辑稿、源程序和带实机图的手册 PDF。只有需要补充数据结构、接口或非可视流程且有依据时才加 `--design`。桌面和服务端按实际平台验证。无 Word 实测、缺页或图片缺失时标清范围，保留可审读部分。勿把内部交接包当作正式提交文件。

对照接收人拿到的解压副本，抽取一处最容易混淆的操作。若手册说“只导出选中对象”，从产物读回一个选中项、一个被排除项，再对照截图中的范围和手册文字。证据只有文件名或按钮时，先查真实内容，结果不明就缩小描述。四次操作的复盘页、控件表、测试辅助代码和导览样例都留在评审区。手册只用该软件、该版本的获准原图，不把离屏图写成真实用户操作。修改手册后，从最终包里核对对应可编辑稿和 PDF 同一处是否都已更新。

依据 [Office 文档工具曾误报成功的案例](https://github.com/anthropics/skills/issues/1770)和 [PDF 成品复查方法](https://github.com/openai/plugins/blob/main/plugins/data-analytics/skills/build-report/report-to-pdf/SKILL.md)，打开实际生成物。网页和原生独立包均将手册 PDF 中渲染的图片区与各章已核原图逐一对照，以提示错图、变形与明显遮挡。缩略图无法可靠分辨细小文字与相近状态，仍需核对实际读数。核对最终排版的页眉、页码、首尾页、跨页图片和源程序长行，确认截图图注紧邻对应操作。按[中心所需文件](https://www.ccopyright.com.cn/index.php?optionid=1080)另核拟交存的那份文档及程序的页数、行数和连续性。审核件中的图解手册若不满足本次交存要求，标记待调整。改动程序、样本或名称版本后，重测受影响的流程，更新相关截图、文稿与页码，保留旧版副本，重新校验对应交付包。
