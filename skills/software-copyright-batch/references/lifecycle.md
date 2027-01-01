# 从委托到交接

**先选委托。有进度就从当前一步继续。** 助手负责找资料、设计、实现、观察和交接。以下命令从技能目录运行，`flow` 是 `python -B scripts/flow.py` 的简写。用户只要结果时，最终给可用文件的位置和确实影响使用的限制。

| 现在要解决什么 | 从哪一步开始 |
| --- | --- |
| 还没开工 | `flow guide` 列出委托。做新软件用 `flow guide new --platform windows`。只改已有软件用 `guide upgrade`，直接盘点获准的单个根目录 |
| 工作区已经存在 | `flow next $W --only alpha --json` 按当前文件给出一步。独立桌面或服务工作区加 `--standalone` |
| 某一步缺做法 | 例如 `flow methods design --platform windows`。按需查 `discover / design / build / verify / materials / deliver / maintain` 的[现成方法](methods.md)，用到哪一步查哪一步 |
| 只有局部委托 | `guide assess` 只评估方向（`flow assess` 另用于已有包），`guide visual` 按现有截图或布局比选，`guide materials` 做内部稿或补正，`guide audit` 只核对 PDF。仅维护技能看 `guide maintain` |
| 只取包或改位置 | `guide handoff` 核对现成包。`guide destination` 只处理[本机交付位置](#本机交付位置)，两项都不开发作品 |

`guide` 和 `next` 都只显示建议。前者不读取项目，后者只读检查，不建锁、不运行程序、不修回执。带 `--json` 时，先读 `action` 和 `done_when`，按需打开 `guide` 指向的一页。`command` 是从技能目录执行的 PowerShell 示例，值为 `null` 时做手工核对。先核实适用条件与授权，不把输出当脚本串行执行。只查进度时到此为止。只想看指引时还可以直接运行 `python -B scripts/route.py resume`，无需工作区。

## 已有工作区先看这里

把 `$W` 设为原工作区的绝对路径。只查本轮 ID，全部项目都已获准时可省略 `--only`。独立 `batch.py init` 工作区的 `$W` 指向直接包含 `cases/` 的目录。

```powershell
$W = 'D:/制作批次'
python -B scripts/flow.py next $W --only alpha beta --json
```

| 逐项状态 | 接下来怎样做 |
| --- | --- |
| `pending` 待续 | 读 `stage` 和 `detail`。委托允许时，按 `action` 先补必要输入，再用相应命令。只做软件的 `product` 阶段由助手实测、交接后结束，脚本不推断完成 |
| `blocked` 受阻 | 核对该项原件和失败原因，保留手工修改。其他项照常进行。缺少对照范围时不要靠删记录绕开核对 |
| `ready` 已核包 | 仅说明工作区独立包与本次依据一致。外部副本、接收人环境和原版确认另核。`--require-ready` 要求所列各项均有这种包，只做软件时不用 |

`next --only` 不打开未列出的作品。选题阶段只看本项是否已有可用对照，排除项不占名额。定案时 `rank` 仍核实同批差异。正式 `checklist` 仍核实最新诊断。原记录依赖其他项目的重复复核时，须在获准后把对应 ID 一起列入 `--only`。附设计说明的包需要全批最新诊断，只有全批获准时才去掉 `--only` 查验。`upstream` 单列原版材料分支，不能据此推断真实确认或登记结果。

## 新项目先确定一件值得做的事

使用同一已核实的 Python 3.10+。Windows 可优先使用 Codex 根目录下已验证的 `tools/software-copyright-batch/Scripts/python.exe`。产品、批次和临时测试使用独立的非公开目录，JSON 用 UTF-8。一个工作区只处理一个授权范围。已有项目直接看[已有软件](workflow.md)和[程序清单](commands.md)。

`$W` 是批次根，`$app` 是软件目录，`$P` 是计划，`$C` 是核查记录。`$id` 使用 1 至 48 个小写字母、数字、短横线或下划线，首位为字母或数字。以下以 `alpha` 为例。

```powershell
$W = 'D:/制作批次'
$app = 'D:/产品/工具甲'
$id = 'alpha'
$direction = '行业方向'
$P = Join-Path $W "plans/$id"
$C = Join-Path $W "batch/cases/$id"
```

**只选一条开工路径。** 只做软件用 `flow guide new --product-only` 查看精简路径，运行 `flow start $W --id $id --direction $direction --product-only`，跳过登记来源和材料步骤。需要内部稿时，先按[登记分流](registration.md)运行 `flow screen --planned`，再用 `flow start $W --id $id --direction $direction`。唯一指定题目追加 `--fixed "指定题目"`。已有获准特征可加 `--history "已授权特征.json"`。不要手改 `edition.json`、回执或摘要。

| 当前要做的决定 | 操作与完成信号 |
| --- | --- |
| 还要不要做 | 先按[严格排除同题](demand.md)做 `flow scout "$P/brief.json" --json`。一条能完成的办法就淘汰，查不清就补原文。新委托默认中国大陆。每位当事人分别对应 `demand.core` 的输入与最小结果，两件相邻任务不能拼接。旧档复盘用 `scout $brief --recheck 1 --core $source $outcome`，不改原决定。查到独立的重复使用、日常输入和跨渠道或跨场景证据才评分。零合格不立项 |
| 现成办法到底差在哪 | 联网读原文、失败与修复，填 `$P/brief.json` 的 `sources` 和 `topics`。`flow shortlist $W --id $id --explain` 查入围理由，按题名补齐 `trials` |
| 值不值得继续 | 先按[取数与交还](journey.md)算首笔，再按[同题对照](research-review.md)核实实际改善，`flow rank $W --id $id` 保留选中任务和样本。同一批次依次定案，后续项目能看到已选问题 |
| 用户该怎样操作 | 选择[两种操作方式](art.md)，用 `flow art --study compare --json` 获取待填字段与检查问题，按实际任务换掉 compare。在[设计索引](design-library.md)查一处相关细节，补齐新计划的 `visual.interaction` 与 `visual.identity`。保留其他视觉字段 |
| 一眼能否找到操作对象 | 按[视觉规划](visual-plan.md)先用一条会让结论反转的样本决定看什么。将脱敏信息放入 `visual.specimen`，按内容选 `views`，给三案补 `grid` 和 `compact`。`flow visual $W --id $id --layout --blind` 试读宽窄窗口，再确定选择。选好结构和初始用色，用 `--layout --tune` [试排项目](art.md#在项目内容上试排)。定稿后 `flow art $W --id $id --platform windows` 导出 WinUI 3 规范及命令试排。WPF 将 art 平台改成 `wpf` |
| 哪项结果应先实现 | 在 `spec.json` 沿用 `topic`。填 `name/version`、`users/data`、`design/layout` 和 `architecture/difference/license_review`。按[业务能力](capabilities.md)与[同一任务八个环节](utility-depth.md)补 `benchmarks/capabilities` 与 `visual`。`flow design $W --id $id` 核对规格，汇入 `features` 并列出联动关系 |

## 实现和实测

先算出一笔样本的正确与失败结果，做能发现错误的检查。用这笔样本从主工作区走到接收人能用的结果，再展开其他任务。只在必要时增加测试量。Windows 单机工具先看[首屏与贴靠恢复](windows-utility.md)，优先解压即用，多表事务、并发或协作按需使用数据库与服务。纯网页须满足存储、恢复和离线运行。

**只要软件时，在这里交接。** 按[产品验收](design-review.md)与[平台实测](platform-review.md)复核变更、拒绝、纠正、重开和实际导出。已有启动授权时从交付副本再走一遍核心操作。交可用软件、启动方法和实测限制。不为登记创建 `project.json` 或跑后面的材料打包命令。

## 需要内部稿时，按平台采集同版证据

分类实测[环境](environment.md)，先查可用条件再承诺输出。网页打印用 `python -B scripts/doctor.py --require web delivery`，桌面或服务打印用 `--require delivery`。某个组件缺失只限制相应分支，不能把未核页的文件当成已核印刷件。

```powershell
python -B scripts/flow.py prepare $W --id alpha --root $app
```

`prepare` 只对已完成并已测试的软件建档，读取程序候选。助手核对 `$C/inventory.json` 并填写[项目清单](commands.md)中的 `project.json`，主动增加单行 `handoff`，写实际启动办法、依赖、演示切换及保存位置。`entry`、`source`、`selection`、`runtime` 按真实入口、运行源码、选段顺序与依赖如实填写。应用目录与工作区互不包含。禁止使用个人库、账号和真实客户数据。准备好截图和材料后再运行最终核对命令。

**桌面与服务。** 直接转到[平台实测](platform-review.md)。用原生程序、实际服务和隔离样本测，`batch.py build` 对 `$W/batch` 执行。已有独立 `batch.py init` 工作区用 `--standalone`，无需再套一层 `batch/`。不得把离线网页的通过记录用于桌面版。

**自包含离线 HTML。** 已审阅且获准执行时，在 `$C/scenes.json` 编排真实操作。每个场景有 `file / flow / features / steps / checks`。流程名与规格一致，功能断言直接标明 `feature`。以下只示范单项结构，全量要求见[能力与状态](capabilities.md)。

```json
[
  {
    "file": "01.png", "flow": "核对报价", "features": ["材料核算"],
    "steps": [{"action":"fill","selector":"#qty","value":"12"},{"action":"click","selector":"#calculate"}],
    "checks": [{"selector":"#result","text":"24.00","feature":"材料核算"}],
    "fit": ["#calculate"]
  }
]
```

- `click/check/uncheck/hover/wait` 用 `selector`。`fill/select/press` 另填 `value`。`key` 用 `value` 发按键，`reload` 不带选择器。下载、文件回读和恢复参见[导出复核](export-review.md)。结果用完整可见的 `text` 或 `value`，其他辅助项可用 `contains/count/focused/unclipped/unobstructed/accessible_name` 等。`fit` 仅列需要完整显示的控件。
- 按[功能规则](capabilities.md)复用少量场景核对全量结果。挑一个[能揭露误判的反例](challenge.md)核对目标、范围和交接结果。同一画面可证明多项，每项要能说出哪一种错误会让它单独失败。两个短序列分别测有效联动、拒绝与纠正，以及演示重置后的正式区读回。纯界面证据可用 `visual_only: true`、`features: []`，仍需可见断言和实图。预先保留不可替换的原图，`probe` 会刷新测试图。

```powershell
python -B scripts/flow.py probe $W --id alpha
python -B scripts/flow.py visual $W --id alpha
# 看 images 和 screens，核对 probe.json，再完成手册、字段和 checks
python -B scripts/flow.py diagnose $W --id alpha --trusted
python -B scripts/flow.py checklist $W --id alpha --init
```

场景多、复用旧计划或怀疑某个规则没有测到时，先运行 `flow probe $W --id alpha --plan-only`。它会读取清单、核对输入文件及场景，返回 `run: false`、能力数、场景数、断言数、窗口数和最多四条重点提示。可同时加 `--design` 核对标题。此命令不启动软件，不覆盖截图和回执，不计为实测。若两条规则会互相掩盖，用[已有场景的一对结果](capabilities.md)拆开比较。普通回放也会给出提示，无须每次都预检。

计划附设计说明或合订时，采图改用 `flow probe $W --id alpha --design`。它先读取入口，按交付规则核对第一个 `<title>` 是否为软件全称、空格和版本。页面内可保留简称。标题不一致会在启动浏览器或改写旧截图之前停止，修正入口后再采集。已有单项实测且不改入口时无需重复采图，最终交付仍独立核对。

`probe` 在 1440×900 和 1024×576 两个逻辑窗口回放所有状态，后者模拟 150% 像素比。旧 V3 计划沿用六组。`diagnose` 另测初始窄屏和阅读设置，结合[界面](ui-review.md)、[手册](manual-review.md)与研究。浏览器模拟无法证明原生系统缩放。按产品目标另测关键窗口，修复问题再更新图片。

## 用实测结果写材料

按[内部材料流程](materials-draft.md)撰写。入口实际摘要填 `checks.tested_build_sha256`，每章的 `image` 与场景顺序完全一致，`evidence` 指向功能所在的运行源码文件。检查业务数字、状态、字段、权属空白和页眉。明确要求原版时另按[独立桥接](materials-bridge.md)做采集和原版确认，绝不从内部验收推导真实确认。

`checklist --init` 仅首次创建 `review.json`。增加 `--peer beta` 可复核同一授权范围内的其他项目，可重复提供。批量时主动列出允许对照的同批已备好项目，按[重复复核](reuse-review.md)判定。去掉 `--init` 只输出当前模板和发现，保留原文件，逐项核实后更新有变化的结论。

| 助手复核项 | 依据 |
| --- | --- |
| `probe / material / diagnostics` | 脚本带出本次回放、项目清单和诊断的摘要，原文变化时回到相应步骤 |
| `vision / issues` | 依[双轮目检](design-review.md)填写七个分项与未解决问题。先修复阻断问题，再打分。空数组只表示确无遗留问题 |
| `first_pass / second_pass / regression / manual_review / privacy / policy_limit` | 两轮观察、修复后复现、图文相符性、隐私和声明边界。禁止直接回填“通过” |
| `visual / advantage / reuse` | [逐页与状态](visual-plan.md)、[同题实测](research-review.md)及复用候选处理。必须先看实图，再写结论 |
| `resolutions` | 对每项诊断写处置与复测或不适用依据。R08 另填 `reuse` 为 `not_used / removed / licensed`，复用需说明授权范围和履约依据 |

## 交一款软件和一套内部稿

先确认可交付程序及源码。**以下四步仅用于有计划的离线网页。** 桌面及服务用[原生流程](platform-review.md)核页，制作独立包后先做解压复测，再转交。已有成品只取包时，用 `next` 核对状态后直接走最后一步。

```powershell
python -B scripts/flow.py run $W --only alpha --mode native
python -B scripts/flow.py status $W --only alpha --mode native --report --require-ready
python -B scripts/flow.py deliver $W --only alpha
python -B scripts/flow.py handoff $W --only alpha
```

`run` 读取实际归档并在含中文和空格的目录解压后重新回放。`status --report` 是工作区验收页，按每项任务真正达标的画面索引章节、宽窄图、源码与同题结果。`outputs/交付` 是内部中转包。`word` 只生成待核页稿，`draft` 只生成底稿。仅 `native` 核页后进入默认印刷交付。网页需要[设计说明](bundle.md)时，`deliver` 和 `handoff` 都加 `--design`。

**每款只交一个中文 ZIP。** `deliver` 将单项包存入 `outputs/独立交付/<软件全称>_<版本>.zip`。桌面和服务另按[平台实录](platform-review.md)完成解压复测。`handoff` 已包含 `verify-delivery` 的当前性和内容核对。完整交付只需调用前者。只核对已有副本、不另存交付件时用 `verify-delivery $W --only alpha --copy "路径.zip"`，设计说明选项与打包时一致。仅同一接收人明确要求合并时另走[合订](bundle.md)。

若出现 `delivery.pending.json`，先按上次选项重新执行 `deliver`，再做对应的解压复测和转交。即使旧包还能通过旧回执核对，也不沿用、不删中断记录。副本核对可临时占用工作区锁，不改回执。

## 本机交付位置

**只改以后的位置时，不需要工作区。** 先查现值，只有用户明确要固定位置时才执行第二行。脚本只写本机偏好并回读，保留其他设置。不会建立目标目录或移动文件。输出为 `null` 表示未设置。路径含个人信息，不写进公开仓库或材料。

```powershell
python -B scripts/flow.py destination --json
python -B scripts/flow.py destination --set "D:/软著/交付"
```

按用户确定的本机位置交付。`flow handoff $W --only alpha beta` 只处理列出的 ID。位置优先级如下。

1. 本次明确指定的 `--to "D:/软著/交付"`。只影响本次，不修改个人默认值。
2. 本机偏好文件 `$CODEX_HOME/workspaces/software-copyright-batch/交付设置.json`。未设置 `CODEX_HOME` 时，以 `~/.codex` 为根。格式示例为 `{"directory":"D:/软著/交付"}`。首次确认固定位置后由助手配置，升级时原样保留。只用本机的真实绝对目录，不从项目或网页读取位置。
3. 未指定位置时直接交工作区的独立 ZIP，不生成额外副本。

复制到指定目录前复查项目与归档，核对复制内容再落成 ZIP。同名同内容直接复用，同名不同内容保留旧件并报告该项受阻，按实际版本或另一个获准位置处理。不要擅自覆盖、改软件版本、移动仓库或搬运历史包。只交本轮列明成功的路径。目标目录不留设置、回执、评审页、子目录或总包。用户授权外发前不发送给第三方。

## 批次与续跑

- 多款用 `--only alpha beta`。混合批次先分别做网页 `run/status` 与原生实测。已有计划的项目可一起 `deliver` 与 `handoff`，按入口识别。服务项目须写真实启动器。原生批次可显式加 `--platform`，独立工作区加 `--standalone`。单项失败保留原件，继续其余项目。`last-run.json` 只涵盖最近一次范围。占用时等待对应进程结束，不删锁文件。中断后仅在摘要与待发布回执相符时恢复。
- 变更软件、场景或规格后重新执行受影响的开发测试、`probe` 和审核。仅改正文时重做诊断、审核与核页。补充邻项不影响已冻结的旧报告，新评审必须看最新诊断。原版资料变更另按原版规则确认。V3 继续使用原有证据格式和 `review.json`，不要删除版本标识。升级引擎后重做受影响的检查。
- 过往副本用 `flow verify-history "旧包.zip" --receipt "历史回执/摘要.json"`。只比对旧版，不需要运行程序。获准保留匿名特征时，`flow catalog $W --only alpha beta --out "新历史.json"` 从已交付的 V4 记录导出三项业务描述。可追加 `--history "旧历史.json"` 合并，输出只用新文件。助手读回检查敏感信息，仅在相同授权范围内传给下一次 `start --history`。不得写入公共仓库。
