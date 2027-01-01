# Windows 小工具如何把窗口留给任务

先确认通过选题筛查。下面的产品仅用于研究交互，成熟工具已能完成的任务仍须淘汰。沿用已有样片、设计记录和实测图，不另建表。

## 先选启动方式，再画第一屏

从求助里挑出用户此刻手上的对象、他正试图辨认的差异和最后要带走的结果。画面里找不到这三者，就回到原帖补证据。只保留这次工作需要的结构。

| 用户在做什么 | 第一屏的视觉主角 | 必须留出的退路 |
| --- | --- | --- |
| 拿一个对象换一个结果 | 输入与结果靠在一起，最醒目的是可直接使用的结果。空态给出打开、拖入或粘贴中实际支持的入口 | 换输入不误写旧结果。拖入有键盘等价操作 |
| 从一批近似项中找少数例外 | 以同一基线对齐原值和候选值，突出差异片段。先露出需要决定的例外和受影响范围 | 展开任一例外能回到原位置。重试只处理失败项，成功项不重复写入 |
| 在图像、波形或其他空间对象中定位 | 让原件占足视野。标记贴住对象，数值和单位跟随光标或选区。避免悬浮工具条盖住决定点 | 收起检查器仍有选区标记。恢复原比例、适配窗口、撤销修改分开 |
| 工作在别处，仅偶尔调用 | 只有持续运行有明确收益时才做驻留。就地显示当前作用范围、结果和退出方式 | 关闭、暂停和退出语义明确。首次启动不能只剩托盘。开机启动、全局热键和外壳集成按需启用 |

一个主任务通常不需要首页、侧栏和统计卡。想做两版，改变对象与结果的相对位置或比较方式，拿同一对易混样本看[实图](visual-plan.md)。能保住区分信息、让人少切一次视线的方案优先。

## 让业务本身决定细节

- **字与色**。沿用系统正文、焦点和标准控件。在示意图上圈出唯一需要人判断的地方，把最强对比留在那里。差异用字重、标记或短词再编码一遍。编号保留前导零，数值右对齐、单位成列，长路径优先保留能区分两项的部分，能用键盘查看或复制完整值。用 [Impeccable 的工具界面原则](https://github.com/pbakaus/impeccable/blob/main/skill/reference/operate.md)审视装饰是否干扰连续阅读。把选定的颜色、字体、间距和焦点规则带入 [art](art.md)。
- **留白和密度**。用真实字体测两条最相似记录，包含缩放后的行高、图标、间隔、滚动条和可见焦点边框。先算主对象和结果同时可辨的最小宽度，再决定检查器能否常驻。若并排要牺牲关键字符，改用上下配对，保留行号和选中项。[PowerRename 的改版反馈](https://github.com/microsoft/PowerToys/issues/14164)记录了侧置输入和过大边距如何挤掉长文件名。
- **命令和反馈**。按[命令栏折叠顺序](https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/command-bar)先移走低频命令。主操作、取消及错误恢复要找得到。主动作写明对象和实际影响，如“应用到 3 项”。只在结果稳定后开放写入。用[微软的 PowerRename 验证方法](https://github.com/microsoft/PowerToys/blob/main/.github/skills/powertoys-verification/references/modules/power-rename.md)核对同一项的输入、预览、按钮状态和实际输出。预览更新中不能继续显示旧的可执行结果。
- **缩放和状态**。分别考虑[跨屏显示缩放](https://learn.microsoft.com/en-us/windows/win32/hidpi/high-dpi-desktop-application-development-on-windows)、[系统文字大小](https://learn.microsoft.com/en-us/windows/apps/develop/input/text-scaling)及应用内容放大。放大内容要保留比较方式，参见 [Files 用户的反馈](https://github.com/files-community/Files/issues/5247)。窗口移回小屏后须能取回标题栏和退出入口，参见 [PowerRename 小屏问题](https://github.com/microsoft/PowerToys/issues/20480)。不要擅改用户系统设置。

## 用已有控件表找出最值得修的一处

在[获准实测的原生窗口](platform-review.md)中，用同一份虚构数据选中那条易混记录，保持业务条件不变。从[主窗口采集](capture-window.md)取基准、收窄或跨屏两幕的 `.txt`。怀疑状态丢失再加恢复幕。已留图无需重跑。下例选一条，百分数填各幕实际 Windows **显示缩放**。不能从图片大小推断缩放。

```powershell
python -B scripts/flow.py window-fit $wide $narrow --scale 100 150
python -B scripts/flow.py window-fit $wide $narrow --scale 100 150 --track apply result --restored $back --restore-scale 100
```

默认跟踪基准表中有标识的常用操作控件。`--track` 改为只看指定的 AutomationId，按给定顺序编号。把示例的两个标识换成实际主命令和关键结果。可加 `--json`。脚本只读本机表格，输出原表行号、尺寸和核对提示，不回显标识、原文、值或路径。逻辑尺寸按像素乘 100 再除以显示缩放百分数估算。相同逻辑宽高可以看跨屏差异，不能证明窄窗可用。

1. 先看 `outside` 的方向与像素，再查 `missing` 和 `disabled`。用 Tab 实走主路径，区分有意折叠、正常滚动和入口被挤走。[AutomationId 仅要求在同级中唯一](https://learn.microsoft.com/en-us/dotnet/framework/ui-automation/use-the-automationid-property)，表中重名标 `ambiguous`，不可按文字猜配。
2. `narrower` 提醒同名同值的控件变窄且未增高，容许 1 个逻辑像素的取整误差。对照原图看最小差异是否还读得出。[控件矩形](https://learn.microsoft.com/en-us/dotnet/api/system.windows.automation.automationelement.automationelementinformation.boundingrectangle)无法证明字形完整、没有遮挡或可以点击。自绘区、无标识控件和托盘直接看实机。
3. 恢复幕与基准比较。`content` 或 `type` 变化时，核对对象、未提交编辑、焦点和滚动位置。只调整造成问题的那一处，再复看受影响的状态。把发现写回原有界面记录，例如“并排时两条编号只差末两位却同时被截断，改为上下配对后同屏可辨”。命令成功只代表完成定位，不写验收结论。
