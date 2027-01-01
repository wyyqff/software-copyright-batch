# V10.0 · 用同一笔工作发现错误的决定

用一份改稿单从选题走到材料。复盘针对三类误判。一次做完很省步，现实中却要分批。宽屏能读，缩窄后最重要的数字被挡住。软件和文稿版本相同，图下的件数却写反了。下面的数字和画面均来自演示或隔离验证，不代表真实用户反馈。

## 1. 先找会让选题失效的事实

沿用国内真实求助、使用频率和现成同题解法三项复核。先尝试对方手边的产品。比如 [Power Query 文件夹合并](https://learn.microsoft.com/zh-cn/power-query/combine-files-overview) 已经覆盖许多汇总工作。遇到[文件名变化后刷新失败的案例](https://stackoverflow.com/questions/61136299/power-query-file-names-loaded-from-folder-become-column-names-causing-failure)，先查能否改好一次查询以后直接复用。一次配置错误本身不足以立项。

| 3 笔任务，手工每笔 11 步 | 手工合计 | 工具合计 | 判断 |
| --- | ---: | ---: | --- |
| 单批完成，每次开工 5 步，逐笔 8 步 | 33 | 29 | 省 4 步 |
| 先做 2 笔，再做 1 笔，每批重新开工 | 33 | 34 | 多 1 步 |

在导览“全程试算”勾选直接读取原表，保留手工回填，再展开“按批试算”。两次开工的数字也能用命令复算。

```powershell
$flow = 'skills/software-copyright-batch/scripts/flow.py'
python -B $flow pilot --manual 11 --entry 0 --inside 5 --exit 3 --gain 3 --batches '2,1' --open 5
```

首设、每批和逐笔成本分别进入[选题和交接复核](../skills/software-copyright-batch/references/journey.md)。每批开工成本假设相同，不同时分开试算。步数无法说明用户规模、节省时间或软件价值。没有稳定优势时继续找题。

## 2. 先决定信息怎样读，再决定样式

[Storybook Controls](https://storybook.js.org/docs/essentials/controls) 给了在同一个对象上即时改变参数的做法。[WinUI Gallery](https://github.com/microsoft/WinUI-Gallery) 展示了怎样把控件与实现放在一起看。[PowerToys 的空间浪费反馈](https://github.com/microsoft/PowerToys/issues/14164) 则提醒我们，美化后应核对实际能看见多少内容。

- **试一次完整的操作。** 在首页切换校样、标记、离开对象再撤销。核对选中、已完成和焦点三个状态。校样和配色只供演示，不自动进入项目。
- **选好结构再调样式。** 按真实对象的阅读顺序盲比，写下取舍和初始参数。转到“用改稿明细试排”，打开右下“调样式”，将字号增至 19，查看项目编号、增减金额和依据是否仍能对上。宽屏展开面板时给它留出位置。小屏可以收起面板再看原尺寸。原始参数可随时复原。
- **交给目标平台。** 导出 6 色、字体名和 4 个尺寸。导入前按原值复核对比。WPF 与 WinUI 3 分别生成资源。WPF 圆角应用于边框，保留[按钮模板](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/controls/button-styles-and-templates)。[完整用法](../skills/software-copyright-batch/references/art.md#在项目内容上试排)涵盖独立试排与项目定稿。

![放大字号后仍能核对同一行的增费和计价依据](tune-v10.png)

## 3. 检查最容易漏掉的一处

| 阶段 | 从哪里查 | 能确认到哪里 |
| --- | --- | --- |
| 功能取舍 | 选一个相似输入，让业务结论反转。改完再撤销，复查邻项、合计与接收人得到的文件 | 只有独立可见的结果才算功能。参考 [PowerToys 的场景复核](https://github.com/microsoft/PowerToys/blob/main/.github/skills/powertoys-verification/references/modules/power-rename.md) |
| Windows 贴靠 | [窗口交叠图](../skills/software-copyright-batch/references/windows-utility.md)标出两种宽度间新增的重合与原表行号。起因见 [PowerToys 中间宽度问题](https://github.com/microsoft/PowerToys/issues/41951) | 控件表只能提示几何风险。仍需看原图、层级、裁剪与焦点。图内不含原图或控件文字 |
| 网页命中 | [U26](../skills/software-copyright-batch/references/ui-review.md) 按钮中心与附近位置的命中层。参考 [Playwright](https://playwright.dev/docs/actionability#receives-events) 和 [elementsFromPoint](https://developer.mozilla.org/en-US/docs/Web/API/Document/elementsFromPoint) | 给出拦截路径，不通过点击触发业务。继续检查键盘、跨页和实际反馈 |
| 操作手册 | [M17、M21、M22](../skills/software-copyright-batch/references/manual-review.md) 查数字、单位、同图记录和章节互换。对照 [GitHub 截图指南](https://docs.github.com/en/contributing/writing-for-github-docs/creating-screenshots) | 根据同版文字记录提示，未识别图片文字。打开原图核对后才改稿 |
| 交付 | 修正处沿用同一组小样本，只更新受影响的文稿、证据或包 | 保留手改和未知字段，仍按每款一个中文 ZIP 交接 |

## 4. 本轮验证和回退

隔离运行离线浏览器，复核窄屏、长标题、状态切换、无效配色阻止导出、布局调参和导出后再读入。在 Windows 用系统 WPF 加载器读取 22 项资源并离屏测量应用样式后的按钮。WinUI 3 仅检查生成的资源结构。未运行用户已有软件，未生成新作品。

[回退到 V9.0](https://github.com/wyyqff/software-copyright-batch/tree/backup/v9.0-before-v10)前保存本地修改。旧档可继续沿用原有记录，无须补造批次或评审证据。
