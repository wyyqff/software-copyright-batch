# 同一接收范围的批量交接

仅在用户明确要求多款合订且接收范围一致时，才用本页的合订命令。默认[每款一个中文 ZIP](lifecycle.md)。若独立包额外需要 `--design`，只采用本页的增强核对及设计资料要求，不运行合订。技术、原版确认、登记前核对各自保留结论，不能合成“通过率”。

## 何时使用

- 用户允许交回完整源码，各项目属于同一授权范围。支持 [flow 工作区](lifecycle.md) 中已用桌面 Chrome 实测的离线 HTML，合订还需真实导出、改动、恢复、刷新及业务结果。其他项目按[独立包](commands.md)或[只读 PDF 核对](pdf-audit.md)处理。不能将禁止交源码的项目做成运行包。
- 先核[登记条件](registration.md)与第三方材料许可。原版接入按[桥接说明](materials-bridge.md)。只核对状态时不加 `--report`，不运行软件。工作区外的程序目录也只读授权范围内的清单。严禁跨客户共用批次根。
- 按[环境](environment.md)先运行 `python -B scripts/doctor.py --require bundle`。需要原版时追加 `--skill` 和已审查的安装位置。先完成各项 `run --mode native` 及 `status --require-ready`，保留单项回执。下文的数字是工具约束或示例，不是新增的登记条件。

## 每个项目补足两份依据

写入 `$W/batch/cases/<id>/`。助手根据实测据实填写，不让委托人手敲配置。勿存姓名、证件、申请流水、授权码或签章原图。

### assurance.json

以下是字段结构示意。例子中的证据必须换成对应项目真实记录。场景名与 `scenes.json` 完全一致，每个 `observe` 是同一场景中的完整断言值。

```json
{
  "summary": "点收箱数后核算入库件数，拒绝负数并可恢复备份。",
  "cover": "01.png",
  "limits": ["仅适用同规格整箱。"],
  "edition": {"kind":"new"},
  "origin": {"code":"unknown","docs":"unknown","form":"unknown"},
  "distribution": {
    "audience":"requester","include_source":true,
    "basis":"仅向本次委托者在本地交回已授权的源码副本和配套材料。",
    "third_party":[]
  },
  "resolutions": [],
  "cases": [
    {"scene":"01.png","kind":"复算","observe":"12 件","why":"6 箱，每箱 2 件。","math":[{"label":"入库件数","expr":"6*2","result":"12"}]},
    {"scene":"02.png","kind":"异常","observe":"箱数不能为负","why":"录入负数后禁止更新库存。"},
    {"scene":"05.png","kind":"恢复","observe":"12 件","why":"将件数改为 18 再读取原备份，核实回到 12 件。"}
  ]
}
```

- `origin` 据实逐项填 `generated / assisted / human / unknown`。有生成内容又经人工修改仍要记录生成事实。升级件用 `edition` 的 `kind=upgrade`，补 `previous`、`changes` 字符串数组、`compatibility` 和验证兼容性的 `scene`。旧版登记与权利另在计划目录的 `registration.json` 核对。
- `distribution` 只确认本次所需交接范围。给其他获授权的接收者用 `audience=authorized_recipient` 加脱敏 `scope`，以小写字母开头，2 至 32 个小写字母、数字、下划线或短横线。不同范围绝不混装。随包第三方资产逐个列 `file / license / evidence`，文件须在 `runtime`。核实发布版本、可交范围和应附声明，不能仅靠文本检测判断许可证。许可未明先移除或另核。
- `resolutions` 逐项对应当前 `diagnostics.json` 的 `group / finding / resolution`。前两项取诊断分组和原文，最后一项记复测和依据。R08 另填 `reuse` 为 `not_used / removed / licensed`。变更输入后重跑受影响环节。
- 每条流程要有实际操作和至少一个样例。覆盖复算或规则变化、异常、真实恢复。每场景只作一个主样例。复算应给独立推算和可读结果，数值明细用 `math`。每行列 `label / expr / result`，支持普通十进制、四则、括号、引用前行 `r1`、`ceil`、`floor` 和 `cent`（四舍五入到分，半分向远离零方向）。分项必须参与最终值。结果中有多个数字时加 `target`，从 1 计数，如 `0 / 10 场` 核总数填 2。分项通过不能证明取数和行业规则正确。
- 非数值流程可填 `kind=规则` 和 `from_scene`，要求较早同一业务流程、同一控件的 `text` 或 `value` 完整断言发生变化。异常要求实际触发并检查可见反馈。恢复按[导出复核](export-review.md)实测四个时点，不把“导入成功”当作业务结果。

### design.json

`sections` 是有序数组。每节含 `title`、至少两段不重复的 `paragraphs`、`source` 相对路径和至少四字符的 `anchor`。锚点须能唯一定位真实实现行，不同章节不能指向同一行。可选 `route` 由 2 至 6 个短节点组成。依次说明输入和单位、计算或状态变化、持久化、异常恢复、兼容性和关键取舍。用真实业务结构决定分节。

脚本把每节映射至软件文件与行号、实际设计页、实际源程序页。未摘录的中段按原文件查。标题、流程图文字不计入正文 30 行。仅支持自然排成不足 60 页的设计说明，篇幅超出时另核交存范围。禁止复制凑行。图解手册单独作为试用参考。源程序的 `selection` 要覆盖全部自有源码，按真实顺序取页。

## 可选的跨项目调研

一次研读全批可共用。`--readings` 指向仓库外的 UTF-8 JSON，`--minimum` 只在委托要求篇数时使用。两参数跨命令保持一致。

- `reviewed_on` 为实际核对日 YYYY-MM-DD，当前制作窗口为七日。再次制作先核变更，不得只刷新日期。
- `entries` 按研读次序，每条为 `kind / area / title / url / observation / use`，分别写来源类型、主题、标题、公开原文、独立发现和具体取舍。排除重复转载、摘要、不可读页面和无关项目。不得复制大段原文。链接不要带账号或授权参数。
- `decisions` 逐项记录 `question / answer / sources`。`sources` 引用 `entries` 从 1 开始的序号数组。对冲突结论先查发布主体、适用对象及现行表单。脚本只查结构、引用及部分重复，不能代读全文。
- 笔记会随合订包交付。只做内部研究或不宜披露时不传此参数。每个产品的立项资料仍由其自己的 `brief.json` 和 `research-notes.json` 管理。

## 执行与恢复

```powershell
$flow = 'scripts/flow.py'
$items = @($W, '--only', 'alpha', 'beta')
# 若本批需要附研读库，可在此追加两项
# $items += @('--readings', $notes, '--minimum', '200')
python -B $flow assess @items --counts-only
python -B $flow assess @items --require-ready --report
if ($LASTEXITCODE) { throw '按项目处理缺项后重查' }
python -B $flow bundle @items
if ($LASTEXITCODE) { throw '保留旧包，先核对错误' }
python -B $flow verify-bundle @items
```

`assess` 不打开产品或 Word。未加 `--report` 不写工作区。`--json` 给本机明细，`--counts-only` 仅给固定统计字段。`--require-ready` 要求全部项目具备合订依据。`can_bundle` 不代表已打印、已交付或可申报。报告中的断言总量按每组窗口分别统计，场景与功能按项目计，缺少本日诊断的项目另列。

`bundle` 按所选 ID 和顺序定位 `outputs/汇总/<范围摘要>/`。首次生成时实际打印、回读页码和正文、查目录及链接，读回 ZIP，在新路径重新回放程序及随包样例。输入不变时复用并重新核对已有包。仅将该目录下的 ZIP 交给获准接收者，回执保存在本地。

- 实际拷贝交付后执行 `python -B $flow verify-bundle @items --copy $copy --replay`，明确可信才重跑软件。普通核对可能写入锁、恢复回执，不作零写用途。
- 中断后保留旧文件重试。只有暂存回执和实际文件吻合才恢复。手改包不覆盖，修改个案从首个失效步骤重做。批次有缺项只处理受影响的 ID，不能悄悄删去失败项。
- 旧版或过期项目仅需核历史副本时，运行 `python -B $flow verify-history $copy --receipt $oldReceipt`。历史回执为 `历史回执/<ZIP 摘要>.json`，须来自独立可信保管。只核文件和清单，不打开程序、不证明权利或当前有效性。
