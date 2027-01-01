# 先检查可用能力

从已信任的技能目录运行。以下命令里的 `python` 表示同一个实际执行环境，避免用系统 Python 做检查却在另一个虚拟环境运行任务。无需将本机项目、真实材料或身份数据提供给检查程序。

```powershell
python scripts/doctor.py
python scripts/doctor.py --require delivery
python scripts/doctor.py --require web delivery
python scripts/doctor.py --require web native --skill "D:/受信任工具/software-copyright-materials/SKILL.md" --json
python scripts/doctor.py --smoke --json
python scripts/doctor.py --require bundle
```

按委托选择自检范围。桌面或本机服务做[独立交付](platform-review.md)用 `--require delivery`，跳过 Playwright 与 Chrome。网页项目要回放及独立交付用 `--require web delivery`，明确要求[合订](bundle.md)用 `--require bundle`。后两种命令检查相同的组件，各组件只试运行一次。需要网页采图的服务项目同样加 `web`。

默认检查 Python、用内存图像往返测试 Pillow 的 PNG 和 JPEG、尝试导入 Playwright、定位 Chrome、在 PATH 中检查固定的 OfficeCLI 1.0.151 版本、查看 Windows 桌面 Word 注册信息。仅发现工具不能当作实测。`--require` 可指定多个要求，决定哪些能力必须通过。`--smoke` 额外实测浏览器、Word 生成和分页，单用该选项不会试印 PDF。

| 能力 | 实测内容 | 不可用时的处理 |
| --- | --- | --- |
| draft | Python 3.10+ 和 Pillow 10.3 至 14 之前 | 复核解释器与仓库 requirements.txt |
| word | draft 加 OfficeCLI 试建小文档、校验结构、回读主题与正文 | 先出底稿，检查 PATH 与 OfficeCLI 版本 |
| native | word 加桌面 Word 实测单页临时文档 | 先出待核页版，不能把估算页数当作实测值 |
| delivery | native 加 [Word 导出 PDF](https://learn.microsoft.com/en-us/office/vba/api/word.document.exportasfixedformat)、合并、A4 和中文正文回读 | 在同一解释器中检查 Pillow 及 `pypdfium2>=4.30,<6`、`pypdf>=6.14,<7`，核对 Windows PowerShell 或 pwsh、桌面 Word 与中文字体 |
| web | draft 加 Playwright 与桌面 Chrome，实际打开临时离线页面，点击并验证结果 | 核对 requirements-web.txt、桌面 Chrome 及本机启动权限。自动回放待验证 |
| bundle | web 和 delivery 的全部组件 | 核对仓库 requirements-bundle.txt。浏览器不可用时仍单独诊断打印链路 |
| materials | 验证上游 2.5 名称、固定版本、必要脚本存在和 OfficeCLI 试建 | 检查上游路径及版本。独立核对包与原版正式流程分开 |

`--skill` 可传明确核实的材料工具目录或 SKILL.md，传入时自动要求 materials。也可设置 SCB_MATERIALS_SKILL，未显式要求时仅作探测。检查不会执行上游脚本，不写确认记录，不安装、更新或移除组件。实测使用独立临时目录并在结束后清理。成功只说明样本通过，产品、Word 页数和原版门禁仍需按项目再次验证。

`--json` 输出的 `checks` 列出各组件和处理提示，`capabilities` 汇总 ready、detected、blocked 和 skipped。`required` 表示必须通过的能力，默认仅 draft。退出 0 且 `ok` 为真表示要求项全部通过，其他未指定能力仍可能受阻。退出 1 表示至少一个要求项不满足，2 表示命令用法错误。

参考 [Flutter 的诊断与隐私处理](https://docs.flutter.dev/release/release-notes/release-notes-3.0.0)、[Playwright Python](https://playwright.dev/python/docs/library) 和 [OfficeCLI](https://github.com/iOfficeAI/OfficeCLI)。诊断摘要仅给组件和错误类型，避免直接输出工作目录和命令错误原文。
