# 从同一笔材料比较界面

**先确定手头有什么。** 只帮人看方案时，尊重原稿和原比例，不改数据、不建项目。负责新产品时，先按[界面实战](ui-playbook.md)试两种表达，用最难判断的那笔材料比较布局。以下命令在技能目录运行，`$out` 为本次评审专用本机目录。

## 已有方案，直接比较

- **只有截图、草稿或实物**，直接按同一任务阅读。未获准另存时不生成评审文件。截图能显示字号、空间和状态，不能证明操作和键盘有效。
- **两或三张已脱敏 PNG 或 JPEG**，获准另存后可并排看。等尺寸图还可叠放，拖动分界线、按方向键微调，或点“只看左图”“只看右图”。保留原始缩放与数据条件，避免把不同状态误判为样式变更。大小不同的图不强行对齐。离线脚本禁用时仍可并排阅读。
- **一份独立布局 JSON**，`--input` 读下文的 `visual` 对象，也可在顶层用 `visual` 包裹。旧稿三案仅比例或镜像不同也可比较，不改原件。只有部分方案、图片或无法用网格准确表达时，直接比已有内容，不为凑数补造。
- **已有新式计划**，只读本项的 `spec.json`，用 `visual --layout`。原生或网页已有实测截图，按下文的实图流程选入口。

```powershell
# 按已有输入选一条
python -B scripts/flow.py preview $out --images $a $b $c --task "定位哪一处改动会影响结算" --blind
python -B scripts/flow.py preview $out --input $file --blind
python -B scripts/flow.py visual $W --id $id --layout --blind
```

实图对照只接收指定的本机静态图。生成的 HTML 内嵌重新编码的像素，不包含文件名、照片元数据或源路径。色彩配置文件不会保留，精确校色另看原图。**画面本身和任务文字必须事先脱敏。** `--blind` 不会抹掉画面里的姓名或结论。按输入顺序标 A、B、C，不标赢家。对照页都只供内部使用，不加入交付包。

## 从零设计，先放内容再决定风格

先查两款成熟工具同一操作的实图和失败分支。在 `visual.peers` 写原文 `url` 与实际采用或放弃的一条 `note`。确认首条 `benchmarks` 的任务、样本和难以区分的对象。可以先填 `visual.specimen` 与 `visual.options`，不用先选赢家。下例是可直接传给 `--input` 的虚构样片，也可参考其结构填写 `spec.json` 中的 `visual`。不要整段覆盖原稿。

```json
{
  "specimen": {
    "task": "核对字幕里有争议的地名",
    "redacted": true,
    "panels": {
      "主区": [["时码","字幕","状态"],["00:03","穿过银沙城","待核"],["00:08","到灯塔附近","已核"]],
      "手记": [["时码","字幕用词","手记用词"],["00:03","银沙城","银沙埕"],["00:08","灯塔","灯塔"]],
      "音轨": [["时码","片段"],["00:03","浅滩"],["00:08","灯塔"]]
    },
    "views": {
      "主区": {"kind":"list","title":"字幕","tones":{"待核":"attention","已核":"success"}},
      "手记": {"kind":"detail","pair":["字幕用词","手记用词"]},
      "音轨": {"kind":"timeline","start":"00:00","end":"00:12"}
    }
  },
  "options": [
    {"grid":"主区 主区 手记 / 音轨 音轨 音轨","compact":"主区 手记 / 音轨 音轨"},
    {"grid":"主区 手记 / 主区 音轨","compact":"主区 / 手记 / 音轨"},
    {"grid":"主区 主区 / 手记 音轨","compact":"主区 / 音轨 / 手记"}
  ]
}
```

- `task` 只写目标，移去操作提示、作者偏好和答案。核对不含客户或未公开资料后才填 `redacted: true`。每个 `panels` 区域放等列文本行。单列按段落显示，多列首行作表头。主区表头以下至少两行不同内容。
- `grid` 和 `compact` 表示标准与窄窗。空格分列，斜线分行，同一区域连续占一个矩形，主区域固定叫“主区”。新产品用三种结构，合并重复行列、镜像和改名后仍须不同。窄窗收起依据时要保留找回入口。三案都无法完成任务时回到结构本身。
- `views` 可选。表头和首列标识承担实际语义。主区用列表、变更、增减、路径或时间轴时，首列须唯一。2 至 40 行时，点击记录或用方向键在同标识的区域间跟随。未关联的批注应保留其真实标识，不能默认归到当前项。原表、超长记录集或多轨重名对象另行核对。
- 纯表格可选 `locator`。用主区及另一个同时出现的区域共有的完整值。只比对整个数据格，表头和编号前缀不算。多行同名时先核对是整组操作还是需要组合标识。盲评隐藏预定定位值的提示。

| 要看清什么 | `kind` | 需要的列与选项 |
| --- | --- | --- |
| 多列事实或段落 | `table` | 默认。短编号、数字与单位尽量保持同行 |
| 顺序和状态 | `list` | 标识、内容、可选状态。`tones` 只为已有状态指定 `quiet / attention / success / error` |
| 当前依据 | `detail` | 非主区。标识后每列一项属性。`pair` 可填两个实际列名，并置标出不同的字，不替人判定正误 |
| 版本改动 | `compare` | 标识、原值、修改值。逐字标出删改 |
| 正负幅度 | `bars` | 标识、数值文本，单位单填 `unit`。同一轴线性绘制，不把颜色当作业务评价 |
| 连续位置和断点 | `path` | 标识、横坐标、纵坐标、可选分段标识。按原顺序等比例画线，按段断开 |
| 时间上的位置 | `timeline` | 递增时码和事件名，用分秒或时分秒，可至毫秒。可填 `start / end`。只按入点画标记。等距归一化峰值 `peaks` 为 2 至 1200 个 0 到 1 的数，必须指定终点，不凭文字推断声音 |

在 `preview $out --sample` 后加 `captions` 看[字幕与批注](../assets/captions.json)，加 `changes` 看[改稿与费用](../assets/changes.json)，加 `path` 看[笔迹与留白](../assets/path.json)。第三例先选 A3，再从“抬笔留空”切到“连接两端”。留白圆和原笔迹应当不动，只有假设的连线和接续提示改变。三份教学样片都不能用作软件实测或登记证据。

### 比较平面上的位置与断点

平面图、绘图轨迹或测量路径可以用 `path`。例如两次走笔在纸面上靠得很近，若笔尖中途离开纸面，两条线不该相连。把下例中的 `panels` 和 `views` 条目并入样片，沿用该样片自己的三个布局。首列标识要与相邻列表、属性等区域对应。主区也可以保留列表，只在另一个区域画路径。

```json
{
  "panels": {
    "主区": [
      ["点号", "水平距离", "垂直距离", "笔画"],
      ["A1", "0", "0", "一"],
      ["A2", "12", "6", "一"],
      ["B1", "12", "7", "二"],
      ["B2", "5", "9", "二"]
    ]
  },
  "views": {"主区": {"kind": "path", "title": "笔尖走向"}}
}
```

- 横轴向右，纵轴向上，同一单位在两个方向占用的长度相同。参考 [SVG 等比例适配](https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Attribute/preserveAspectRatio)。请先用同一平面坐标系，数值用十进制文本，整数和小数部分各最多 12 位。工具不推断地图投影，不计算地理距离。
- 按输入顺序画线，不按横坐标排序。参考 [D3 断开连续线的做法](https://d3js.org/d3-shape/line#line_defined)，相邻两行的第四列不同即另起一段，方点标记段首。相同段号再次出现也不越过其他段连线。只有三列时视为一个连续段。每个区域内点号唯一，坐标可以相同。
- 选择 A2，再从点索引定位 B1。点重合时用索引或原表区分。把 `change` 的某一处变化写成 `["主区","B1","笔画","一"]`，A2 至 B1 之间应当接上，B1 至 B2 则应断开。切换时同一区域沿用两种条件的共同范围。用“原表对照”复核真实坐标。

### 区分已知路径与假设连线

仍用上一张点表。假如两次走笔之间有一处不能落笔的圆形区域，绘图设备抬笔移动与持续落笔会造成相反后果。下例把 B1 的垂直距离从 7 改为 14 以便观察，另设“接续”面板，沿用原样片其他区域。选择同时能看到主区和接续信息的布局。

```json
{
  "panels": {
    "主区": [
      ["点号", "水平距离", "垂直距离", "笔画"],
      ["A1", "0", "0", "一"],
      ["A2", "12", "6", "一"],
      ["B1", "12", "14", "二"],
      ["B2", "5", "9", "二"]
    ],
    "接续": [["点号", "动作"], ["A2", "抬笔移动"]]
  },
  "views": {
    "主区": {
      "kind": "path",
      "unit": "mm",
      "ranges": [{"center": ["12", "10"], "radius": "2", "label": "避让孔位"}],
      "links": [{"from": "A2", "to": "B1", "label": "连续落笔", "when": 2}]
    }
  },
  "change": {
    "labels": ["分两次走笔", "自动接续"],
    "cells": [["接续", "A2", "动作", "连接下一笔"]]
  }
}
```

两个端点各距圆心 4 毫米，都在半径 2 毫米的圆外。切到第二个条件才出现一条穿过圆心的假设虚线。原笔画始终是两段。选中 A2，检查缩略图、主视图与图例是否一致，切换时圆心、范围、段首和选中点都应留在原位置。

- `ranges` 与 `links` 分别按需提供。圆心 `center` 可引用点号，例如 `"A2"`，也可用两个固定坐标。点号对应的坐标改变时，引用它的圆会随之移动。半径用正十进制文本。范围必须指定统一的平面单位 `unit`。不要直接把经纬度和米制半径混用。
- `links` 只引用本区域内两个不同的点号。`label` 给出判断依据，最长 48 字。`when` 仅在已有 `change` 时使用，整数 1 或 2 决定该项在哪个条件可见，省略则始终可见。只变更旁边面板的数据时，同样可以比较主图上的假设。不能用图例替代真正改变的业务值。
- 参照 [Observable Plot 的分层表达](https://observablehq.com/plot/features/marks)和[断点反例](https://observablehq.com/plot/marks/line)，假设虚线与输入实线独立绘制。两种条件共用包含全部点与有效圆周的范围。图例独立于绘图区，保留窄窗阅读空间。实物有侧栏或浮动工具时，参照 [Leaflet 的边界留白](https://leafletjs.com/reference.html#fitbounds-options)按每侧遮挡量调整取景。评审图只展示输入假设，是否相交仍由业务规则验证。

## 用一个变化检验布局

最容易错的业务决定会随一个条件改变时，先手算第二种结果。把它作为可选的 `specimen.change` 放进原来那份样片。只需给两个条件起名，逐格写出受影响的预期值。每行依次为区域名、首列标识、列名和完整新值。区域、标识与列必须存在且能唯一定位，不能改标识、重复填同一格或写入与原来相同的值。两种状态都要先脱敏。

[改稿样片](../assets/changes.json)把展墙长度、费用和依据放在同一个视野里。选中 E-04，在“按整墙估算”和“扣除 2 米门洞”之间切换。原价计 6 米，初稿计 9 米，改成计 7 米。按每米 450 元，增费从 1350 元降为 450 元。运输 T-21 仍为 680 元，却成了增费最多的一项。若选中行也跟着跳走，用户会丢掉刚才核对的依据。若金额条重新缩放，没变动的运输看起来也会跟着变。

按 [Explorable Explanations](https://worrydream.com/ExplorableExplanations/) 让读者改变前提，按 [ONS 的同尺度比较](https://service-manual.ons.gov.uk/data-visualisation/chart-types/small-multiple-charts)固定同一区域的零点和数值范围。切换后仍比较原来的行，保留选区、布局和窗口。用“原表对照”读回数值。若换条件后结论根本不依赖这列，就考虑移走这列。若需要增删整行、重排或更换对象，用真实原型实测。

这里切换的是两份事先推算的预期。盲比时也会显示两种条件和预期值，别在其中写方案优劣。实际业务计算、动画、数据保存与恢复仍须在成品里实现。两次预期与实机观察分别记录，不能拿样片当实测图。

## 先看布局，再看原有判断

1. 先用 `--blind`。切换“原表对照”看新表达究竟减少了哪次查找。选同一条易混记录，切换 A、B、C 和两种窗口，看能否读到原值、后果和下一步。“突出所选”帮助追踪标识。三案总览悬停同一分区比较空间，尺寸是网格估算。没有 `views` 的旧样片沿用原表总览。
2. 在“原尺寸”核对关键字和窄窗操作。画面大于查看窗口时在画面内滚动。任务是评原稿的，到此给出有依据的取舍与局限。任务是制作产品的，才写各案 `tradeoff`、`choice`（1 至 3）与 `reason`。去掉 `--blind` 再生成评审页，核对原有判断。缺少选择或原因时仍自动隐去取舍。提供 [`identity`](art.md) 后可以试排项目样式。
3. 用实际运行画面完成[两轮复核](design-review.md)。实图页按来源选下列一条。网页先看标准和窄窗总览，再逐场对照。原生只取实际章节图。四幕有序时可“隐去说明”观察发生的事。另有其他场景时可只筛联动四幕。网页状态取自 `trial`，原生使用本版 `platform.json` 的 `visual.states`。可点图看原件。

```powershell
python -B scripts/flow.py visual $W --id $id
python -B scripts/flow.py visual $W --id $id --platform
```

报告在批次根目录离线引用现有截图，不启动产品、不进入交付 ZIP。实图仍可能含敏感资料。变更后刷新证据，不能用旧报告证明新状态。按 [Storybook 逐状态对照](https://storybook.js.org/docs/writing-tests/visual-testing)、[可用性观察](https://www.gov.uk/service-manual/user-research/using-moderated-usability-testing)和[相同渲染条件](https://playwright.dev/docs/test-snapshots)确认问题。无 `method` 的 V4.0 仍可只用 `grid` 输出结构线框。

## 让设计在次级页面同样成立

| 规划字段 | 需要落实到实机的决定 |
| --- | --- |
| `type` | 写明中文字体、后备字体、字号和行高层级。按[微软字体映射](https://learn.microsoft.com/en-us/windows/apps/design/globalizing/loc-international-fonts)试排简体中文，Windows 正文可从 [14/20 有效像素](https://learn.microsoft.com/en-us/windows/apps/design/signature-experiences/typography)试起。核对中英混排、负号、小数位、长名称、单位和数字对齐 |
| `color` | 明确背景、正文、选中、错误与焦点的颜色或系统色。用文字、图形或边界补充状态。按 [WCAG 文本对比](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)和[控件辨识](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)核对适用范围，复杂底色看实际画面 |
| `spacing` | 写出组内、组间距离与对齐基线，统一图标边界和控件高度。缩小截图看第一、第二视觉落点，内容密度由任务决定。只有同等地位的对象才采用相同视觉权重 |
| `feedback` | 说明焦点、选中、禁用、等待、完成和失败如何反馈。动画解释对象去了哪里，支持减少动态，出错后保留输入与上下文 |
| `pages`、`dialogs` | 逐项对照导航、路由和隐藏入口。`pages` 是页面名到主要任务及视觉重心的映射，单页工具按真实工作区列。`dialogs` 是实际弹窗名数组，无弹窗用 `[]`。共用组件按状态复查，不强行为每页更换风格 |

在同一授权批次里，`design` 和 `diagnose` 的 R23 会比较已选主工作区。结构相同且页面任务相同，或结构、字体、间距和反馈方案均相同时，复看两款产品的主要对象与纠错路径。只共用基础布局、字体或设计体系可以保留。不要为了躲避提示给同一布局改名，需在实机上检查视觉重心和下一步操作是否清晰。

## 用已采集的场景复核

V4 静态页面可以在 `scenes.json` 单独记录空状态、帮助页或仅检查焦点的弹窗。沿用所属业务流程名，标记 `visual_only: true`，将 `features` 设为 `[]`。保留实际步骤和至少一条可见控件断言。只核数量无法证明控件可见。断言中省略 `feature`、`trial` 和 `workspace`。

```json
{
  "file": "empty.png",
  "flow": "调整发车",
  "visual_only": true,
  "features": [],
  "steps": [{"action":"wait","selector":"#empty"}],
  "checks": [{"selector":"#empty","text":"请先导入班次表"}]
}
```

这些场景按原顺序回放、截图并对应手册章节。将示例中的 `empty.png` 填入 `visual.states.empty`。弹窗截图可填入对应的 `dialogs` 条目。若同一幅图已有业务结果断言，直接复用该图，无需再拍一次。

`visual_plan.review_template(spec["visual"], scenes)` 为 `review.json → visual` 预填清单和已有场景引用。脚本按 `trial` 的 `baseline / changed / rejected / recovered` 关联操作前、操作后、错误和恢复四张图。已有四态时 `states` 只需补 `empty`，不要重复跑场景。桌面可传按实测顺序整理的 `[{"file":"01.png"}]` 等截图索引，手动关联四态，另核文件与版本。实际观察由助手看过实机后填写。

- **逐页与状态。** `pages` 每页指向一张独立代表图。`states` 用 `before → after`、`error → recovered` 记录操作和纠错的前后画面。`empty` 指向空工作区，确无空态可填 `{"file":"01.png","why":"始终打开当前轨道"}`。同一图可兼作页面和状态证据。按 [Storybook](https://storybook.js.org/docs/writing-stories) 的思路，同一控件更换输入观察状态，无需另装工具。检查演示与正式工作区标识、初始入口、保存反馈和重置范围。
- **键盘与弹窗。** `keyboard` 记录按键、落点和实际结果。`dialogs` 按弹窗名分别填写 `file` 和 `return_focus`。按[模态对话框模式](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/)实测进入、正反 Tab、取消、关闭后焦点，触发项移除时落到合理的下一项。适用的网页场景复用 `focused`、`unclipped` 和 `unobstructed` 断言。
- **窗口与缩放。** `compact` 写下最窄已测窗口、重排方式与剩余可操作范围。按[微软响应式布局](https://learn.microsoft.com/en-us/windows/apps/design/layout/responsive-design)调整位置、折行与次要区收起方式。复用[界面体检](ui-review.md)的检查，另看最大化、还原及长中文。支持多屏且有条件时拖到不同缩放的显示器。PowerToys 曾收到[最大化裁切](https://github.com/microsoft/PowerToys/issues/46475)和[跨屏重叠](https://github.com/microsoft/PowerToys/issues/46092)反馈，浏览器像素比模拟不能证明桌面表现。
- **先盲评再合并证据。** 按 [Impeccable](https://github.com/pbakaus/impeccable/blob/main/skill/reference/critique.md) 的评审思路，允许独立评审时只给任务、窗口范围和成品，隐藏预期步骤、评分快照和扫描结果。先收首次注视点、尝试的入口、最容易误解的位置，再对照实测。`critique.mode` 记 `independent`，缺少独立评审时记 `self` 并在 `reason` 如实说明。`observation` 写具体页面及影响，`action` 写修复或有依据的保留，`recheck` 写原样本复测结果。仍有缺陷写入外层 `issues`。
- **按影响复验。** 局部改动先复验关联控件与相邻状态，共用样式改动复查使用它的页面，交付前再做最终验证。参考 [Impeccable 的过度执行反馈](https://github.com/pbakaus/impeccable/issues/985)与 [gstack 的对照复盘](https://github.com/garrytan/gstack#what-we-know-about-this-version)，避免为了完成清单重复生成设计稿、运行相同扫描。

`visual_plan.validate(value, modern=True)`（样片格式 4.1）与 `check` 核对结构、记录完整性和截图引用顺序。V4 网页验收还按窗口检查代表图尺寸，在页面组和弹窗组内分别核对实际像素。改名或更换 PNG 元数据不能把同一张图算给两个页面或两个弹窗。页面、弹窗与状态可共同引用一幕。手册与原生截图另做全章核验。轻微像素差不会自动判重，仍须看清变化是否只来自时钟、光标或动画。审美、覆盖面、引用来源和评审独立性均须另外确认。
