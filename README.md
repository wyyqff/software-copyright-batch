# 软著产品设计与交付 · V11.0

给 Codex 一个方向，先查国内哪些人反复遇到同一个麻烦，现成办法能不能直接帮他们办完。只为有证据、有实际缺口的工作做工具。默认每款软件单独交付一个中文 ZIP。也可单独做选题、改软件或整理材料初稿。

[开始使用](#一句话开始)　·　[本地交互导览](#先看怎么做)　·　[Skill 入口](skills/software-copyright-batch/SKILL.md)　·　[本版改进与依据](docs/iteration-v11.md)　·　[安装](#安装)

![交互复盘，修改入口后对照饰面面积、费用及不应改变的地面](docs/studio-v11.png)

**三个人都在问外链，可以据此做一款版本溯源工具吗？** [对照三条求助](docs/demand-v11.png)，分别看批量断开、定位和刷新。换一个想要的结果，支持它的原帖也会变化。用 [scout --recheck](skills/software-copyright-batch/references/demand.md) 只读重看旧选题，逐人查原件、重复时机和最小结果。

**每项都有画面，为什么仍要复核？** 有时筛选按钮还在，列表却一项也没少。[challenge](skills/software-copyright-batch/references/challenge.md) 会从任务或实录中找最容易漏掉的错误，指出该改哪一条、保留哪一条、读回哪个结果。

**窗口缩窄后，两个同名项还能分开吗？** [队列诊断](skills/software-copyright-batch/references/windows-utility.md#列表里两项同名还能选对吗)分开核对行文字、来源、状态和滚动裁切。[交互复盘](skills/software-copyright-batch/references/windows-offscreen.md#在一页上定位四次操作)按字段定位四幅原图，可切回上一步、放大局部。导览首屏是虚构演示，项目复盘只使用本机授权的实图。

**怎样看出设计改得值不值？** 拿同一笔材料，调整字号、行高、间距和配色，再试长标题、窄窗与大字号。导览的[界面试排](docs/studio-v10.png)可以标记三张校样并撤销。点击下方“用改稿明细试排”，直接在[费用表上调字号](docs/tune-v10.png)。做项目时，在选好的布局上试排自己的内容，导出基础参数，接到 [WPF、WinUI 3 或网页](skills/software-copyright-batch/references/art.md#在项目内容上试排)。

**同样三笔工作，为什么一次处理省四步，分两批却多一步？** 每批重新准备要花五步。V10 的[全程试算](skills/software-copyright-batch/references/journey.md)分开算首次配置、每批开工和逐笔处理。估算用来找最容易失效的假设。

**工具内省了六步，为什么反而更慢？** 只算核对需要 5 步。加上每笔取数 4 步、回填 3 步，全程就是 12 步，比原来的 11 步还多。V9 把这些动作接入选题、续做和成品复核。[试算画面](docs/journey-v9.png) · [算法与用法](skills/software-copyright-batch/references/journey.md)

**为什么有人求助，仍然放弃立项？** 看[另外四个国内案例](docs/domestic-v8.png)。几万张照片可能只整理一次。合并打印缺少的功能，在制作 PDF 时就能解决。新委托先核工作触发频率、日常输入、独立用户和现成路径。[筛选方法](skills/software-copyright-batch/references/demand.md)

**怎么让每款软件用起来不一样？** 先拿同一份内容[试两种操作](docs/atlas-v9.png)，再比较布局。单件转换、批量处理、原文对照、画布、时间轴和连续录入各有自己的试法。可以[看按钮与错误反馈](docs/controls-v8.png)，或检索[340 篇文章与 477 份组件指南](skills/software-copyright-batch/references/design-library.md)。示例只演示判断过程，软件外观依据各自的使用场景设计。

**默认用代码导入和验证。** 按[隔离实测说明](skills/software-copyright-batch/references/windows-offscreen.md)核对宽窄布局，不操作用户键盘和鼠标，不向真实业务库写入。正式验收与演示证据分开。

## 一句话开始

已安装时，在 Codex 里告诉助手要做到哪一步。

> 用 $software-copyright-batch，从国内常见的办公附件收发、补交与退改中，找出多个岗位反复手工做的工作。查到现成解法就换题，做成 Windows 解压即用的工具，按实际版本整理软著内部稿。只交一个中文压缩包。

> 用 $software-copyright-batch，先评估国内个人电脑文件整理方向，排除一次搬家和偶发故障。只推荐仍有独立求助且已有工具无法解决的任务，列出淘汰理由。先不做软件。

> 用 $software-copyright-batch，只改这个已有软件。保留数据和快捷键，解决连续录入容易选错行、改完回不到原处的问题。不要重做材料。

多款可直接说“从互不相似的方向各做一款，排除已授权历史里的同类作品，单独交付”。只做软件、只比界面、核对 PDF、处理补正、取现成包或续做已有批次，也能单独委托。**助手负责操作，接收人无需维护计划文件。**

## 先看怎么做

下载仓库后，在仓库根目录用 PowerShell 运行。导览只需 Python 3.10+，离线生成一页中文说明和三个交互示例，不读取项目。

```powershell
$flow = 'skills/software-copyright-batch/scripts/flow.py'
$out = Join-Path $env:TEMP 'software-copyright-batch-v11'
python -B $flow preview $out --tour
```

在浏览器打开命令输出的 `使用导览-….html`，保留同目录的三份样例。点击下列页面即可试用。页面使用本地样例，不启动项目或上传内容。

| 页面 | 可以亲手试的判断 |
| --- | --- |
| 交互复盘 | 扩宽入口、试填超限值、纠正。逐项核对净宽、饰面面积、费用与保持不变的地面，切回上一步对照 |
| 界面试排 | 切换校样、标记与撤销。用长标题和窄窗看信息能否读全，检查四组对比度，导出不含校样的参数 |
| 操作比选 | 同一条件改变两种做法。把“路口”提前一秒收尾，检查下一段是否被意外移动。可切换另外五类任务和模拟窄窗 |
| 全程试算 | 勾选直接读取原表，保留手工回填。展开“按批试算”，把批次从 `2,1` 改为 `3`，看节省的步数如何变化 |
| 界面评审 | 在同一组数字上切换卡片和图纸。扣除门洞后，增费最多的项目从展墙换成运输，六项合计从 +1,110 元变为 +210 元。下方可继续试字幕、改稿和笔迹三个布局样例 |
| 国内选题 | 先切换三条外链求助的目标，再看表格合并、相片整理、表内图片和双面打印。找出哪条原文足以淘汰候选，哪条只是征集意见 |
| 按钮反馈 | 输入 10 米，核对提示与保留的旧结果。改为 2 米，应用，再撤销。检查未受影响的费用 |
| 工作流程 | 选择委托范围和目标平台，查每步要做出的决定、命令和完成条件 |
| 设计资料 | 按标题、八个主题或来源筛选。选择主题后查看建议改法和相应验收动作。打开原文才联网 |

有自己的设计时可[直接对照两三张脱敏截图](skills/software-copyright-batch/references/visual-plan.md)，也可读一份已有布局。等尺寸图支持拖动分界线和方向键对照。实图含有的文字仍可见，生成的页面留在本机。

## 一笔任务怎样变成软件

| 阶段 | 助手要做出的判断 |
| --- | --- |
| [选题](skills/software-copyright-batch/references/product-playbook.md) | 先查内置、龙头、开源、插件和小工具，覆盖就淘汰。新题默认中国大陆。查两位独立当事人的反复手工经历，交叉核对渠道、使用场景与日常输入。指定题也要排重，确认已覆盖就说明现成办法 |
| [功能](skills/software-copyright-batch/references/capabilities.md) | 从交出去的结果倒推至少三条完整流程。用两个外表相似、结论不同的输入找出核心规则。按产品类型规划约 40 项可独立演示的能力，按钮、单位和重复入口合并计算 |
| [界面](skills/software-copyright-batch/references/ui-playbook.md) | 对照两款成熟同行，先试两条操作路径，再用同一笔材料盲比三种布局。最难的操作先在目标平台做通，再把有效的设计带到相邻页面、弹窗和错误状态 |
| [开发与实测](skills/software-copyright-batch/references/engineering-playbook.md) | 核实既有组件和许可，行业规则自行实现。按业务选择 Windows 桌面、本地服务或离线网页。演示区可切换、重置，与正式数据隔离。复用少量样本，确认变更、拒绝、纠错、重开和交接结果 |
| [材料与交付](skills/software-copyright-batch/references/lifecycle.md) | 按委托核当次要求和同版实机证据，核页、解压复测、逐项交接。受阻项保留原件，继续其余项目。旧稿与未经核实的信息单列 |

助手负责查原文、写软件、看实图和修复。脚本提供[分步指引](skills/software-copyright-batch/references/lifecycle.md)、[可复用方法](skills/software-copyright-batch/references/methods.md)、[样式导出与按内容换布局](skills/software-copyright-batch/references/art.md)和复核工具。可以单独查看一条路线或查一个界面问题。

```powershell
python -B $flow guide new --product-only --platform windows
python -B $flow pilot --manual 11 --entry 4 --inside 5 --exit 3 --gain 3
python -B $flow library 按钮 --limit 5
python -B $flow art --study queue --json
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

V11.0 增加逐人核对、旧题复盘、功能反例、Windows 同名队列和交互复盘。[V10.1](docs/iteration-v101.md) 增加逐件计步、四次读数对照与 WPF 离屏重排核验。[V10.0](docs/iteration-v10.md) 增加实时试排、分批试算、窗口交叠图和手册读数对照。V9.0 的首笔成本与复用规则保留。V8.0 与更早工作区按原记录复算。旧项目不追填用户求助。保留旧版工作区和手改件，续做先查 `next`，只核历史成品用 `verify-history`。个人交付位置、工作区、身份和历史资料保存在仓库外。

[升级前的 V10.1 分支](https://github.com/wyyqff/software-copyright-batch/tree/backup/v10.1-before-v11)可单独克隆用于恢复。回退前保存当前安装目录，按[回退步骤](docs/iteration-v5.md#回退)切换指令和脚本。旧版摘要复核见[版本边界](docs/iteration-v61.md#版本边界)。

[维护方法](skills/software-copyright-batch/references/maintenance.md) · [V9 全程工作量](docs/iteration-v9.md) · [V8 设计资料与国内选题](docs/iteration-v8.md) · [V5.1 改进](docs/iteration-v51.md) · [V5 设计与借鉴](docs/iteration-v5.md) · [V4.1 复盘](docs/iteration-v41.md) · [V4 来源](docs/sources-v4.md) · [早期研读索引](docs/reading-index.md)
