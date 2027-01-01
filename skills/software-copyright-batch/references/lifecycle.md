# 操作规程

由助手执行下列动作。脚本负责可复算的检查，由助手联网、阅读、产品设计、开发和实机观察。命令在本技能目录运行，`python` 代表同一个已核实的 Python 3.10+ 解释器。Windows 可优先使用 Codex 根目录下已验证的 `tools/software-copyright-batch/Scripts/python.exe`。除用户指定项目外，产品、批次和临时测试分别使用独立的非公开目录。所有 JSON 使用 UTF-8。一个工作区只处理一个授权范围。

## 一　研究和设计

`$W` 是批次根，`$app` 是软件目录，`$P` 是计划，`$C` 是项目核查记录。`alpha` 为例，实际 ID 用小写字母、数字、短横线和下划线，以字母或数字开头。只为获准的新项目建档。已有项目直接看[程序清单](commands.md)。

```powershell
$W = 'D:/制作批次'
$app = 'D:/产品/工具甲'
$P = Join-Path $W 'plans/alpha'
$C = Join-Path $W 'batch/cases/alpha'
python -B scripts/flow.py screen --planned
python -B scripts/flow.py start $W --id alpha --direction '行业方向'
# 联网阅读原文，补齐 $P/brief.json 中 sources、topics
python -B scripts/flow.py shortlist $W --id alpha
# 按题名补齐 trials。遇到撞题、分数接近或优势很小时，在 shortlist 后加 --explain 看依据
python -B scripts/flow.py rank $W --id alpha
# 保留同题任务，先填 visual.specimen 与三套 options 的 grid 和 compact
python -B scripts/flow.py visual $W --id alpha --layout --blind
# 试读同一任务，决定布局，再补齐其余规格
python -B scripts/flow.py design $W --id alpha
```

- 开工按[方法清单](methods.md)和[登记分流](registration.md)核查。选题见[同题对照](research-review.md)。`start` 可附 `--fixed "用户指定的唯一题目"` 或 `--history "已授权特征.json"`。同一批次要先后 `rank`，让后续项目看见已选问题。调研、布局和实现可以独立进行。缺失某一项证据只影响该项。禁止手改 `edition.json`、回执或摘要来规避检查。
- `spec.json` 的 `topic` 沿用决策。`name/version` 写真实全称和版本，`users/data` 写使用场景和数据关系，`design/layout` 写视觉取舍和页面差异，`architecture/difference/license_review` 写平台、独有价值和实际授权。按[业务能力](capabilities.md)填 `benchmarks/capabilities`，按[视觉规划](visual-plan.md)填 `visual`。`design` 把独立结果汇入 `features`，列出要先打通的联动关系。完成规格不等于实现功能。
- 选型服从业务。Windows 单机工具优先解压即用，多表事务、并发或共享协作按需求选择本地数据库与服务，纯静态页面须能满足实际存储、恢复和离线运行。按[产品验收](design-review.md)做最难的路径，再展开其余任务。先用一笔样本算出正确结果和失败结果，写能发现错误的测试，再实现并验证。有实际需求才扩展测试量。

## 二　选择实测路线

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
- 按[功能规则](capabilities.md)复用少量场景核对全量结果。两个短序列分别测有效联动、拒绝与纠正，以及演示重置后的正式区读回。纯界面证据可用 `visual_only: true`、`features: []`，仍需可见断言和实图。预先保留不可替换的原图，`probe` 会刷新测试图。

```powershell
python -B scripts/flow.py probe $W --id alpha
python -B scripts/flow.py visual $W --id alpha
# 看 images 和 screens，核对 probe.json，再完成手册、字段和 checks
python -B scripts/flow.py diagnose $W --id alpha --trusted
python -B scripts/flow.py checklist $W --id alpha --init
```

`probe` 在 1440×900 和 1024×576 两个逻辑窗口回放所有状态，后者模拟 150% 像素比。旧 V3 计划沿用六组。`diagnose` 另测初始窄屏和阅读设置，结合[界面](ui-review.md)、[手册](manual-review.md)与研究。浏览器模拟无法证明原生系统缩放。按产品目标另测关键窗口，修复问题再更新图片。

## 三　先看证据，再做材料

按[内部材料流程](materials-draft.md)撰写。入口实际摘要填 `checks.tested_build_sha256`，每章的 `image` 与场景顺序完全一致，`evidence` 指向功能所在的运行源码文件。检查业务数字、状态、字段、权属空白和页眉。明确要求原版时另按[独立桥接](materials-bridge.md)做采集和原版确认，绝不从内部验收推导真实确认。

`checklist --init` 仅首次创建 `review.json`。增加 `--peer beta` 可复核同一授权范围内的其他项目，可重复提供。批量时主动列出允许对照的同批已备好项目，按[重复复核](reuse-review.md)判定。去掉 `--init` 只输出当前模板和发现，保留原文件，逐项核实后更新有变化的结论。

| 助手复核项 | 依据 |
| --- | --- |
| `probe / material / diagnostics` | 脚本带出本次回放、项目清单和诊断的摘要，原文变化时回到相应步骤 |
| `vision / issues` | 依[双轮目检](design-review.md)填写七个分项与未解决问题。先修复阻断问题，再打分。空数组只表示确无遗留问题 |
| `first_pass / second_pass / regression / manual_review / privacy / policy_limit` | 两轮观察、修复后复现、图文相符性、隐私和声明边界。禁止直接回填“通过” |
| `visual / advantage / reuse` | [逐页与状态](visual-plan.md)、[同题实测](research-review.md)及复用候选处理。必须先看实图，再写结论 |
| `resolutions` | 对每项诊断写处置与复测或不适用依据。R08 另填 `reuse` 为 `not_used / removed / licensed`，复用需说明授权范围和履约依据 |

## 四　打包、复核和续跑

换会话、查询进度或混合批次中断时，先用 `python -B scripts/flow.py next $W --only alpha beta`，选择全部获授权项目时可省略 `--only`。只有原生独立目录时改用 `next $B --standalone`。`--json` 输出逐项状态、阶段、原因、上游状态和 `guide`。从当前技能目录打开 `guide` 指向的参考页，续做同一批次时只读当前环节。每个项目单独判断，不重跑已通过且依据未变的步骤。只读，不建锁、不启动程序、不修补回执。V4.1 在立项前核对实际入围与达标情况，排除项的记录不占名额。`next --only` 不读取其他作品，提示只反映本项判断，最终 `rank` 仍须核对同批历史。`pending` 按提示补足，`blocked` 先修该项。`ready` 只说明工作区独立包与本次依据一致。外部目录里的副本要另核。`--require-ready` 要求所选项目全部达到此状态。原版确认、接收人环境与登记判断须另外核实。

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
