# 手册与填表参考的 20 项改进

[国家版权局发布的登记办法](https://www.ncac.gov.cn/xxfb/flfg/bmgz/202410/t20241015_869486.html)列明登记所需的申请表、鉴别材料和证明文件。办理时应另查登记机构的当期要求。下面是项目内部的编辑建议，来自[阿里云收集的补正案例](https://help.aliyun.com/zh/copyright-and-patent-service/software-copyright-registration/support/amendments-of-software-copyright-registration/)、[Google 对步骤和结果的写作建议](https://developers.google.com/style/procedures)、[Microsoft 对标题和操作顺序的建议](https://learn.microsoft.com/en-us/style-guide/procedures-instructions/writing-step-by-step-instructions)和 [W3C 对感官提示的说明](https://www.w3.org/WAI/WCAG22/Understanding/sensory-characteristics.html)。这些提醒不改变登记条件。

[脚本](../skills/software-copyright-batch/scripts/manual_review.py)只读检查。[使用说明](../skills/software-copyright-batch/references/manual-review.md)解释命中和跳过的情况。可在仓库根运行 `python -m unittest discover -s tests -p test_manual_review.py -v`。下表各项均在[测试文件](../tests/test_manual_review.py)中覆盖触发样例和反例。

| 编号 | 可能漏掉的问题 | 实际改进 | 对照测试 |
| --- | --- | --- | --- |
| M01 | 页眉已更新，正文还在介绍旧版本 | 用全称、简称或“本软件”等称呼定位相邻版本，降低依赖库版本误报 | `test_M01_version` |
| M02 | 收到软件后仍不知打开哪个文件 | 在开头两章、简介和运行条件查找入口文件名与启动动作 | `test_M02_entry` |
| M03 | 表中写 Windows，手册仅介绍 Linux | 比较双方明确提到的系统集合，支持多平台重叠 | `test_M03_platform` |
| M04 | 源程序语言在填表时被遗漏 | 按常见后缀提示候选语言，区分 Java 和 JavaScript 等相似名称 | `test_M04_languages` |
| M05 | 开发目的、功能、实现方式复制同一句 | 忽略空格和标点比对三项内容，指出重复字段 | `test_M05_distinct_fields` |
| M06 | 主要功能提到打印、备份等，手册里没有用法 | 对照常见业务动作及同义表达，排除部分否定或规划语句 | `test_M06_claim_scope` |
| M07 | 章节全叫“操作说明”“界面 2” | 去掉序号后识别缺少具体对象的标题 | `test_M07_heading` |
| M08 | 批量写作时多章只替换了几个数字 | 比较较长的单段文字，归一化数字、标点和空白，定位前后章节 | `test_M08_reused_paragraph` |
| M09 | 图注只介绍页面，读者无从下手 | 对每章查找具体操作动词 | `test_M09_action` |
| M10 | 只写点哪里，读者无法判断是否成功 | 查找状态、结果、输出或界面变化等描述 | `test_M10_result` |
| M11 | 改主题或调整布局后“点绿色按钮”指代不明 | 标出仅靠外观或位置指引的典型句子，建议使用控件标签 | `test_M11_sensory` |
| M12 | 在清空数据之后才提醒无法恢复 | 检查危险动作前是否已有备份、确认或影响提示 | `test_M12_destructive` |
| M13 | 本机记录被清理后用户才知道会丢失 | 发现本地保存描述后查找迁移、清理影响或备份说明 | `test_M13_storage` |
| M14 | 调整章节后交叉引用失效 | 将“参阅第 N 章”等引用和操作章节总数比较，识别全角数字 | `test_M14_crossref` |
| M15 | 交接说明与运行条件对联网的说法冲突 | 跨手册、填表和交接提示找出离线与强制连接措辞并存的情况 | `test_M15_online` |
| M16 | 使用不同参数导致示例无法复现 | 给出本章缺失的回放输入步骤序号，兼容千位分隔与小数尾零 | `test_M16_inputs` |
| M17 | 手册没有可核验的数值结果 | 对照该场景的文本检查与手册数字，完全没有交集时提示 | `test_M17_outputs` |
| M18 | 有导出操作却没交代文件格式 | 对照每个下载后缀与该章正文，列出遗漏格式 | `test_M18_formats` |
| M19 | 展示了报错，却没有告诉用户如何继续 | 从失败提示或禁用检查定位异常场景，查找修正与重试说明 | `test_M19_recovery` |
| M20 | 操作依赖特殊按键，读者只看到结果 | 对照回放中的组合键与功能键，兼容 Ctrl 和 Control 等别名 | `test_M20_shortcut` |

另有测试覆盖无场景时的跳过行为、配置损坏、中文目录、只读输出和提示对退出码的影响。
