# V5 设计记录

[返回使用说明](../README.md)　·　[入口指令](../skills/software-copyright-batch/SKILL.md)　·　[本地方法索引](../skills/software-copyright-batch/references/methods.md)　·　[升级前的 V4.1](https://github.com/wyyqff/software-copyright-batch/tree/backup/v4.1-before-v5)

这次改版从一个问题开始。**如果同一份数据能支持两个完全相反的决定，软件能不能告诉人，究竟哪个条件起了作用？** 选题时拿它挑战卖点，设计时把这个条件放回主界面，做完再沿相同的工作路径核对。下面两组例子均为 Skill 的虚构教学材料。

## 先看这次要做什么

![中文导览按委托和平台切换步骤，右侧链接两份交互示例](guide-v5.png)

原来要先读一份长流程，才能从一堆命令里找出现在该做的事。借鉴 [Diátaxis](https://diataxis.fr/) 把体验、任务操作和字段说明分开，按 [Agent Skills 的分层阅读](https://agentskills.io/skill-creation/best-practices)只把当前委托带进上下文。

- **想看怎么用**，`preview $out --tour` 生成离线导览。选目标、选平台、展开看完成条件。命令与参考折叠在里面。可以收藏当前委托的本地网址，例如在导览路径后加 `#assess` 或 `#product/windows`。
- **还没开工**，`guide` 用同一份[路线定义](../skills/software-copyright-batch/scripts/route.py)列出范围、操作和结束点。`guide new --product-only` 保留产品开发和实测，跳过申请与打印。
- **已经做了一部分**，`next` 只读本轮指定的记录，给出当前一步、原因和对应的参考页。先处理实际缺口，保留手改件。完成核包和转交到接收位置是两件事。

## 选题先算真正要换掉的工作

从 [gstack 的提问](https://github.com/garrytan/gstack/blob/main/office-hours/SKILL.md.tmpl)和 [PM Skills 的假设排序](https://github.com/phuryn/pm-skills/blob/main/pm-product-discovery/skills/prioritize-assumptions/SKILL.md)各取一步。查清用户上次是怎样绕过去的，再找最可能让方案失去优势的条件。[Buffer 复盘关闭 Reply](https://buffer.com/resources/sunsetting-reply/)时区分了企业和小团队的需求。沿同一行业再找一个不会换工具的人，能更快看出需求成立的边界。

以展陈改稿为例。团队已经有表格算总价。要解决的是交接时遗漏了图纸上标出的门洞。先试在现用表格上加净长公式、沿用原图标注和共同复核。它们足够时，就放弃“另做一个费用面板”。确认仍有跨版本复核困难，才继续。

| 一次前提变化 | 旧办法 | 先设置 8 步的新办法 | 决定 |
| --- | --- | --- | --- |
| 2 笔，每笔从 6 步变为 4 步 | 12 | 16 | 多 4 步。要省步骤，先把准备压到 3 步以内 |
| 4 笔 | 24 | 24 | 持平 |
| 5 笔 | 30 | 28 | 净省 2 步，继续看错误和交接 |
| 5 笔，每笔还需补一次复核 | 30 | 33 | 优势消失。维持这个条件，第 9 笔才开始省步骤 |

手段来自[换用经历的提问](https://www.intercom.com/blog/podcasts/podcast-bob-moesta-on-jobs-to-be-done)和[完整任务原则](https://www.gov.uk/service-manual/service-standard/point-2-solve-a-whole-problem)。[选题对照](../skills/software-copyright-batch/references/research-review.md#本批要做几笔)在有复用依据时接受 `switching`，排名和成品复核共用同一口径。单笔实测和整批推算分开展示。只核到两笔就按两笔判断，不能拿想象中的订单摊销，步数也不能直接折算为工时。

## 让功能之间有因果关系

[OpenCutList 的余料问题](https://github.com/lairdubois/lairdubois-opencutlist-sketchup-extension/issues/285)已经有[对应修复](https://github.com/lairdubois/lairdubois-opencutlist-sketchup-extension/pull/287)。有价值的启发是分清本单用不上与以后都不能用。两种排法总余量同为 584 毫米，下一单要一根 420，或两根 280，推荐会反转。沿用 [Excel 反向求值](https://support.microsoft.com/en-us/excel/use-goal-seek-to-find-the-result-you-want-by-adjusting-an-input-value)的想法，还能从接单人要保证的件数倒推出每件最长能做多长。

把这个决定接到后面的人。已切一刀之后不能假设原料仍完整。实量不足时要指出哪张预留单短缺。另一张单还可用的材料也不能随手作废。借鉴[故事地图](https://github.com/deanpeters/Product-Manager-Skills/blob/main/skills/user-story-mapping/SKILL.md)找分岔，按[完整业务路径](https://github.com/mattpocock/skills/blob/main/skills/engineering/to-tickets/SKILL.md)逐段实现。每个功能都要能说明删掉之后谁得改回手工做什么。[完整算例和字段写法](../skills/software-copyright-batch/references/capabilities.md)

## 让工作对象决定页面长相

**先试信息怎样表达。** 参考 [Audacity 的轨道标记](https://manual.audacityteam.org/man/label_tracks.html)，有入点只画点，有源采样才画波形。字幕与批注沿同一时码跟随。展陈费用用增减条、修订前后文字和计价依据，避免把所有内容都做成同一张表。原始表格可以随时调回。借 [Taste Skill](https://github.com/Leonxlnx/taste-skill/blob/main/skills/taste-skill/SKILL.md) 的方法，看过同行后关掉参考，用本题内容重新组织第一屏。

**再改一个条件。** 在改稿样片点 E-04，扣除 2 米门洞，墙体增费从 1350 元变成 450 元。T-21 运输费仍然是 680 元，却成了增费最多的一项。保留 E-04 的选择，方便核对“怎么变的”。按 [Bret Victor 的交互解释](https://worrydream.com/ExplorableExplanations/)把假设变成开关，根据 [ONS 可比较尺度](https://service-manual.ons.gov.uk/data-visualisation/chart-types/small-multiple-charts)让两次金额共用零点和量程。该机制也能用于自己的[脱敏布局](../skills/software-copyright-batch/references/visual-plan.md#用一个变化检验布局)。

![切换计价条件后，同一项的修订、金额和依据一起变化，未改项的刻度保持不变](decision-v5.png)

**最后回到真实操作。** 用 [Impeccable](https://github.com/pbakaus/impeccable/blob/main/skill/reference/operate.md) 的界面状态和 [Emil 的动效取舍](https://github.com/emilkowalski/skills/blob/main/skills/emil-design-eng/SKILL.md)判断什么需要反馈，什么应立即完成。参考 [Linear 的跨页改版](https://linear.app/now/how-we-redesigned-the-linear-ui)，从最难的一次操作延伸到编辑、复核、结果和返回，检查位置、键盘与错误恢复。样片能比结构，成品必须实机使用。

两三张等条件的实图可以并排比较。尺寸相同再用分界线检查基线、对齐、图标和断行。参考 [img-comparison-slider](https://github.com/sneas/img-comparison-slider) 和 [WAI 滑块交互](https://www.w3.org/WAI/ARIA/apg/patterns/slider/)，支持拖动、键盘、单看一侧。禁用脚本仍能并排查看。图中两侧来自同一份教学数据。

![左边为原始表格，右边为校对视图，用同尺寸的两张截图滑动比较](compare-v5.png)

## 把设计带到接下来的页面

`art` 采用 [Google Labs DESIGN.md](https://github.com/google-labs-code/design.md) 的 alpha 格式，把选中的区域、交互约束、窄窗取舍和样式一起写下来。参考 [Adobe Spectrum](https://spectrum.adobe.com/page/design-tokens/) 把颜色按用途命名。无明确数值就保留原有设计说明，不凭行业名猜配色。

[按内容决定换位](../skills/software-copyright-batch/references/art.md#按内容决定何时换布局)来自 [web.dev 的响应式设计建议](https://web.dev/articles/responsive-web-design-basics)。按区域实测最小宽度和跨度推算两种排法。在示例的等宽列中，常规需要 1236，窄窗需要 735。网页可生成容器查询与位置规则。WinUI 可从资源字典读数，按容器实际宽度设置行列。字体、字号或工作对象变化时要重新量取。

## 复用与来源

| 取用范围 | 来源、实现与边界 |
| --- | --- |
| 界面经验 | `methods` 可按阶段与平台定位方法。中文问题查询使用 [UI UX Pro Max 固定版本](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/c5bf3c9af7498dd38ffc0cf74b3c244208d42ea6/src/ui-ux-pro-max/data/ux-guidelines.csv)的部分原字段，附本地中文词组和操作示例。[来源与检索范围](../skills/software-copyright-batch/references/methods.md) · [MIT 许可](../skills/software-copyright-batch/assets/ux/LICENSE.txt) |
| 离线图标 | [Lucide Static](https://github.com/lucide-icons/lucide) 1.98.0 的图标子集。页面不请求外部资源，随页保留[许可和署名](../skills/software-copyright-batch/assets/lucide-LICENSE.txt) |
| 登记内稿 | [Fokkyp 原方法](https://github.com/Fokkyp/SoftwareCopyright-Skill)用于同版程序、业务理解和截图编排。保留[原版独立调用与确认范围](../skills/software-copyright-batch/references/materials-bridge.md)。社区[个案](https://github.com/Fokkyp/SoftwareCopyright-Skill/issues/47)只作核查线索，具体按[版权保护中心填表说明](https://www.ccopyright.com.cn/index.php?optionid=1081)和当次声明[逐项判断](../skills/software-copyright-batch/references/registration.md) |

## 回退

[升级前的远端分支](https://github.com/wyyqff/software-copyright-batch/tree/backup/v4.1-before-v5)指向 [cab274f](https://github.com/wyyqff/software-copyright-batch/commit/cab274f270a1cde8be0e50f357c3f9aabda682ab)。要单独取回这一版，可在新目录运行下列命令。

```powershell
git clone --single-branch --branch backup/v4.1-before-v5 https://github.com/wyyqff/software-copyright-batch.git software-copyright-batch-v41
```

停止正在写入的批次后，将现用安装完整备份到技能目录之外，再把旧版 `skills/software-copyright-batch` 作为完整目录安装。不要混合两版脚本和资源。用新会话打开旧版。旧工作区保留原件。在 V5 下新增的切换成本、条件样片和交接记录，使用对应版本的副本核对。远端若需回退，可在独立分支上回退相应提交再合并，保留主线历史。
