# 把已定的视觉方向带到下一页

在主流程实图上确认过颜色、文字和间距后，可从技能目录运行下列命令。`$W` 是批次根目录，`alpha` 换为实际计划 ID。独立调用时用 `python -B scripts/art.py` 代替 `python -B scripts/flow.py art`。

```powershell
python -B scripts/flow.py art $W --id alpha
python -B scripts/flow.py art $W --id alpha --platform windows
```

脚本用 `flow.plan_spec` 核对立项和首条同题任务，按[Google Labs DESIGN.md](https://github.com/google-labs-code/design.md) 的 alpha 格式输出。参考 [Ant Design 的实例](https://raw.githubusercontent.com/ant-design/ant-design/master/DESIGN.md)，把可直接用的数值放在 YAML 开头，把主工作区、窄窗取舍、页面重点、弹窗与操作反馈写在正文。从 V8 起，新计划需写明 `visual.identity` 和 `visual.interaction`。早期计划缺少视觉标识时仍可整理既有方向，按需补字段。

提供 `visual.specimen.views` 后，正文会按选定布局中的实际区域提取组件规则。例如时码与批注要用同一标尺，并排原文只标出分歧。窄窗收起了哪些区域，会列出相应的返回要求。若有[两组条件](visual-plan.md#用一个变化检验布局)，加入切换时保留选区、刻度和顺序的要求。这些约束来自布局与类型，正文不需要带入原始数据行。

## 在排位置之前先比操作

试两种**处理同一对象的方式**，再比较宽窄布局。下列命令只打印试排办法和取舍问题，不读取项目，也不需要窗口。选择最影响结果的一行即可。

```powershell
python -B scripts/flow.py art --study compare
python -B scripts/flow.py art --study compare --json
```

加 `--json` 会给出试排问题、两种操作方式、[检索主题](design-library.md)和空白 `visual_patch`。按实际结果补齐后，仅将其中的 `identity` 和 `interaction` 合入 `visual`。不要把整个返回值写进计划。现有手改优先，不预选赢家、配色或字号。

| `--study` 参数 | 第一个办法 | 第二个办法 | 看什么 |
| --- | --- | --- | --- |
| `direct` | `live` 随输入更新 | `proof` 先校样再生成 | 换输入后是否误取旧结果 |
| `queue` | `inline` 逐行就地改 | `exceptions` 逐项处理例外 | 能否只重试失败项 |
| `compare` | `paired` 双列同步 | `delta` 原位置逐处审阅 | 总量相同能否定位局部变化 |
| `canvas` | `handles` 原件上的控制柄 | `inspector` 独立数值检查器 | 边缘目标是否被标注盖住 |
| `timeline` | `range` 区间选取 | `cue` 按事件跳转 | 能否只改一个时间边界 |
| `form` | `sections` 分组连续录入 | `guided` 条件分步 | 条件改变时能否留住其他输入 |

在同一份脱敏材料中找一个容易犯的错。把两个办法各走到这个错误和恢复处，观察哪些依据不能同时看清，哪一步会误改相邻项。先用草图或程序视图即可，记录观察方法，不虚构试用结论。两种都不好就调整方案。`winner` 选择操作方式，`visual.choice` 另选区域布局，不能通过换色或镜像代替这两次判断。

新作在 `visual` 增加下列 `interaction` 对象，配合下一节的 `identity`。例中任务是核对两份修订内容。仅示范字段，不使用任何真实名称、编号或文件路径。

```json
{
  "shape": "compare",
  "trials": {
    "paired": "在双列草图中两行的增减方向同时可见，窄窗改为逐对上下排列。",
    "delta": "在差异草图中只看一处，核实相反方向的改动还要再展开一行。"
  },
  "winner": "paired",
  "commands": [
    {"label": "采用所选修订", "effect": "apply-selection", "role": "primary"},
    {"label": "撤销修订", "effect": "restore", "role": "undo"},
    {"label": "查看依据", "effect": "inspect", "role": "secondary"},
    {"label": "另存副本", "effect": "save-copy", "role": "more"},
    {"label": "清空草稿", "effect": "discard", "role": "danger"}
  ],
  "messages": {
    "blocked": "请先选择需要修订的行",
    "busy": "正在写入所选修订",
    "failed": "目标文件被占用，草稿已保留。关闭文件后重试",
    "done": "修订已写入副本，原件保持不变"
  }
}
```

```powershell
python -B scripts/flow.py art $W --id alpha --platform windows --require-actions
```

- `--require-actions` 在规范缺少上述任一对象时停止导出。旧稿不加这个参数仍可单独整理。`trials` 只留在本机计划。`DESIGN.md` 交接选中的做法、窄窗和恢复要求。程序核对字段与冲突，实际判断要看同一笔材料的两次试排。
- `commands` 描述**当前任务的一个操作区**。按 [Ant Design 按钮层级](https://ant.design/docs/spec/buttons-cn/)只强调一个下一步。两种方案同等合理时先让人选内容，再用主按钮应用选择，不提前暗示哪边正确。`label` 不超过 32 字。`effect` 用小写英文字母开头的短标识，可含数字和连字符。标识相同表示范围、结果和可撤销性都相同。导出优先保留主操作，其次是常规可见命令，再到菜单，同层保留首项。不能把“仅当前行”和“全部行”标成同一结果。
- `primary` 与 `undo` 在窄窗保留，`secondary` 按常规顺序移入更多，`more` 默认折叠，`danger` 在菜单最后单独分隔。不支持撤销时不虚构入口，交代退出、备份或保护办法。窄窗实际宽度由文字、焦点边界和可用区域决定。参照 [Windows 命令栏](https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/command-bar)核查低频命令能否被找回。
- `messages` 是计划使用的四条短文案，每条最多 100 字。说明阻塞原因、正在作用的对象、失败后保留的内容和恢复办法、实际完成结果。请勿录入业务样本。`Commands.html` 是无需联网的命令样式对照，可切换四种状态和可操作状态、展开更多菜单。它不执行命令，也不作为手册或验收图。默认用代码检查静态试排，不打开用户窗口。
- CSS 交接 `.scb-actions`、`.scb-command`、`.scb-command-primary` 和 `.scb-command-danger`。WinUI 交接 `ScbCommandPrimary`、`ScbCommandSecondary`、`ScbAction1` 起的命令文字与 `ScbCommandBlocked/Busy/Failed/Done`。WPF 使用 `art --platform wpf` 生成同名资源并保留原生按钮模板。事件、可用条件、溢出逻辑和读屏提示由产品接入，不能仅凭样式推断写入成功。

## 选定数值后再导出

以下是虚构的浅色练习。只把对象放入 `spec.json` 的 `visual.identity`，用本项目实选值替换。没有默认行业配色。不要整段覆盖 `visual`。

```json
{
  "surface": "#FFFFFF",
  "on_surface": "#202438",
  "primary": "#2946AD",
  "on_primary": "#FFFFFF",
  "error": "#A42533",
  "focus": "#805100",
  "font": "Microsoft YaHei UI",
  "size": 16,
  "line": 24,
  "gap": 8,
  "radius": 0
}
```

- 颜色用不透明六位十六进制。按 [WCAG 普通文本](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)核对正文与工作面、错误文字与工作面、主操作文字与底色，三组至少 4.5∶1。按[非文字对比](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)核对焦点外框与相邻工作面，至少 3∶1。按[相对亮度](https://www.w3.org/WAI/WCAG22/Techniques/general/G18.html)原值判断，显示时才舍入。焦点框若紧贴其他颜色，须另看实际背景、选中态和控件边界。
- `font` 填单个本机字体名，限 100 个字符内的文字、数字、空格、短横线和下划线。`size / line / gap / radius` 为字号、行高、组内间距和控件圆角半径，均用 0 至 4096 的整数。字号大于零，行高不小于字号。字号与间距仍须用目标设备的中文长句和缩放验证。

## 让同一套字阶在不同任务里各有侧重

先在主工作区选一行正文、一项需要读准的数字和一次容易漏看的警告。参照 [Impeccable 的操作界面建议](https://github.com/pbakaus/impeccable/blob/main/skill/reference/operate.md)让高频阅读的字号接近，给真正影响判断的量留出层次。按 [UI UX Pro Max 的全局规范和页面差异做法](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill#readme)，先定义共用角色，再仅为用途不同的页面覆盖必要值。

例如校对展陈费用时，工作台要让待复核的差额先被看见，交接页则要让接收方看清项目名称和依据。可在已有 `visual.identity` 的 `visual` 内加以下可选的 `roles` 对象。例中 `visual.pages` 依次列出“核价工作台”“导出核验”。只需要强调一项时，保留对应的 `type` 或 `states` 即可。

```json
{
  "type": {
    "title": {"size": 24, "line": 32, "weight": 700},
    "heading": {"size": 17, "line": 24, "weight": 600},
    "metric": {"size": 26, "line": 34, "weight": 600},
    "caption": {"size": 14, "line": 21, "weight": 400}
  },
  "states": {
    "warning": {"ink": "#804408", "fill": "#FFF3DB", "label": "需要核对"},
    "success": {"ink": "#145A47", "fill": "#E7F7F0", "label": "已完成"}
  },
  "pages": {
    "导出核验": {
      "type": {"metric": {"size": 20, "line": 28}},
      "states": {"warning": {"label": "复核明细", "fill": "#FFF9E9"}}
    }
  }
}
```

- 共用字阶可设 `title` 页面标题、`heading` 分组标题、`metric` 关键数值、`caption` 辅助说明。均沿用 `identity.font`。字号和行高用正整数，行高不小于字号，字重选 400、500、600 或 700。关键数值启用等宽数字，字体支持情况须在目标设备确认。
- 状态可设 `selected / warning / success / error / info`。每项给出 `ink` 文字色、`fill` 底色和不超过 36 字的短标签。每对纯色按未舍入的 4.5∶1 校验。依据 [WCAG 用色原则](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html)，状态同时用标记和文字表达。标签写当前实际状态，具体对象、待改值和改正办法紧随其后。
- `pages` 只引用已列出的页面和已定义的角色。局部修改与共用值合并后再检查。例如只把字放大到超过继承的行高，导出会要求一起修正行高。未改动的角色沿用共用定义。页面序号按 `visual.pages` 的顺序生成，页面增删或重排后请按新版 `DESIGN.md` 核对接入点。

**网页。** 引入 `tokens.css`。像下例一样在页面根容器放 `.scb-page-2`，字号和配色由子项继承。状态标记来自样式，实际文字写入正文。动态更新时让辅助技术也能读到新文字。

```html
<section class="scb-page-2">
  <h2 class="scb-heading">本次增费</h2>
  <p class="scb-metric">450.00 元</p>
  <p class="scb-warning" role="status">复核明细　门洞宽度已扣除，请确认墙面长度。</p>
</section>
```

**Windows。** 合并 `Tokens.xaml` 后，`TextBlock` 引用对应样式。选中页面明确引用该页的覆盖项，其余项使用共用资源。状态由 `Label`、`Ink`、`Fill` 一起使用。参考 [WinUI 资源字典](https://learn.microsoft.com/en-us/windows/apps/develop/platform/xaml/xaml-resource-dictionary)和[行高策略](https://learn.microsoft.com/en-us/windows/windows-app-sdk/api/winrt/microsoft.ui.xaml.linestackingstrategy)。

```xml
<StackPanel>
  <TextBlock Style="{StaticResource ScbHeading}" Text="本次增费"/>
  <TextBlock Style="{StaticResource ScbPage2Metric}" Text="450.00 元"/>
  <Border Background="{StaticResource ScbPage2WarningFill}">
    <TextBlock Foreground="{StaticResource ScbPage2WarningInk}"
               Text="{StaticResource ScbPage2WarningLabel}"/>
  </Border>
</StackPanel>
```

**实物对照。** 非盲选评审页展示共用角色和每页差异，示范数字仅用于检查负号、小数点和等宽数字。把相同的真实任务放进主页面与最弱的一页，各看一次长标题、最大数值、错误和恢复。弹窗、菜单和通知可能渲染到容器之外，检查是否丢失局部主题或被遮住。[Ant Design 的主题说明](https://ant.design/docs/react/customize-theme/)列出了静态消息和对话框的上下文差异。样式文件和试排图不能证明成品已使用这些值。

## 用同一笔材料试排

## 在项目内容上试排

只在完成结构选择后，用项目自己的长文、临界数字和主操作来调色与排字。调样式时来回查看同一处，检查原件、变动和下一步是否仍然按正确顺序被读到。字号、间距一变就丢了单位或影响范围，先换行列关系。页面自有的角色和状态样式仍需在实际程序里核对。

```powershell
# 有可用的项目计划
python -B scripts/flow.py visual $W --id $id --layout --tune
# 只有一份脱敏布局，或者先体验虚构样片
python -B scripts/flow.py preview $out --input $layout --tune
python -B scripts/flow.py preview $out --sample changes --tune
# 将导出的样式单独转成 WPF 基础资源，打印到标准输出
python -B scripts/flow.py art --identity $style --platform wpf
```

打开右下角“调样式”。调整六色与字号、行高、间距、圆角。按 Escape 收起，或“恢复原值”。出现对比不足或行高小于字号时，修正后才可导出。下载的 `界面样式.json` 只含 `identity`。脚本不读浏览器下载目录，请使用本次隔离工作区内保存的文件。

`art --identity` 可选 `web`、`service`、`windows` 或 `wpf`，只生成基础变量或资源。若采纳，只把 `identity` 中确认过的字段更新到获准编辑的 `visual.identity`。保留原有布局、文字角色、状态、命令和手改件。再运行项目级 `art … --require-actions` 生成完整设计说明、样式和命令试排。导出的 WinUI 3 与 WPF 文件不可混用。WPF 使用 CLR 数值与字符串，`ScbRadius` 供 [Border](https://learn.microsoft.com/en-us/dotnet/api/system.windows.controls.border.cornerradius) 使用。保留 [Button 原有模板](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/controls/button-styles-and-templates)和系统响应。

在有 `identity` 和已完成取舍的 `visual --layout` 评审页，切换右上角“项目样式”。先看主操作底色是否压过了待核内容，再看长句、金额、负号和编号的断行。下方用色与排版区始终列出原始规格，包括本项目的六色、实际指定的数值和四组对比度。盲评不带这组样式或结论。

按 [Spectrum 的语义用色](https://spectrum.adobe.com/page/design-tokens/)把色值分配给用途，按 [Ant Design 的局部主题](https://ant.design/docs/react/customize-theme/)把试排限制在样片内。浏览器若没有指定字体会回退。要验证真正的主题切换，尤其要打开弹窗、菜单与通知，有些组件另起渲染根节点。试排只说明这些值放进评审组件时的效果。

## 按内容决定何时换布局

宽表挤掉操作栏，或侧栏打开后整列金额断行时，先在真实组件上试最难排的一笔。逐区量出仍能完成操作的最小外宽，包含该区的边框和内边距。要看最长编号、双行中文、焦点框、错误提示、金额和单位。结合 [web.dev 的内容断点](https://web.dev/articles/responsive-web-design-basics)与 [Windows 响应式设计](https://learn.microsoft.com/en-us/windows/apps/design/layout/responsive-design)，用主工作区的可用宽度判断。固定导航、外层内边距、滚动条和工具栏占用都要扣掉。

仅当选定的两种布局使用等宽列，且各区有量取依据时，才在 `visual` 增加可选的 `fit`。下面是[虚构改稿样片](../assets/changes.json)的演算值，仅供讲解。

```json
{
  "gap": 12,
  "minimum": {"主区": 486, "差额": 208, "依据": 300}
}
```

`gap` 只指区域间隔。`minimum` 按两种布局的区域名填写正整数，取相同字体、缩放和单位。某区跨两列时，所需列宽等于该区最小宽度扣掉一条间隔再除以二，向上取整。所有区域共享其中最大的列宽。

- 常规布局 `差额 主区 主区 依据` 由最右侧的 300 决定，需要 4 × 300 + 3 × 12 = **1236**。
- 窄窗 `差额 主区 主区 / 依据 依据 依据` 让依据独占底行，由主区决定列宽，(486 − 12) ÷ 2 = 237，需要 3 × 237 + 2 × 12 = **735**。
- 只剩 900 时，保留前两项并排，依据下移。再窄到 734 时改为逐区阅读。若窄窗同样宽或更挤，导出会说明原因并跳过无效分支。先考虑让限制宽度的区域换位置。

`DESIGN.md` 给出具体区域和换位依据。搭配 `identity` 时，网页 `tokens.css` 还会生成[容器查询](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_containment/Container_queries)和[网格位置](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/grid-area)。外层用 `.scb-host`，其内容区用 `.scb-areas`，把每个直接子项绑定到导出的 `.scb-zone-1` 等编号。并排方案中没有的区域会接到后续整行。切换位置不应打乱[朗读和键盘顺序](https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Grid_layout/Accessibility)。

Windows 的 `Tokens.xaml` 提供 `ScbRegionGap`、`ScbWideFrom` 和适用时的 `ScbCompactFrom`。根据[容器实际宽度变化](https://learn.microsoft.com/en-us/windows/windows-app-sdk/api/winrt/microsoft.ui.xaml.frameworkelement.sizechanged)选择布局，依说明中的行列索引与跨度设置 [Grid](https://learn.microsoft.com/en-us/windows/windows-app-sdk/api/winrt/microsoft.ui.xaml.controls.grid)。资源字典不含事件处理程序。

这里推算的是当前内容的水平空间。容器改变时可据此切换。换字体或语言、放大文字、列数改变后要重测。窄到单列也放不下时，改进换行和操作入口，宽表只在自身范围滚动。评审页仍按原有两档比较结构，实际断点须看真实窗口。

## 在目标平台复用

新计划补齐 [coverage](utility-depth.md) 后，Windows 版 `DESIGN.md` 会把本项目的首屏、就地纠正、撤回与接收复用写成具体的交互说明。只提能力名称，不摘录业务样本和实测值。用[贴靠复核](windows-utility.md)确认实现。

文件位于 `plans/<id>/art/<平台>-<内容摘要>/`。相同内容共用原目录，值变更后另存一版。脚本遇到链接、文件被改或缺失时保留原件并报错。不要直接把导出目录当作产品目录。

**网页与服务。** 默认 `web`，`--platform service` 同样提供 `tokens.css`，供有网页界面的服务使用。按 [CSS 自定义属性](https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Cascading_variables/Using_custom_properties)引入后，在目标组件引用。键名前加 `--scb-`，下划线改成短横线，尺寸使用 CSS 像素。

```css
.transcript {
  background: var(--scb-surface);
  color: var(--scb-on-surface);
  font: var(--scb-size)/var(--scb-line) var(--scb-font), sans-serif;
}
```

**Windows。** `--platform windows` 提供 WinUI 的 `Tokens.xaml`。按[资源字典](https://learn.microsoft.com/en-us/windows/apps/develop/platform/xaml/xaml-resource-dictionary)并入获准修改的项目后使用 `Foreground="{StaticResource ScbOnSurface}"`。其余字段同样加 `Scb` 前缀并将各词首字母大写。颜色为画刷，字体为 FontFamily，圆角为 CornerRadius，字号、行高和间距为 Double，尺寸按有效像素使用。

导出仅写入当前计划，不会改软件、下载字体、导入同行素材或替代[实机验收](design-review.md)。不导出样本行、研究链接和未选方案。正文仍可能含业务术语，按内部资料保管。实际接入后用同一对象对照主页面和最弱的一页，检查字体回退、焦点、错误与恢复。
