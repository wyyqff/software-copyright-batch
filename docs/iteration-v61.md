# V6.1　Windows 交付实测复盘

把一个 Windows 桌面项目从选题做到独立压缩包复测。仓库只保留通用方法和合成测试。以下用虚构的展厅登记举例。

## 先判断能为接班人解决什么

在两个展厅各放一个 009 号展位。只调整东厅的占用，西厅的记录必须保持原样。锁定邻位，另留一段暂时不能分配的空间。用同一笔输入分别试保留与释放，查明这条规则是否真的影响结果。差异表只列要处理的对象，完整表和打印标签都要带上展厅名。

成熟工具已有许多快捷路径，例如 [Vectorworks 的冲突处理](https://app-help.vectorworks.net/2026/eng/VW2026_Guide/LightingDesign2/DMX%20patching.htm)和 [Lightwright 的对照流程](https://www.lightwright.com/docs/user-guide/14-external-integration/11-ma3-console-link.html)。如果对方已有一份可直接使用的差异单，就撤掉这条卖点。参考[因基础资料错误而出现冲突的案例](https://forum.malighting.com/forum/thread/1047-patch-collision/)，区分数据录错、软件计算与现场事实。

## 拍一次，找到该看的图

在 Skill 目录运行 `python -B scripts/flow.py guide new --platform windows` 查看原生路径。`prepare` 现在区分网页和原生步骤。需要留图时，用[指定窗口采集](../skills/software-copyright-batch/references/capture-window.md)核对本机进程、入口和启动时间。只保留授权的脱敏画面和控件表，原始控件表单独保管。

在手册排版前定位预期值，已有 `platform.json` 后可选查指定画面。`$dir` 和 `$images` 是本次控件表和原图的目录。没有控件表就按实际操作核验，不要求重拍。

```powershell
$spec = Join-Path $W "plans/$id/spec.json"
$C = Join-Path $W "batch/cases/$id"
python -B scripts/flow.py evidence $spec $dir --images $images --inspect-images
python -B scripts/flow.py evidence $spec $dir --images $images --record "$C/platform.json" --only '#3'
```

| 实测发现 | 本版处理 |
| --- | --- |
| 撤销或重做后，两张文件名不同的图完全相同 | 比较解码后的 RGB 内容，提示疑似空白、尺寸异常。合并相同画面的用途，共用一张原图 |
| 下拉选项在现场可读，控件接口却只在另一张列表里读到同一段文字 | 标出只在其他画面命中的项，回指定原图检查选中内容。没有实测图时保留缺口 |
| 两条记录显示相同的值，复核状态却只属于其中一条 | 索引提示多处匹配、同值能力和坐标。依据所属行判断。原生验证失败按规格序号定位，不把业务值打印到日志 |
| 控件与渲染来自不同瞬间 | 前后核对身份、尺寸、前后台状态和控件。实际图像仍由人复核 |
| C# 逐字路径以反斜线结尾，旧分词器可能误认结束引号 | 仅对 .cs 处理逐字字符串与插值边界，保留行号。不完整输入仍交给[重复复核](../skills/software-copyright-batch/references/reuse-review.md) |

实现参考 [Microsoft UI Automation 缓存](https://learn.microsoft.com/en-us/dotnet/framework/ui-automation/use-caching-in-ui-automation)和 [PrintWindow 行为](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-printwindow)。详见[定位结果解释](../skills/software-copyright-batch/references/native-index.md)。

## 解压之后再交接

按[平台实测](../skills/software-copyright-batch/references/platform-review.md)从中文带空格的解压目录冷启动，用独立的数据目录完成原任务。另读导出的差异行和打印标签，确认退出。项目支持确定性编译时，使用相同的工具版本、依赖、目标和输出名重建。仅改输出文件名也可能改变程序集元数据，不能凭一次文件摘要差异认定源码不符。

## 版本边界

沿用 `edition: 4` 和 `method: "4.1"`。采图与定位均可选，不改规格、不代填结果。重复复核与部分交付摘要包含工具版本。旧包保留原回执，按对应版本核对。需要时使用 [V6.0 备份](https://github.com/wyyqff/software-copyright-batch/tree/backup/v6.0-before-v61)。继续修订时先保留原工作区，按 `next` 提示复核受影响项，不手改旧摘要。
