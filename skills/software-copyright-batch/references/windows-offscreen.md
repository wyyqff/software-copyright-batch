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
