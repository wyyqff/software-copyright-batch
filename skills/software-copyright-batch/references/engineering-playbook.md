# 把业务规则做到可用、可恢复

从最容易造成错误决策、返工或数据丢失的任务开始。只选下文实际涉及的分支，复用项目已有工具、[规格与场景](capabilities.md)和[验收记录](lifecycle.md)。用隔离副本和虚构数据，不要求另装这里引用的 Skill。

## 一次做完一条真实路径

1. **先分清业务含义。** 参考 [Matt Pocock 的领域建模](https://github.com/mattpocock/skills/blob/main/skills/engineering/domain-modeling/SKILL.md)，从行业依据、界面和现有代码查同名异义。把“剩余”拆清为实物库存、已预留和可用量。确认单位、取整时点、记录身份、能否部分撤销。用一笔跨边界输入检验理解，把结论写进 `spec.data` 和实际手册术语。
2. **让一次操作走完所有环节。** 依照[纵向拆分](https://github.com/mattpocock/skills/blob/main/skills/engineering/to-tickets/SKILL.md)先贯通输入、规则、持久化、回显和下一位使用者需要的输出。先做真正有前置依赖的工作。主流程能从发行目录独立演示，才按同样办法展开其他流程。
3. **让规则只有一个维护点。** 借鉴[模块设计](https://github.com/mattpocock/skills/blob/main/skills/engineering/codebase-design/SKILL.md)与[依赖取舍](https://github.com/mattpocock/skills/blob/main/skills/engineering/codebase-design/DEEPENING.md)。界面提交操作意图，业务模块返回结果或具体拒绝原因。编辑、批量导入和导出共用口径。同一条规则改动要同步改三个页面，就找出分散的判断。去掉某一层后所有调用仍同样简单时，考虑去掉该层。在 `spec.architecture` 记下关键取舍。
4. **从真实入口检验。** 按[面向公开行为的测试](https://github.com/mattpocock/skills/blob/main/skills/engineering/tdd/SKILL.md)先独立算答案，看到错的实现确实失败，再修到通过。可替代外部依赖做局部测试，接收方依赖的文件读写、数据库约束和窗口交互仍须实测。

**用一句反例检查规则。** 参照 [Cucumber 的实例映射](https://cucumber.io/blog/bdd/example-mapping-introduction/)和[条件、动作、结果](https://martinfowler.com/bliki/GivenWhenThen.html)，把每条要实现的规则配到一个可判定的行为。比如“20 件，原预留 12 件，改为 18 件”应先返还本单 12 件，再核总量。若直接拿余量 8 与 18 比就会误拒。反过来，把另一单预留也一起返还又会错误放行。可用原场景的两份记录区分这两个错误。在 `benchmarks[].rule` 写口径，`failure` 写会破坏它的条件，`effect` 选下游实际使用的值。没有依据决定取整、所有权或撤回边界时先查证。

## 一笔样本怎样发现多种错误

以下仅示范测试口径。某批有 20 件，每箱 2 件，不允许超额预留。始终修改同一条预留记录，另留一条其他批次记录观察误改。

| 操作 | 已预留与可用量 | 能发现什么 |
| --- | --- | --- |
| 预留 6 箱并导出 | 12 件，8 件 | 箱件混用、错误单位、只改显示 |
| 改成 9 箱 | 18 件，2 件 | 把修改当新增、汇总未联动 |
| 尝试 11 箱 | 明示超额，仍为 18 件，2 件 | 部分写入、失败后旧值被误认成成功 |
| 改成 10 箱并重开 | 20 件，0 件 | 把恰好用完判成超额、用默认值吞掉合法的零 |
| 在隔离副本恢复原文件 | 原记录回到 12 件，8 件，其他批次不变 | 空读、重复追加、只恢复汇总 |

同一次操作能验证多条规则，按[可观察行为](https://testing-library.com/docs/guiding-principles/)验收。公式测试给出精确期望，界面检查读实际显示的数量与单位，文件回读确认接收方能使用同一结果。若前两步正确、导出列却被截断，故障落在交接环节，按影响范围复查这一条路径。

把前四步放进网页 `trial` 或原生 `transition`。恢复按[文件回读](export-review.md)另核。合计始终为 20 件只能说明一条关系成立，仍要核对明细与各自的预期值。

参考 [Trail of Bits 的性质测试](https://github.com/trailofbits/skills/blob/main/plugins/property-based-testing/skills/property-based-testing/SKILL.md)与[失败解释](https://github.com/trailofbits/skills/blob/main/plugins/property-based-testing/skills/property-based-testing/references/interpreting-failures.md)，按真实承诺选一条最能排错的关系。重复规范化后值不再改变，换序后总量不变，或者无损导入导出后记录与关联保持一致。只在规则允许时使用。顺序影响优先级、导出有舍入、导入按追加处理时，换用相应业务预期。失败后先区分输入越界、预期错误和实现错误。已有小样本能区分对错就不扩量。

## 分清依赖和能独立交付的部分

借鉴 [Addy Osmani 的规格与模块顺序](https://github.com/addyosmani/agent-skills/blob/main/skills/spec-driven-development/SKILL.md)。把 `design` 列出的核心决定、下游结果和使用者连起来，按依赖关系安排顺序。先打通可验收的一条，再考虑并行。把依赖方向与实现范围留在 `spec.architecture`，不另起一套任务文件。普通技术选择由助手负责，按现有授权处理。

例如改一条预留。规则层仅接受数量、单位、可用量与记录身份，保存层还要识别版本冲突，界面要定位超额原因，导出读取已保存的同一版本。首条路径缺哪一步会造成误发，就先完成哪一步。导出和打印能共用同一张交接表，独立能力应按接收任务决定，不能因有两种格式自动翻倍。

## 按实际风险选测

| 触发条件 | 实施与反例 |
| --- | --- |
| 离线网页依赖浏览器存储 | 从原位置重开，再用另一目录与空白浏览器环境读回导出文件。直接打开本地 HTML 时，[存储行为依浏览器而异](https://developer.mozilla.org/en-US/docs/Web/API/Window/localStorage)。模拟一次[保存失败](https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria)，保留编辑内容和另存机会，不用大文件填满磁盘。要求跨机器携带正式数据时提供可验证的文件迁移，必要时调整技术选型 |
| 保存、导入、跨表改动 | 先解析和核验版本、类型、单位及关联。给一笔正确记录再给一笔损坏记录，核实整体拒绝或逐项结果符合承诺。整体保存时在同一事务完成关联更新。普通文件先在同目录写入独立副本、关闭并回读，再按[平台替换与备份语义](https://learn.microsoft.com/en-us/dotnet/api/system.io.file.replace)提交。模拟拒写，确认上次成功文件仍可开，界面不得显示已保存 |
| 更换数据结构或多人编辑 | 用小型旧版样本演练升级、重开和回退。检查[字段改名误生成删列加列](https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/managing#column-renames)会丢的值。SQLite 副本按需分别查 [integrity_check](https://www.sqlite.org/pragma.html#pragma_integrity_check) 和 [foreign_key_check](https://www.sqlite.org/pragma.html#pragma_foreign_key_check)，再核业务余额。支持并发才用两窗口读同一版本、先后保存，确认冲突或合并策略生效。回退须验证程序与数据版本配套 |
| Windows 解压运行 | 按[微软打包 Skill](https://github.com/microsoft/winappCli/blob/main/plugins/winapp/skills/winapp-package/SKILL.md)核实际发布输出、架构和依赖。使用 .NET 时分别核 [.NET 自包含选项](https://learn.microsoft.com/en-us/dotnet/core/compatibility/sdk/8.0/runtimespecific-app-default)及 [Windows App SDK 运行时](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/self-contained-deploy/deploy-self-contained-apps)。按[原生 UI 测试 Skill](https://github.com/microsoft/winappCli/blob/main/plugins/winui/agent-plugin/skills/winui-ui-testing/SKILL.md)把目标环境、进程和窗口配对，文件框另查所属窗口。通过自动化接口读到控件后，实际输入、确认、重开，观察同一环境的结果 |
| 本机服务或动态网页 | 借鉴 [Anthropic Webapp Testing](https://github.com/anthropics/skills/blob/main/skills/webapp-testing/SKILL.md)的启动、观察、操作、退出顺序。端口已开后仍等[业务就绪](https://learn.microsoft.com/en-us/aspnet/core/host-and-deploy/health-checks)，确认访问的是本次实例。根据 [Playwright 官方说明](https://playwright.dev/docs/api/class-page#page-wait-for-load-state)和[移除嵌入页面后等待超时的案例](https://github.com/microsoft/playwright/issues/43879)，用目标控件、结果或完成事件判断，避免依赖 `networkidle`。再试一次取消或快速切换记录，早先的慢响应不得覆盖新选择 |

## 失败后只追首个偏差

按 [Superpowers 的根因追踪](https://github.com/obra/superpowers/blob/main/skills/systematic-debugging/root-cause-tracing.md)和[复现缩减](https://github.com/mattpocock/skills/blob/main/skills/engineering/diagnosing-bugs/SKILL.md)，先保留能重现症状的最短步骤。从错的读数向前查导出、保存、计算、输入，找到首次偏离的值。每次只改一个判断，重测原反例和一个相邻正常值。若只在整批运行时失败，先核上一个任务遗留的目录、缓存、端口和数据。

按 [Addy Osmani 的质量约束](https://github.com/addyosmani/agent-skills/blob/main/skills/constraint-driven-development/SKILL.md)与[可回退发布](https://github.com/addyosmani/agent-skills/blob/main/skills/shipping-and-launch/SKILL.md)，复核修复前后是否删了断言、跳过了关键样本或降低原目标。把触发条件、根因、修复和复测写入已有 `review.regression` 或[平台实测记录](platform-review.md)。最终用解压副本核实关键操作。记录实际启动条件、数据位置、恢复办法和未测范围，未修复的丢数风险所在项目不交付。
