# 接入用户安装的软著申请资料 Skill

`materials_bridge.py` 用独立 Python 进程调用 [Fokkyp/SoftwareCopyright-Skill 的 2.5 版](https://github.com/Fokkyp/SoftwareCopyright-Skill/tree/947d5963194bfda8ce57b8b454b486f13359dee4/software-copyright-materials)。仓库不包含上游源码、模板或可执行文件。上述参考提交的 [LICENSE](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/947d5963194bfda8ce57b8b454b486f13359dee4/LICENSE) 标注 MIT。调研时主分支已经升级到 [2.7](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/ae8575086fc5bc3370328d93452c20903a2cce5a/software-copyright-materials/SKILL.md)，[许可证](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/ae8575086fc5bc3370328d93452c20903a2cce5a/LICENSE) 和 OfficeCLI 要求均有变化。请按确切版本检查安装来源、代码和适用许可。版本检查不能代替信任审查。

## 两条路径的区别

- 无人值守时，已授权的项目可以跑原版到第一个需要用户确认的步骤。保留原样的 `STOP_FOR_USER` 和 `NEXT_ACTION`。内部交付包由本工具单独构建，权属等信息留空。不要把它改名为原版正式资料。
- 正式流程用上游的人工审核及内容指纹。助手不能代填用户确认。原版资料留在单个项目工作区下，含本地路径、可能的身份资料和确认记录，不默认复制到 ZIP 或公开仓库。生成文件不会发起申报。

## 采集和业务稿

让助手从技能目录执行，须先阅读上游对应阶段的 SKILL.md 和 references 文件。先用 `batch.py init` 为已选定的一个项目建档。配置的 `root` 是授权检查的整个项目目录，原版分析会读取其中的文档及源码，在隔离的干净副本运行。不要把凭证、其他客户的资料或外部链接混进去。每个步骤以 case 为当前目录，原版只写该项目的 `软件著作权申请资料/`。

```powershell
$case = 'D:/批次/cases/project-a'
$env:SCB_MATERIALS_SKILL = 'D:/受信任工具/SoftwareCopyright-Skill/software-copyright-materials/SKILL.md'
python scripts/materials_bridge.py collect $case
```

也可通过 `--skill` 指定本地安装目录或 SKILL.md。上游和项目须分开存放。脚本拒绝其他版本，使用 PATH 上的 OfficeCLI 1.0.151，不自动安装、切换或者升级。采集成功后助手阅读 `analysis/project.json`、`草稿/业务理解证据.md`、真实运行记录与源码。填好 [project.json](commands.md)，在同级另写 `business.json`，结构示例如下。每个标题必须与手册章节一一对应，按项目实际内容填写。

```json
{
  "target_users": ["仓库复核员"],
  "core_value": "在提交盘点结果前找出数量差异并保留说明。",
  "operation_flow": ["录入实盘数", "查看差异", "核对原因"],
  "system_requirements": [
    {"item":"网络","minimum":"离线可用","recommended":"本机离线运行"}
  ],
  "faq": [{"question":"负数表示什么？","answer":"实盘数小于账面数。"}],
  "glossary": [{"term":"差异数","definition":"实盘数减去账面数。"}],
  "modules": {
    "核对盘点差异": {
      "purpose":"查看每个货位的账面数与实盘数。",
      "usage":"清点完货架后复核短缺的货品。",
      "entry":"从盘点单的差异页签进入。",
      "visible_elements":["货位","账面数","实盘数","差异数"],
      "operation_steps":["输入实盘数","检查差异数","填写原因并保存"],
      "validation_rules":["实盘数为非负整数。"],
      "feedback":["保存后该行显示核对时间。"],
      "screenshot":"保存后的货位、差异数与核对时间"
    }
  }
}
```

可补充 `product_positioning`、`software_technical_option`、`manual_sections`。无校验规则时 `validation_rules` 写空数组。助手负责行业判断、内容撰写、操作限制和证据核查。脚本将已有的项目事实、每章正文、源文件和上述补充内容合并为 `bridge-model.json`，再由原版校验。主要功能按原版要求填写 500 至 1300 个非空白字符。

```powershell
python scripts/materials_bridge.py business $case
```

退出码 0 表示本次动作正常结束。3 表示待确认，保留原文并停止这条正式流程。1 表示执行或输入异常，2 为参数错误。请勿把 3 当作生成成功。用户有意继续时，查看原版草稿和待办。项目、版本、原始配置或已参与下一阶段生成的内容变更时重新核查，必要时用新 ID 存放新版本，不删除旧稿。

## 真实确认后的续作

在明确收到相应阶段用户回复后，按原版 SKILL.md 用原版 `confirm_stage.py`、对应的 `--stage`、`--workdir` 与真实回复记录该次确认。每次只推进到下一个待办。

```powershell
python scripts/materials_bridge.py resume $case
```

1. `business` 确认后，依原版 application_fields.md 汇集用户已核实的字段，写入 case 下的 `answers.json`。以中文字段名为键、文本为值，含全称、版本、权利人、开发日期、方式、软件说明、发表情况、权利范围及取得方式、开发和运行的硬件与系统等。身份信息仅在受控的本机工作区保存。没有用户确认的事实继续留空。
2. 从原版候选清单逐个选择完整文件、写理由并检查顺序。用户确认 `code-selection` 后，继续调用原版抽取源码、拟定申请表。核对实际名称和版本、源程序量、页数以及各项建议。待用户确认 `application-fields` 后继续生成操作手册草稿。
3. 核对手册与自检记录。上游 [PR #41](https://github.com/Fokkyp/SoftwareCopyright-Skill/pull/41) 和 [PR #42](https://github.com/Fokkyp/SoftwareCopyright-Skill/pull/42) 提及默认配套文档和不适用的账号描述。2.5 版需要检查并改写这些内容。不得虚构配套资料。适配器在正式生成前检查常见残留，完整语义仍需人工复核。
4. 按用户选择记录 `screenshot-method`。选择自动采图时，先用原版 check_playwright_cli.py 验证 CLI 0.1.20，按上游 playwright_cli_screenshots.md 用该 CLI 操作程序，图片放入 `截图原始/`。用户提供时用 `用户截图/`。恢复后由原版整理。明确跳过时核对可见预留文字。批量工具自己的 Playwright Python 采图不能冒称原版 CLI 采图。
5. 截图及全部草稿最终通过用户复核后记录 `markdown`。再次恢复才会调用原版 Word/TXT 生成，输出在 `正式资料/`。已有同名目录时先核查上次结果。打开生成报告、逐页核对 Word、页眉、源码、示例数据和图文，原版构建通过不能证明符合登记或签署条件。

可将 `SCB_TEST_MATERIALS` 指向可信安装目录，再从仓库根运行 `python -m unittest discover -s tests -p test_bridge.py -v`。包含一个使用真实原版的临时样例测试，只到等待用户核实业务稿，不会触碰用户的正式项目或写入确认。
