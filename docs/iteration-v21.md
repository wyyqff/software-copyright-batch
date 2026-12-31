# V2.1 的 120 项改进与复验

用户仍然可以只给方向。设计和开发由会话中的助手负责，能稳定重复的核对交给脚本。本轮优先解决三件事。选题依据经不经得起反问，另一位用户能不能从交付包完成真实任务，批量恢复会不会发错版本。

## 逐项检查

每张表列明 20 项具体风险、实际改动及复现入口。每项只归到一张表。同一个功能换几个窗口、重复跑测试或补一段文档均不另计。诊断建议、实际业务测试和发布约束作用不同，不可把编号总数当作质量或登记合格分。

| 阶段 | 改进清单 | 如何使用 |
| --- | --- | --- |
| R01–R20 | [选题、联网证据与产品规格](changes-research.md) | 对入围题做反例和敏感性复查，核实原文、许可与差异 |
| U01–U20 | [界面、排版、阅读与交互](changes-ui.md) | 浏览器观察真实状态，定位问题，结合人工目检调整 |
| D01–D20 | [功能输出、数据交换与恢复](changes-data.md) | 定义业务预期，解析真实下载，导回新数据，验证状态 |
| M01–M20 | [图文手册和申请信息](changes-manual.md) | 查名称、平台、操作、步骤和结果能否相互印证 |
| W01–W20 | [最终 Word 核对稿](changes-word.md) | 在包内重新读取文档部件、实际段落、配图和隐藏信息 |
| B01–B20 | [环境诊断、批处理、材料接口与交付](changes-delivery.md) | 检查依赖、异常恢复、版本一致性和离线验收工作台 |

按[操作规程](../skills/software-copyright-batch/references/lifecycle.md)开始。按[自主复核表](../skills/software-copyright-batch/references/self-review.md)逐阶段反问。对比[上版基线](evaluation.md)可查看先前的完整开发和测试记录。

## 本轮实际跑了什么

复用上轮从零开发的印刷拼版应用，在独立目录从调研重新建档。该应用只有 4 份运行文件、943 行源码。没有把真实项目、联系人、业务截图和交付包放入公共仓库。以下为本机一次回归的实测范围，不能推算其他系统的结果。

1. 原先采用的某论坛原文无法再次打开。记录失效，替换为可阅读的[导出后图形被截案例](https://community.adobe.com/questions-671/indesign-cutting-off-graphic-when-i-export-to-pdf-874150)。补读[折页面宽计算](https://smartpress.com/support/product-resources/brochure-folding-ideas)和[出血与裁切边界](https://helpx.adobe.com/indesign/desktop/print/page-set-up-and-printer-marks/print-bleed-and-slug-areas.html)，重新比较 10 个选题。首选保持不变。
2. 10 项能力、3 条业务流程、9 个场景。原目录和 ZIP 解压后各 6 组窗口、54 次回放、228 条页面断言。共 108 次场景回放和 456 条页面断言。两组高 DPI 使用仿真。另测初始页、9 个业务界面、320 像素宽的初始页和文字间距变化。选题、界面、手册在本轮定版无剩余提示。
3. 实际核对 CSV 的 15 条裁切记录和第 4 件的位置、SVG 的物理纸面与视口、JSON 中的订单数量与备损值。将数量由 1500 临时改为 123，再导入本轮备份恢复到 1500。成品宽度改到 900 毫米超出纸张时，保存和导出均不可用。
4. 修复手册里缺少的裁切点、备份格式与恢复示例。重出核对包，检查 25 个填表字段、19 页源程序、9 页操作手册和 9 幅实际配图。工具逐段读取最终 Word 核对稿，分页使用本机 Word。实际登记范围、文档密度和申请声明仍需逐案核实。
5. 在临时批次同时放入正常、待完成、选题记录损坏各一项，状态检查返回非零，仅显示一个下载入口。用真实 Chrome 的 1280 和 390 像素窗口分别核对图片、溢出和下载字节。再修改正常包副本，重出报告，下载入口消失。
6. 对接本机原版 2.5 采集项目证据。另用合成项目调用真实上游至首次人工确认，验证等待和拒绝代填。上游确认后的自动化分支用隔离夹具验证，未替申请人签字或向平台提交。

## 复现与维护

```powershell
# 仓库根，先按 README 安装本次依赖
python -m unittest discover -s tests -v
# 已核实原版安装、OfficeCLI 和 Chrome 的机器再开启集成测试
$env:SCB_TEST_CHROME = '1'
$env:SCB_TEST_MATERIALS = 'D:/受信任工具/software-copyright-materials/SKILL.md'
python -m unittest discover -s tests -v
```

本轮全部依赖开启时共 130 个测试方法。单个方法可包含多组独立样本。关闭真实依赖时会有跳过项，请查看执行摘要。[清单测试](../tests/test_release_docs.py)检查六组编号、实际测试方法引用及本地文档链接。发布前另跑真实应用及 Word 环境检查，不能只靠合成测试。

维护方法参考 [OpenAI 的技能评测](https://developers.openai.com/blog/eval-skills)、[Anthropic 的 Skill Creator](https://github.com/anthropics/skills/blob/main/skills/skill-creator/SKILL.md)与 [Google SRE 的可靠性测试实践](https://sre.google/sre-book/testing-reliability/)。先复现会误放行的输入，再保留反例和正常样本，最后在新检出目录验证安装版本。
