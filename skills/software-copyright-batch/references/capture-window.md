# 只读取指定的 Windows 主窗口

适用于已获授权、由当前普通用户运行的本机桌面软件。先按[平台实测](platform-review.md)在隔离工作区完成要验证的动作。只用虚构数据，关闭菜单、悬浮提示和独立对话框。核对画面中不会出现真实姓名、路径、账号、密钥、客户记录或私人通知后再采图。没有权限、仍有敏感内容或只受托审查现有记录时，不运行此命令。

## 留下这一幕

建议使用 64 位 Windows 10 1703 或更高版本，以及系统自带的 64 位 Windows PowerShell 5.1。需要可用的 UI Automation、DWM 和 .NET Framework。不会安装依赖、修改执行策略或请求管理员权限。

在 Skill 目录下执行。示例中的 `$app` 是本次已授权启动时保留的进程对象，`$exe` 是运行前确认的绝对 EXE 路径，`$evidence` 是隔离证据目录的绝对路径。不要根据当前前台窗口反推程序路径或随意挑选同名进程。

```powershell
$reader = (Resolve-Path -LiteralPath '.\scripts\capture_window.ps1').Path
$started = $app.StartTime.ToUniversalTime().Ticks

powershell.exe -NoProfile -NonInteractive -File $reader `
    -ProcessId $app.Id -ExpectedExe $exe -ExpectedStartTicks $started `
    -OutDir $evidence -Stem '01-before' -WaitSeconds 5
if ($LASTEXITCODE -ne 0) { throw '这一幕未采集成功，请先看错误原因。' }
```

- `ProcessId`、`ExpectedExe`、`OutDir` 和 `Stem` 必填。保留启动时间可进一步防止原进程退出后 PID 被复用。路径使用本地盘绝对路径，不经链接、目录联接或网络共享。输出目录不存在时会在成功采图后创建。
- `Stem` 为不带扩展名的文件名，首字为汉字、其他字母或数字，其余可含短横线和下划线，最长 64 个字符。任一同名目标已经存在时拒绝写入。下一幕改用 `02-after` 等新名称。
- 默认要求主窗口已在前台。`-WaitSeconds` 最多等待 30 秒让操作者自行切回目标窗口，默认不等待。脚本不会启动、激活、恢复、移动、缩放或操作窗口。
- 无须检查焦点且确认应用已经稳定时，可以显式加 `-AllowStableBackground`。若实际采图时主窗口在后台，会给出警告，并在文本首行标明 `background`。这不能证明前台焦点样式、遮挡关系或真实屏幕显示效果。若需看焦点，回到前台复核。

## 怎么读两份结果

| 文件 | 用法 |
| --- | --- |
| `01-before.png` | [PrintWindow](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-printwindow) 请求目标应用渲染自己的窗口，按 [DWM 可见边界](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getwindowrect) 裁除不可见边框。没有桌面截图回退。先目视核对是否黑屏、局部空白、旧帧或画布缺失。 |
| `01-before.txt` | UTF-8 制表符分隔。首行为 PID、图片像素尺寸、进程启动时间刻度、采集 UTC 时间及前后台状态。其后依次是相对图左上角的 `x,y,w,h` 像素、控件类型、AutomationId、可访问名称、ValuePattern 值与启用状态。部分裁切控件的坐标可能为负，空值表示该属性没有读到内容。 |

同一输入只改一个业务条件，以控件 ID 和画面上的稳定标识对应两幕。先确认哪条结果真的变化，再查相邻记录有没有误变。原图和控件文本仅作本机复核，先人工审阅、脱敏再按委托范围取用。控件文本可能与可见文字不同，不能单独证明没有裁切、获得焦点、完成持久化或导出成功。

## 拒绝采图时

- 主窗口不匹配、最小化、无响应、处于禁用状态、有可见的从属弹窗或跨进程子窗口时停止。核对来源及目标后再处理，不能改用整个桌面。文件选择器等独立界面按授权单独实测。
- 采图前后会核对进程、窗口句柄、前台状态、位置、尺寸和可读控件。窗口还在加载、内容持续变动或自动化提供程序超时，先停在可复核的稳定状态。无法稳定时记录缺口，不用旧图代替。
- 发现密码控件、部分敏感名称或值、异常大的控件树，或没有可读控件时拒绝。检测不能识别自绘文字、图片中的秘密或所有个人信息。遇到误报也先回到脱敏样本，不要移除检查。
