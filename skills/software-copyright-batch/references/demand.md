# 选小工具前，先找一个足以放弃它的事实

**先帮当事人用现成办法做完。** 做得成就记下办法并淘汰该题。做不成才查下一步。调研由助手操作，记录不需要用户填写。这里的数量和时限是 `utility-1` 内部选题标准，不能推断登记结果。

## 常见误判

[一位用户](https://github.com/microsoft/PowerToys/issues/3098)截屏后还要重新定位保存目录。[另一条诉求](https://github.com/microsoft/PowerToys/issues/27143)想把剪贴板图片直接粘贴成文件。只看两条标题，很容易决定做一个小程序。

继续打开 [PowerToys 现行说明](https://learn.microsoft.com/en-us/windows/powertoys/advanced-paste)，已经能把图片粘贴成 PNG 文件。[后来的故障报告](https://github.com/microsoft/PowerToys/issues/39702)把范围缩到了直接贴在桌面，报告人说打开资源管理器里的桌面目录仍能完成。**淘汰“截图粘贴成文件”。** 单个版本的故障值得向原项目反馈，不能再包装成另一个选题。

## 按这个顺序查，发现覆盖马上停

1. 先读用户最后一次遇事的经过、回复和解决链接。写出谁手里有什么，要得到什么结果。沿用原始任务的边界。撤掉“必须离线、只允许某种格式、交接人少一份文件、只能点一次”等假设，除非原帖确实说明这个约束。把不同叫法归并，给同一任务沿用同一句 `task`。
2. 先查最可能解决的一处。用任务动词、输入文件、输出结果分别查中英文名称、行业别名和报错原句。依次核 Windows 或原应用自带办法、商业主流产品的现版本、GitHub 开源项目及小工具。再查宿主插件市场、批处理、脚本、导出选项及组合操作。看实际操作说明、发行记录、已解决讨论或小样本结果。榜单和星数用于找线索。查不到或没权限核查就记待查。
3. 如果发现专做这件事的产品、主流产品已有对应入口，或者现成组合能交出目标结果，立即淘汰。收费、步骤多、界面旧、中文化、改成桌面版、再加功能，都不能撤销这个结论。获准参考历史时，把新输入交给旧规则。若只改列名即可得到相同结果，同样淘汰。无权查看的历史不打开。
4. 剩下的题才找独立印证。按 [Discovery Interview Prep](https://github.com/deanpeters/Product-Manager-Skills/blob/main/skills/discovery-interview-prep/SKILL.md)找最近反复遇到问题、已试过解决方案的人，按 [Office Hours](https://github.com/garrytan/gstack/blob/main/office-hours/SKILL.md.tmpl)追问谁还会再用、目前怎么处理、谁必须配合。至少两位不同当事人在过去一年各有真实记录。复述、转载、点赞、同一事件多端报错只算一件。往后看该版本是否修复，关闭或标为重复时追到原帖。
5. 按 [PM Skills 的发现流程](https://github.com/phuryn/pm-skills/blob/main/pm-product-discovery/commands/discover.md)先验证最可能推翻选题的一项。能否拿到原始输入，能否在原有权限内操作，结果能否直接回到原工具使用？一次配置、数据整理或培训会不会抵消后续收益？[Juttu 的复盘](https://www.nikonoll.com/p/post-mortem-lessons-from-a-15-year)里，两个客户反复使用，复制到其他团队却需要大量集成与引导。优先选一个人能反复完成、有实际后果且能小样本复算的任务。删掉无关功能后没有独立价值就放弃。

## 同数异义

同行也写了“比较”或“核对”，先看当事人拿着结果要做哪一个决定。只想找缺失编号，有编号清单就够了。若原帖明说“都在，怎么数目还不对”，用 `flow methods discover --case 同数异义` 取下面的办法。不能给只要清单的人追加新的验收条件。

用两种最小变化核对同行。基准是两行，甲的数量为 2，乙为 1。以下是 PowerShell 7.7 在合成输入上的观察。[Compare-Object](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/compare-object) 可指定比较字段，[Measure-Object](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/measure-object) 可对数量求和。

| 对照输入 | 只比编号 | 比总量 | 同时比编号和数量 |
| --- | --- | --- | --- |
| 甲 3，乙 1 | 无差异行 | 从 3 到 4 | 甲的旧行 2 和新行 3，能定位增加处 |
| 甲 1，乙 2 | 无差异行 | 都是 3 | 甲的旧行 2 和新行 1，乙的旧行 1 和新行 2，能看出两处变动相抵 |

操作为 `Compare-Object $old $new -Property 编号`，再改为 `-Property 编号,数量`。对两端分别用 `Measure-Object -Property 数量 -Sum`。若任务只要求找到变化的明细，这条现成路径已经够用，淘汰。不能拿第一次空结果证明缺口。

换回当事人的对象和输入，先从原帖固定应识别的变化及不应改变的项，再查同行最强设置、扩展或组合。把版本、实际入口、两组可观察输出、仍须手工判断的具体行放进已有的 `checks[].finding`，`url` 链接所据的原文。标明来自实测、官方样例还是文档推演。若一条真实路径已覆盖任务，立即停止，不必跑第二组。只看过功能名称、不能复原输出或无权访问的情况记 `unknown`。只有用户原本就要判断的关键事实在对照中确实缺失，才把这条办法记为 `gap` 并继续查其他工具。不得用额外格式、限定单文件、换平台或组合无关功能挽救同题。

## 记录和继续

`flow scout <文件> --json` 只读一条候选、候选数组或 `brief.json`，也可用 `-` 读标准输入。它只检查已有记录，无法替你访问网页、辨别两条发言是否独立或证明市场空白。联网核完才填结论。以下展示**可提前结束**的单条记录，日期应换成实际复查日。

```json
{
  "name": "截图粘贴成文件",
  "demand": {
    "task": "把剪贴板图片保存成当前目录里的 PNG",
    "checks": [{
      "kind": "utility",
      "name": "PowerToys Advanced Paste",
      "url": "https://learn.microsoft.com/en-us/windows/powertoys/advanced-paste",
      "checked_on": "2027-01-01",
      "result": "covered",
      "finding": "微软的操作说明列出将剪贴板图片粘贴为 PNG 文件的操作"
    }]
  }
}
```

未命中再补齐每项的 `demand`。来源用公开 HTTPS 原文，避免令牌、账号和私有地址。日期用年、月、日，按上例用短横线连接。

| 字段 | 怎样填写 |
| --- | --- |
| `task / audience` | 一个明确动作和一个实际操作者。多种解法共享同一任务表述 |
| `input / output / gap / access` | 已有输入、可直接用的结果、仍有哪笔损失、操作者如何实际取得输入并使用结果。缺任一项就停 |
| `checks[]` | 按上例记录。未命中须在近七日分别核实 `builtin` 内置、`leader` 主流、`utility` 小工具或开源。可用 `plugin` 记录插件，计入最后一类。每种办法写明具体操作及其结果。`gap` 表示试过或查到明确限制，`unknown` 表示还不能判定。获授权的旧作可另记 `history`，用匿名代号和脱敏结果，省略网址 |
| `signals[]` | 每条用 `actor` 匿名区分报告者，`url` 链到原帖，`occurred_on` 是实际发生日期。写下 `recurrence` 反复触发的场合、`workaround` 手工绕行和 `cost` 真实损失。按最新结果填 `status`，`open` 仍无解，`solved` 现有办法已解决，`unknown` 无法核实。不能用访问日代替事发日，不能编造耗时 |

**淘汰**（`covered`）随同一任务和同一问题传递，旧命中不会随时间自动变成机会。**待查**（`research`）先追一条最可能改变结论的原文。无合格项就换方向，唯一指定题保留原目标并说明阻碍。**可对照**（`eligible`）才进入[同题比较](research-review.md)。对照沿用 `task` 和 `output`，`sample` 先保留 `input` 再补小样数据。`need_url` 选一条未解原帖。`peer / url` 取该原帖的 `workaround / url`。其他手工路径按相同方式取自不同报告。只有原文明示尝试后仍办不成，才给相应信号填 `can_finish: false`。仅当全部同题原帖均明确办不成才用 `blocked` 对照，`blocker` 沿用 `cost`。计步则核算整批和首次准备成本。后续查到现成办法，回到这里改判。
