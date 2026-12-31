# 从新方向到内部交接

以下是助手执行的本地任务。命令里的路径按环境替换。在已安装技能目录调用脚本，或使用绝对路径。`$W` 为批次根，只保留同一授权范围内的历史。不同委托人或接收范围使用不同根目录。`$app` 为独立产品目录。不要用产品目录或公共仓库做工作区。配置信息一律 UTF-8。一次只启动一个写入同一项目的流程。

## 环境和选题

如有已验证的独立环境，Windows 下优先使用用户 Codex 根目录中 `tools/software-copyright-batch/Scripts/python.exe`，没有再用本机解释器。先检查 Python 3.10+、Pillow，本地 HTML 自动回放还需 Python Playwright 和桌面 Chrome。用同一解释器运行 `python -c "import PIL, playwright.sync_api"`。检查 `officecli --version` 是否为 1.0.151，核页需本机 Microsoft Word。接原版前读取其 SKILL.md 和对应参考，不自动安装全局组件。按[环境自检](environment.md)选择本次可用模式。离线包脚本不负责联网。执行者要用网络工具读取当期材料要求、行业实例、项目实现和失败案例。检索不到的登录内容记录为未核实。

```powershell
$W = 'D:/制作批次'
$app = 'D:/产品/工具甲'
# 先按本次能力实测，若启用材料工具则追加 --skill 和已核实路径
python scripts/flow.py screen --planned
python scripts/doctor.py --require web native
# 需合订时改用 --require bundle，包含浏览器和真实分页
python scripts/flow.py start $W --id alpha --direction '印刷制作'
# 助手联网调研并写入 plans/alpha/brief.json
python scripts/flow.py rank $W --id alpha
```

`start` 生成可编辑的 `brief.json`。按检索日填写 `reviewed_on`（YYYY-MM-DD），`sources` 每项填 `kind`、原文 `url` 和 `finding`。至少包括 official（政府或登记机构）、failure（具体故障或补正）、github（项目或代码链接）、industry（行业使用实例）。脚本只检查格式、类别和不超过七天的时间窗口，事实需要助手阅读原文。每批仍应查询当天的变更。

`topics` 至少十个。分别填 `name`、`reason` 和 `scores`。七个整数依次为需求 20、差异 20、验证 15、业务深度 15、可行 10、体验 10、可追溯 10。有无法获取的设备、未解决的权利障碍等情况，在 `exclude` 写清原因。非空的排除理由或需求、验证、可行三项任一为 0 都会跳过该题。`decision.json` 按总分优先，再按输入顺序择优。与其他 ID 已选题名的字符相似度达到 0.82 时跳过，不能借改名重复制作。该阈值是内部初筛。人工阅读其他项目的需求、布局、规则与实现，发现重复则在开发前修订候选并重评。

`rank` 自动提供空白 `spec.json`，已有规格不覆盖。确认选题后，把下表内容写成有依据的决定，避免模板套话。

| 字段 | 内容 |
| --- | --- |
| topic / name / version | decision.selected 原文、软件全称、真实版本，三个字符串 |
| users / data | 使用人和具体场合、核心字段、计量口径与保存机制 |
| design / layout | 行业视觉取舍、各主要页面布局与交互差别 |
| architecture / difference / license_review | 技术设计、与历史项目的实质区别、引用及分发情况 |
| features | 至少八项独立的业务能力名称数组。与其他项目的名称集合交并比达到 0.8 时需复核 |
| benchmarks | 至少三条不同的业务流程。每项用 flow、initial、action、expected、failure 表示流程名、起点、操作、可复算结果、失败条件 |

旧规格可暂时没有 benchmarks。新项目在开发前填好。按[选题复核](research-review.md)运行 `python scripts/research_review.py $W --id alpha --init`，助手核实并补齐 research-notes.json。去掉 `--init` 复查并处理发现。

## 开发、测试与材料

按 [设计与验收](design-review.md) 编码。应用代码位于 `$app`，外部测试夹具与日志单独存放。运行产品测试并修复。已知正式项目名称与范围时允许直接走 [已有项目](commands.md)，不虚构十个候选。

```powershell
python scripts/flow.py prepare $W --id alpha --root $app
$C = Join-Path $W 'batch/cases/alpha'
# 在 $C/project.json 填入 entry、runtime、source、selection，另写 scenes.json
python scripts/flow.py probe $W --id alpha
```

`prepare` 仅初次执行。`project.json` 按[程序清单及手册字段](commands.md)填写，额外加 `handoff` 字符串，用普通中文讲清启动方式、必要依赖、保存和备份。入口 HTML 也要列入源码。`probe` 用本机 Chrome 无痕会话离线打开真实入口，适合无需服务器的静态应用。每个尺寸重开上下文，同一尺寸顺序执行场景，允许前后步骤共享状态。先审查产品、操作和本地文件权限，浏览器隔离不能代替运行不受信任代码的沙箱。

`scenes.json` 为数组。每条场景一幅 PNG，手册章节中的图片必须按相同顺序出现。flow 的名称集合与 benchmarks 一致，需覆盖至少三条命名业务流程和规格中的全部功能。以下为一条结构示例。

```json
[
  {
    "file": "01.png",
    "flow": "核对报价",
    "features": ["材料核算"],
    "steps": [
      {"action":"fill","selector":"#quantity","value":"12"},
      {"action":"click","selector":"#calculate"}
    ],
    "checks": [{"selector":"#result","text":"24.00"}],
    "fit": ["#calculate"]
  }
]
```

`click/check/uncheck/hover/wait` 用 selector。`fill/select/press` 另加 value。`reload` 不用选择器。`download` 触发下载并检查 suffix 和可选 UTF-8 子串 contains，文件检查后清除。checks 每条用 selector 和 text（可见全文）、contains、value 或 count 之一。还可以用 `key` 的 value 模拟 Tab 等键，每条断言可改用 `focused`、`unclipped`、`unobstructed`（取 true）、`accessible_name`（文本）或[导出复核](export-review.md)中的状态断言。单个场景不允许只断言 count 为 0。fit 可选，检查需要完整显示的控件，勿将有意滚动的画布放入。播放时检查字体、图片、页面横向溢出和浏览器错误。脚本将刷新同名测试图，人工原图请另存。

桌面软件、需要服务的网页和其他非静态程序，沿用上述选题和设计。`prepare` 后以 `$W/batch` 为工作区，按 [已有应用命令](commands.md) 用对应驱动实测、截屏、生成、解压再运行，明确没有运行静态回放。原版适配器接受同样的项目工作区。

## 合并辅助检查

补完手册和场景后，在信任并有权运行该软件和步骤的前提下执行 `python scripts/flow.py diagnose $W --id alpha --trusted`。它使用本机 Chrome，合并选题、[界面](ui-review.md)、[手册](manual-review.md)三项诊断。只把建议保存到 plans 下的 diagnostics.json，不进 ZIP。工具执行不完整时需修复。检查完成但有提醒时逐条核实，避免把经验建议当作强制性要求。只有当天且软件、场景、证据和诊断器版本相符，工作台才展示建议。历史对比是运行当时的快照，其他项目有变化时重新诊断。

按[自主复核表](self-review.md)确认从选题到业务交接是否成立。源码、场景、规格、调研变化后从受影响步骤重来，实机回放、辅助检查和审核摘要也要更新。只改手册则重新诊断并复核材料。

## 两个独立的输出

1. 指定上游时，软件定稿先执行 `python scripts/flow.py materials $W --id alpha --skill "上游安装目录/SKILL.md"`。首次运行调用真实上游采集项目证据。在 `$C/软件著作权申请资料/草稿` 阅读证据，按 [原版接口](materials-bridge.md) 填写 `$C/business.json`。本地核对包使用独立的项目事实和自研排版流程。完成该包后再次执行同一 materials 命令生成上游业务稿，保留任何原版等待标记。若只要求正式流程，直接依原版分阶段推进。不要自动写确认记录。生成业务稿前如更改了代码，用 materials_bridge.py collect 重新采集。上游确认后同一命令会尝试恢复，返回码 3 表示等待，不能算成功生成正式件。
2. 自动内部包用 `probe.json` 中的入口摘要填 `checks.tested_build_sha256`。补齐业务、申请信息、操作手册和开发记录。每章依据一幅 images 原图，图名与场景一一对应。目检 `images` 和 `screens`。写 `$C/review.json`，包含 `probe`、`material`（分别为 probe.json、project.json 文件字节的小写 SHA-256），`vision`（七个整数，次序见设计验收），`issues`（未解决产品缺陷数组），以及非空文字 `first_pass`、`second_pass`、`regression`、`manual_review`、`privacy`、`policy_limit`。使用真实发现、处理过程、复验结果和限制。测试通过后仍需独立核对手册与业务。摘要和得分不能证明事实或资格。

```powershell
python scripts/flow.py run $W --only alpha --mode native
python scripts/flow.py status $W --only alpha --mode native --report --require-ready
```

`run` 首先校验依据，再用 batch 引擎在 `batch` 下生成候选包，重读 ZIP 的程序文件、手册、字段、源程序、图文和页数。对 Word 核对稿追踪页眉、页码、正文、图片、修订和署名信息。把完整软件解压至含中文与空格的新目录，重放与打包前相同的六组窗口和场景后才将压缩包放进 `outputs/交付`。预览 Word 前后页及手册，不通过则修复再跑。`--mode word` 只进 `outputs/待核页`，`--mode draft` 只进 `outputs/草稿包`。这三档都是核对稿。

要求同一接收范围的多项合成一个包时，按[合订与研读](bundle.md)完成 `assess → bundle → verify-bundle`。已有独立应用不要倒填虚构的立项记录。

### 工作台与续跑

零写查验用 `assess` 不加 `--report`。`status --report` 输出本机的 `验收工作台-模式.html` 和同名 JSON。已复测表示当前回执、材料和包通过一致性复核。待完成会指出下一步。需修复的项目不提供下载。只核对本次指定的 ID，运行状态与原版材料的确认记录分列。报告是离线快照，查看前重新生成。打包和照片文件仍在工作区，不能只发 HTML。`--require-ready` 在存在待完成项目时也返回非零。即使技术复测通过，也必须另核实际适用的申请声明。

执行同项目写入或状态判定时使用系统文件锁。出现占用时等待当前进程结束后重新核对，勿手改回执或删除锁文件。中断后重跑，只有待提交记录与已有内容相符才自动恢复。由旧版本升级时保留原目录，更新调研、重新 probe、diagnose、人工复核和 run。请勿用旧指纹冒充新一轮测试。

混合技术栈时，静态项目用 flow.py run --only 指定对应 ID，桌面与服务项目用 batch.py build --only 分开构建。纯静态批次中，`run/status` 可省略 `--only` 处理所有已登记项目。`last-run.json` 只记录最近一次调用的范围，合并统计时改读各项回执。`assess --counts-only` 只汇总当前范围，非零退出检查 blocked 项，`plans/项目ID/release-模式.json` 记录成功回执。旧包不会自动删除，失败后不得将其作为新版派发。修改源码、资源、测试、规格和调研后重新运行相应步骤，再 probe 和复审。只改手册也要重新核对 material。改动已确认的上游资料要遵守原版重新确认流程。
