# 软著产品设计与交付 · V7.1

给 Codex 一个方向，先找**现成工具做不到、使用者还得反复手工处理**的事。优先做功能齐全的 Windows 小工具。让同一份真实任务贯穿首屏操作、例外处理、纠错、撤回和交付后的再使用。也能改进已有软件，或单独整理材料初稿。**默认每款软件单独交付一个中文 ZIP。**

[开始使用](#一句话开始)　·　[使用导览](#先看怎么做)　·　[Skill 入口](skills/software-copyright-batch/SKILL.md)　·　[本版改进与依据](docs/iteration-v71.md)　·　[安装](#安装)

![选题评审示例。对照真实的撤回批量改名求助和微软现行操作说明，淘汰已有解法的选题。](docs/guide-v7.png)

**V7.1 默认通过代码导入、测试和读回。** 不操作用户键盘和鼠标，不抢焦点，不向真实业务库写入。使用[隔离的程序视图](skills/software-copyright-batch/references/windows-offscreen.md)核对宽窄布局。正式验收的八个环节禁止借用演示图。选题增加“数值相同、含义不同”的反例，界面把当前对象和全局结果分开表达。

**[V7.0](docs/iteration-v7.md) 先淘汰同题，再比较价值。** 只需查到一条能办成的现成路径即可淘汰。不足以判断就继续找。没有合格题目时可以零立项。通过筛选的任务才按使用者现在的手工办法核对收益。新增[筛选说明](skills/software-copyright-batch/references/demand.md)、[功能完整性](skills/software-copyright-batch/references/utility-depth.md)和[桌面小工具设计](skills/software-copyright-batch/references/windows-utility.md)。

**V6.1** 可以只采集目标 Windows 窗口，把预期值定位到原图，提前找出同图重复、尺寸不符和只在其他场景出现的结果。更新了 C# 源码复核和原生操作指引。[改进记录和命令](docs/iteration-v61.md)。

**V6.0** 把选题、功能和界面放到同一笔业务里看。一个现成的捷径能否抵消换工具的好处？拿掉一条关键规则，验收结果会不会照样通过？改了展墙计价方式，用户能否一眼看出增费最多的项目换成了运输？[查看这三个例子](docs/iteration-v6.md)。

## 一句话开始

已安装时，在 Codex 里告诉助手要做到哪一步。

> 用 $software-copyright-batch，以小型制造车间为方向，找出最值得减少返工的一项工作。查到现成解法就换题，做成 Windows 解压即用的工具，按实际版本整理软著内部稿。只交一个中文压缩包。

> 用 $software-copyright-batch，先评估印刷后道方向。只推荐仍有独立求助且已有工具无法解决的任务，列出淘汰理由。先不做软件。

> 用 $software-copyright-batch，只改这个已有软件。保留数据和快捷键，解决连续录入容易选错行、改完回不到原处的问题。不要重做材料。

多款可直接说“从互不相似的方向各做一款，排除已授权历史里的同类作品，单独交付”。只做软件、只比界面、核对 PDF、处理补正、取现成包或续做已有批次，也能单独委托。**助手负责操作，接收人无需维护计划文件。**

## 先看怎么做

下载仓库后，在仓库根目录用 PowerShell 运行。导览只需 Python 3.10+，离线生成一页中文说明和三个交互示例，不读取项目。

```powershell
$flow = 'skills/software-copyright-batch/scripts/flow.py'
$out = Join-Path $env:TEMP 'software-copyright-batch-v7'
python -B $flow preview $out --tour
```

在浏览器打开打印出的 `使用导览-….html`，四个 HTML 放在一起。点击“选题建议”，切换三条真实求助，对照公开说明。展开步骤看具体做法。只有把委托发给助手才会开始工作。

| 可以亲手试的地方 | 看看哪个决定会改变 |
| --- | --- |
| 选题建议 | 查批量改名、截图落盘和纯文本粘贴为什么被淘汰。仍靠手工时再展开工作量对照，检查首次设置会不会抵消收益 |
| 只做软件 | 对照正确计价和漏扣门洞两次报价。封顶 450 元时，错误结果也能通过。取消封顶后，能看出差多少吗？ |
| 字幕与批注 | “银沙城”和“银沙埕”只差一个字。选中争议句，切换布局、窄窗与原表，核对手记、音轨和时码是否仍指向同一处 |
| 改稿与费用 | 先找增费最多的项目。再扣掉 2 米门洞，观察哪项变成第一，哪几条金额和依据应当保持原样 |
| 笔迹与留白 | 选 A3，依次试“抬笔留空”和“连接两端”。保持画面比例，分清真实笔迹、留白范围和拟接线，找出受影响的两端 |

有自己的设计时可[直接对照两三张脱敏截图](skills/software-copyright-batch/references/visual-plan.md)，也可读一份已有布局。等尺寸图支持拖动分界线和方向键对照。实图含有的文字仍可见，生成的页面留在本机。

## 一笔任务怎样变成软件

| 阶段 | 助手要做出的判断 |
| --- | --- |
| [选题](skills/software-copyright-batch/references/product-playbook.md) | 先查内置、龙头、开源、插件和小工具，覆盖就淘汰。找至少两位独立当事人的近期重复手工经历，核实损失和可用输入。指定题也要排重，确认已覆盖就说明现成办法 |
| [功能](skills/software-copyright-batch/references/capabilities.md) | 从交出去的结果倒推至少三条完整流程。用两个外表相似、结论不同的输入找出核心规则。按产品类型规划约 40 项可独立演示的能力，按钮、单位和重复入口合并计算 |
| [界面](skills/software-copyright-batch/references/ui-playbook.md) | 对照两款成熟同行。先试信息应该怎样呈现，再用同一笔材料盲比三种布局。最难的操作先在目标平台做通，再把有效的设计带到相邻页面、弹窗和错误状态 |
| [开发与实测](skills/software-copyright-batch/references/engineering-playbook.md) | 核实既有组件和许可，行业规则自行实现。按业务选择 Windows 桌面、本地服务或离线网页。演示区可切换、重置，与正式数据隔离。复用少量样本，确认变更、拒绝、纠错、重开和交接结果 |
| [材料与交付](skills/software-copyright-batch/references/lifecycle.md) | 按委托核当次要求和同版实机证据，核页、解压复测、逐项交接。受阻项保留原件，继续其余项目。旧稿与未经核实的信息单列 |

助手负责查原文、写软件、看实图和修复。脚本提供[分步指引](skills/software-copyright-batch/references/lifecycle.md)、[可复用方法](skills/software-copyright-batch/references/methods.md)、[样式导出与按内容换布局](skills/software-copyright-batch/references/art.md)和复核工具。可以单独查看一条路线或查一个界面问题。

```powershell
python -B $flow guide new --product-only --platform windows
python -B $flow methods discover --case 旧故障
python -B $flow methods design --platform windows --case 窄窗
python -B $flow methods design --platform web --issue '高密度的中文表格行高与焦点'
```

## 完整交付长什么样

```text
软件全称_V1.0.zip
└── 软件全称_V1.0/
    ├── 00_请先阅读.txt
    ├── 01_登记材料（内部核对稿）/
    │   ├── 01_填表参考.txt
    │   ├── 02_源程序.pdf
    │   ├── 03_操作手册.pdf
    │   └── 04_软件设计说明书.pdf       按需附加
    ├── 02_软件本体/                    入口、运行资源及获准交付的源码
    └── 03_中间材料/
        ├── 可编辑文档/                 Word 文档
        ├── images/                     实机截图
        ├── 试用样例/                   有样例时附带
        └── 权属与经办变量.json
```

先完整解压，按 `00_请先阅读.txt` 启动。`handoff` 只转交本轮核实成功的项目，不覆盖同名异版文件。可以说“把以后软著的默认交付位置设为 D:/软著/交付，保留旧包和仓库位置”。未指定时使用工作区 `outputs/独立交付/`。[位置与续做](skills/software-copyright-batch/references/lifecycle.md#本机交付位置) · [按需合订](skills/software-copyright-batch/references/bundle.md)

**登记材料供内部核对，不能整包上报。** 约 40 项是产品规划目标。办事要求按[国家版权局登记办法](https://www.ncac.gov.cn/xxfb/flfg/bmgz/202410/t20241015_869486.html)、当次申请页面及声明原文[逐项核实](skills/software-copyright-batch/references/registration.md)。身份、权属、日期、开发经过和工具使用据实处理，未知留空。不代签、代报或承诺获批。

默认使用[内置初稿与补正流程](skills/software-copyright-batch/references/materials-draft.md)，参考 [Fokkyp 原作者](https://github.com/Fokkyp/SoftwareCopyright-Skill)的方法。只有明确委托原版确认流程时才需另装受支持的 2.5。2.7 的许可和工具约束有变化，详见[版本对照](skills/software-copyright-batch/references/materials-bridge.md)。

## 安装

Windows PowerShell 首次安装示例。已下载仓库可跳过克隆，在仓库根目录从 `$homeDir` 一行开始。已有安装先保留副本并比对本地改动。

```powershell
$ErrorActionPreference = 'Stop'
git clone https://github.com/wyyqff/software-copyright-batch.git
if ($LASTEXITCODE -ne 0) { throw '仓库未能完整下载，请检查路径和网络' }
Set-Location -LiteralPath 'software-copyright-batch'
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$skills = Join-Path $homeDir 'skills'
$dest = Join-Path $skills 'software-copyright-batch'
if (Test-Path -LiteralPath $dest) { throw '已有同名技能，请先比对' }
New-Item -ItemType Directory -Force -Path $skills | Out-Null
python -m pip install -r requirements-bundle.txt
if ($LASTEXITCODE -ne 0) { throw '请先解决依赖问题' }
python -B skills/software-copyright-batch/scripts/doctor.py
Copy-Item -LiteralPath 'skills/software-copyright-batch' -Destination $dest -Recurse
```

新开 Codex 会话后调用 `$software-copyright-batch`。只需底稿可用 [requirements.txt](requirements.txt)，网页回放用 [requirements-web.txt](requirements-web.txt) 和桌面 Chrome。生成 Word 另需 [OfficeCLI 1.0.151](https://github.com/iOfficeAI/OfficeCLI/releases/tag/v1.0.151)，实际核页需要 Windows 桌面版 Microsoft Word。详见[按任务选依赖](skills/software-copyright-batch/references/environment.md)。

## 版本与回退

V7.0 新建计划在 `edition: 4`、`method: "4.1"` 上增加 `policy: "utility-1"`。旧项目不追填用户求助。保留旧版工作区和手改件，续做先查 `next`，只核历史成品用 `verify-history`。个人交付位置、工作区、身份和历史资料保存在仓库外。

[升级前的 V6.1 分支](https://github.com/wyyqff/software-copyright-batch/tree/backup/v6.1-before-v7)可单独克隆用于恢复。回退前保存当前安装目录，按[回退步骤](docs/iteration-v5.md#回退)切换指令和脚本。旧版摘要复核见[版本边界](docs/iteration-v61.md#版本边界)。

[维护方法](skills/software-copyright-batch/references/maintenance.md) · [V5.1 改进](docs/iteration-v51.md) · [V5 设计与借鉴](docs/iteration-v5.md) · [V4.1 复盘](docs/iteration-v41.md) · [V4 来源](docs/sources-v4.md) · [早期研读索引](docs/reading-index.md)
