# 软件著作权批次 Skill · V3.0

给 Codex 一个方向，或指定已有项目、PDF、补正意见。助手按委托范围调研、开发和复核，脚本负责保留证据、重放操作、核对材料及本地交接。**可以批量验证软件和内部核对稿。不能自动证明权利、代签、代报或承诺获证。**

[三款试制复盘](docs/iteration-v3.md) · [230 份资料索引](docs/reading-index.md) · [经验与开源实现](docs/research-v3.md) · [Skill 入口](skills/software-copyright-batch/SKILL.md) · [原版材料接口](skills/software-copyright-batch/references/materials-bridge.md)

## 直接使用

> 用 $software-copyright-batch 评估仓储收货方向。只查需求、失败案例和登记风险，先给出是否值得做的判断。

> 用 $software-copyright-batch 从两个不同方向各做一款可信离线工具。先验证最难的业务结果和异常恢复，再完成界面、实测和内部核对稿。交回同一委托人的一个中文 ZIP。

> 用 $software-copyright-batch 只读核查我指定的源程序和说明书 PDF。列出可疑页码、原因和需要人工查证的事项，不改原件。

| 要做什么 | 从哪里开始 |
|---|---|
| 判断声明、权属、升级、补正或相关业务 | [登记前分流](skills/software-copyright-batch/references/registration.md) |
| 已有材料只查疑点 | [已有 PDF 核对](skills/software-copyright-batch/references/pdf-audit.md)，无需运行软件或打开 Word |
| 从行业方向选题并开发 | [操作规程](skills/software-copyright-batch/references/lifecycle.md)，使用业务需求、独立复算与失败样例评估 |
| 只改已有产品或核对手册 | [现有项目](skills/software-copyright-batch/references/commands.md)与[手册](skills/software-copyright-batch/references/manual-review.md) |
| 查批次缺口、交一个包或核旧副本 | [合订与研读](skills/software-copyright-batch/references/bundle.md) |
| 检查本机是否满足条件 | [环境自检](skills/software-copyright-batch/references/environment.md)，`doctor.py --require bundle` 实测 Chrome、Word 和中文 PDF |

## 实测结论

三个离线业务样本共 11 条流程、65 个场景。每轮六组窗口与像素比共 390 次回放、2,232 项界面断言。实测覆盖程序、异常、导出、恢复、真实分页与解压后的副本。针对已知问题的同一组回归与对照，V2.1 通过 5/16，V3.0 通过 16/16。另做的任务判断盲测两版持平。详见[覆盖范围、计分方法与限制](docs/iteration-v3.md)。

三件样本都涉及生成内容，均提示与公开表单样式冲突。依据[中心公告](https://www.ccopyright.com.cn/index.php?optionid=999&method=view&optionid=999&auto_id=1524)和[协会对照](https://www.ssia.org.cn/page65?article_id=2588)，要核对当次签章页与代码、文档、申请材料的真实制作经过。无法如实承诺时不得签署。权利和证明文件按[登记办法](https://www.ncac.gov.cn/xxfb/flfg/bmgz/202410/t20241015_869486.html)另核。

自动回放和多项合订适用于有权交源码、可以真实测试备份恢复的离线 HTML。同一授权范围才可合订。桌面客户端、服务端与硬件程序按其环境单独验收。申请材料只需核验时无需走开发和打包流程。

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
python -m pip install -r requirements-bundle.txt
python -m unittest discover -s tests -v
python skills/software-copyright-batch/scripts/doctor.py
Copy-Item -LiteralPath 'skills/software-copyright-batch' -Destination $dest -Recurse
```

重新打开会话后调用 `$software-copyright-batch`。只需回放可安装 `requirements-web.txt`。只用批处理与底稿可安装 `requirements.txt`。自动回放另需桌面 Chrome。生成 Word 需要全局 [OfficeCLI 1.0.151](https://github.com/iOfficeAI/OfficeCLI/releases/tag/v1.0.151)。实测页数需要 Windows 上的 Microsoft Word。工具不会自动安装或升级这些组件。

需要原版确认流程时，另行安装并核查 [software-copyright-materials 2.5](https://github.com/Fokkyp/SoftwareCopyright-Skill/tree/947d5963194bfda8ce57b8b454b486f13359dee4/software-copyright-materials)。向助手提供安装路径，或设置 `SCB_MATERIALS_SKILL`。适配器通过独立进程调用原版，检查版本、采集项目证据、生成业务稿，等待实际确认后按原版规则续做。上游主分支已有差异，不能直接混用。

## 一包交接

```text
软件与登记核对稿.zip
└── 软件交接册/
    ├── 00_打开交接台.html
    ├── 00_复盘/                 批量制作可行性、可选的研读资料
    ├── 01_软件全称_V1.0/
    │   ├── 00_请先阅读.txt
    │   ├── 01_登记材料（内部核对稿）/   填表参考、源程序与设计说明 PDF
    │   ├── 02_软件本体/              可运行文件与获准交付的源码
    │   └── 03_中间材料/              手册、可编辑稿、截图、验收证据及空白权属变量
    └── 02_其他软件_版本号/
```

完整解压后打开交接台。原版材料的业务确认单独保留。不要整包上传至登记系统。历史回执只证明文件与保管的副本相符。

## 维护

用 `python -B -m unittest discover -s tests -v` 回归。需要升级时先备份并比对本地自定义内容，再按[续跑说明](skills/software-copyright-batch/references/lifecycle.md#工作台与续跑)更新受影响的记录。不要手改日期或指纹沿用旧验收。项目、研读底稿、身份信息和真实测试记录保存在公开仓库外。

[上一版 120 项复验](docs/iteration-v21.md) · [V2 评估](docs/evaluation.md) · [35 个开源项目](docs/research-v2.md) · [早期工具对照](docs/research.md)
