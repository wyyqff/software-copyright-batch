# V7.0　先排除已经有人做好的工具

V6.1 可以把一笔业务从选题追到截图，但一个做起来顺手、演示起来漂亮的题目仍可能根本不值得做。新版先判断有没有必要开发，再比较怎么开发。功能和界面继续用同一份任务验证。

[使用入口](../skills/software-copyright-batch/SKILL.md) · [选题记录](../skills/software-copyright-batch/references/demand.md) · [功能完整性](../skills/software-copyright-batch/references/utility-depth.md) · [Windows 窗口](../skills/software-copyright-batch/references/windows-utility.md)

## 一个会改变决定的反例

假设有人想做舞台灯具改模式后的地址冲突检查。它有真实规则、专业术语和直观的界面表现。只看演示价值，容易把它排在前面。

- [Kynetic Media 的 DMX Address Planner](https://www.kyneticmedia.com/tools/dmx-planner/)已能输入现有地址与占用范围、查重叠、预看模式变化、给出修正分配。按“改模式后找出冲突并调整地址”这个核心任务，查到这里已经足以放弃。
- 即使把题目换成“专业人员核对配接”，还要看 [Vectorworks 的配接说明](https://app-help.vectorworks.net/2026/eng/VW2026_Guide/LightingDesign2/DMX%20patching.htm)等成熟产品。不能自己假设接收人没有原表、不能用控制台、只能收一种文件，使原本可行的做法变成无法完成。

这个判断限于上述任务。没有当地从业者的直接反馈，无法推断一个行业的人数或购买意愿。也不要从反例衍生出一批只改输入格式的新题目。

## 哪些资料能回答哪类问题

[国家版权局 2025 年统计](https://www.ncac.gov.cn/xxfb/tzgg/202603/t20260317_962958.html)列出计算机软件著作权登记 3,182,829 件。[清华大学的公开成果](https://www.sss.tsinghua.edu.cn/info/1471/8659.htm)中有宏观经济效率、全劳动生产率等专项测算工具。[武昌首义学院的成果清单](https://kjc.wsyu.edu.cn/1294/list.htm)中有工作流效率工具。它们可用于找行业用语、任务对象和重题线索。登记总数没有给出特定工具的日常使用量、申请通过率或必需的功能数量。

对新方向，由助手先找现有解法，再找已经发生的真实损失。下面是调研时采用的方法。星数是本次 GitHub 页面近似值，供定位资料。

| 借鉴对象 | 具体改变 |
| --- | --- |
| [gstack](https://github.com/garrytan/gstack) 约 14.7 万星 · [Office Hours](https://github.com/garrytan/gstack/blob/main/office-hours/SKILL.md.tmpl) | 从“会有人喜欢吗”追到上一次怎么补救、下一次何时发生、谁还要配合。找不到第二个独立经历先继续查 |
| [PM Skills](https://github.com/phuryn/pm-skills) 约 2.9 万星 · [发现流程](https://github.com/phuryn/pm-skills/blob/main/pm-product-discovery/commands/discover.md) | 最先查一旦出错就会推翻立项的前提。拿不到必要输入、接收方不会使用、现版本已修好，分别处理 |
| [PowerToys](https://github.com/microsoft/PowerToys) 约 14.3 万星 · [模块验证](https://github.com/microsoft/PowerToys/blob/main/.github/skills/powertoys-verification/references/modules/power-rename.md) | 从用户实际打开的入口核对。把[撤销改名的旧诉求](https://github.com/microsoft/PowerToys/issues/12088)与[现行撤销能力](https://learn.microsoft.com/en-us/windows/powertoys/powerrename)放在同一页看 |
| [Impeccable](https://github.com/pbakaus/impeccable) 约 13.5 万星 · [操作型界面](https://github.com/pbakaus/impeccable/blob/main/skill/reference/operate.md) | 按主要操作安排空间。把最高对比留给决定性差异，宽窗和贴靠后都要看到当前对象与下一步 |
| [Juttu 复盘](https://www.nikonoll.com/p/post-mortem-lessons-from-a-15-year) · [ShareX 真实故障](https://github.com/ShareX/ShareX/issues/8483) | 即便少数客户常用，也要核查配置与协作成本。剪贴板有内容不能证明目标目录已写入，验收要到实际接收端 |

## 一条线索如何变成决定

`scout` 先读一条记录或一组候选，不需要评分、建项目或下载开源软件。以下方法由助手按需要取用。公开网页由助手检索、核对版本和后续回复。离线脚本只核记录的一致性、时效与对应关系。

```powershell
$flow = 'skills/software-copyright-batch/scripts/flow.py'
python -B $flow methods discover --case 求助
python -B $flow methods discover --case 同题
python -B $flow methods discover --case 旧故障
python -B $flow methods build --case 预览
python -B $flow methods design --platform windows --case 窄窗
```

1. **淘汰。** 一条已核实的现成解法足够否决整项。收费、速度、外观、包装或多加功能不抵消。同一任务或同一损失的其他叫法不能递补。助手还须人工归并同义表达，脚本只能识别部分重复。
2. **待查。** 近一年至少两位独立当事人，原帖、事件、手工办法和损失能互相印证。内置、主流、开源或小工具三类都要查。缺证据、受限页、发布状态不明时继续查。以上期限和数量为本 Skill 自定的产品筛选标准。
3. **可对照。** `shortlist --explain` 只让合格方向排队。只剩一个也能继续。全被淘汰时不生成新决策和规格。开放任务换一类需求再找。指定题目给出现成做法和依据，不擅自改变委托。
4. **可立项。** 同题比较沿用原始任务、可用输入和输出，手工路径绑定求助原帖，计步含首次设置。其他路径的未知成本可能抵消收益时先查清。已经有人手工办成不能写成完全受阻。`rank` 与续做时重算资格，开工后不静默换题。
5. **可交接。** 约 40 项能力围绕同一工作展开。每项有可辨认结果，八个关键环节跨流程相接。把交付物在接收端实际打开，用里面的内容完成另一项判断。修正后不能损伤未选项。使用少量可区分对错的样本。

## 桌面软件怎样避免做成一套模板

用启动时就在手里的对象决定第一屏。批处理要让例外在行内显现，定位类任务要把标记放在原件上，快速转换要让结果可直接带走。沿用设计比较和实际观察，不强制把一个动作拆成多个页面。`art --platform windows` 将本题操作名写入 `DESIGN.md`。对照真实 Windows 控件表使用 `window-fit` 定位窄窗越界、入口消失、恢复后内容变化。控件矩形不能证明文字读得全或快捷键可用。

离线导览点“选题建议”，可切换三个带原文链接的真实反例。变更前后的小图仅做说明。工作量计算只用于尚未解决的手工工作。

## 升级与回退

新计划写入 `policy: "utility-1"`，对应的版本标记、调研、决定及规格保持一致。旧计划按原标准恢复，不倒填用户证据，不视为通过了新筛查。交付工具指纹有变化，历史核验按原版本进行。保留旧工作区及回执，在独立目录取[升级前的 V6.1 分支](https://github.com/wyyqff/software-copyright-batch/tree/backup/v6.1-before-v7)，按[回退步骤](iteration-v5.md#回退)整体切换。

本轮仅迭代 Skill，使用合成记录和本地导览验证。没有制作新作品，也没有以实际用户采用率或登记结果作为验证结论。
