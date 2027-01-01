# 界面体验的 20 项可复验改进

[界面体检脚本](../skills/software-copyright-batch/scripts/ui_review.py) 为下列每一项提供独立的检测条件、页面位置、出现状态和中文修复建议。[执行说明](../skills/software-copyright-batch/references/ui-review.md) 列出适用范围和例外。助手按提示回到真实项目复核，确认问题后修复软件。检查结果只用于找出嫌疑点。

[真实 Chrome 测试](../tests/test_ui_review.py) 的 `Browser.test_individual_rules_and_restore` 按表中编号分别载入 `CASES` 样本，验证相应规则命中、报告中的节点可定位、检查后 HTML 还原。最后一列给出具体的独立触发条件，便于修改产品时复测。可在仓库根执行以下命令。

```powershell
$env:SCB_TEST_CHROME = '1'
python -m unittest discover -s tests -p test_ui_review.py -v
```

| 编号 | 容易遗漏的用户问题 | 已实现的检查和改进方向 | 独立复验样本 |
| --- | --- | --- | --- |
| U01 | 浅色辅助文字在亮屏下难辨 | 计算可判断的纯色文字与背景亮度比，按字号和字重区分阈值，改用清晰色阶 | 白底普通字 `#aaa` 触发，另测大字例外 |
| U02 | 工具栏小按钮紧挨，容易点错 | 量出不满 24 CSS 像素的目标，结合相邻目标的距离筛选，提示扩大热区或增加间距 | 两个 12 × 12 像素按钮贴在一起 |
| U03 | 放大阅读后正文必须来回横移 | 用独立的 320 像素宽窗口测整页可滚宽度，提示把二维内容的滚动限制在局部 | 固定宽度 450 像素的内容块 |
| U04 | 放大字号后关键内容消失 | 逐节点按原字号加倍，比较前后溢出状态，定位需放宽高度的容器 | 16 像素单行字置于高 26 像素的隐藏溢出区 |
| U05 | 用户调整阅读间距后文字丢失 | 独立调整字、词、行、段后间距，定位新增的隐藏内容，提示改用自适应布局 | 行高为字号一倍，16 像素文字所在区高 20 像素 |
| U06 | 用户减少动态效果后页面仍长时间运动 | 检查运行中动画的活动时长，建议暂停、简化或核实必要性 | 减少动态偏好下仍无限播放的 8 秒动画 |
| U07 | 页面主动限制缩放 | 查视口配置中的禁止缩放和过低上限，提示恢复用户控制 | `user-scalable=no` |
| U08 | 长段落挤在一起难扫读 | 按字数、是否多行和实际行距比定位密排正文，提示用真实中文复排 | 八十字窄段落行高 1.05 倍 |
| U09 | 使用标题导航时不清楚上下级 | 追踪可见标题的层级变化，建议按内容分层并单独控制字号 | 一级标题直接进入三级 |
| U10 | 图片信息缺少替代说明 | 找出未说明用途的图片，区分装饰图与需要文字解释的业务图 | 加载一张无 `alt` 和替代声明的图片 |
| U11 | 点击标签无法定位控件，或说明指错对象 | 对标签与辅助说明引用的目标逐一清点，找出不存在或不唯一的关联 | `label` 指向不存在的字段 |
| U12 | 点击页内目录没有落点 | 对文档内片段解码，核查 ID 与旧式命名锚点，提示复核路由 | 链接指向无匹配的 `#gone` |
| U13 | 输入后再也看不到字段含义 | 找出仅靠占位提示且未检测到常驻关联文字的输入框，建议保留字段和单位 | 只有占位提示的输入框 |
| U14 | 知道输入错了，找不到纠正办法 | 核查标为无效的字段是否关联非空错误说明，提示在字段旁给出修复方法 | `aria-invalid=true` 且没有提示引用 |
| U15 | 多组“是或否”选择项缺少所属问题 | 依据表单和字段名识别单选组，检查共同的组名或题干 | 两个同名选项放在未分组的标签中 |
| U16 | 数据表脱离视觉布局后无法理解行列意义 | 在多行数据表查找原生或语义表头，排除声明为排版用途的表格 | 只有两行普通单元格的表格 |
| U17 | 已隐藏区域仍接收键盘操作 | 筛出辅助读取已隐藏却仍可顺序进入的控件，排除停用和 `inert` 区域 | `aria-hidden=true` 的容器里有启用按钮 |
| U18 | 外观像按钮却无法通过键盘到达 | 检测自定义按钮是否缺少键盘入口，提示换原生控件并验证激活操作 | 无键盘入口的 `div role="button"` |
| U19 | 没有当前标签或同时选中多个标签 | 统计每个单选标签组的可见选中项，提示和面板同步更新 | 标签组没有 `aria-selected=true` 项 |
| U20 | 弹窗内找不到明显的退出办法 | 检查打开的弹窗有无可用按钮，提示补可见退出入口并验证回到原任务 | 打开的对话框只有正文 |

`test_all_rules_in_one_visit` 验证同屏多种风险能够一起报告，`test_healthy_and_exempt` 检查正常样本与例外，`test_states_and_privacy` 核查操作后才能出现的弹窗及报告隐私，`test_export_return_across_scenes` 验证真实下载可供后一个场景导入，`test_no_network` 检查外部资源被拦截。固定样本反映检测能力，不能推出某个项目全面符合标准。

本页保留当时的 20 项改进记录。V4.1 新增的 U21–U25 见[界面复核指南](../skills/software-copyright-batch/references/ui-review.md)，覆盖关键文字裁切、模态焦点、固定层遮挡、图标名称和活动项失效。新的合并样例一次覆盖 25 项。

## 参考依据与使用方式

- [WCAG 最低对比度](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)及[目标尺寸](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)用于 U01、U02 的阈值和人工例外复核。复杂背景与真实点击范围要看实机。
- [重排](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html)、[字号放大裁切失败案例 F69](https://www.w3.org/WAI/WCAG22/Techniques/failures/F69)及[文本间距](https://www.w3.org/WAI/WCAG22/Understanding/text-spacing.html)用于 U03–U05 的额外测试场景。
- [持续动画控制](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html)、[axe-core 检查项](https://github.com/dequelabs/axe-core/blob/develop/doc/rule-descriptions.md)和[USWDS 排版](https://designsystem.digital.gov/components/typography/)用于 U06–U08 的筛查设计。行距提示属于内部体验标准。
- [标题组织](https://www.w3.org/WAI/tutorials/page-structure/headings/)、[图片用途判断](https://www.w3.org/WAI/tutorials/images/decision-tree/)、[表单说明](https://www.w3.org/WAI/tutorials/forms/instructions/)、[GOV.UK 错误摘要及字段链接](https://design-system.service.gov.uk/components/error-summary/)、[单选项](https://design-system.service.gov.uk/components/radios/)和[数据表](https://www.w3.org/WAI/tutorials/tables/)用于 U09–U16 的结构和纠错复核。
- [W3C 隐藏区域失败模式](https://www.w3.org/WAI/standards-guidelines/act/rules/6cfa84/)、[按钮](https://www.w3.org/WAI/ARIA/apg/patterns/button/)、[标签页](https://www.w3.org/WAI/ARIA/apg/patterns/tabs/)及[对话框](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/)用于 U17–U20 的可操作性检查。脚本只筛选可观测的局部问题，完整交互仍需实际操作。
