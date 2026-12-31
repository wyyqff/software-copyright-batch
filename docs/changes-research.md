# 选题与产品规划的 20 项改进

助手在开发前按[复核说明](../skills/software-copyright-batch/references/research-review.md)运行[复核器](../skills/software-copyright-batch/scripts/research_review.py)。以下 20 条诊断分别有具名反例，另测旧项目兼容、历史缺失、不覆盖输入等行为。运行 `python -m unittest discover -s tests -p test_research_review.py -v` 可复现[对应测试](../tests/test_research_review.py)。诊断是复核线索，交由助手处理，不能判定法律资格。

| 编号 | 实际问题 | 改进与处理 | 复验用例 |
| --- | --- | --- | --- |
| R01 | 填的可能是检索页、站点首页或异常地址 | 识别常见中转页、主机和端口问题，提示定位原文 | `test_r01_not_original` |
| R02 | 同页不同锚点或渠道参数让证据看起来更多 | 合并比较网址，保留能区分正文的业务参数 | `test_r02_duplicate_page` |
| R03 | 只看搜索摘要便采用结论 | 记录阅读状态，未读全文的来源不支持选择 | `test_r03_unread` |
| R04 | 更新了调研总日期，但沿用了未复查的旧资料 | 逐条检查复核日期，识别超期、未来和无效记录 | `test_r04_checked_date` |
| R05 | 不同网站转述同一段观点 | 标出归纳内容重合的来源对，追查原始出处 | `test_r05_repeated_finding` |
| R06 | 将项目经验、转载或讨论串写成登记规则 | 对规则用途核对来源类别和域名，提示补读适用原文 | `test_r06_not_authority` |
| R07 | 复用的文件随主分支更新而失去可追溯版本 | 复用时提示记录具体提交，拒绝将分支名当作固定版本 | `test_r07_moving_branch` |
| R08 | 公开可读被误认为可以直接分发 | 区分借鉴与复用，复用时分别查许可和实际履约措施 | `test_r08_distribution` |
| R09 | 热门仓库难以证明目标人群确有需求 | 首选与备选分别关联已读行业操作或故障证据 | `test_r09_popularity_only` |
| R10 | 首选靠单一主观评分领先 | 逐项去掉评分维度，指出可能追平或反超的可行题和关键维度 | `test_r10_one_dimension` |
| R11 | 同一能力靠全半角或符号差异重复计数 | 在设计阶段归一化能力名，提示按可见成果拆分 | `test_r11_counting_twice` |
| R12 | 候选用不同产品后缀凑数量 | 对照剔除常见后缀的候选名称，提示逐项核实差异 | `test_r12_topic_aliases` |
| R13 | 每题都用同一套理由，无法解释取舍 | 找出重复理由，要求给出各自收益和成本 | `test_r13_rationale` |
| R14 | 做到一半才发现关键假设不成立 | 对入围题检查最小实验和改变决策的具体条件 | `test_r14_no_switch` |
| R15 | 换过项目名称和功能名称，业务逻辑仍重复 | 对照历史数据定义及输入、动作、预期三者的组合 | `test_r15_business_reuse` |
| R16 | 用“正常运行”作验收标准 | 找出空泛或重复动作的结果，要求给出可观察输出 | `test_r16_no_output` |
| R17 | 规格承诺的能力没有计划验收，或验收写了范围外功能 | 对比业务示例和能力清单，同时列出遗漏与多余项 | `test_r17_coverage` |
| R18 | 反例只写“失败”或复制成功结果 | 指出笼统失败描述，提示明确输入和应保护的状态 | `test_r18_no_counterexample` |
| R19 | 流程标题不同，实际操作却相同 | 按输入状态与动作组合比对，提示复核场景覆盖 | `test_r19_duplicate_action` |
| R20 | 查了踩坑记录却没有用于验收 | 检查业务流程与已读故障原文的关联，提示转化为反例 | `test_r20_incident_trace` |

## 取舍依据

- [Python URL 解析注意事项](https://docs.python.org/3/library/urllib.parse.html#url-parsing-security)指出解析成功仍可能缺乏有效性。工具只做离线线索筛查，访问与内容核实仍由助手完成。
- 依据 [GitHub 固定版本链接](https://docs.github.com/en/repositories/working-with-files/using-files/getting-permanent-links-to-files)和[仓库许可说明](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)，分开记录版本与许可。
- 参考 [GOV.UK 需求调研](https://www.gov.uk/service-manual/user-research/start-by-learning-user-needs)和[多指标决策敏感性分析](https://www.gov.uk/government/publications/green-book-supplementary-guidance-multi-criteria-decision-analysis/use-of-multi-criteria-decision-analysis-in-options-appraisal-of-economic-cases)，要求依据可以追溯。逐项去分是本项目的简化实验，不能代替完整决策分析。
- 按 [GOV.UK 用户故事与验收标准](https://www.gov.uk/service-manual/agile-delivery/writing-user-stories)和 [Cucumber 示例规约](https://cucumber.io/docs/gherkin/reference/)的思路，先定义业务操作与能复查的结果，再开发。
