# 从行业工作区到实机审美复核

新产品由助手完成以下步骤。只修一个既有控件时，沿用现有设计，验证该控件及相邻状态。不要让用户填表，也不为对比额外开发三套软件。界面记录保留在工作区。

准备设计或改版时，按[界面实战](ui-playbook.md)把成熟产品的操作关系落实为三种不同布局，再用同一批小样本查全局一致性、局部可读性和操作反馈。

## 先看同行如何完成同一件事

1. 用选题时的任务和一小份虚构数据，找两个成熟产品的真实操作界面。优先查厂商帮助、公开演示和可验证的高赞开源实现。读对应的使用问题或失败案例，截取操作线索，分清实测和仅从图文看到的现象。把原文 HTTPS 链接、能借用的交互及需调整之处写入 `spec.json → visual.peers` 的 `url`、`note`。核实许可，只借方法时不搬运截图、图标、文案或代码。
2. 看用户工作时持续盯着什么、手在哪里、哪种误读最贵。画布工具优先让对象始终可见，连续录入优先让光标和字段稳定，核对工具优先并排显示差异与依据。先做最常用且最难排好的页面，再推导设置、详情、结果和次级入口。借鉴 [UI UX Pro Max 的行业与平台判断](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/main/src/ui-ux-pro-max/templates/base/skill-content.md)和 [frontend-design 的主题与内容选择](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md)。
3. 对同一任务用三种结构安排主区、上下文、输入和结果。每种都用相同样本走一遍，看关键对象能否同时看见，是否反复切页、丢选择、遮住结果。淘汰会误读或无法操作的版本，再比较首屏重心、阅读节奏、窄窗保留内容和高频动作距离。

`visual.options` 的每项写 `grid` 和 `tradeoff`。线框用空格分列，`/` 分行，等列数，同名区域连续成矩形。核心区域命名为“主区”。举例仅演示格式，按当次任务自行设计。

```json
[
  {"grid":"原文 主区 批注","tradeoff":"同屏对照方便，窄屏长句折行多"},
  {"grid":"主区 / 音轨","tradeoff":"保留整条时间轴，定位批注多一步"},
  {"grid":"主区 批注 / 音轨 音轨","tradeoff":"整轨与批注同屏，正文可见行数少"}
]
```

`choice` 填 1 至 3，`reason` 说明哪项权衡决定胜负。线框检查会合并重复行列、折叠镜像、忽略区域改名。它看不出换标签后业务是否雷同。遮住品牌、撤去装饰再看，若能原样套进上个项目，回到行业对象重排。

## 先看布局，再看原有判断

```powershell
python -B scripts/flow.py visual $W --id alpha --layout
# 网页 probe 完成后
python -B scripts/flow.py visual $W --id alpha
# 原生项目完成实机采集并填写项目清单后
python -B scripts/flow.py visual $W --id alpha --platform
```

首条命令从已核规格生成三种可对比的区域线框。先试同一用户任务，再展开初选理由。后两条按实际平台择一。网页用当前场景的两组图按顺序并排显示，桌面只使用实际采集的章节图。点击图片看原图。按 [Storybook 的逐状态对照](https://storybook.js.org/docs/writing-tests/visual-testing)和[可用性观察](https://www.gov.uk/service-manual/user-research/using-moderated-usability-testing)逐处记录错误判断与改进。用[相同渲染条件](https://playwright.dev/docs/test-snapshots)核实视觉变化，避免把字体环境差异算成产品退步。

报告在本地引用既有截图，不写入评分、选择器或预期结果，不启动产品，也不复制到交付 ZIP。图片与截图中的文字仍可能包含敏感资料。证据更新后重新生成，不使用旧链接证明当前状态。线框只说明区域关系，不能取代界面成品评审。

先用“标准总览”和“窄窗总览”查各页重心、留白、对齐与尺寸突变，再用“逐场对照”检查同一现场在两个窗口的差异。原生报告用“全部总览”和“逐场查看”。这些选项共用同一批图，Tab 进入后可用方向键切换。旧浏览器不支持切换时仍能逐场查看。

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

`visual_plan.validate` 与 `check` 核对结构、记录完整性和截图引用顺序。V4 网页验收还按窗口检查代表图尺寸，在页面组和弹窗组内分别核对实际像素。改名或更换 PNG 元数据不能把同一张图算给两个页面或两个弹窗。页面、弹窗与状态可共同引用一幕。手册与原生截图另做全章核验。轻微像素差不会自动判重，仍须看清变化是否只来自时钟、光标或动画。审美、覆盖面、引用来源和评审独立性均须另外确认。
