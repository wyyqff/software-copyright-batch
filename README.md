# 软件著作权批次 Skill · V4.1

给 Codex 一个行业方向。它会先找出用户正在反复做的事，拿同一项任务和成熟工具比较，再决定做哪种软件。**优先把业务做深、界面做清楚，最后从实际交付的版本整理软著材料初稿。** 一个项目一个中文 ZIP。

[Skill 入口](skills/software-copyright-batch/SKILL.md) · [怎样选题](skills/software-copyright-batch/references/product-playbook.md) · [怎样做界面](skills/software-copyright-batch/references/ui-playbook.md) · [全流程命令](skills/software-copyright-batch/references/lifecycle.md) · [V4.1 改进与依据](docs/iteration-v41.md) · [前期调研](docs/sources-v4.md)

## 一句话开始

> 用 $software-copyright-batch 做一款适合小型制造车间的 Windows 工具。具体题目自己找，优先解决容易返工的环节，最后只交一个压缩包。

> 用 $software-copyright-batch 从两个互不相似的方向各做一款软件。排除已授权历史里的相近题材，分别交付。

> 用 $software-copyright-batch 只改这个已有软件的界面。保留文件格式和快捷键，重点处理连续录入、误操作和小窗口。

> 用 $software-copyright-batch 只把以后软著的默认交付位置设成 D:/软著/交付。保留现有文件和仓库位置。

> 用 $software-copyright-batch 只优化 Skill 本身。先查同行经验，禁止新建软件和改动已有作品。

也能[只评估方向](skills/software-copyright-batch/references/research-review.md)、[核对已有 PDF](skills/software-copyright-batch/references/pdf-audit.md)、[处理补正](skills/software-copyright-batch/references/materials-draft.md)或[续做上次的批次](skills/software-copyright-batch/references/lifecycle.md)。用户已指定唯一题目时，在题内选择更好的做法。

## 从方向到成品

| 阶段 | 助手要做的事 | 如何判断值得继续 |
| --- | --- | --- |
| [选题](skills/software-copyright-batch/references/product-playbook.md) | 从返工、操作和行业限制初筛至少 15 个独立问题，先对照前三项。查版本、快捷入口、历史相似方向和放弃条件 | 与最有效的现成方法做同题对照。`shortlist --explain` 显示哪些评分可能反转名次，哪项优势刚好达标 |
| [功能](skills/software-copyright-batch/references/capabilities.md) | 从下一人需要的成果倒推至少三条流程，按产品规划约 40 项可独立验证的能力，超出 32–48 项时说明取舍 | 改变输入能观察核心规则和下游结果，拒绝时保留有效数据。未选中的对象不应误改。字段、入口和单位不凑数 |
| [界面](skills/software-copyright-batch/references/ui-playbook.md) | 先看两款成熟同行。`visual --layout --blind` 在定案前用同一份脱敏内容比较三种布局、两档窗口 | 关掉标题仍能认出工作对象。用稳定标识追踪同一项，逐页看实图、焦点、空态与异常恢复 |
| [实现](skills/software-copyright-batch/references/engineering-playbook.md) | 先找[现有 Skill、库和平台控件](skills/software-copyright-batch/references/methods.md)，自行实现行业规则。优先 Windows 解压即用，按业务选择本地服务、数据库或离线网页 | 最难的一条业务流程先能独立完成。演示数据可切换和重置，正式数据隔离保存 |
| [实测](skills/software-copyright-batch/references/design-review.md) | 少量样本覆盖输入、变化、纠错、重开和交接。[复核重复实现和串稿](skills/software-copyright-batch/references/reuse-review.md) | 每项承诺都能看到独立结果。实际收益与立项依据相符。改动后只复测受影响的部分 |
| [交付](skills/software-copyright-batch/references/lifecycle.md) | 核对当次规则、程序、文档、实机截图和最终压缩包。批次受阻时逐项续做 | 网页用真实浏览器回放。[桌面和服务](skills/software-copyright-batch/references/platform-review.md)核对真实启动入口和解压复测记录。只交本轮核实通过的副本 |

## 实际怎样选布局

以字幕校对为例，先交给评审者同一个任务和同样的两行字幕。三个方案分别侧重目录与批注、整行字幕与音轨、批注与音轨的同时对照。校对人先找需要复听的片段，再判断左右切换时哪里容易跟丢，最后才看作者原先的选择。缩到窄窗还要能找到同一行。

![内置盲评页的虚构样片。三个方案同时展示相似字幕，保留完整时码与状态](docs/layout-review-v41.png)

图中使用[文档自带的虚构数据](skills/software-copyright-batch/references/visual-plan.md)。`visual --layout --blind` 在本地生成可切换的比较页。真实项目的评审页、操作实图和交付偏好不放进仓库。

## 接收人拿到什么

每款软件交一个 ZIP。`deliver` 先生成可核对的独立包，按平台完成实测后，`handoff` 只把本轮核实的包放到[个人交付位置](skills/software-copyright-batch/references/lifecycle.md#本机交付位置)。不会覆盖同名异版文件。`flow.py destination` 可单独查询或用 `--set` 持久设置。`handoff --to` 仅另存本次成品。未设置目录时直接使用工作区 `outputs/独立交付/`。以下用 V1.0 示意。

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

完整解压后按 `00_请先阅读.txt` 启动。历史回执、开发计划、诊断日志和其他客户资料不随单项包交接。同一接收人明确要求合并时可用[合订交接](skills/software-copyright-batch/references/bundle.md)。

**材料供内部核对，不能整包上报。** 约 40 项是产品规划目标。登记要求另按[国家版权局登记办法](https://www.ncac.gov.cn/xxfb/flfg/bmgz/202410/t20241015_869486.html)、[当次表单和签章要求](skills/software-copyright-batch/references/registration.md)核实。身份、权属、开发方式、生成工具使用情况和日期按事实处理，缺证据留待核实。工具不代签、代报或保证获批。

## 材料流程

默认使用本 Skill 的内部初稿流程。[内部初稿与补正](skills/software-copyright-batch/references/materials-draft.md)吸收了 [Fokkyp 原作者](https://github.com/Fokkyp/SoftwareCopyright-Skill) 的业务分析和手册整理方法。明确要运行原作者的确认流程时，按[版本对照与原版接口](skills/software-copyright-batch/references/materials-bridge.md)使用单独安装的 2.5。2.7 的许可和工具要求有变化，暂不接入该版本的执行程序。原版需本人确认的项目保持待确认。

## 安装

Windows PowerShell 示例。Python 3.10+，安装到当前用户的 Codex 技能目录。首次安装时按下列步骤操作。已有同名安装请先备份并比对本地改动。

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

重新打开会话后调用 `$software-copyright-batch`。只需回放可安装 `requirements-web.txt`。只用批处理与底稿可安装 `requirements.txt`。自动回放另需桌面 Chrome。生成 Word 需要全局 [OfficeCLI 1.0.151](https://github.com/iOfficeAI/OfficeCLI/releases/tag/v1.0.151)。实测页数需要 Windows 上的 Microsoft Word。工具不会自动安装或升级这些组件。

## 维护与升级

[技能迭代指引](skills/software-copyright-batch/references/maintenance.md) · [环境要求](skills/software-copyright-batch/references/environment.md) · [V4 迭代](docs/iteration-v4.md) · [V3 实测复盘](docs/iteration-v3.md) · [历史资料索引](docs/reading-index.md)

既有 V3 和 V4.0 计划保留原格式。新建计划使用 `edition: 4`、`method: "4.1"`。升级后先按[操作规程](skills/software-copyright-batch/references/lifecycle.md)读进度，保留手改件，只补失效项目。旧成品用 `verify-history` 和原回执核验。个人交付位置、工作区、匿名历史、交付物与身份资料均留在公共仓库之外。
