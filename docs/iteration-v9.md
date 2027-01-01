# V9.0　从拿到原件到交还结果

[打开方式](../README.md#先看怎么做) · [试算字段](../skills/software-copyright-batch/references/journey.md) · [选题依据](../skills/software-copyright-batch/references/demand.md) · [功能追踪](../skills/software-copyright-batch/references/utility-depth.md) · [交互设计](../skills/software-copyright-batch/references/ui-playbook.md)

## 一次结论反转

工具里只要 5 步，手工要 11 步。每笔还要做 4 步格式转换，给下游回填 3 步。改用工具就要 12 步。原先的 6 步优势消失了。

![全程试算，软件内核对与取数、交还分别列出](journey-v9.png)

以下是同一份虚构交班表，不含一次性设置。约定至少少 3 步。切换导览里的两个条件就能复算。

| 直接读原表 | 原格式交还 | 取数 + 内部 + 交还 | 原来 11 步 | 选择 |
| --- | --- | ---: | ---: | --- |
| 否 | 否 | 4 + 5 + 3 | 多 1 步 | 退回改设计 |
| 否 | 是 | 4 + 5 + 0 | 省 2 步 | 还差 1 步 |
| 是 | 否 | 0 + 5 + 3 | 省 3 步 | 刚好达到目标 |
| 是 | 是 | 0 + 5 + 0 | 省 6 步 | 继续检查真实接收路径 |

`pilot` 在建档前做只读推演。`shortlist --explain` 从已有记录比较更强手工路径、首笔与整批。`rank` 固定比较起点、交还标准和外部动作。`next` 在开始设计前提示首笔负担或容易误判的条件。网页回放与桌面核验复用同一算法。整程包含推算，所以不得把预计省几步写成实测节省时间。

## 哪些旧结论需要重审

| 风险 | 以前容易满足的表面条件 | 现在如何处理 |
| --- | --- | --- |
| 偶发问题误作日常需求 | 一次换机产生上千行，或在多个地方发帖 | 复核周期与原帖的矛盾，追问同一人下一次独立触发。GitHub 仓库首页和问题列表不能代替具体求助 |
| 只有少数人能拿到全部输入 | 文件扩展名常见就算普遍 | 多个系统的组合输入还要有共同使用证据。程序识别明显矛盾，助手核实具体工作范围 |
| 假定别人不能办完 | 只允许接收一份文件，就认定同行受阻 | 先撤掉自设约束。确需限制则回到原帖找依据。改错任务保留一条正常记录，避免修错时误伤 |
| 功能数量掩盖断点 | 导入、处理、交付各自都有页面 | 在 `design` 和 `probe --plan-only` 反向查首条决定能否追到交付流程。发现只传原值时，只提示核对相关一处。是否真实传值仍靠交接物读回 |
| 选方案凭印象 | 设计记录里写两段理由 | 在“操作比选”里同步改变两种方案的同一个条件。先判断工作对象、未改项和恢复位置，再进入本项目的真实布局比选 |

![时间轴和事件目录互相对照，缩窄后比较关键信息](atlas-v9.png)

六种示例覆盖时间、差异、队列、画布、表单和单件转换。每组两个候选来自 `art --study` 的同一份定义。先在示意中理解取舍，用项目自己的原件决定采用何种方法。页面没有上传功能，不会替用户选择设计，也不能替代实际产品的实测截图。

## 经验用在哪里

- 从 [PM Skills 的假设识别](https://github.com/phuryn/pm-skills/blob/main/pm-product-discovery/skills/identify-assumptions-new/SKILL.md)和 [GOV.UK 原型阶段](https://www.gov.uk/service-manual/agile-delivery/how-the-alpha-phase-works)提炼先查可能推翻当前选择的前提。结合[国内开发者复盘](https://v2ex.com/t/924434)提醒关注再次使用与长期维护，个人经历不能推断市场占比。
- 按 [GOV.UK 完整任务](https://www.gov.uk/service-manual/service-standard/point-2-solve-a-whole-problem)和 [NN/g 旅程分析](https://www.nngroup.com/articles/journey-mapping-101/)把比较边界移到软件前后。本文的成本公式是本仓库的实现。
- [Shape Up](https://basecamp.com/shapeup/3.2-chapter-11) 与 [Spec Kit 任务范式](https://github.com/github/spec-kit/blob/main/templates/tasks-template.md)用于组织首个可交接结果。[PowerRename 冲突案例](https://github.com/microsoft/PowerToys/issues/41950)和[修复](https://github.com/microsoft/PowerToys/pull/42006)提醒我们，即使其中一项值没改，下一项也可能受到影响。
- 参考 [Windows 响应式布局](https://learn.microsoft.com/en-us/windows/apps/design/layout/responsive-design)和 [Carbon 数据表](https://carbondesignsystem.com/components/data-table/usage/)比较宽窄窗口、选中范围和批量操作。按 [Compound Engineering](https://github.com/EveryInc/compound-engineering-plugin/blob/main/docs/guides/ce-compound.md)把观察到的失败变成下次可复用的反例。

## 版本范围

仅新委托把 `demand_review` 固定为 `routine-1` 并要求 `journey`。已建档 V8 和更早项目按原规则复算。沿用只读复核与隔离运行，不接管用户的键盘鼠标。只读试算、界面教学和风险提示均不构成真实需求验证。既有资料与交付包无需重做。

[升级前 V8.0 分支](https://github.com/wyyqff/software-copyright-batch/tree/backup/v8.0-before-v9) · [V8 迭代记录](iteration-v8.md)
