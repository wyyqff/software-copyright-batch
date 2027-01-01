# 受托使用原作者的确认流程

默认仅走[内部初稿](materials-draft.md)，由助手整理资料、保留待核项、每款交付一个 ZIP，接收人无需安装原版或编写 JSON。只有明确要求走 [Fokkyp 原版](https://github.com/Fokkyp/SoftwareCopyright-Skill)时才进入本页。先按[登记前分流](registration.md)查声明与事实。存在冲突时不代作承诺，不标记可提交。

## 版本与边界

- 2027-01-01 对照了[桥接支持的 2.5](https://github.com/Fokkyp/SoftwareCopyright-Skill/tree/947d5963194bfda8ce57b8b454b486f13359dee4/software-copyright-materials)与[上游 2.7](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/ae8575086fc5bc3370328d93452c20903a2cce5a/software-copyright-materials/SKILL.md)。2.5 参考提交标注 [MIT](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/947d5963194bfda8ce57b8b454b486f13359dee4/LICENSE)，2.7 的[许可文本](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/ae8575086fc5bc3370328d93452c20903a2cce5a/LICENSE)和 OfficeCLI 约束已变。桥接仅以独立进程调用本机受信任的 2.5，仓库不含上游源码、模板或程序。
- 升级前核对准确提交、许可、依赖、申请字段、产物结构和确认指纹。在隔离目录验证旧记录保护和未确认时的停止行为。遇到不支持的版本保留原安装，不篡改版本号、不自动降级。2.7 的手册改进已用于内部初稿复核。
- 无人值守时停在第一处需用户确认的步骤，原样保留 `STOP_FOR_USER` 和 `NEXT_ACTION`。每步按实收回复处理，不能以“全权安排”代替内容审核。原版资料留在单个项目工作区，含本地路径、可能的身份资料和确认记录，不默认复制到 ZIP 或公开仓库。原版生成文件不会发起申报。

## 采集和业务稿

助手阅读原版对应阶段的 SKILL.md 和 references。已有流程工作区时执行 `python scripts/flow.py materials "$W" --id <id> --skill <已核安装路径>`，按状态逐次推进。单独使用适配器时，沿用已有项目目录或用 `batch.py init` 新建。下例为单独使用。两种入口操作同一项目时必须指向同一 case，勿重复建档。

采集前核对 `project.json` 的全称、版本与本次构建，采集快照会绑定两项。[原版 2.5](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/947d5963194bfda8ce57b8b454b486f13359dee4/software-copyright-materials/SKILL.md#L249-L260)对低于 V1.0 的版本会提示另选 V1.0。[中心填表说明](https://www.ccopyright.com.cn/index.php?optionid=1081)只将其作为格式示例。按实确认，换版另建项目 ID，勿只改 `answers.json`。

`root` 指向获准检查的项目隔离副本。原版会读取其中的文档及源码，排除凭证、其他客户资料和外部链接。每步以 case 为当前目录，原版只写该项目的 `软件著作权申请资料/`。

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

## 业务稿校验与旧版衔接

采集时记录证据 Markdown 与 JSON 的摘要。原版脚本成功生成业务理解的 Markdown 和 JSON 后，适配器才会记录业务输入与两份草稿的摘要。原版确认脚本写入的确认状态、说明、时间与指纹单独处理。需要修改未确认的业务稿时，先备份，再调整项目配置或 `business.json`，重跑 `materials_bridge.py business` 后核对两份新稿。已确认的业务稿发生变化时，另建项目 ID 保留旧记录。

旧版未确认稿如缺少生成时的快照，先备份并核对，再按上述步骤重新生成。旧版已确认但尚未保存后续绑定记录时，无法核实此前审阅的内容，应另建 ID。

## 真实确认后的续作

在明确收到相应阶段用户回复后，按原版 SKILL.md 用原版 `confirm_stage.py`、对应的 `--stage`、`--workdir` 与真实回复记录该次确认。每次只推进到下一个待办。

```powershell
python scripts/materials_bridge.py resume $case
```

1. `business` 确认后，助手按[原版字段说明](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/947d5963194bfda8ce57b8b454b486f13359dee4/software-copyright-materials/references/application_fields.md)列出本版已有的全称、版本、权利人、开发日期和方式、软件说明、发表情况、权利范围与取得方式、开发及运行环境等供用户确认。仅追问缺项或矛盾，不让用户重填。确认值写入 case 下的 `answers.json`，中文字段名为键，文本为值。身份信息仅存受控本机。未知留空，缺必填项保留待办。无简称或未发表时相应简称或首次发表日期留空。已发表核日期，另核原版字段未覆盖的首次发表地点。省略自动统计的 `源程序量` 与 `页数`。已绑定的旧记录先核实际数字，勿直接改写确认文件。
2. 从原版候选清单逐个选择完整文件、写理由并检查顺序。用户确认 `code-selection` 后，继续调用原版抽取源码、拟定申请表。核对实际名称和版本、源程序量、页数以及各项建议。待用户确认 `application-fields` 后继续生成操作手册草稿。
3. 核对手册与自检记录。上游 [PR #41](https://github.com/Fokkyp/SoftwareCopyright-Skill/pull/41) 和 [PR #42](https://github.com/Fokkyp/SoftwareCopyright-Skill/pull/42) 提及默认配套文档和不适用的账号描述。2.5 版需要检查并改写这些内容。不得虚构配套资料。适配器在正式生成前检查常见残留，完整语义仍需人工复核。
4. 按用户选择记录 `screenshot-method`。选择自动采图时，先用原版 check_playwright_cli.py 验证 CLI 0.1.20，按上游 playwright_cli_screenshots.md 用该 CLI 操作程序，图片放入 `截图原始/`。用户提供时用 `用户截图/`。恢复后由原版整理。明确跳过时核对可见预留文字。批量工具自己的 Playwright Python 采图不能冒称原版 CLI 采图。
5. 截图及全部草稿最终通过用户复核后记录 `markdown`。再次恢复才会调用原版 Word/TXT 生成，输出在 `正式资料/`。已有同名目录时先核查上次结果。打开生成报告、逐页核对 Word、页眉、源码、示例数据和图文，原版构建通过不能证明符合登记或签署条件。

## 复查已生成的文件

根据上游选材清单核对代码全卷或前、后两卷，以及同名软件的操作手册、申请表信息和生成报告。缺卷、混入旧卷、空文件都会阻止写入生成回执。生成成功后再次执行 `resume` 会核对最终确认记录、草稿清单、各项输入和输出摘要，重显报告警告，保留原文件。没有回执的旧目录不会被脚本覆盖。

[作者答复 #27](https://github.com/Fokkyp/SoftwareCopyright-Skill/issues/27#issuecomment-5728167465)说明前后两卷是编辑稿。一般交存超过 60 页时，前、后各 30 页内部连续，两卷间可省略中段。按[中心申请须知第 10 项](https://www.ccopyright.com.cn/index.php?optionid=1057)核 PDF，若当次程序栏仅收一个文件，按前、后顺序合并同版导出件。回执只证明清单及摘要一致。仍须打开实物核[分页](https://github.com/Fokkyp/SoftwareCopyright-Skill/issues/32)、卷间衔接、每页内容、截图及跳过截图时的预留位置。

可将 `SCB_TEST_MATERIALS` 指向可信安装目录，再从仓库根运行 `python -m unittest discover -s tests -p test_bridge.py -v`。包含一个使用真实原版的临时样例测试，只到等待用户核实业务稿，不会触碰用户的正式项目或写入确认。
