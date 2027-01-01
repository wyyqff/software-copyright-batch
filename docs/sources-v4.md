# V4 采用了哪些成熟方法

2027-01-01 查阅。下表为当日 GitHub 仓库页面显示的约数，k 表示千。多个 Skill 共用同一仓库的总星数。星数帮助决定优先研读的顺序。实际采用还要看能否解决手头任务、维护状态、当前版本和适用许可。它们不能用来推算产品质量、登记条件或通过率。

**使用时从当前问题出发。** [工具选择表](../skills/software-copyright-batch/references/methods.md)列出可以调用的现有能力。流程只在需要时读取对应实战页和维护者原文，无需先安装下表项目。仓库没有打包它们的程序、模板、图片或整套指令。

## 先决定值不值得做

| 参考项目 | 约千星 | 采用的办法 |
| --- | ---: | --- |
| [ECC](https://github.com/affaan-m/ECC) | 333 | [Search First](https://github.com/affaan-m/ECC/blob/main/skills/search-first/SKILL.md) 先查依赖、库和已有工具。能用现成实现就只补行业差异 |
| [Vercel Skills](https://github.com/vercel-labs/skills) | 46 | [Find Skills](https://github.com/vercel-labs/skills/blob/main/skills/find-skills/SKILL.md) 用平台、对象、动作找专用技能，再看原仓库 |
| [PM Skills](https://github.com/phuryn/pm-skills) | 29.2 | [三种视角](https://github.com/phuryn/pm-skills/blob/main/pm-product-discovery/skills/brainstorm-ideas-new/SKILL.md)各找五种机会。合并同义项，前三项才深入读与试 |
| [Product Manager Skills](https://github.com/deanpeters/Product-Manager-Skills) | 8.5 | [Jobs to Be Done](https://github.com/deanpeters/Product-Manager-Skills/blob/main/skills/jobs-to-be-done/SKILL.md) 顺着用户已经付出的代价找需求 |
| [gstack](https://github.com/garrytan/gstack) | 147 | [Office Hours](https://github.com/garrytan/gstack/blob/463445f9aaa5d4779911790e3e5fbe747966e26b/office-hours/SKILL.md) 追问最具体的一次返工，设想用户仍不愿换工具的原因 |
| [Anthropic Knowledge Work Plugins](https://github.com/anthropics/knowledge-work-plugins) | 38.8 | [产品构思](https://github.com/anthropics/knowledge-work-plugins/blob/main/product-management/skills/product-brainstorming/SKILL.md) 在同一个障碍上试删步骤、改变顺序与跨行借鉴 |
| [BMad](https://github.com/bmad-code-org/BMAD-METHOD) | 57.6 | [分段工作](https://docs.bmad-method.org/start/how-bmad-works/) 只做这次受托范围内缺失的部分 |

[选题实战](../skills/software-copyright-batch/references/product-playbook.md)把这些方法接入 `start → shortlist → rank`。下面三种情况需要分开判断。

- [Actual Budget 的合并请求](https://github.com/actualbudget/actual/issues/669)后来有[功能实现](https://github.com/actualbudget/actual/pull/4739)和[转账关系修复](https://github.com/actualbudget/actual/pull/7600)。客户几年前的抱怨已经有解决方案时，先查最新版最快的路径。
- [Immich 外部库的说明](https://docs.immich.app/features/libraries/)与[使用者迁移反馈](https://github.com/immich-app/immich/issues/5629)提示要追踪人手工整理的内容。用少量样本核实移动、冲突和回退后还能保留哪些关系，再判断能否形成差异。
- [FreeCAD 旧图报告](https://github.com/FreeCAD/FreeCAD/issues/21540)与[尺寸修复手册](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/TechDraw_DimensionRepair.md)把“知道哪一处错了以后怎样改”和“在大量文件里找到哪一处错了”区分开。先核实旧版依据能否提供可信的参照，再考虑自动定位。

## 从行业动作决定界面

| 参考项目 | 约千星 | 采用的办法 |
| --- | ---: | --- |
| [Anthropic Skills](https://github.com/anthropics/skills) | 214 | [Frontend Design](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md) 先决定让人认出工作对象的视觉特征。另用其 Skill Creator 和 Webapp Testing 的方法 |
| [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | 177 | 根据产品用途、信息密度和平台比较候选风格，统一字体、间距与控件习惯 |
| [Taste Skill](https://github.com/Leonxlnx/taste-skill) | 136 | [工具界面方法](https://github.com/Leonxlnx/taste-skill/blob/main/skills/taste-skill/SKILL.md) 从已经在工作的页面出发，首屏露出主要操作 |
| [Impeccable](https://github.com/pbakaus/impeccable) | 135 | [评审](https://github.com/pbakaus/impeccable/blob/main/skill/reference/critique.md)后分别做适配、异常处理和细节修正，区分新手与高频用户 |
| [shadcn/ui](https://github.com/shadcn-ui/ui) | 132 | [官方组件 Skill](https://github.com/shadcn-ui/ui/blob/main/skills/shadcn/SKILL.md) 先看当前主题、已有变体和差异再改组件 |
| [Vercel Agent Skills](https://github.com/vercel-labs/agent-skills) | 36.6 | [Web 界面规范](https://github.com/vercel-labs/agent-skills/tree/main/skills/web-design-guidelines) 核对焦点、表单、动效与交互习惯 |
| [Google Stitch Skills](https://github.com/google-labs-code/stitch-skills) | 19.2 | [设计规范提取](https://github.com/google-labs-code/stitch-skills/blob/main/plugins/stitch-utilities/skills/design-md/SKILL.md) 从胜出方案提取可跨页复用的视觉规则 |
| [OpenAI Plugins](https://github.com/openai/plugins) | 13.8 | 先读[产品上下文](https://github.com/openai/plugins/blob/main/plugins/product-design/skills/get-context/SKILL.md)再做[工作界面](https://github.com/openai/plugins/blob/main/plugins/build-web-apps/skills/frontend-app-builder/SKILL.md)。[旧技能库](https://github.com/openai/skills)仅作历史索引 |
| [WinUI Gallery](https://github.com/microsoft/WinUI-Gallery) | 3.8 | Windows 项目使用平台的列表、详情、窄窗与键盘范例 |

[界面实战](../skills/software-copyright-batch/references/ui-playbook.md)用[PowerRename 的改名预览](https://learn.microsoft.com/en-us/windows/powertoys/powerrename)和[Advanced Renamer 重名处理](https://advancedrenamer.com/user_guide/name_collision_rules)示范如何对照同行。用会产生同名冲突的两个文件，看人能否发现问题、精确定位和修改规则。三份布局面对同一任务，评审人先看方案再看偏好。

## 从规则到能交接的结果

| 参考项目 | 约千星 | 采用的办法 |
| --- | ---: | --- |
| [Matt Pocock Skills](https://github.com/mattpocock/skills) | 364 | [领域建模](https://github.com/mattpocock/skills/blob/main/skills/engineering/domain-modeling/SKILL.md)区分同名异义。按[完整任务拆分](https://github.com/mattpocock/skills/blob/main/skills/engineering/to-tickets/SKILL.md)贯通输入、计算、保存和交接 |
| [Superpowers](https://github.com/obra/superpowers) | 347 | [定位原因](https://github.com/obra/superpowers/blob/main/skills/systematic-debugging/SKILL.md)追到最早的错误，再用[技能编写方法](https://github.com/obra/superpowers/blob/main/skills/writing-skills/SKILL.md)把反复误判写成匿名反例 |
| [Spec Kit](https://github.com/github/spec-kit) | 158 | [独立验收故事](https://github.com/github/spec-kit/blob/main/templates/spec-template.md)和[跨文档检查](https://github.com/github/spec-kit/blob/main/templates/commands/analyze.md)把能力、实际操作和手册接起来 |
| [PowerToys](https://github.com/microsoft/PowerToys) | 143 | [桌面验证 Skill](https://github.com/microsoft/PowerToys/blob/main/.github/skills/powertoys-verification/SKILL.md)分别记录操作、观察和结论，受阻项目单列 |
| [Addy Osmani Agent Skills](https://github.com/addyosmani/agent-skills) | 128 | [代码评审](https://github.com/addyosmani/agent-skills/blob/main/skills/code-review-and-quality/SKILL.md)只追本轮变化及受影响的调用者 |
| [Playwright](https://github.com/microsoft/playwright) | 104 | [最佳实践](https://github.com/microsoft/playwright/blob/main/docs/src/best-practices-js.md)等待可观察的业务状态、隔离数据、验证接收人可见的输出 |
| [OpenSpec](https://github.com/Fission-AI/OpenSpec) | 78.2 | [变更范围](https://github.com/Fission-AI/OpenSpec/blob/44db134422e9a8e730e00a5c789a6b7d23a57027/schemas/spec-driven/schema.yaml)区分新增、修改、移除和应保留的行为 |
| [Get Shit Done](https://github.com/gsd-build/get-shit-done) | 64 | [恢复现场](https://github.com/gsd-build/get-shit-done/blob/main/get-shit-done/workflows/resume-project.md)先读计划和现状，再提示下一步。仅参考归档版本 |
| [Agent Skills](https://github.com/agentskills/agentskills) | 28.6 | [按需阅读](https://agentskills.io/skill-creation/best-practices)与[实际评估](https://agentskills.io/skill-creation/evaluating-skills)区分触发、判断和真实执行 |
| [SoftwareCopyright-Skill](https://github.com/Fokkyp/SoftwareCopyright-Skill) | 6.9 | 对比[原版 2.5 的业务理解](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/947d5963194bfda8ce57b8b454b486f13359dee4/software-copyright-materials/references/business_understanding_rules.md)与[上游 2.7](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/ae8575086fc5bc3370328d93452c20903a2cce5a/software-copyright-materials/SKILL.md)，保留真实确认边界 |
| [jscpd](https://github.com/kucherenko/jscpd) | 6.8 | [重复代码处理](https://github.com/kucherenko/jscpd/blob/master/skills/dry-refactoring/SKILL.md)定位重复块，再判断规则是否应共同维护 |
| [Windows App Development CLI](https://github.com/microsoft/winappCli) | 1.4 | [发布准备](https://github.com/microsoft/winappCli/blob/main/plugins/winapp/skills/winapp-package/SKILL.md)核实运行时和目标架构。[WinUI 实测](https://github.com/microsoft/winappCli/blob/main/plugins/winui/agent-plugin/skills/winui-ui-testing/SKILL.md)确认进程、窗口和文件对话框属于当前程序 |

[工程实战](../skills/software-copyright-batch/references/engineering-playbook.md)和[实机验收](../skills/software-copyright-batch/references/platform-review.md)把方法落到少量样本上。三条保护直接来自失败经验。

- [ERPNext 处理退回后丢失可选行](https://github.com/frappe/erpnext/issues/59730)及[修复](https://github.com/frappe/erpnext/pull/59947)提示要核对下一张单据能否读到正确对象。仅检查上一张单保存成功会漏掉这类问题。
- [Playwright 的等待问题](https://github.com/microsoft/playwright/issues/43879)提醒把判断条件写成“哪一个操作结果已出现”。避免固定延时和重复等待。
- [文档工具误报成功](https://github.com/anthropics/skills/issues/1770)提示重读最终文档并检查实际渲染。按 [Copyright Forge 的补正流程](https://github.com/Rodert/copyright-forge-skill/blob/main/skills/copyright-forge/prompts/correction/workflow.md)保存原稿并逐项回应通知，核实[当次官方依据](../skills/software-copyright-batch/references/registration.md)。具体执行见[材料初稿](../skills/software-copyright-batch/references/materials-draft.md)与[上游版本对照](../skills/software-copyright-batch/references/materials-bridge.md)。

[回到使用说明](../README.md) · [本次变化与边界](iteration-v4.md)
