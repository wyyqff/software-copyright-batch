# 命令与字段

从技能目录运行，或将 `scripts/batch.py` 换成绝对路径。核心环境为 Python 3.10+ 与 Pillow。自动采图另需 Playwright Python 包和本机 Chrome；可直接使用用户已有实机 PNG 或 JPEG。Word 模式从 PATH 查找 OfficeCLI 1.0.151，native 另需 Windows 桌面版 Word，工具不会自行升级或安装。网络查询由助手执行。

## 盘点与登记本地任务

```powershell
python scripts/batch.py plan "D:/产品"
python scripts/batch.py scan "D:/产品/课程练习"
python scripts/batch.py init "D:/批次" --id quiz --root "D:/产品/课程练习" --name "课程练习软件" --version V1.0
```

`plan` 只看一层项目根，每项递归发现候选。未知文本格式也会收录。大文件、编码异常、模板和依赖需人工复核。工作区放在产品目录之外，同一批次重复使用同一工作区。每个不同项目执行一次 init。ID 用小写英文、数字、短横线或下划线，不超过 48 个字符。更换产品或不希望替换原交付包时用新 ID。已初始化则打开已有文件继续处理。

助手负责编辑 `D:/批次/cases/quiz/project.json`，`inventory.json` 只列候选，不自动作为交付清单。输入采用 UTF-8。按以下含义填写。

| 键 | 内容 |
|---|---|
| name / version / root | 软件全称、准确版本、本项目根目录绝对路径。只有 root 用绝对路径 |
| entry | 最终可运行入口，相对 root，如 `课程练习.exe` 或 `index.html` |
| runtime | 保持原相对路径的必要附件、动态库、离线依赖、图标、说明、测试及许可文件，逐文件列出，不用通配符 |
| source | 完整运行源码文件，UTF-8。包含必要样式，保持原始文件。入口本身是源码时也列入这里 |
| selection | 从 source 中挑出的完整文件，按阅读顺序排列。不要按字典序盲选。不足 3300 个排版行须包含所有运行源码。估算 3246–3299 行时已到第 60 页，按前 1650 行及其余全部分卷，不重复、不补行。按实际 Word 分页复核末页 |
| fields | 按已有键填写非敏感的技术和产品事实。主要功能用单行 500–1300 个非空白字符，技术特点不超过 100 字。长度是本工具模板规则，需按当日表单复查 |
| checks.tested_build_sha256 | 测试过的入口文件 SHA-256 小写十六进制。执行 `(Get-FileHash -LiteralPath "完整入口路径" -Algorithm SHA256).Hash.ToLowerInvariant()`。不能只取哈希跳过实测 |
| checks.smoke_test | 写明实测环境、业务路径、预期与实际结果，简述范围和限制 |
| checks.rule_review | 复核时间、公开出处、是否查看当期表单、疑问和需要补证的事项 |
| checks.development_record | 实际开发、文档和工具参与情况。会写入填表参考，不能填写无法证明的承诺 |
| checks.reviewer_notes | 其他核对情况。checks 全部随包交付，不写身份信息或内部机密 |
| manual | intro、features、requirements、faq、glossary 为非空段落，换行分段。chapters 按实机流程排列，结构见下方 |

```json
{
  "title": "恢复中断的练习",
  "body": "从学习首页打开未完成的练习。核对上次所选答案和标记，再继续作答。若另一窗口已经交卷，请刷新后打开原报告。",
  "image": "01.png",
  "evidence": "src/session.js"
}
```

每章一幅图，文件名相对本项目 `images/`。evidence 必须属于 source。正文用纯文本，不要内嵌 HTML 或远程图片。所有程序文件路径用正斜杠，如 `web/app.js`。运行依赖与源码不可重复。若需要保留 node_modules 等被排除的依赖，先构建可分发成品或提供合法的离线安装方式，禁止绕过滤除规则夹带环境文件。

## 可选的实机截图

只在可丢弃的本地测试数据上运行。以独立端口启动真实程序，在项目工作子目录写 `shots.json`，先核对按钮、选择器和动作副作用。以下是场景结构示例，按实际产品替换。

```json
[
  {"file":"01.png","path":"/","ready":"main h1"},
  {"file":"02.png","path":"/","steps":[{"action":"click","selector":"button[data-tab='history']"}],"ready":"#historyTable","full":true}
]
```

```powershell
python scripts/capture.py "D:/批次/cases/quiz" --url http://127.0.0.1:18761
```

采图脚本仅连接本机服务，复用同一次无痕会话。支持 wait、click、check、select、fill；后两种另填 value。ready 应唯一且能证明目标状态已加载。默认不覆盖已有图，重新拍摄可加 `--replace`。网页若依赖跨域资源或混合应用，改用经核对的既有截图。采图后检查遮挡及隐私，保留 PNG/JPEG，短边至少 300、长边至少 600，像素数不超 4000 万。不要把虚构测试图片用于真实项目。

## 构建与恢复

```powershell
python scripts/batch.py build "D:/批次" --mode draft
python scripts/batch.py build "D:/批次" --mode native --only quiz
python scripts/batch.py verify "D:/批次/交付/quiz.zip"
```

不传 `--only` 时运行 cases 里的所有项目。多个 ID 以空格隔开。一次只跑一个批处理实例。模式互不覆盖。

| 模式 | 输出目录 | 检查 |
|---|---|---|
| draft | 草稿包 | 免 OfficeCLI，程序、截图、可编辑底稿、填表参考。没有 Word |
| word | 待核页 | 增加 Word 文档，检查主题、结构、逐段回读与图片数量。实际页数留空 |
| native（默认） | 交付 | 另取 Word 实际页数。代码页数须与预期吻合。仍需核对每页内容、完整性与签章条件 |

`last-run.json` 记录最近一批。built 是新包，unchanged 是相同输入复验通过，blocked 表示该项未交付。任何一项阻塞整体退出码为 1。修复后重跑，已知且未改变的包会跳过。更换 Word、浏览器、字体或其他外部环境时用 `--force` 复核。包被手工改过会拒绝覆盖，先另存并移出目标路径。只对同一项目、同一模式自动更新。更改入口以外的代码时也必须重新构建实测，哈希本身不能证明源码与二进制对应。

verify 仅用于本工具生成的本地可信包，检查归档结构、文件清单与内容摘要。摘要不是数字签名，也无法证明作者、法律状态或开发事实。核对记录不会把机器上的项目根路径写入包，但实际源码、截图和人工录入字段仍需检查。

## 独立桌面或服务包

上述 `build` 是核对包。需完整交接时按[平台实录](platform-review.md)填项目的 `handoff` 阅读提示与 `platform.json`，完成 Word 核页，运行 `flow.py deliver $B --standalone --only quiz`。按实际平台完成解压核对后，运行 `flow.py handoff $B --standalone --only quiz` 放到[交付位置](lifecycle.md#本机交付位置)。已有 `flow` 计划用实际 `$W` 和 `--platform`。已有离线网页不能当作桌面程序。没有启动授权时只做获准的文档工作。
