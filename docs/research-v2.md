# 从一句方向到交付包的设计依据

2026-12-31 查询。要先回答三个问题。人们要完成什么任务？哪组可复算的结果能证明它能用？登记材料里的每条功能描述能否回到同一版本、同一处操作和同一段代码？

**核心取舍**　用项目需求和测试结果筛选题目。把软件验收、内部材料核对、原版工具确认、登记资格分开记录。全流程自动生成的示例可以证明开发和交接流程能运行，不能据此作出未使用生成式工具的承诺。

[登记依据与限制](#登记依据与限制) · [上游版本差异](#上游版本差异) · [35 个项目的取舍](#35-个项目的取舍) · [八个实际问题](#八个实际问题) · [复验方法](#复验方法)

## 登记依据与限制

| 信息层级 | 核实到的内容 | 在工作流里怎么用 |
| --- | --- | --- |
| 部门规章 | [国家版权局《计算机软件著作权登记办法》](https://www.ncac.gov.cn/xxfb/flfg/bmgz/202410/t20241015_869486.html) 第 4、7、9 至 12、17、21、22 条涉及申请人、开发依据、鉴别材料、签名和补正 | 先核实开发和授权关系。分开准备申请表、程序与文档、证明文件。核查全称、署名及证明是否一致。收到补正通知按实际通知办理，办法第 22 条规定补正期限为 30 日。 |
| 通知转发 | [2026-03-16 申请表新旧内容对照](https://www.ssia.org.cn/page52?article_id=2588) 涉及主要功能 500 到 1300 字、经办人身份、承诺范围扩展到代码、文档和登记材料。[湖北省版权保护与服务网](https://www.ccct.net.cn/html/bqzx/2026/0318/6637.html) 有相应报道 | 把变更列为每次必查项。实测填写时检查当期字段提示。生成式工具参与上述任一环节时保留记录，不能作出与事实冲突的声明。 |
| 主管机关政策解读 | [国家版权局 2026 年规划解读](https://www.ncac.gov.cn/xxfb/ztzl/bqsww/ghal/202611/t20261120_1017357.html) 讨论人的具体贡献、过程性证据及生成式工具使用情况 | 记录谁做了哪些决定、写了哪些内容、哪些由工具产生。规划解读不能直接替代当前软件登记表。 |
| 地方答复 | [湖南省政府门户公开答复](https://hunan.gov.cn/hnszf/hdjl/wxszsjh/xjgs/202612/t20261216_1110143998.html) 对辅助开发边界仍建议咨询国家登记机构 | 未明确的场景要列为待核实，不能把个案当成普遍豁免。 |
| 办理经验 | [北京科技成果转化手册第 32 页](https://kw.beijing.gov.cn/xwdt/bmdt/202411/P020241202530932167832.pdf#page=32) 提到漏签和错传鉴别材料等问题 | 在交付说明中把留存、填报参考、需签章三类分开。手册为 2024 年版本，不能单独据此判定当前上传格式。 |

一般交存时，源程序和一种文档分别核对。按[登记办法第十条](https://www.ncac.gov.cn/xxfb/flfg/bmgz/202410/P020241015604759788122.pdf#page=3)取前后各连续 30 页，不足 60 页交全部。除特定情况外，程序页至少 50 行，文档页至少 30 行。程序和文档分别计页。图片较多、末页不足、疑似超页或需要例外交存时单列核对。不能靠复制代码、删改业务逻辑或填充空话凑篇幅。

本次没有读取[中国版权保护中心](https://www.ccopyright.com.cn/)登录后的实时签章页。执行新任务时重新核查当期表单、签章文字、可上传格式和附件数量，记录检索日期、链接及无法核实的项目。若当前表单要求声明未使用 AI 编写代码、撰写文档或生成申请材料，全自动生成的项目无法如实作出该声明。可以交付可运行软件、测试记录和内部核对稿，不能标为可直接申报。还须核实接收方的权利依据。收到 ZIP 本身不能证明接收方有权申请。

## 上游版本差异

| 固定样本 | 命令及材料差异 | 接入决定 |
| --- | --- | --- |
| [本次指定的 2.5](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/947d5963194bfda8ce57b8b454b486f13359dee4/software-copyright-materials/SKILL.md)，该提交的 [MIT 文本](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/947d5963194bfda8ce57b8b454b486f13359dee4/LICENSE) | 要求 OfficeCLI 1.0.151，操作手册含相关文档，业务理解等关键步骤要求人工确认 | 以用户已有的本地副本和它的脚本为准。对照实际版本，相关文档只列真实存在的项目文件。无确认时停在对应步骤，给出续办位置。 |
| [默认分支快照 2.7](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/ae8575086fc5bc3370328d93452c20903a2cce5a/software-copyright-materials/SKILL.md)，该提交的 [AGPL-3.0 文本](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/ae8575086fc5bc3370328d93452c20903a2cce5a/LICENSE) | 改变了 OfficeCLI 版本要求，相关文档章节默认省略，仍含人工确认 | 不按同名目录推断兼容性。换版前分别回归环境检查、业务字段、手册章节、确认记录失效规则和实际分页。 |

切换上游版本前须核对提交。只把适配代码放进本仓库，用户另行提供受信任的工具路径。脚本真实返回的待确认状态应保留。独立生成内部底稿不改变原版的状态。禁止代写确认记录。

## 35 个项目的取舍

截至 2026-12-31，样本中有 21 个仓库超过 1 万 Star，其中 12 个超过 5 万。按工程环节选取成熟项目，另用“软著”“软件著作权”“software-copyright-skill”检索专用工具，包括小众和较早的实现。Star 仅表示该次查询的关注数，不用于登记成功率预测。

下表名称直接链接到阅读的文件和提交。表内为工程取舍及复验建议，只有标为“调用”的行表示相应功能会用到该工具。其余项目用于比较方法，没有批量安装、执行或复制其模板与源码。

### 任务规划与开发

| 文件所在项目 | Star | 最近推送 UTC | 许可标识 | 用途与取舍 |
| --- | ---: | --- | --- | --- |
| [github/spec-kit](https://github.com/github/spec-kit/blob/571736d35db0f0611f2faf90bc0703f2eb632670/templates/spec-template.md) | 157,692 | 2026-12-24 | MIT | 按优先级划分能独立验证的用户流程。每条写初始数据、动作、预期变化与失败样例。 |
| [Fission-AI/OpenSpec](https://github.com/Fission-AI/OpenSpec/blob/44db134422e9a8e730e00a5c789a6b7d23a57027/schemas/spec-driven/schema.yaml) | 78,120 | 2026-12-31 | MIT | 参考产物间依赖。明确规格、界面、实现和测试的先后关系，修改上游时查找受影响的下游产物。 |
| [bmad-code-org/BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD/blob/2047f07bc848a1f92fa28790237092cf3d260427/README.md) | 57,565 | 2026-12-31 | NOASSERTION | 把选题、产品、实现、独立验收分工。最终复验从成品出发，不能只复述开发者的总结。 |
| [OpenHands/OpenHands](https://github.com/OpenHands/OpenHands/blob/0451ea0a9d616bdd23297fc439e4b4eed999dc8a/README.md) | 96,742 | 2026-12-31 | MIT | 区分本机、容器和虚拟机。第三方代码先审查依赖与启动方式，用隔离的工作目录和测试数据。 |
| [obra/superpowers](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/verification-before-completion/SKILL.md) | 346,243 | 2026-12-31 | MIT | 完成声明先找验证命令。记录退出状态、失败项和本次构建标识，代码改过便重跑对应验证。 |
| [openai/skills](https://github.com/openai/skills/blob/49f948faa9258a0c61caceaf225e179651397431/skills/.system/skill-creator/SKILL.md) | 30,932 | 2026-10-28 | 未列 | 保持技能入口简短，按阶段加载参考资料。将可复现检查放入脚本，判断性工作交给执行者。 |

### 视觉设计与交互

| 文件所在项目 | Star | 最近推送 UTC | 许可标识 | 用途与取舍 |
| --- | ---: | --- | --- | --- |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/c5bf3c9af7498dd38ffc0cf74b3c244208d42ea6/src/ui-ux-pro-max/scripts/design_system.py) | 176,788 | 2026-12-29 | MIT | 中文字体、信息密度、调色板与禁用样式一起选择。密集任务界面宜先确定工作区和常用快捷操作。 |
| [anthropics/skills](https://github.com/anthropics/skills/blob/719bc4d770751e89b8937629f83a2f87bcdef070/skills/frontend-design/SKILL.md) | 213,834 | 2026-12-22 | 未列 | 从产品任务确定主视觉和字体层级。逐页判断是否有重复卡片、装饰渐变和无意义的欢迎语。 |
| [shadcn-ui/ui](https://github.com/shadcn-ui/ui/blob/00d00f6a6c64c5854dcfa5be1351d9f00c57383c/apps/v4/registry/new-york-v4/ui/dialog.tsx) | 132,094 | 2026-12-29 | MIT | 检查窄屏弹窗的边缘余量、关闭按钮、标题与辅助说明。打开、取消和提交都要测。 |
| [ant-design/ant-design](https://github.com/ant-design/ant-design/blob/7a7cd3d5515449c83f2716e4386d6fa99ec08701/components/table/index.zh-CN.md) | 100,848 | 2026-12-31 | MIT | 用固定列、超长中文、响应式表格和展开行作为测试输入。被省略的值必须有完整读取途径。 |
| [tabler/tabler](https://github.com/tabler/tabler/blob/205c61153692dd436a6cac2bb64c8251e238fe33/README.md) | 42,349 | 2026-12-31 | MIT | 分别看数据页、表单和错误页的布局。保留主操作位置，避免所有视图机械复制仪表盘。 |
| [lucide-icons/lucide](https://github.com/lucide-icons/lucide/blob/6f86565e1bb5cd31eac606e87aa40369bf71b652/LICENSE) | 26,888 | 2026-12-30 | NOASSERTION | 许可文件对部分来源图标另列条款。仅借鉴一致的图标体系，采用具体图标时要核实归属。 |
| [storybookjs/storybook](https://github.com/storybookjs/storybook/blob/dbfc7139b8528fa34049c09e66938917543318e7/docs/writing-stories/index.mdx) | 92,117 | 2026-12-30 | MIT | 为关键组件列出空数据、长文本、错误、成功等状态，用固定输入在同一分辨率复现。 |

### 自动测试与复验

| 文件所在项目 | Star | 最近推送 UTC | 许可标识 | 用途与取舍 |
| --- | ---: | --- | --- | --- |
| [microsoft/playwright](https://github.com/microsoft/playwright/blob/ee42e2ecf12d12503fb466411ff1288a73b0e1eb/docs/src/best-practices-js.md) | 103,967 | 2026-12-31 | Apache-2.0 | 按可见角色和标签定位，等操作结果出现。独立场景使用新上下文，验证重启持久化的步骤则共享同一测试数据。 |
| [microsoft/playwright-python](https://github.com/microsoft/playwright-python/blob/2656b936674aa8cf0dfbd81efab33d64811cf620/README.md) | 15,213 | 2026-12-30 | Apache-2.0 | 可选调用浏览器驱动采集本地 Web 界面。只访问本机项目，切断业务页面对非必要外部资源的依赖。 |
| [vitest-dev/vitest](https://github.com/vitest-dev/vitest/blob/872d4b586a3860f78e43c592ec7dcf7702c42cae/docs/guide/browser/component-testing.md) | 17,693 | 2026-12-31 | MIT | 涉及焦点、CSS、键盘和浏览器 API 的行为，在真实浏览器中操作验证。 |
| [pytest-dev/pytest](https://github.com/pytest-dev/pytest/blob/653e9c293291b41b9681f814cdfd15bae43b9cfa/doc/en/how-to/parametrize.rst) | 15,131 | 2026-12-29 | MIT | 同一业务规则用表格驱动边界样例，明确每组预期结果。可用标准库子测试实现，无需引入新依赖。 |
| [dequelabs/axe-core](https://github.com/dequelabs/axe-core/blob/a2d21d2becd4d3c6fe391b5b54f48b71119e744d/doc/API.md) | 8,105 | 2026-12-30 | MPL-2.0 | 扫描结果含需要复核的项目。区分通过、失败、未能判定和不适用，避免把漏测记成通过。 |
| [GoogleChrome/lighthouse](https://github.com/GoogleChrome/lighthouse/blob/bae573ffaf7a096377d67e3d21f8cdaaf165a51d/core/config/default-config.js) | 31,472 | 2026-12-30 | Apache-2.0 | 区分自动检查与需独立复核的可访问性问题。视觉评审必须检查键盘焦点和操作可达性。 |
| [astral-sh/ruff](https://github.com/astral-sh/ruff/blob/48eed7024e34f9f3597f42313c880a9e98b7dcc8/docs/linter.md) | 52,340 | 2026-12-31 | MIT | 区分可能改变语义的修复。批量格式调整后重跑回归，不自动执行不安全修复。 |

### 材料制作与渲染

| 文件所在项目 | Star | 最近推送 UTC | 许可标识 | 用途与取舍 |
| --- | ---: | --- | --- | --- |
| [Fokkyp/SoftwareCopyright-Skill](https://github.com/Fokkyp/SoftwareCopyright-Skill/blob/ae8575086fc5bc3370328d93452c20903a2cce5a/software-copyright-materials/SKILL.md) | 6,898 | 2026-12-03 | AGPL-3.0 | 调用本地指定 2.5 的分析与业务理解流程。此行链接展示上游版本对照，具体版本见上表。 |
| [iOfficeAI/OfficeCLI](https://github.com/iOfficeAI/OfficeCLI/blob/47dd1fa032077f41f2edc1e138fba265feb18bd9/README.md) | 34,409 | 2026-12-29 | Apache-2.0 | 调用外部命令生成 Word，并分别检查文档结构、正文、渲染和分页。只使用与所选工作流兼容的版本。 |
| [python-pillow/Pillow](https://github.com/python-pillow/Pillow/blob/5e546d70f4d4478745e45e1de565094ad9570553/src/PIL/Image.py) | 14,170 | 2026-12-31 | NOASSERTION | 调用图像解码和像素统计。能够打开文件只是第一步，还要回看截图是否拍到了目标内容。 |
| [CatCatUncle/ruanzhu-kit](https://github.com/CatCatUncle/ruanzhu-kit/blob/13cef6c8307b4a3d324677930abe923ee7224e76/lib/paginate.mjs) | 124 | 2026-10-24 | MIT | 按实际显示宽度核算长代码行。区分原始行、折行和渲染页，复验首尾选材。 |
| [IvanCodesDev/software-certificate-skill](https://github.com/IvanCodesDev/software-certificate-skill/blob/ee7d4636f35210767adc0b5689f8678c68e6f7e6/scripts/capture_web_screenshots.py) | 189 | 2026-08-17 | MIT | 参考截图计划、就绪检查及图像统计。截图前验证页面状态，截图后检查空白、重复与顺序。 |
| [Rodert/copyright-forge-skill](https://github.com/Rodert/copyright-forge-skill/blob/12ccf65b2a3b653cc08ad54805e33472d2073738/README.md) | 23 | 2026-09-02 | Apache-2.0 | 采用单一软件事实来源。功能描述应对应真实源码、可操作界面及已验证的结果。 |
| [suling-fun/software-copyright-materials-skill](https://github.com/suling-fun/software-copyright-materials-skill/blob/6c9e6e72d8afce7aaccc9831ccd645a6ae2ccb16/scripts/verify_materials.py) | 156 | 2026-10-16 | MIT | 按文件完整性、名称、页数、截图尺寸与占位符分类检查。权属空白要列明，技术占位符应修复。 |

### 源码收集、截图和成套生成的对照样本

| 文件所在项目 | Star | 最近推送 UTC | 许可标识 | 用途与取舍 |
| --- | ---: | --- | --- | --- |
| [jindongjie/SoftwareCopyrightSourceCodeCollector](https://github.com/jindongjie/SoftwareCopyrightSourceCodeCollector/blob/42e091f2bcc5a04403206f35dfdb0998866bf470/README.md) | 127 | 2026-05-25 | MIT | 面向多平台列出实测与未测环境。记录下载来源，用本地摘要校验交付物变更。 |
| [kenley2021/swcr](https://github.com/kenley2021/swcr/blob/1a3d512b15aa52946b0ae303dc5610c151993f9f/README.md) | 220 | 2024-06-04 | MIT | 参数可调整目录和行距。把扫描范围与最终选材分开，折行后再用实际排版复验。 |
| [tendyliu/Source2Docx](https://github.com/tendyliu/Source2Docx/blob/17ed14439640c4b7d67451ce6e9480c5427310b3/README.md) | 71 | 2024-01-08 | Apache-2.0 | 命令接受源码目录、文件类型和前后卷路径。多语言项目避免只靠单一后缀筛选。 |
| [chenluyong/OEasyScreenshot](https://github.com/chenluyong/OEasyScreenshot/blob/4490539e3eb57bab4f93ebc3559d0641329e2e7f/Readme.md) | 316 | 2018-10-06 | NOASSERTION | 桌面多屏及窗口定位值得独立验证。原始界面截图保留真实内容，录入前先隔离敏感信息。 |
| [LideLinusZhang/CopyrightApplicationHelper](https://github.com/LideLinusZhang/CopyrightApplicationHelper/blob/63c0f0ff111e0b6b2e7fddde345aad908ff26fee/HelperLibrary/Processing/SourceProcessor.cs) | 78 | 2023-12-20 | GPL-3.0 | 按语言选择注释过滤器可能跳过未覆盖的文件。未知可读文本应进候选，交接源码保留原文。 |
| [soultoolman/pyerz](https://github.com/soultoolman/pyerz/blob/03311ce81dda7cba69f2eb0f0bf9c2c5a282a297/README.md) | 165 | 2023-04-18 | MIT | 对照分页和注释设置。字符串可能包含注释标记，避免基于行首匹配批量删源码。 |
| [Gloridust/eSoftCopyright](https://github.com/Gloridust/eSoftCopyright/blob/0673bb0ee0ab278d7fc50d96cc2cc068b345e080/README.md) | 53 | 2025-06-03 | 未列 | 对照已完成清单和待办部分。网页展示、计划中的功能和可运行实现，应分别验证。 |
| [flanliulf/AI-Copyright-Application-Generator](https://github.com/flanliulf/AI-Copyright-Application-Generator/blob/c5df496b723b44c2d205687764f4471f694903e9/README.md) | 92 | 2025-07-02 | Apache-2.0 | 仅参考按阶段组织材料的思路。需求文档本身不能替代已运行、已验证的软件及实际源码。 |

许可标识取自 GitHub API。NOASSERTION 或未列时，要逐个阅读许可。这里另核对了 [BMAD 的 MIT 文本](https://github.com/bmad-code-org/BMAD-METHOD/blob/2047f07bc848a1f92fa28790237092cf3d260427/LICENSE)、[Pillow 的 MIT-CMU 文本](https://github.com/python-pillow/Pillow/blob/5e546d70f4d4478745e45e1de565094ad9570553/LICENSE)、[Lucide 的图标条款](https://github.com/lucide-icons/lucide/blob/6f86565e1bb5cd31eac606e87aa40369bf71b652/LICENSE)、[前端设计技能](https://github.com/anthropics/skills/blob/719bc4d770751e89b8937629f83a2f87bcdef070/skills/frontend-design/LICENSE.txt)与 [Skill Creator](https://github.com/openai/skills/blob/49f948faa9258a0c61caceaf225e179651397431/skills/.system/skill-creator/LICENSE.txt) 的目录级许可。根目录标识不能概括全部子目录、图标或依赖。参考 [GitHub 的许可说明](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)，在复制、修改或分发之前核对具体版本、文件头、上游来源与再分发义务。

## 八个实际问题

下表是读过的用户反馈及对应的回归测试设计。问题可能已在其他版本得到处理，不代表当前版本一定复现，亦不能据此推断登记机构要求。

| 原始反馈 | 容易漏掉的故障 | 应如何复验 |
| --- | --- | --- |
| [spec-kit #5380](https://github.com/github/spec-kit/issues/5380) | 安装扩展覆盖同名自建 Skill | 在已安装目录加入自定义修改，更新时先比对所有权与摘要，保留人工修改。 |
| [spec-kit #5036](https://github.com/github/spec-kit/issues/5036) | 重新评估后误用旧测试报告 | 修改需求或运行源码，再次运行应要求更新关联测试及截图。修复后核查 README 中的命令仍能运行。 |
| [ui-ux-pro-max-skill #136](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/issues/136) | Windows 控制台输出 Unicode 失败 | 在含中文、空格和非 ASCII 符号的目录中执行命令，验证 UTF-8 日志、错误信息及解压后的启动。 |
| [playwright #40922](https://github.com/microsoft/playwright/issues/40922) | 同一测试多次运行，Unicode 渲染不稳定 | 固定浏览器和字体，等字形加载与业务状态就绪，再截长中文、单位、特殊符号并抽看。 |
| [pyerz #4](https://github.com/soultoolman/pyerz/issues/4) | 入口文件顺序与注释处理困惑 | 列出选取顺序，抽查入口、跨文件边界和最后一行是否能映射至原文件。 |
| [SoftwareCopyright-Skill #27](https://github.com/Fokkyp/SoftwareCopyright-Skill/issues/27) | 前后卷和实际上传入口的文件数量可能不同 | 检查当前系统允许的文件类型与数量。若合并为单个上传文件，重新检查前后卷顺序、连续页码与分页。 |
| [SoftwareCopyright-Skill #32](https://github.com/Fokkyp/SoftwareCopyright-Skill/issues/32) | macOS 估算页数与 Word 实际分页不符 | 把估算和实测分列。未读到可信实测值时标为待核页，避免误报成功或失败。 |
| [OfficeCLI #621](https://github.com/iOfficeAI/OfficeCLI/issues/621) | 末尾空白页预览变成第一页重复图 | 构造尾页为空的样本，对比首尾截图与正文，在目标办公软件复核末页。 |

## 复验方法

1. 每次新选题先查行业用户的实际困难、同类产品操作和失败案例，再选工程工具。记录来源、日期、要解决的动作和能复算的结果。通用高星项目只能提供实现思路。
2. 对照历史项目的业务对象、计算规则、操作路径和布局。选题分只辅助比较可行性。不能用换名换色替代业务差异。
3. 在空数据、正常数据、边界和异常状态下复验关键操作，记录实际输入、预期和观察结果。用同一版本生成截图与手册。软件变更后更新受影响的记录，打包后从独立目录再次启动。
4. 复查开源项目时，按仓库名读取 [GitHub REST 元数据](https://docs.github.com/en/rest/repos/repos#get-a-repository) 中的 `stargazers_count`、`license.spdx_id`、`pushed_at` 和 `archived`。本表的推送时间对应仓库，代码链接固定到查询时默认分支提交。推送时间不等同于文件最后修改时间。对工具升级另行验证目标版本，保留替换前的报告。
5. 复核申报时单独记录可以证实、尚需确认和与现行承诺冲突的事实。交付报告写清哪些测试真正执行过。外部项目给出的合规宣传、星数及单个成功案例都不能推算本项目的登记结果。

进一步阅读可查阅[早期 16 个同类工具的比较](research.md)。两轮样本有重叠。
