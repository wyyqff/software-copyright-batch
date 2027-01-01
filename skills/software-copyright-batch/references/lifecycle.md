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
# 将前三项真实的试走和取舍按原名填入 brief.json 的 trials
python -B scripts/flow.py rank $W --id alpha
# 补全 $P/spec.json，随后核对规划
python -B scripts/flow.py design $W --id alpha
python -B scripts/flow.py visual $W --id alpha --layout
```

- 开工先按[方法清单](methods.md)和[登记分流](registration.md)核查。选题、开放方向和明确指定的区别见[同题对照](research-review.md)。`start` 可附 `--fixed "用户指定的唯一题目"` 或 `--history "已授权特征.json"`。`shortlist` 输出未填模板，不改资料。`rank` 生成决策和首次规格。不要改写 `edition.json`、回执或测试摘要来规避核查。
- `spec.json` 的 `topic` 沿用决策，`name/version` 填真实软件全称和版本，`users/data` 写使用场景和数据关系，`design/layout` 写视觉取舍和页面差异，`architecture/difference/license_review` 写平台、独有价值和实际授权。按[能力设计](capabilities.md)填 `benchmarks/capabilities`，按[视觉设计](visual-plan.md)填 `visual`。`design` 才从已验证的结果派生 `features`，不会实现功能。按提示逐项追查，尤其是不同编号的同一类字段。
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

换会话、查询进度或混合批次中断时，先用 `python -B scripts/flow.py next $W --only alpha beta`，选择全部获授权项目时可省略 `--only`。只有原生独立目录时改用 `next $B --standalone`。`--json` 输出逐项状态、阶段、原因和上游状态。只读，不建锁、不启动程序、不修补回执。`pending` 按提示补足，`blocked` 先修该项。`ready` 表示当前独立材料包和技术依据一致。`--require-ready` 要求所选项目全部达到此状态。原版确认、接收人环境与登记判断须另外核实。

```powershell
python -B scripts/flow.py run $W --only alpha --mode native
python -B scripts/flow.py status $W --only alpha --mode native --report --require-ready
python -B scripts/flow.py deliver $W --only alpha
python -B scripts/flow.py verify-delivery $W --only alpha
```

`run` 读取实际归档并在含中文和空格的目录解压后重新回放。`status --report` 是本地验收工作台，可核每项任务对应的章节、两组图、源码文件和同题结果。`outputs/交付` 是内部中转包。`word` 只生成待核页稿，`draft` 只生成底稿。仅 `native` 核页后才进入默认印刷交付。需要[设计说明和额外证据](bundle.md)时，网页项目在 `deliver` 与 `verify-delivery` 两处都加 `--design`。

**最终只取 `outputs/独立交付/<软件全称>_<版本>.zip`，每款各一个。** 检查指南、材料 PDF、可编辑文档、软件本体、样例、原图和空白变量。核对实际转交副本时给 `verify-delivery` 加 `--copy "路径.zip"` 且只选一个 ID。仅同一接收人明确要合并时另走[合订](bundle.md)。不要把客户工作区、内部复盘、ZIP 套 ZIP 或原版确认记录一并发送。

- 多款项目用 `--only alpha beta`。混合批次分别做网页的 `run/status` 与原生实测。已有规划的项目在 `deliver` 和 `verify-delivery` 可一起指定 ID，按入口文件逐款识别。服务项目登记真实启动器为入口，不能拿单独的 HTML 代替服务。只对原生批次也可显式加 `--platform`，已有独立工作区按 `--standalone` 处理。非零退出先找各项失败原因，保留原件，单独重试。不要整目录复制旧包。`last-run.json` 只涵盖最近一次范围。发生占用等待对应进程结束，不删锁文件。中断后仅在摘要与待发布回执符合时恢复。
- 变更软件、场景或规格后重新执行受影响的开发测试、`probe` 和审核。仅改正文时重做诊断、审核与核页。补充邻项不影响已冻结的旧报告，新评审必须看最新诊断。原版资料变更另按原版规则确认。V3 继续使用原有证据格式和 `review.json`，不要删除版本标识。升级引擎后重做受影响的检查。
- 过往副本用 `flow verify-history "旧包.zip" --receipt "历史回执/摘要.json"`。只比对旧版，不需要运行程序。获准保留匿名特征时，`flow catalog $W --only alpha beta --out "新历史.json"` 从已交付的 V4 记录导出三项业务描述。可追加 `--history "旧历史.json"` 合并，输出只用新文件。助手读回检查敏感信息，仅在相同授权范围内传给下一次 `start --history`。不得写入公共仓库。
