# 先想一想，哪种错误实现也能通过

在准备定题、扩展能力或怀疑证据太弱时选一处即可。只用当前获准的规格与实录。命令不会启动软件、改写档案、接管输入、上传资料或重新核定功能数量。

## 先从一件事找缺口

没有计划也能开始。只写脱敏任务，避免把真实材料、姓名或路径放入命令行历史。以下用虚构的物资发放场景。

```powershell
python -B scripts/flow.py challenge --task "两个人同名，补交了尺码，筛选这一批再发给库管"
```

假设库管收到三份清单，前两份姓名相同，第三份只差一个字。把第二份的尺码由 M 改成 L，对调顺序。若库管还按第一个同名人发放，先解决辨认和纠正。若操作者已能准确区分，接收人却看不到更正，就先修交接。单独统计“导入三份”仍然会漏掉这两种错。

真实需求是否反复出现、用户是否拿得到材料、现成软件能否处理，仍按[选题](demand.md)判断。只采用有事实支持的分支，不为满足建议新加账号、流程、字段或页面。

## 已有计划或实测时

```powershell
python -B scripts/flow.py challenge $spec --limit 3
python -B scripts/flow.py challenge $spec --observed $record --controls $shots --json
```

`$spec` 是 `spec.json`。工具从 `topic` 和 `benchmarks` 的起点、动作、规则与例外寻找线索，也可用 `--task` 补一条真实任务。`#序号` 按 `features` 排列。未生成该列表时按 `capabilities.outcomes` 的书写顺序。可先判断同名、范围、补交、批量、交接、合计、重试和撤销等分支是否重要。没有合适线索时，直接从两份相近但处理结果应不同的样本开始。

`$record` 是同一版原生 `platform-observed.json`。可选的 `$shots` 是[控件表](native-index.md)目录。只定位 `results` 中能力同名、预期和 `observed` 相同且 `control` 有“控件表第 12 行”这类明确引用的记录。只读 `image` 对应的同名 TXT，不读取截图或按图名推断先后。没有定位依据的不作控件判断。先用原有平台流程核对版本，工具本身不查发行指纹。

| 发现 | 做一次能推翻错误实现的操作 | 决定怎样改 |
| --- | --- | --- |
| 筛选项指向按钮，或另一图已有同一标识与内容 | 甲只在展示字段命中，乙只在内部字段命中，丙无关。查一次再清空，看按规则应出现和应排除的对象 | 允许查隐藏信息时明确命中依据。多个按钮仅切同一范围，合并计数 |
| 几项能力共用同一行，或只显示状态 | 只改变一项的前提。看另一项能否保持原结论 | 共用摘要可以合理。两件事可独立改变接收决定就分开留证，只有一个结果就合并 |
| 多份交接物只核了文件名 | 保留文件名，改变一笔应生效的结果。接收端读回新件和一个邻项 | 接收人仍须手抄或猜版本时优先补这一步。只多一种格式不单计 |

文本默认列前六组。`--json` 默认给全部，`--limit` 可缩短。`risk / change / observe / decision` 依次给出可能的错误实现、最小改动、观察位置和取舍。`matched` 仅表示同名同值，`inspected` 表示实际比过的行数，包括对不上的行。未发现疑点不等于通过。文字线索可能误判，真正的判断依赖实际运行结果。复核仍沿用[专项工具验收](utility-depth.md)。

## 经验依据

- [Spec Kit](https://github.com/github/spec-kit/blob/main/templates/spec-template.md) 和 [Google Testing Blog](https://testing.googleblog.com/2014/04/testing-on-toilet-test-behaviors-not.html) 把可独立交付的行为作为拆分单位。[Anthropic 的评测员](https://github.com/anthropics/skills/blob/main/skills/skill-creator/agents/grader.md) 要求检查断言本身能否区分真实完成和表面一致。
- [Stryker](https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/) 用变更后仍能通过的测试找弱点。这里仅提出反例，不修改代码或执行变异测试。
- [IBM 的筛选问题](https://github.com/carbon-design-system/ibm-products/issues/6105) 与 [MUI 的字段范围设置](https://mui.com/x/react-data-grid/filtering/quick-filter/) 说明匹配范围可因产品而异。[PowerToys 的验证手册](https://github.com/microsoft/PowerToys/blob/main/.github/skills/powertoys-verification/references/modules/file-locksmith.md) 启发了相似目标和应排除项的对照。
