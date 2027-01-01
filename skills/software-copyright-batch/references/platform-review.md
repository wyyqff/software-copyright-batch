# Windows 桌面与本机服务验收

适用于真实的桌面程序或本机服务。先看用户允许的范围。只审查记录时不启动程序。获准实测时用已审查的入口、小量虚构样本和隔离数据目录。全程不在真实业务库做变更。若只有网页截图、缺少目标设备或无法部署，列出缺口，不把浏览器回放算作原生实测。

## 先决定怎样运行

| 使用情境 | 选择与反查 |
| --- | --- |
| Windows 单机 | 优先解压即用。核对系统版本、CPU 架构、运行时和原生 DLL。[.NET 单文件](https://learn.microsoft.com/en-us/dotnet/core/deploying/single-file/overview)可能仍依赖系统运行时。[Windows App SDK 自包含部署](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/self-contained-deploy/deploy-self-contained-apps)另核配套文件。需安装时写清前提 |
| 原生窗口或混合应用 | 结合[微软 UI Automation](https://learn.microsoft.com/en-us/windows/win32/winauto/entry-uiauto-win32)与 [FlaUI](https://github.com/FlaUI/FlaUI)检查焦点、可见名称、控件值和键盘操作。不使用桌面输入。对原生文件框、托盘、系统缩放等尚未覆盖的交互列出限制。[Electron](https://www.electronjs.org/docs/latest/tutorial/automated-testing)核启动的桌面进程及其窗口。[Tauri](https://tauri.app/distribute/windows-installer/)核 WebView2 和离线运行前提 |
| 本机服务或数据库 | 明确启动器、绑定地址、依赖、测试库和退出方式。按[服务健康检查](https://learn.microsoft.com/en-us/aspnet/core/host-and-deploy/health-checks)区分进程存活与业务可用。用一笔样本保存再读回。冲突测试用自有测试端口，不占用既有服务。关闭只处理本次启动的实例 |

## 实测一次完整工作

以下平台步骤统一受[代码隔离边界](windows-offscreen.md)约束。用新进程直接加载发行程序的视图、导入和命令路径，重新打开文件验证结果。字段中注明“程序集内启动”或“系统启动”。若后者未测，不得互换结论。

1. 用中文带空格的独立路径和普通账户从发行目录冷启动，检查工作目录变化、只读安装位置下的数据保存、字体与按钮显示。桌面缩放记录实际值。承诺断网可用时核实网络确实已禁用。[Windows 沙盒](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/)默认允许联网。记录真实测试条件，未测系统不外推。
2. 逐项对照[业务结果](capabilities.md)。新计划参照[功能完整性](utility-depth.md)让交付物进入下一流程，复用原有记录。一个样本可覆盖多项。检查修改引起的下游变化，制造一次无效输入，核实之前的有效结果未被污染，改正后重新核实输出。按[视觉复核](visual-plan.md)查看实际窗口、弹窗、空白、异常和恢复画面。保留选题时约定的同题样本，另记原生的操作数、错误或可达性与现场依据。
3. 在正式工作区的隔离测试副本保存一项可识别的值，切到演示区修改并重置。完全退出后重开正式区，核实原值仍在。若承诺备份恢复，按产品支持的方式恢复到隔离副本再核同一记录。SQLite 参考[在线备份](https://www.sqlite.org/backup.html)与[损坏案例](https://www.sqlite.org/howtocorrupt.html)，不要在写事务进行中只拷贝主文件，也不要删除关联日志。
4. 从成品解压到另一处空目录，启动前核对下方 `--copy`。再从新位置走一遍核心路径，检查缺失依赖、旧缓存和退出释放。[Tauri 中文名称打包问题](https://github.com/tauri-apps/tauri/issues/3081)及 [.NET 解包目录部分文件被清理](https://github.com/dotnet/runtime/issues/3830)是历史反例，按当前版本复核，不预设故障仍存在。

## 把一张图用对地方

- 在 Windows 上，先准备有授权的隔离数据。默认以代码读取自己的视图，使用[离屏方法](windows-offscreen.md)。明确另行委托单窗采集时才查[窗口采集](capture-window.md)。已留好图不必补跑。改址、换批、换型号这类场景，要看同一个对象的原值、调整值、对邻项的影响和交出去的文件。不要混用预览与已应用的结果。
- 用[证据定位](native-index.md)从已有控件表定位业务值。先核对图号和对应对象。同一位置的拒绝与恢复共用一次操作链，但必须分别展示有效状态。数字相同的另一条记录不会证明该对象未动。锁定、预留或上限这类条件，必要时撤掉一项再推演一次。
- 用代码核对快捷键映射、控件可用性、返回目标与当前对象。在 `keyboard` 填写验证层次和未覆盖的焦点、实体键盘行为，禁止发送系统输入。有自绘表格或画布时，另看键盘可达的等价操作。窄窗按实测逻辑尺寸与缩放检查界面，保留原始像素，不把缩小截图当作缩放测试。已有同一任务的控件表时用 [window-fit](windows-utility.md) 同时定位贴靠后消失、缩窄、越界以及恢复后内容变化的控件，逐项看图判断。
- 导出后重新读取关键行、版本和标识。导出有域、组、楼层或机位等作用范围的编号时，特意放两条编号相同、范围不同的记录。检验变更表只包含该改的对象，完整表仍能区分两条记录。见[分享、复核和再编辑](export-review.md#先分清分享复核和再编辑)。

## 让记录和文件互相印证

沿用[项目清单](commands.md)的 `project.json`、`checks` 和 `images`。入口填实际程序或服务启动文件。由助手在核实文件及测试范围后执行，以下示例中 `$C` 为项目记录目录，`$spec` 为本项 `spec.json`，`$copy` 为刚解压的 `02_软件本体`。所有路径都指向本机已授权的独立目录。

```powershell
$C = Join-Path $W 'batch/cases/alpha'
$spec = Join-Path $W 'plans/alpha/spec.json'
python -B scripts/flow.py visual $W --platform --id alpha
python -B scripts/flow.py checklist $W --platform --id alpha --init
# 由助手根据实际观察补完 platform.json 与重复复核
# 需要核手册时，同步核验平台实录和版本，按章节比对实测读数
python -B scripts/manual_review.py $C --platform --spec $spec --json
# 若只委托核验平台记录，上一步换成 python -B scripts/platform_review.py $C --spec $spec --json，核完即停
python -B scripts/batch.py build "$W/batch" --mode native --only alpha
python -B scripts/flow.py deliver $W --platform --only alpha
# V4 解压本次 ZIP 到新目录，$copy 指向其中的 02_软件本体
python -B scripts/platform_review.py $C --spec $spec --copy $copy --receipt "$C/delivery.json"
# 由助手从副本实际启动、复测、退出，另存 $C/unpacked.json 后再核验原包
python -B scripts/flow.py handoff $W --platform --only alpha
```

`checklist` 可重复指定已授权的 `--peer`。有旧记录时去掉 `--init` 对照当前模板。独立命令 `platform_review.py --template` 只在终端输出范围、摘要及空白记录。已有记录保留原件。V4 新项目带 `--spec`，核对规格名、版本、逐项预期、演示隔离和所有页面证据。旧规格按 `features` 核对。已有软件缺规格时省略 `--spec`，仅按手册章节核对，不能宣称已验证全部功能。

| `platform.json` 字段 | 依据 |
| --- | --- |
| `reuse` | 按[重复复核](reuse-review.md)逐项解释命中依据。缺失源文件时先补齐，不能只写已查看 |
| `stamp` | 模板从项目配置、入口、源码、运行依赖、手册图、所选规格与同题对照计算。变化后查清差异，重测受影响部分，保留前后记录，禁止只换摘要 |
| `kind`、`environment`、`runtime`、`launch` | `desktop` 或 `service`，真实系统与缩放、部署前提、实际冷启动过程。服务另填 `service.ready` 的样本回读值、`conflict` 的端口占用响应和原实例状态、`stop` 的本次进程退出与端口释放情况。V4 服务再逐项填写 `service.verdicts` 下同名结论 |
| `results` | 每项给出 `image` 原图名、`control` 控件名或行列、`observed` 现场输出。多个值可共用一张图。例 `{"image":"03.png","control":"排期表第2行检票口","observed":"西侧"}`。先读取实际值，再与规格比较 |
| `failure`、`transition` | `invalid` 写错误输入，`message` 写可见错误，`feature` 指向对应能力，`corrected` 填纠正后的实测值。V4 选择一条有真实联动的流程，将 `feature` 设为该流程的核心能力，按下方示例记录联动 |
| `restart`、`workspace` | `method` 写完全退出和重开方式，`before` 与 `after` 分别抄录正式区同一字段的原值，逐字相等。`demo` 和 `reset` 分别记录演示区修改和重置后的字段值。V4 三个业务值经 NFKC 归一化并去除空白后仍须互异，保留符号、小数点和大小写。功能名或“保存成功”不能充当实测值。已有演示修改或重置截图时，原图名分别填 `demo_image` 或 `reset_image`，无图留空。无演示区的旧项目用 `null` 并说明范围 |
| `visual` | V4 复用界面规划，按手册截图清单的顺序关联操作前后及异常恢复。观察与处理结论由评审填写 |
| `advantage` | V4 的 `topic` 有值时，脚本按 `brief.json` 中的同一任务、样本、指标和最低改进量核对。模板带出 `metric` 和首条流程核心能力 `feature`。实际在隔离的正式区完成后才填 `workspace: "formal"` 和与该能力 `results` 一致的 `image`，不得用错误现场、演示或重置画面。`record` 写依据，`observed` 填实际步数、错误数或是否受阻的整数值。计步时另填 `actions`，从同一起点到结果逐个列出实际操作，排除单纯等待 |

## V4 用同一笔样本检查联动

按手册顺序复用 `visual.states` 的四张图。每张都核同一对控件，记录实际输出。以下仅举例，`failure.feature` 是“安排班次”，业务拒绝冲突时保留晚班和西侧检票口。

```json
{
  "linked_feature": "更新检票口",
  "before":    {"main": "午班", "linked": "北侧"},
  "after":     {"main": "晚班", "linked": "西侧"},
  "error":     {"main": "晚班", "linked": "西侧"},
  "recovered": {"main": "早班", "linked": "东侧"}
}
```

把这组字段放在 `transition`。先让核心和下游结果都发生变化。拒绝无效输入后，逐项核对两者仍等于上次有效值。可参照 [SQLite 的原子提交原则](https://www.sqlite.org/atomiccommit.html)另核实际持久化。纠正后换一笔有效输入，使主结果可辨，两个字段分别核对预定结果和恢复图。V4.0 的两项 `results.image` 均指向 `visual.states.recovered`。V4.1 未指定 `factor` 时，两项可共同指向 `after` 或共同指向 `recovered`。以实际达到约定结果的同一幕为准，不拼图。即使在“晚班／西侧”已完成日常任务，仍须保留后面的拒绝与纠正观测。`failure.corrected` 始终对应纠正幕的主值（此例为“早班”）。同时核对独立影响因素，不假定同一班次总有同一检票口。真实界面无法观察某一项时另选可核实的联动路径，仍缺证据就标明缺口。

**V4.1 的条件与受保护对象。** `linked_feature` 必须对应本流程 `effect`。`preserve` 和 `factor` 选用方式见[业务能力](capabilities.md)。有声明时四幕模板会多出对应空栏，按实际画面逐字记录，不能抄预期。`preserve` 四次都应保持原值，`factor` 到纠正时才改变。若指定了第二条件，选主值恢复到初值、下游结果因该条件不同而改变的样本。例如上表改用“早班，一号站台，北侧”作起点，纠正时“早班，二号站台，东侧”。纯输入条件不进入 `results`。若 `factor` 引用独立能力，核对该能力的实际结果。指定 `factor` 时主值与联动值必须在纠正图中共同达到预期。`advantage` 的核心结果图不得早于该流程下游结果图，不能把起点或拒绝现场当成功。

有当前版本的 `platform.json` 且四幕实图完整有序时，`visual --platform` 可标出变更与纠正过程。缺少状态时仍可先看手册图，不能据此认定已验收。

## V4 从本次交付包解压复测

借鉴 [PowerToys 验证流程](https://github.com/microsoft/PowerToys/blob/main/.github/skills/powertoys-verification/SKILL.md)，每测一项就保存操作、现场结果与依据，再给结论。服务三项和解压复测的结论初始留空。实测符合预期填 `pass`，结果不符填 `fail`，区分产品缺陷和清单错误。无法执行填 `blocked`，写明具体障碍，例如远程桌面断开导致无法输入。后两种都保留记录，解决后重测。脚本按明确结论核对，不从描述猜测是否通过。

1. 启动前用上方 `--copy` 加 `--receipt` 核对独立副本、当前交付回执、输入摘要和软件清单。只打印空白实测模板。保留 `kind`、首条流程核心能力 `feature`、包摘要 `zip_sha256` 和绑定本次回执、规格与原实录的 `stamp`。
2. 助手从解压目录实际启动，在 `launch` 记入口与启动现场。按首条流程的同一样本操作，在 `observed` 填实际读回的业务值，再与原实录对照。在 `stop` 记退出结果，服务另核端口。最后填 `verdict`。缺少观察的字段留空，不从规格或旧记录抄答案。
3. 助手将记录另存为 `$C/unpacked.json`，原失败记录留在内部。换包或依据变动后重新解压复测。运行 `handoff` 核对原包与本次实录，并放到[本机交付目录](lifecycle.md#本机交付位置)。只检查时用 `verify-delivery`。只有实测结论为 `pass` 且业务值与原实录一致才通过。`platform.json` 和 `unpacked.json` 均留在内部，不进 ZIP。

已有 `batch.py init $B` 创建的独立桌面或服务目录，其记录在 `$B/cases/<id>`，上述 `flow.py` 命令使用 `$B --standalone` 代替 `$W --platform`，`batch.py build` 直接使用 `$B`。V3 或无规格项目只用 `--copy` 比对，不传 `--receipt`，无规格再省略 `--spec`。解压记录核对和实机运行必须分别完成。原生路线不自动生成软件设计说明。

缺项时退出码非零。成功只说明记录、所选文件与摘要相符。`--copy` 另核一份独立解压目录的完整文件集合与内容，不接受附加文件、链接或硬链接到原件。脚本不启动程序，不连接服务，不识别图片中的数值，不证明测试亲历、依赖完整性、原创性或登记资格。`platform.json` 留在内部验收目录。
