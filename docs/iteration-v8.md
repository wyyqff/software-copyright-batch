# V8.0　谁会再用一次，哪一步最容易做错

[使用方法](../README.md#先看怎么做) · [选题证据](../skills/software-copyright-batch/references/demand.md) · [操作方式与命令](../skills/software-copyright-batch/references/art.md) · [设计资料与适用条件](../skills/software-copyright-batch/references/design-library.md) · [上版记录](iteration-v71.md)

## 先看上次为什么会选偏

旧版能从迁移后数据对不上的求助中抓住真实错误，却容易把同一次迁移里的多次核对当成多次使用。两边都有导出功能，也不能证明足够多的人会同时保有两份可比较的数据。即使对账逻辑完全正确，这个产品仍可能只会用一次。

新版把“同一人何时会再次遇到”“另一个场景是否有相同问题”“输入在谁手里”放到制作前。曾经满足旧规则的记录如果只写了重复操作，作为新线索会停在待查。这个结论只评价现有证据，不能推断真实市场人数。已建档的 V7 项目继续按原记录处理。

![国内案例对照，原始诉求、现成路径和适用范围同屏](domestic-v8.png)

### 用四条公开线索检查取舍

| 线索 | 影响决定的证据 | 动作 |
| --- | --- | --- |
| [WPS 大表合并](https://bbs.wps.cn/topic/85547) | 求助者采纳的回复提到已有工具，[操作说明](https://bbs.wps.cn/topic/10190)给出同题路径 | 通用合并淘汰，转查实际交接时仍要返工的任务 |
| [整理大量照片](https://meta.appinn.net/t/topic/90417) | 当事人回帖确认找到工具。照片数量无法证明使用频率 | 淘汰。保留原帖的解决过程 |
| [按编号导出图片](https://meta.appinn.net/t/topic/93201) | 作者在征集别人的工作经验。还要核实实际操作和回复里的解法 | 待查。不能把作者本身计入独立求助人数 |
| [批量打印](https://bbs.wps.cn/topic/79356) | 只看[批量入口](https://bbs.wps.cn/topic/11236)很难确认自动补白。沿结果倒查，[合并 PDF 时已有补白选项](https://www.openyunzhi.cn/articles/pdf-tool.html)。另有[从正面起印](https://www.print-conductor.com/how-to/single-print-job-mode)的路径 | 放弃合并补白。分件命名是另一项任务，另查 |

以上是公开原文对照，没有执行第三方程序或附件。导览用资料回放筛选逻辑，不把回放日期写作新调研证据。以后选题由助手重新核对当时的实际版本。

### 从国内常见工作开始找

1. 先从办公附件的收发和补交、个人文件整理、校务或门店的周期性交接找近期的原始叙述。只抽出求助者本人需要的输入与结果。[GOV.UK 用户研究](https://www.gov.uk/service-manual/user-research/start-by-learning-user-needs)和 [PM Skills](https://github.com/phuryn/pm-skills)用于约束问题范围。
2. 按 [gstack Office Hours](https://github.com/garrytan/gstack/blob/main/office-hours/SKILL.md.tmpl)追上一次实际行动和下次触发。按[机会树](https://github.com/deanpeters/Product-Manager-Skills/blob/main/skills/opportunity-solution-tree/SKILL.md)从结果找别的场景。持续去掉转载、同事件回复、工具征集、平台总用户数与一次性搬家。
3. 任何能完成原任务的内置办法、商业软件、小工具或组合都优先淘汰该题。再要求两位独立当事人、两个渠道或不同工作场景、日常能取得的输入和第三方工作流程证据。按批到达的工作另查同一操作者收到的下一批。
4. 同等得分时，跨渠道且跨场景的候选先试。仍需比较现有最快手工办法、首次设置和后续开销。合格题目可以是零。助手负责判断原文是否可信，脚本只检查记录和冲突。
5. 只有能从真实工作倒推出连续处理、纠正、保护与接收复用的任务才继续。保持[功能完整性](../skills/software-copyright-batch/references/utility-depth.md)要求，避免把入口数量当产品深度。

## 改两层界面

**第一层是评审工具。** 把同一份展墙报价放进数字卡片和可量度的图纸。对比时保持费用、顺序和选择。取消宽度 2 米的计价后，入口展墙从增加 1,350 元变为增加 450 元。运输仍增 680 元，变成最大增项。合计从增加 1,110 元变为增加 210 元。以这三个变化复核表达是否清楚。

![试算门洞宽度，明确区分待应用值、已生效值和恢复入口](controls-v8.png)

输入 10 米必须拒绝，保留原输入和结果。应用 2 米后才更新合计，撤销回到上次有效值。评审的其他页面同步调整导航、图例、阅读密度、深色与窄窗呈现。修正窄窗下坐标图失去尺寸、深色外壳改变浅色内容可读性的问题。

**第二层是未来软件的工作方式。** 每款先选任务对应的两种操作做对照。批量任务先试就地修改和只处理例外。时间轴先试区间和事件。界面保留当前对象、影响范围和错误恢复通道，再决定视觉语言。用同一内容试三种布局，避免把评审页本身用作默认皮肤。

- 从 [Anthropic 前端设计](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md)、[Impeccable](https://github.com/pbakaus/impeccable) 和 [Taste Skill](https://github.com/tasteskill/tasteskill)提炼识别特征、批评与删减步骤。以真实中文长名、单位和焦点检验可读性。
- 参照 [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) 按问题检索，按 Windows、Ant Design、Carbon 等规范核实适用范围。一个操作组只保留一个主动作。重复后果合并展示，危险命令独立分隔。窄窗分清保留和折叠的动作。
- 新规格缺失视觉参数或两种操作的观察时提示补全。`art --study queue --json` 只给待填字段，不预选赢家。导出 `DESIGN.md`、`Commands.html` 和对应平台的样式资源，实机行为留到目标软件验证。旧稿和只看截图的委托仍可按原范围进行。

### 资料怎么收集

[设计索引](../skills/software-copyright-batch/assets/design-sources.json)分两组。对优设和 Smashing Magazine 取得的 571 条目录记录按标题与栏目去重筛选，保留 340 篇文章。对六套公开设计指南取回的 610 份文档按路径、标题、正文和重复情况筛选，保留 477 份。可在导览中按主题、来源和标题组合检索。计数表示索引收录数量，不代表逐篇精读。只收元数据和出处，实际应用时再读相关原文。

### 升级与回退

保留 [V7.1 回退分支](https://github.com/wyyqff/software-copyright-batch/tree/backup/v7.1-before-v8)。新计划将 `market` 从建档带入定案和规格，默认中国大陆。只有委托明确要求时才用 `--market` 指定其他地区或客户。旧档保持原约束。回退先单独保存新建项目、安装目录和手改，再按[回退步骤](iteration-v5.md#回退)恢复版本对应的整个技能目录。

本次范围止于技能、示例和隔离检验。没有生成新软件、正式申请材料或新的交付包。
