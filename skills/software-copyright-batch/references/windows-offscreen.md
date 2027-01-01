# Windows 默认只用代码验证

全流程沿用一组小型合成样本。**不打开用户桌面窗口，不激活、移动或切换窗口，不接管键鼠，不读写剪贴板和真实业务数据。** 禁用按键、鼠标注入和桌面自动化回退。无头运行失败时缩小到能隔离的环节，说明剩余缺口。

## 一次运行串起导入、决定和交接

1. **先隔离，再初始化。** 在空临时目录生成输入副本，配置、暂存、缓存、输出及恢复入口全部指到该目录。启动前检查路径和链接解析结果，关闭最近文件恢复、单实例转发、外部同步和系统集成。隔离不成立就只加载无副作用的模块。
2. **从真实入口传值。** 用代码把路径或流交给产品的导入方法。批处理直接调用程序已有批量入口，保留一条对照、一条异常。只替换文件选择、确认框等外部依赖。用实际控件绑定的命令、参数和目标，核对可用状态及 `CanExecute` 后执行。若只能调用事件背后的业务方法，记录到方法级。不要自行填写预期结果或伪造输入事件。
3. **看副作用。** 对照原件、选中项、未改项和总量。让一次无效输入被拒绝，再改正，读回导出的实际文件。用全新实例从同一临时目录恢复，确认决定和备注仍对应原对象。执行成功、按钮变色或状态文字均不能单独证明结果。

## 解压后分开记录两种结果

在新的中文目录展开交付包，复核文件清单和程序摘要。让隔离进程从副本加载业务逻辑，走一遍代表性样本，记录实际输入和读回值。另查发行入口是否能独立启动。优先程序自带的无界面诊断或隔离测试环境。有可用的非交互测试桌面时，只在该环境中从副本冷启动本次程序，不切换输入桌面。用进程标识确认启动与正常退出，设定超时，释放本轮资源。不能触碰已有实例。

若只做了程序集内测试，在 `launch` 写清方法与限制。不能用它推断独立进程已启动，也不能把入口正常退出当作功能通过。恢复视图与原图完全相同时，在验证记录保留二者，手册合并同图的说明。

## WPF 直接渲染产品视图

在 STA 线程加载同版资源、模板、绑定和真实内容根节点，传入前一步的工作区。不要调用 `Show` 或 `ShowDialog`，不要另画一张替代界面。初始化若依赖窗口显示，抽出产品与验证共用的初始化方法。以下片段中的 `root` 为实际内容视图，`width`、`height` 为正整数逻辑尺寸。

```csharp
var size = new Size(width, height);
root.Measure(size);
root.Arrange(new Rect(size));
root.UpdateLayout();
if (!root.IsMeasureValid || !root.IsArrangeValid)
    throw new InvalidOperationException("视图尚未布局完成");
var frame = new RenderTargetBitmap(width, height, 96, 96, PixelFormats.Pbgra32);
frame.Render(root);
var png = new PngBitmapEncoder();
png.Frames.Add(BitmapFrame.Create(frame));
using (var file = File.Open(outputPath, FileMode.CreateNew)) png.Save(file);
```

按 [WPF 布局](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/advanced/layout)和[视图渲染接口](https://learn.microsoft.com/en-us/dotnet/api/system.windows.media.imaging.rendertargetbitmap.render)生成同一对象的正常、收窄两幅图。怀疑状态丢失时再恢复原宽。先等数据和绑定完成，再看原图中的关键文字、选择、可见依据与裁切。[复杂布局可能延后排版](https://github.com/dotnet/wpf/issues/3682)，遇到空白或旧值，限时等候调度队列并核对目标值，未稳定就标记未覆盖。

在原记录写清版本、样本、操作层级、逻辑尺寸和实际结果。图注明“程序视图离屏渲染”。96 是位图输出参数。离屏图不能证明真实显示缩放、跨屏、键鼠、焦点、系统对话框或安装启动体验，禁止伪造原生控件表或将其标作实机截图。

## 检查队列里两项的区分信息

把 [OffscreenReview.cs](../assets/OffscreenReview.cs) 仅编入隔离测试工程。入口为 `OffscreenReview.Save(FrameworkElement root, int width, int height, int dpi, string stem)`。在未连接桌面的 STA 视图根上调用 `Scb.Review.OffscreenReview.Save(root, width, height, 144, stem)`。`width` 和 `height` 为逻辑尺寸，`dpi` 只控制位图输出比例，`stem` 为隔离目录中无扩展名的新路径。一次调用自动生成同名 PNG 和六列 TXT 控件表。文件包含可见内容，只用合成数据并留在内部目录。保持选中同一对象，先宽窗、再窄窗，恢复后才会出错的任务再补恢复幕。不要重建工作区。

| 要比较的内容 | 采集约定 |
| --- | --- |
| 滚动范围 | 给 `ScrollViewer` 的 `AutomationProperties.AutomationId` 设为 `rows`。辅助程序记录其 `ScrollContentPresenter` 为 `rows.viewport`。若该内容区自带独立标识，就传实际标识。 |
| 两个行容器 | 例如 `RowA`、`RowB`，使用绑定到对象的稳定标识，避开行号、文件名、用户信息。`ListBoxItem` 和 `ListViewItem` 的 `AutomationProperties.Name` 用产品真实可访问名称。辅助程序单独标记为 `ListItemName`，只供队列诊断，留空会被提示。自绘行未提供此信息时只检查实际文字。 |
| 行内文字 | 给实际 `TextBlock` 设置 `RowA.label`，按需加 `RowA.detail` 显示来源和 `RowA.state` 显示处理状态。另一行同理。状态单独对比，不拿它区分同名对象。 |

```powershell
python -B scripts/flow.py window-fit $wide $narrow --offscreen --scale 150 150 --queue RowA RowB --viewport rows.viewport --restored $back --restore-scale 150 --map | Out-File "$C/队列辨识.html" -Encoding utf8 -NoClobber
```

`$wide`、`$narrow`、`$back` 指向实际采得的三份 TXT。`$C` 为内部工作目录。仅有两幕就去掉 `--restored` 和 `--restore-scale`。去掉 `--map` 与输出管道可读终端报告。换用 `--json` 查看 `windows[].queue`，矩形依次记录左、上、右、下边界的像素坐标，以该幕左上角为原点。

- **先看歧义。** `collisions` 分开记录完整文字框读数重复与行名称重复。`distinct_at_baseline` 为真表示这几项在基准幕本来能凭相应读数分开。某行全程没有 `.label` 和 `.detail` 时，仅按中心点归入无标识 Text，标记推测，需排除计数、状态和相邻文字干扰。
- **再看滚动。** 按窗口、指定内容区和行框的交集检查文字。`label_cut` 表示文字框越界，`narrow_label` 提醒同文变窄且未增高。没有传 `--viewport` 时只查窗口边缘。传了却找不到唯一视口时停止判读本幕。WPF 开启逻辑滚动后 [ViewportHeight 可能是项数](https://learn.microsoft.com/en-us/dotnet/api/system.windows.controls.scrollviewer.viewportheight?view=windowsdesktop-11.0)，请用内容区实际像素范围。辅助程序保留部分可见行的原始框，忽略完全不可见的节点，故缺行也可能来自滚动或虚拟化。
- **最后核对实际结果。** `state_hidden` 或 `state_changed` 时复查同一对象的状态、命令参数与输出。框内文字仍可能被模板、遮罩或省略号截短。回到原图和[同名样本](windows-utility.md#列表里两项同名还能选对吗)检查，尤其是自绘区域、嵌套裁剪和长路径。此诊断不证明屏幕阅读器朗读、焦点或实际命中。

## 先看改变过的值

保留同一笔对象的四张原图及控件表，依次为起点、有效输入生效、非法输入被拦截、另一组有效值纠正。选择确实应当改变的结果字段与需要保护的邻项。原流程没有有意义的联动时不用凑四张。指定实际稳定的 AutomationId，名称相同的两行不能混用。`Value` 优先，只有文本字段才看 `Text`。分辨率换算见[宽窄对照](windows-utility.md#用已有控件表找出最值得修的一处)。

```powershell
python -B scripts/flow.py transition $before $after $denied $fixed --offscreen --change inputTotal downstream --keep neighbor
```

四份都来自桌面采集时去掉 `--offscreen`。按命令行传入顺序看各字段的表行与字母。同字段相同字母表示读数相同。例如输入从 12 改为 14，拒绝后仍为 14，纠正为 10，对应 `ABBC`。纠正为最初值则为 `ABBA`。保护项应为 `AAAA`。若应变项一直没动，先排除误用了表头、按钮或无关标签。拒绝丢值时先修状态保存，再看错误文案。

默认只对照文本变化，不泄露原值、控件标识或路径，不写入验收记录。缺值、标识重复、类型改变、越界等只提示回看。仍须检查原图、实际数字、单位、业务方向、关联对象和交接文件。滚动列表请先把目标完整带入可见范围，采表时按每一层视口排除不可见节点。局部可见的读数需查原图，不能凭整段 Text 认定文字完整。采到与坐标无关的匹配时，检查是否把路径转义序列、隐藏字段或长编号中的子串当成了搜索结果。

## 在一页上定位四次操作

只在已获准本机复看原图时使用。四张图分别与其控件表同目录、同名、扩展名为 `.png`。若图和表分开存放，用 `--images $images` 指向四张图所在的同一目录。先核实四组来自本次同一流程。给字段起短名时只用通用名称，依次对应 `--change` 和 `--keep`。

```powershell
python -B scripts/flow.py transition $before $after $denied $fixed --offscreen `
  --change main total --keep neighbor --labels 选择值 联动费用 保护项 --board $out
```

打开输出的 `交互复盘-….html`。选字段看本步控件位置、表行与变化序列，用“局部”看原始字形，“对照上一步”返回前一状态，再切回。定位框来自控件边界，文本可能被内部裁切。若标识重复，先纠正控件对应关系。拒绝后结果未动有时是正确行为，需另查错误提示和原对象是否保持。相同图像只提示核实。

- 配图需 Pillow，并核对四张控件表的像素尺寸、静态 PNG 可解码性和独立文件。尺寸相同不能排除拍错时点。相同控件名不代表是同一条业务数据。
- 网页包含**四张完整原始图片**及其文件内附带信息。用脱敏数据重采，输出到单独评审目录，禁止放进提交材料、公开仓库或交付压缩包。默认命令不生成此页。不要在原图上画框再拿去做手册。
- WPF 辅助程序保留 AutomationId，用可见文字控件的正文和输入控件的值，不拿读屏补充说明代替可见字。复杂模板、遮罩、图标、列表虚拟化及真实系统交互仍需分别核实。更多同图命中与重复读数见[功能反例](challenge.md)。
