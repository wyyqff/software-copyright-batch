# software-copyright-batch

一套给 Codex 使用的中文 Skill，把软件开发、成品验收、登记前材料核对和分项目交接串起来。既可只处理一个项目，也能把若干项目作为一批运行。每个项目独立生成一个 ZIP，能单独重做。

**适用范围**　已获授权的真实软件项目。输出保留“内部核对稿”标识。工具不会替签、代报、虚构权属或承诺通过率。涉及生成式工具参与时，先核对登记机构现行承诺，留存真实记录。

[技能入口](skills/software-copyright-batch/SKILL.md) · [完整工作流](skills/software-copyright-batch/references/workflow.md) · [命令与配置](skills/software-copyright-batch/references/commands.md) · [16 个同类仓库的考察](docs/research.md)

## 在 Codex 里直接使用

安装后可以直接说：

> 使用 $software-copyright-batch 盘点指定目录，只做第 1 项。先读需求，界面排版和交互优先，补齐功能并增加至少五个真正有用的功能。完成验收后再整理材料。未知权属和日期留空，最后只给我一个包含登记核对稿、软件本体、中间材料的 ZIP。

> 使用 $software-copyright-batch 处理本批已经完成的 A、B、C 三个项目。不要修改已有程序。分别核查可运行版本、截图、源码和文档。单项失败继续下一项，最后列出成功包及具体缺口。

> 使用 $software-copyright-batch 从上次工作区续跑。先看 last-run.json，只修复失败项，不重复打包其余项目。

## 从一次交付归纳出的流程

| 阶段 | 助手要解决的问题 | 可检查的结果 |
| --- | --- | --- |
| 01 范围 | 多项目中哪些已授权，哪些只有需求 | 盘点表、对应路径和下一步 |
| 02 查证 | 当前规则、成功经验、常见补正与许可 | 来源、日期、适用性和疑问 |
| 03 设计与开发 | 主要用户、核心任务、数据规则、界面和新增功能 | 可运行成品、与需求对应的验收样例 |
| 04 优化 | 测试先行，整理重复实现，检查宽窄窗口、空状态和异常反馈 | 回归结果、旧数据兼容性 |
| 05 成品复验 | 从发布版本启动，隔离测试数据，实际操作并采图 | 入口哈希、测试记录、真实截图 |
| 06 组织证据 | 区分全部运行源码、选材范围和最终交存页数 | 一个项目一份配置，每章标明源码出处 |
| 07 生成材料 | 统一名称版本，填表参考、代码、带图手册、空白变量 | 三种执行模式，区分是否核过页数 |
| 08 检查与交付 | 重读正文、核查截图、校验 ZIP 和解压运行 | 单项目单包，单项失败可重跑 |

**分工**　Codex 负责理解需求、写软件、评审界面、测试真实产品、查证资料、填写项目配置、撰写操作内容和目检文档。Python 负责发现、读取、折行、截图、生成、回读、打包和续跑。仅运行命令不会从一句话自动写出新软件。配置中的实测记录由执行者提供，工具不能证明记录本身属实。

## 安装与首次运行

Windows PowerShell 示例。仅复制实际 Skill 子目录。已有同名安装时先自行比较更改。

```powershell
git clone https://github.com/wyyqff/software-copyright-batch.git
Set-Location software-copyright-batch
$root = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$skills = Join-Path $root 'skills'
$dest = Join-Path $skills 'software-copyright-batch'
if (Test-Path -LiteralPath $dest) { throw '已有同名 Skill，请先核对版本' }
New-Item -ItemType Directory -Force -Path $skills | Out-Null
Copy-Item -LiteralPath 'skills/software-copyright-batch' -Destination $dest -Recurse
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

使用 Python 3.10 或更高版本。运行脚本的解释器需能导入 Pillow。可选自动截图另装 `python -m pip install playwright`，使用本机 Chrome。生成 Word 需要全局 [OfficeCLI 1.0.151](https://github.com/iOfficeAI/OfficeCLI/releases/tag/v1.0.151)，实测分页另需 Windows 和 Microsoft Word。技能不静默安装这些组件。若当前会话没有发现新技能，请新开会话。

```powershell
$tool = Join-Path $dest 'scripts/batch.py'
python $tool plan 'D:/待处理项目'
python $tool init 'D:/软著工作区' --id project-a --root 'D:/待处理项目/项目A' --name '项目全称' --version V1.0
# 先让助手实测并完善 cases/project-a/project.json 和 images，然后运行
python $tool build 'D:/软著工作区' --mode native --only project-a
python $tool verify 'D:/软著工作区/交付/project-a.zip'
```

盘点时自动跳过本工具仓库、含项目配置的工作区和内置 Python 的 runtime 目录。会列出 EXE、CMD、BAT、SH 等候选入口，执行前仍需核对启动脚本。实际交付所需的运行环境要在配置中另行列出。

批量运行时为每个项目初始化不同的 ID，省略 `--only` 即可串行处理全部已登记项目。完整输入样例见[配置说明](skills/software-copyright-batch/references/commands.md)。没有 Word 时用 `--mode word` 生成待核页版，没有 OfficeCLI 时用 `--mode draft` 生成底稿。三档使用不同目录，不会把估算页数写成实测页数。

## 交付布局

```text
交付/
└── project-a.zip
    └── project-a_V1.0/
        ├── 01_登记材料（内部核对稿）/  填表参考、源程序、图文手册
        ├── 02_软件本体/              入口、配置中列出的源码及运行资源
        └── 03_中间材料/              空白变量、手册与原图、代码底稿、核对记录
```

软件本体与中间材料用于授权交接，不应整包上传至登记平台。完整源码和程序仅在有权交付时提供。工作区、实机文件、个人信息和业务数据请保存在仓库之外。

## 检查与限制

- 已执行本地单元测试，覆盖混合成功和失败批次、重跑、文件越界、重复图片、外部修改、源码首尾和归档异常等。另在 Windows 上用真实本地应用检验了 14 幅截图、两份各 30 页的源码和 Word 正文回读。公开库不含该应用。
- 本地 Web 页面可选自动采图。原生桌面和移动端需提供真实截图。输出以中文图文手册为主，暂不支持无界面程序专用文档、手册自动分卷、例外交存和在线提交。
- 对照[国家版权局登记办法](https://www.ncac.gov.cn/xxfb/flfg/bmgz/202410/P020241015604759788122.pdf)和[登记表变动参考](https://www.ssia.org.cn/page52?article_id=2588)核实当期要求。规则不是永久固定的。人工审核范围及各类使用情况请向登记机构核实。
- 脚本仅拒绝部分常见敏感文件和不安全路径，不能替代隐私审查。ZIP 自带摘要用于发现意外变更，不提供签名认证。
