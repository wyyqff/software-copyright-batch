# 软著项目全流程制作 · V2.1

给 Codex 一个方向，助手负责联网调研、选题、设计开发、测试和文档。脚本负责记录选择、回放操作、检查文件、生成 Word 核对稿、批量打包和解压复测。每个项目只交付一个中文 ZIP。

[120 项改进与复验](docs/iteration-v21.md) · [使用说明](skills/software-copyright-batch/SKILL.md) · [新项目流程](skills/software-copyright-batch/references/lifecycle.md) · [已有项目](skills/software-copyright-batch/references/commands.md) · [原版材料接口](skills/software-copyright-batch/references/materials-bridge.md) · [35 个项目调研](docs/research-v2.md) · [实测与迭代](docs/evaluation.md)

## 这版解决了什么

- 助手从入围选题中检查哪些有需求原文、失败案例和可独立复算的结果。对反例和备选方案给出取舍理由。
- 真实浏览器回放覆盖原目录与解压后的六组窗口。可核对 CSV、SVG、JSON 的内容，导出后再导入，检查业务数据能否恢复。
- 交接核对稿前复查 Word 实际内容、截图、页眉、分卷和隐藏信息。离线工作台分别列出已复测、待完成和需修复的项目，展示可下载版本、图文场景和辅助复核建议。
- 升级已有批次时保留原目录。回放器已更新，先查调研，再按[升级步骤](skills/software-copyright-batch/references/lifecycle.md#工作台与续跑)重新回放和复核，旧回执不能直接沿用。

## 用一句话开工

> 使用 $software-copyright-batch，方向是印刷制作。从零做一款能离线使用的软件，自己选具体场景，优先界面和交互。验收后接入本机材料 Skill 2.5，交付一个中文压缩包，标明待核实事项。

> 使用 $software-copyright-batch 分别做农业、办公、科研三个项目。比较已有产品，避免业务雷同。每个项目分别验收和打包，单项失败保留进度。

> 使用 $software-copyright-batch 只整理现有的第 1 项。不要修改程序。核对当前版本、实机截图和源码，给我一个登记前交接包。

## 从方向到成品

| 阶段 | 可以检查的结果 |
| --- | --- |
| 联网、选题 | 至少十个细分方向，包含需求证据、失败案例、实现与许可。评分代表制作和验证的可行性 |
| 设计、开发 | 新项目默认至少八项业务能力、三条完整流程。对照历史题名、功能、业务规则与界面 |
| 实机、视觉 | 离线 HTML 在六组逻辑窗口回放，检查关键数据、导出内容、异常反馈、横向溢出，助手检查截图并改进 |
| 材料、预审 | 核对名称版本、源程序量、章节与图片、选材出处。OfficeCLI 生成后回读。native 用桌面 Word 核页 |
| 解压、交付 | 离线 HTML 从 ZIP 在新的中文空格路径重新运行，通过后进入输出目录。每项独立回执，失败可续做 |

**适用边界**　新项目的自动回放驱动针对本地静态 HTML。原生程序、需要服务的应用沿用独立的开发与实机验收路线，按实际环境操作。单独运行 Python 命令无法替代联网阅读、开发和审美判断。项目事实、图片和复核记录应由执行者据实填写。测试不会判定法律资格。

## 安装

Windows PowerShell 示例。Python 3.10+，安装到当前用户的 Codex 技能目录。首次安装时按下列步骤操作。已有同名安装请先备份并比对本地改动。

```powershell
git clone https://github.com/wyyqff/software-copyright-batch.git
Set-Location software-copyright-batch
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$skills = Join-Path $homeDir 'skills'
$dest = Join-Path $skills 'software-copyright-batch'
if (Test-Path -LiteralPath $dest) { throw '已有同名技能，请先比对' }
New-Item -ItemType Directory -Force -Path $skills | Out-Null
python -m pip install -r requirements-web.txt
python -m unittest discover -s tests -v
python skills/software-copyright-batch/scripts/doctor.py
Copy-Item -LiteralPath 'skills/software-copyright-batch' -Destination $dest -Recurse
```

重新打开会话后调用 `$software-copyright-batch`。只用原有批处理与底稿可安装 `requirements.txt`。自动回放另需桌面 Chrome。生成 Word 需要全局 [OfficeCLI 1.0.151](https://github.com/iOfficeAI/OfficeCLI/releases/tag/v1.0.151)。实测页数需要 Windows 上的 Microsoft Word。工具不会自动安装或升级这些组件。

需要原版确认流程时，另行安装并核查 [software-copyright-materials 2.5](https://github.com/Fokkyp/SoftwareCopyright-Skill/tree/947d5963194bfda8ce57b8b454b486f13359dee4/software-copyright-materials)。向助手提供安装路径，或设置 `SCB_MATERIALS_SKILL`。适配器通过独立进程调用原版，检查版本、采集项目证据、生成业务稿，等待实际确认后按原版规则续做。上游主分支已有差异，不能直接混用。

## 交付与登记

```text
软件全称_V1.0_项目ID.zip
└── 软件全称_V1.0/
    ├── 00_请先阅读.txt
    ├── 01_登记材料（内部核对稿）/   填表参考、源程序和图文手册
    ├── 02_软件本体/               程序、运行资源及授权交付的源码
    └── 03_中间材料/               空白权属变量、底稿、截图与核对记录
```

上面展示 V2 离线应用的 native 输出。`draft` 只有底稿，`word` 没有实测页数。内部包与原版正式资料分开。不要整包上传，交付前核实源代码分发权限。个人信息、业务项目和上游确认记录保存在仓库外。ZIP 摘要只能检测意外变化，不能证明身份或权利。

依据[登记办法](https://www.ncac.gov.cn/xxfb/flfg/bmgz/202410/t20241015_869486.html)，需核实申请主体、证明材料与交存范围。[签章文字调整对照](https://www.ssia.org.cn/page65?article_id=2588)涉及 AI 参与开发、文档与材料的声明。执行时复核当期表单和实际开发情况。无法如实作出声明时不得签署。此工具不代签、不提交、不承诺通过率。

## 维护与复验

先看 [V2.1 逐项复验](docs/iteration-v21.md)、[环境自检](skills/software-copyright-batch/references/environment.md)和[助手自查清单](skills/software-copyright-batch/references/self-review.md)。[V2.0 实测与迭代](docs/evaluation.md)包括描述盲测、自动化回归、真实应用验证、已修复问题和下一轮评测建议。阅读[本轮调研](docs/research-v2.md)和[早期同类工具对照](docs/research.md)可追溯具体选择。仓库仅发布技能、脚本和测试，不含用户的软件及登记材料。
