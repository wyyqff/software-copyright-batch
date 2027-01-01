# 从桌面控件表找到要看的原图

[原生实测](platform-review.md)已有规格、原图和同一时刻导出的控件表时，用这一步缩小查图范围。没有控件表就按原图和实际操作核对，不必为索引重跑流程。

在技能目录运行。`$spec` 指向规格 JSON，`$dir` 仅存这次已授权的本机控件表，`$images` 是原图目录。文件名会出现在输出里，建议使用不含个人信息的序号。

```powershell
python -B scripts/native_index.py $spec $dir
python -B scripts/native_index.py $spec $dir --images $images --only 02.png 03.png '#4'
python -B scripts/flow.py evidence $spec $dir --images $images --inspect-images --json
python -B scripts/flow.py evidence $spec $dir --images $images --record "$C/platform.json" --only '#4'
```

第二条命令只查第 4 项能力在两张图里的位置。`--only` 可重复，图名也可用 `02.txt` 或 `02`。PowerShell 中用引号包住 `'#4'`。序号从 1 开始，依次对应 `spec.features`。尚未派生清单时按 `capabilities.outcomes` 的流程与能力顺序编号。即使只查其中一项，仍会提醒哪些其他能力的预期值相同。

如果尚未留图，按[离屏方法](windows-offscreen.md)从目标程序的隔离视图生成图像和布局表，注明来源和虚拟像素参数。与此前的[指定窗口采集](capture-window.md)记录分开。目录中没有其他资料时，可把同一个输出目录分别传给 `$dir` 与 `--images`。在多用途工作目录中用 `--only` 明确限定图名。带有路径、身份或客户资料的表只留在获准的本机区域。

## 三个会让结论出错的问题

**控件树有值，画面没显示。** 列表可能为窗口外的行保留读数。若画布高 1236 像素，第 1536 像素才开始的行会被排除。越过下边缘但露出一部分的行保留提示，需从原图辨认完整对象、字段和值。即使矩形都在画布内，也要查滚动容器、浮层和遮挡。[微软对 IsOffscreen 的说明](https://learn.microsoft.com/en-us/dotnet/api/system.windows.automation.automationelement.automationelementinformation.isoffscreen)也指出该属性无法判断其他窗口的遮挡。看不清时，用获准的程序化方式将目标移入可见区域，重新采集同一状态的图表。

**不同操作产生了同一张图。** 例如先改成第 3 组、撤销、再重做，首尾状态可能完全相同。第三条命令在写手册前检查同名 PNG 的尺寸、疑似空白、与控件表头是否相符，并给出解码后像素完全相同的图名组。处理时把讲同一结果的功能合到一个章节，共用原图。不同结果确实需要独立取证时，选能显示业务差异的时刻。不得改图、加字或改编码凑数量。检查只处理原图与控件表的交集，使用 Pillow，不能代替版面与操作复核。

**文字在别的画面也出现过。** 第四条命令将每项的 `results.image` 和 `observed` 与已选范围分别核对。`assigned` 为 `other_frame` 时只在别的图找到了预期值。退回指定时刻看原图，别把下一页的汇总替代本次选择。`check_multiple` 要核对同一窗口的多个匹配对象。`locate` 也仅能缩小范围。`visual_only` 时，先看自绘内容、未展开的下拉选项和虚拟化列表。`not_linked`、`outside_selection`、`value_differs` 分别表示未关联、遗漏图表、记录值不同。没有实测记录不加 `--record`。不自动写入任何验收结果。

## 控件表如何提供

复用当前自动化工具导出的控件属性，按截图名另存 UTF-8 纯文本，允许 BOM。例如 `02.png` 对应 `02.txt`。每个控件占一行。只用虚构数据，排除口令、个人账号和无关窗口。直接留存采集结果，不要照规格抄一张表。

最简格式只有一列，首行是 `Text`。例如实际显示的两个完整名称如下。

```text
Text
余料 120 mm
待复核
```

也可使用两列 `Text`、`Value`，以**制表符**分隔。没有值时保留空列。更完整的表支持以下六列，首行还可在表头上方附一行类似 `PID 123 | 1280x720 | origin 0,0` 的窗口元数据。

```text
x,y,w,h	Type	Id	Text	Value	Enabled
16,42,95,24	Text	balance	余料 120 mm		True
16,88,95,24	Edit	length	净长	120	False
```

离屏 WPF 可在六列表头上方保留 `WPF offscreen | 1920x1236 | 144 dpi`。宽高为正，按原始 PNG 的物理像素计。桌面窗口与离屏图都以图片左上角为原点，勿二次套用屏幕偏移或 DPI。若 `--inspect-images` 提示尺寸不符，请先找回正确图表配对，再核对定位结果。

坐标为截图内左上角及宽高，`Enabled` 为 `True` 或 `False`。对应 [Microsoft UI Automation 控件属性](https://learn.microsoft.com/en-us/dotnet/framework/ui-automation/ui-automation-properties-overview)与 [ValuePattern](https://learn.microsoft.com/en-us/dotnet/api/system.windows.automation.valuepattern) 的当前值。使用导出时已经展开的单行显示值，不推断多行或被截断的内容。

## 读懂提示

- 只匹配整格 `Text` 或 `Value`。区分前导零、大小写、符号和空白。`120` 不会命中 `1120` 或 `余料 120 mm`。同一个控件两列都匹配时只记一次。控件标识、类型、元数据均不参与匹配。
- 六列表有有效尺寸时排除完全位于画布外或仅贴边、没有像素交集的控件。`candidates` 中 `partial: true` 表示部分越界，`false` 表示矩形在画布内。缺少坐标或尺寸时省略该字段，仅供文字检索。几何位置不能证明内容可读。
- 输出只含序号、命中类别、表或图的文件名、控件表行号、命中列及可用的坐标、越界和禁用状态。JSON 的 `entries` 使用 `missing`、`single`、`multiple_controls`、`multiple_images` 表示未命中、单处、同图多处或多图。`shared_with` 列出同值能力。多图优先显示，逐处位置保留在 `candidates`。
- `--images` 只检查同名 PNG 是否存在，缺图的表列入 `skipped` 并略过。未传目录时显示表名，JSON 中 `image` 为 `null`。不加 `--inspect-images` 时不读取像素。文件同名不能证明来自同一次拍摄。限定图名后不会读其他控件表，不递归搜索目录。
- 先处理多图和同值项。选择正确业务发生后的画面，确认同一行或同一对象，区分输入框、旧状态、禁用控件和实际结果。某图上的“待复核”可能属于另一笔订单。未命中也可能是自绘画布、列表虚拟化或多行折叠，回原图或目标应用核实。

此命令不启动程序，不读取当前桌面，不修改规格或 `platform.json`。退出码 0 仅表示索引完成，未命中也可能正常退出。原生验收仍需逐项确认控制位置与实测结果。
