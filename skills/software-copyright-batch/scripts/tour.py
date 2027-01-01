"""Offline reader for the Skill's real task guide and the bundled specimens."""

from html import escape as e
import json
from pathlib import Path
from urllib.parse import quote

from delivery import local_folder
import route
import studio_ui as ui
from studio_ui import icon


# One realistic request per scope. Commands and completion criteria always
# come from route.describe, shared with the agent and the command-line guide.
GROUPS = (
    ("产品设计", ("new", "product", "assess", "upgrade", "visual")),
    ("材料与交接", ("materials", "audit", "handoff")),
    ("工作区", ("resume", "destination", "maintain")),
)
PROMPTS = {
    "new": (
        "layers",
        "软件与材料",
        "从行业方向到完整交付",
        "以小型展陈制作车间为方向，找出最容易返工的一项工作，做成一款{target}。先查真实求助，现成工具能做就换题。把例外、纠错、撤销和交接都做全，实测后按实际版本整理软著内部稿，最后只交一个中文压缩包。",
    ),
    "product": (
        "panels-top-left",
        "只做软件",
        "把一个问题做成能用的软件",
        "为展陈团队做一款{target}，查清改稿返工中哪些任务仍靠手工完成。跳过已有工具能做的事，保留可重置的演示区，交付能运行的版本和启动方法。这次不做登记材料。",
    ),
    "assess": (
        "compass",
        "选题建议",
        "这件事，已有工具能做吗？",
        "我想做印刷后道方面的工具。先查真实求助和最新解法，有工具能做就淘汰。找不到合格题目时说明原因，继续换任务找。先给建议，不建项目。",
    ),
    "upgrade": (
        "pen-tool",
        "改已有软件",
        "沿着真实操作改版",
        "只优化我提供的{target}。先看现有数据和快捷键，把容易选错行、改完后找不到原位置的问题解决，再统一相邻页面和弹窗。保留数据格式，不重做材料。",
    ),
    "visual": (
        "columns-2",
        "对照界面",
        "比较同一任务的不同设计",
        "比较我提供的两张脱敏截图。看哪种布局更容易找到对应的原始记录，指出具体依据和还需实测的地方。可另存本地对照页，不改原稿。",
    ),
    "materials": (
        "file-text",
        "材料初稿",
        "用同一版本整理内部核对稿",
        "只整理我提供的定稿版本。根据实际功能制作填表参考、源程序和带实机图的手册，给可编辑稿和可核页的 PDF。权属等未核实项留空，不改软件。",
    ),
    "audit": (
        "file-search",
        "核对 PDF",
        "先定位具体页码和问题",
        "只检查我提供的两份 PDF。对照登记名称、版本、程序与手册，按文件和页码列出具体问题。不要修改原件或另存副本。",
    ),
    "handoff": (
        "package-check",
        "取已完成的包",
        "只取已核实的交付件",
        "只取这个工作区里我指定项目的现成包。逐项复核，分开放到已设置的交付目录。缺材料的单独说明，不重新打包。",
    ),
    "resume": (
        "clock-arrow-up",
        "继续上次工作",
        "从中断的那一步继续",
        "继续这个工作区上次指定的项目。先只读查进度，保留人工修改，只补尚未完成或已经失效的步骤。",
    ),
    "destination": (
        "folder-open",
        "交付位置",
        "只改今后交付的位置",
        "把今后的软著成品放到 D:/软著/交付。先查原设置，改后回读，不搬旧包、不移动仓库。",
    ),
    "maintain": (
        "wrench",
        "维护 Skill",
        "改进 Skill 本身",
        "这次只升级 Skill。先从成熟项目和失败经验找改法，用隔离样例说明改进之处，不制作新软件，不碰已有作品。",
    ),
}
TITLES = {
    "screen": "先核实登记范围与待确认事实",
    "start": "明确用途和交付范围",
    "choose": "用同一笔任务比较成熟做法",
    "design": "从关键判断推导功能和布局",
    "product": "完成软件，在实际环境中使用",
    "prepare": "核对运行入口、源码与依赖",
    "draft": "按实测版本写稿",
    "platform-draft": "核对实机操作与内部稿",
    "web-draft": "采集网页状态与实测依据",
    "package": "逐款核页、解压复测与交接",
    "research": "确认返工发生在哪一步",
    "select": "对比现有解法和换用代价",
    "scan": "看入口、原有数据和操作习惯",
    "change": "重排最难用的一步",
    "verify": "用同一份数据检查改动",
    "inputs": "对齐比较时的内容和条件",
    "compare": "说清换哪种条件会改选",
    "facts": "查当次要求和开发事实",
    "proof": "逐章核对图文、版本和分页",
    "pdf": "只打开获准的本地文件",
    "report": "按原页列出可复核的问题",
    "next": "定位每项的下一步",
    "continue": "只补获准的未完成工作",
    "ready": "核实所选项目的独立包",
    "destination": "查看现有交付偏好",
    "save-location": "只保存已指定的本机位置",
    "inspect": "复原原有行为，查同行如何处理",
    "recheck": "在隔离样片上复核改动",
}
TARGETS = {"windows": "Windows 工具", "web": "离线网页", "service": "本地服务应用"}


# Keep a short running example next to the three creative decisions. The
# completion criteria and the expandable technical details use the CLI route.
EXHIBIT = {
    "choose": "展陈团队用表格算总价。图纸标了门洞，报价却算了整面墙，客户因此退回了报价单。若改一条公式或补一句交接说明就解决，立即换题。以下只演示设计方法。",
    "design": "把原报价、新尺寸和计价依据放在一起。改成扣除门洞时，金额条要与尺寸一起变，未改的运输费仍留在原来的位置。",
    "product": "从图纸更正到重开报价单，接手人要能看出费用为什么变了。若又收到旧图纸，应先提示版本差异，再让人决定。",
}
INTRO = {
    "screen": "联网查看本次登记表单和声明，核实开发经过、权属和可用材料。先说明哪些能填、哪些还缺依据。",
    "start": "先找实际返工和现有解法。指定题目也要核实是否已有工具能直接完成。",
}


def path_step(item, number, illustrate):
    stage = item["stage"]
    commands = []
    if stage in INTRO and INTRO[stage] != item["action"]:
        commands.append(f"<p>{e(item['action'])}</p>")
    if item["command"]:
        commands.append(f"<code>{e(item['command'])}</code>")
    for other in item.get("options", []):
        commands.append(f"<p>{e(other['when'])}</p><code>{e(other['command'])}</code>")
    title = e(TITLES.get(stage, stage))
    guide = e(item["guide"])
    label = "执行命令与参考" if commands else "参考章节"
    case = (
        f'<p class="example-note"><b>展陈示例</b>{e(EXHIBIT[stage])}</p>'
        if illustrate and stage in EXHIBIT
        else ""
    )
    return (
        f'<details class="path-step"><summary><span>{number:02}</span>{title}{icon("chevron-down", 15)}</summary>'
        f"<div><p>{e(INTRO.get(stage, item['action']))}</p>{case}"
        f'<p class="when">{e(item["done_when"])}</p>'
        f'<details class="technical"><summary>{label}</summary>{"".join(commands)}<small>{guide}</small></details></div></details>'
    )


def request(key, platform):
    goal = "new" if key == "product" else key
    data = route.describe(goal, platform, product_only=key == "product")
    prompt = "用 $software-copyright-batch，" + PROMPTS[key][3].format(
        target=TARGETS.get(platform, "软件")
    )
    steps = "".join(
        path_step(item, n, key in ("new", "product"))
        for n, item in enumerate(data["stages"], 1)
    )
    klass = f"route-{platform}" if platform != "auto" else "route-default"
    return (
        f'<div class="{klass}"><div class="request">'
        f'<div class="request-caption"><b>{icon("message-square-text", 16)}委托示例</b>'
        f'<button type="button" class="btn copy" hidden>{icon("copy", 15)}复制委托</button></div>'
        f'<p class="text" tabindex="0">{e(prompt)}</p><span role="status"></span></div>'
        f'<div class="roadmap"><h2>执行步骤</h2><small>展开查看做法与完成条件</small></div>'
        f'<div class="steps">{steps}</div><div class="limit">{icon("circle-dot", 16)}<span>{e(data["stop"])}</span></div></div>'
    )


def exhibit(key):
    """Illustrate the existing wall adjustment, not another software project."""
    specimen = json.loads(ui.asset("changes.json"))["specimen"]
    amounts = {row[0]: int(row[1]) for row in specimen["panels"]["差额"][1:]}
    change = specimen["change"]
    charges = []
    panels = []
    controls = []
    for i, label in enumerate(change["labels"]):
        if i:
            for zone, row, field, value in change["cells"]:
                if zone == "差额" and field == "金额变化":
                    amounts[row] = int(value)
        charges.append(amounts["E-04"])
        leader = max(amounts, key=amounts.get)
        controls.append(
            f'<label><input type="radio" name="wall-{key}" value="{i}"'
            + (" checked" if not i else "")
            + f">{e(label)}</label>"
        )
        panels.append(
            f'<div class="calculation" data-bill="{i}">'
            f"<span>展墙增费</span><b>+{amounts['E-04']:,} 元</b>"
            f"<span>增费最多</span><b>{e(leader)}　+{amounts[leader]:,} 元</b>"
            f"<span>增减合计</span><b>{sum(amounts.values()):+,} 元</b></div>"
        )
    if key == "product":
        return capped_wall(*charges, amounts["T-21"])
    return f"""
<section class="lesson">
 <div class="lesson-head">
  <h2>扣除门洞后，哪项增费最多？</h2>
  <small>展陈改稿 · 虚构演示</small>
 </div>
 <div class="wall-board">
  <div class="wall-drawing">
   <svg viewBox="0 0 380 196" role="img" aria-label="九米展墙含两米门洞，原报价按六米。虚线框标出门洞。">
    <defs>
      <pattern id="{key}-hatch" width="7" height="7" patternUnits="userSpaceOnUse"
        patternTransform="rotate(35)"><path stroke="#fbbd6b" stroke-width="2" d="M1 0V7"/></pattern>
    </defs>
    <g stroke="#8398c1" fill="none">
     <path d="M28 38V16M352 38V16M28 24H157M223 24H352M24 28l8-8M348 28l8-8"/>
     <path d="M17 150H362M208 155V178M280 155V178M208 170H224M264 170H280M205 173l6-6M277 173l6-6"/>
    </g>
    <g fill="#e1e7fa" text-anchor="middle" font-size="13">
      <text x="190" y="28">9 m</text><text x="244" y="174">2 m</text>
    </g>
    <g stroke="#99f5de" stroke-width="1.6">
      <path d="M28 150V46H352V150H280V75H208V150Z" fill="#50d7ce33"/>
      <path d="M64 46V150M100 46V150M136 46V150M172 46V150M316 46V150M208 46V75M244 46V75M280 46V75" opacity=".4"/>
    </g>
    <path class="charge" d="M208 75H280V150H208Z" fill="url(#{key}-hatch)"/>
    <path d="M208 75H280V150H208Z" fill="none" stroke="#ffc273" stroke-width="1.5" stroke-dasharray="4 3"/>
    <path d="M47 87h40m-40 10h83m-83 8h62" stroke="#9ce7df" stroke-width="3"/>
    <text x="47" y="127" font-size="14" fill="#e2fff8">入口展墙　E-04</text>
   </svg>
  </div>
  <div class="wall-values" aria-live="polite">{"".join(panels)}</div>
 </div>
 <div class="wall-choice">
  <fieldset class="segment"><legend class="sr">切换计价依据</legend>{"".join(controls)}</fieldset>
  <span>原价按 6 米，增减每米 450 元。</span>
 </div>
 <p class="lesson-note">改动门洞的计价方式，核对展墙、排序和总额。运输费应始终增加 {amounts["T-21"]} 元。</p>
</section>"""


def capped_wall(full, adjusted, freight):
    """Hold the inputs still. Change only the cap hiding a missed deduction."""
    states = []
    for i, cap in enumerate((adjusted, None)):

        def billed(charge):
            return min(cap, charge) if cap is not None else charge

        rows = []
        for title, charge in (("正确扣除门洞", adjusted), ("漏扣门洞", full)):
            paid = billed(charge)
            rows.append(
                f'<div class="fee-row"><span>{title}</span>'
                f'<div class="fee-rail" aria-hidden="true">'
                f'<i style="width:{charge / full:.3%}"></i>'
                f'<b style="width:{paid / full:.3%}"></b></div>'
                f"<strong>{paid:,} 元</strong></div>"
            )
        delta = billed(full) - billed(adjusted)
        insight = (
            f"相差 {delta:,} 元。只改上限，就能发现漏扣的 2 米门洞。"
            if delta
            else "两次结果相同。上限挡住了错误，试试取消封顶。"
        )
        states.append(
            f'<div class="fee-pair" data-bill="{i}">{"".join(rows)}'
            f'<p class="lesson-note">{insight}</p></div>'
        )
    return f"""
<section class="lesson cap-demo">
 <div class="lesson-head"><h2>金额算对了，规则就生效了吗？</h2><small>功能验收 · 虚构对照</small></div>
 <div class="wall-choice">
  <fieldset class="segment"><legend class="sr">改变展墙增费上限</legend>
   <label><input type="radio" name="cap" value="0" checked>封顶 {adjusted:,} 元</label>
   <label><input type="radio" name="cap" value="1">取消封顶</label>
  </fieldset>
  <span>新增 3 米，门洞 2 米，每米 450 元</span>
 </div>
 <div class="fee-chart" aria-live="polite">
  <div class="fee-key">展墙增费 <span>实计金额</span><span>被上限截去</span></div>
  {"".join(states)}
 </div>
 <p class="lesson-note">运输费始终增加 {freight:,} 元。抽查这项，确认展墙的计价规则没有影响其他项目。</p>
</section>"""


def manual():
    choices = []
    pages = []
    rules = []
    for category, keys in GROUPS:
        choices.append(f"<p>{category}</p>")
        for key in keys:
            symbol, label, title, _ = PROMPTS[key]
            active = " checked" if key == "new" else ""
            choices.append(
                f'<label class="choice"><input id="scope-{key}" type="radio" name="scope" aria-label="{label}"{active}>'
                f"{icon(symbol, 17)}{label}</label>"
            )
            variants = (
                ("windows", "web", "service")
                if key in ("new", "product", "upgrade")
                else ("auto",)
            )
            platforms = ""
            if len(variants) > 1:
                labels = "".join(
                    f'<label><input type="radio" name="{key}-platform" value="{p}"'
                    + (" checked" if p == "windows" else "")
                    + f">{name}</label>"
                    for p, name in (
                        ("windows", "Windows"),
                        ("web", "离线网页"),
                        ("service", "本地服务"),
                    )
                )
                platforms = f'<fieldset class="segment"><legend class="sr">目标平台</legend>{labels}</fieldset>'
            detail = "".join(request(key, p) for p in variants)
            if key in {"new", "product"}:
                detail = exhibit(key) + detail
            if key == "assess":
                detail = (
                    counterexamples()
                    + '<details class="after-gaps"><summary>若用户仍靠手工，怎样判断开发是否划算？</summary>'
                    + adoption()
                    + "</details>"
                    + detail
                )
            pages.append(
                f'<article class="chapter" id="chapter-{key}"><div class="chapter-title"><h1>{title}</h1>{platforms}</div>{detail}</article>'
            )
            rules.append(
                f".tour:has(#scope-{key}:checked) #chapter-{key}" + "{display:block}"
            )
    menu = (
        '<fieldset class="chapters"><legend class="sr">本次委托</legend>'
        + "".join(choices)
        + "</fieldset>"
    )
    return menu, "".join(pages), "\n".join(rules)


def counterexamples():
    """Public issue/feature pairs. Replay the actual veto, without contacting a site."""
    import scout

    cases = [
        (
            "批量改名",
            "撤销一批误改的文件名",
            12088,
            "批量替换后改错了一组文件，怎样恢复原来的名字？",
            "PowerRename",
            "powerrename",
            "微软列明可在重命名完成后撤销本次操作。",
            "撤销重命名",
            (
                ("样张_01.tif", "封面.tif"),
                ("样张_02.tif", "内页.tif"),
                ("样张_03.tif", "封底.tif"),
            ),
        ),
        (
            "截图落盘",
            "将剪贴板截图存入当前文件夹",
            3098,
            "截图后，能否直接在已打开的目录里粘贴成图片文件？",
            "Advanced Paste",
            "advanced-paste",
            "把剪贴板图片直接粘贴为 PNG 文件，先试资源管理器中的目标文件夹。",
            "粘贴为 PNG",
            (),
        ),
        (
            "纯文本粘贴",
            "粘贴时去掉原文格式",
            1684,
            "从网页复制一段文字，希望粘贴时去掉字体、颜色和样式。",
            "Advanced Paste",
            "advanced-paste",
            "直接粘贴纯文本的快捷键已经可用，不需要先打开选择窗口。",
            "直接粘贴纯文本",
            (),
        ),
    ]
    tabs = []
    examples = []
    for i, (label, task, issue, story, tool, slug, finding, action, rows) in enumerate(
        cases
    ):
        manual = f"https://learn.microsoft.com/en-us/windows/powertoys/{slug}"
        post = f"https://github.com/microsoft/PowerToys/issues/{issue}"
        hit = dict(
            kind="utility",
            name=tool,
            result="covered",
            finding=finding,
            url=manual,
            checked_on="2027-01-01",
        )
        verdict = scout.screen(
            [dict(name=label, demand=dict(task=task, checks=[hit]))]
        )[0]
        state = scout.LABEL[verdict["state"]]
        checked = " checked" if not i else ""
        tabs.append(
            f'<label><input type="radio" name="refute" id="fact-{i}"{checked}>{label}</label>'
        )
        if i == 0:
            art = "".join(
                f'<div class="restore-file">{icon("file-text", 17)}<s>{old}</s>'
                f"{icon('corner-down-left', 15)}<b>{new}</b></div>"
                for old, new in rows
            )
        elif i == 1:
            art = f'<div class="paste-diagram"><span>{icon("scan", 26)}截图</span>{icon("chevron-right", 18)}<span>{icon("file-check-2", 26)}.png</span></div>'
        else:
            art = (
                '<div class="paste-diagram">'
                + " + ".join(f"<kbd>{key}</kbd>" for key in ("Ctrl", "Win", "Alt", "V"))
                + "</div>"
            )
        examples.append(
            f'<div class="finding" data-fact="{i}"><div class="proof-body"><div class="timeline">'
            f'<div><a href="{post}" rel="noreferrer" target="_blank">用户求助　#{issue} {icon("arrow-up-right", 14)}</a><p>{story}</p></div>'
            f'<div><a href="{manual}" rel="noreferrer" target="_blank">官方说明　{tool} {icon("arrow-up-right", 14)}</a><p>{finding}</p></div>'
            f'</div><div class="explainer"><div>{icon("folder-open", 17)}{action}<small>示意</small></div>{art}</div></div>'
            f'<div class="callout-veto"><b>{icon("circle-check", 17)}已有解法</b><span>{e(verdict["incumbent"])} 已能完成这项任务</span><strong>{state}</strong></div></div>'
        )
    return (
        '<section class="proof-board"><div class="proof-title"><h2>从求助查到现成解法</h2>'
        f'<fieldset class="segment"><legend class="sr">选择真实求助</legend>{"".join(tabs)}</fieldset></div>'
        f'<div aria-live="polite">{"".join(examples)}</div></section>'
        '<p class="proof-foot">原帖和官方说明可点击查阅。真实案例仅演示筛选，未操作本机文件。</p>'
    )


def adoption():
    """The lesson and the real shortlist use the same decision calculation."""
    from discovery import switching_estimate

    options = []
    figures = []
    samples = [
        (2, 4, "2 笔"),
        (3, 4, "3 笔"),
        (5, 4, "5 笔，已有模板"),
        (5, 5, "5 笔，逐笔复核"),
    ]
    # Last case reuses the previous setup example. The first compares a
    # slower per-item shortcut requiring no initial mapping.
    scale = max(
        max(6 * uses + 15, 8 * uses, 8 + per * uses) for uses, per, _ in samples
    )
    for i, (uses, per, label) in enumerate(samples):
        trial = {
            "metric": "steps",
            "before": 6,
            "alternatives": [{"before": 8, "setup": 0}],
            "switching": {
                "uses": uses,
                "before_setup": 15 if i < 2 else 0,
                "after_setup": 8,
                "basis": "虚构教学示例，字段映射仅在本批复用",
            },
        }
        calc = switching_estimate(trial, per)
        saved = calc["best_net_saved"]
        verdict = (
            f"省 {saved} 步"
            if saved > 0
            else "刚好持平"
            if saved == 0
            else f"多 {abs(saved)} 步"
        )
        if not i:
            cue = f"与原流程比省了 {calc['net_saved']} 步。现成捷径同样只需 {calc['best_total']} 步，这一批先用捷径。"
        elif i == 1:
            cue = f"只增加一笔，新工具用 {calc['after_total']} 步，首次胜过最快的现成做法。"
        elif per > 4:
            cue = f"每笔多核对一步。按同样的条件，到第 {calc['first_saving_use']} 笔才会省步骤。"
        elif saved > 0:
            cue = "这批可以省两步。若接手人还要复核每一笔呢？"
        else:
            cue = f"要在本批省下步骤，先把设置压到 {calc['max_after_setup']} 步以内。"
        selected = " checked" if not i else ""
        options.append(
            f'<label><input type="radio" id="try-{i}" name="volume"{selected}>{label}</label>'
        )
        bars = []
        for caption, amount, setup, each in (
            ("原流程", calc["before_total"], trial["switching"]["before_setup"], 6),
            ("现成捷径", 8 * uses, 0, 8),
            ("新工具", calc["after_total"], 8, per),
        ):
            formula = (f"{setup} + " if setup else "") + f"{each} × {uses}"
            bars.append(
                f'<div class="estimate-line"><span>{caption}</span>'
                f'<span class="ruler" aria-hidden="true"><i style="width:{setup / scale:.3%}"></i>'
                f'<b style="width:{(amount - setup) / scale:.3%}"></b></span>'
                f"<span>{formula} = <strong>{amount}</strong> 步</span></div>"
            )
        figures.append(
            f'<div class="forecast" data-volume="{i}">{"".join(bars)}'
            f"<p><strong>{verdict}</strong>{cue}</p></div>"
        )
    return (
        f'<section class="adoption"><div class="lesson-head"><h2>每笔少两步，值得换吗？</h2>'
        "<small>手工对照 · 虚构例子</small></div>"
        "<p>假设没有成品能做，原流程每笔手工 6 步，免设置的手工办法每笔 8 步。新工具需设置 8 步，再逐笔处理。前两组原流程需设置 15 步，后两组原流程可复用模板，免去这笔设置。</p>"
        f'<fieldset class="segment"><legend class="sr">选择这批的工作量</legend>{"".join(options)}</fieldset>'
        f'<div aria-live="polite">{"".join(figures)}</div></section>'
    )


def wave_mark():
    sample = json.loads(ui.asset("captions.json"))["specimen"]
    # Show just the first nine seconds. A 00:03 marker belongs one third
    # of the way through this excerpt, and on the first disputed word.
    from representations import seconds

    track = sample["views"]["音轨"]
    peaks = track["peaks"]
    values = peaks[: round(len(peaks) * 9 / seconds(track["end"]))]
    strokes = []
    for i, value in enumerate(values):
        amp = value * 36
        strokes.append(
            f"M{(i + 0.5) * 285 / len(values):.1f} {41 - amp:.1f}v{2 * amp:.1f}"
        )
    return (
        f'<svg aria-hidden="true" viewBox="0 0 285 84" preserveAspectRatio="none"><path d="{"".join(strokes)}" '
        'stroke="#bcb6ff" fill="none" stroke-linecap="round" stroke-width="1.5"/></svg>'
    )


def fees(changed=False):
    data = json.loads(ui.asset("changes.json"))["specimen"]
    rows = data["panels"]["差额"][1:]
    scale = max(abs(int(row[1])) for row in rows)
    if changed:
        updates = {
            key: v for area, key, _, v in data["change"]["cells"] if area == "差额"
        }
        rows = [(key, updates.get(key, value)) for key, value in rows]
    return "".join(
        f'<div><span>{e(key)}</span><i><b style="width:{abs(int(v)) / scale * 50:.1f}%" class="{"plus" if int(v) > 0 else "minus"}"></b></i><strong>{e(v)}</strong></div>'
        for key, v in rows
    )


def examples(cap, changes, path):
    pictures = (
        (
            cap,
            "字幕与批注",
            "点选一句字幕，看争议字、批注和音轨标记如何一起变化。",
            f'<div class="clip" aria-hidden="true"><div>银沙<mark>城</mark>　银沙<mark>埕</mark></div>{wave_mark()}<i></i><b>00:03</b></div>',
        ),
        (
            changes,
            "改稿与费用",
            "先找增费最多的一项。扣除门洞后，换成哪一项？",
            f'<div class="fees initial" aria-hidden="true">{fees()}</div>'
            f'<div class="fees revised" aria-hidden="true">{fees(True)}</div>',
        ),
        (
            path,
            "笔迹与留白",
            "保留同一张图，换一种接续方式。哪段连线会划过留白区？",
            '<div class="pen" aria-hidden="true"><svg viewBox="0 0 268 115">'
            '<circle cx="134" cy="58" r="29" fill="#ea974023" stroke="#ad6415" stroke-width="1.7"/>'
            '<path d="M95 58H173" stroke="#a85215" stroke-width="2" stroke-dasharray="5 4"/>'
            '<path d="M23 94 62 31 95 58 M173 58 212 19 251 97" fill="none" stroke="#3f435f" stroke-width="3" stroke-linejoin="round"/>'
            '<g fill="#fff" stroke="#3f435f" stroke-width="2.5"><circle cx="95" cy="58" r="4"/><circle cx="173" cy="58" r="4"/></g></svg></div>',
        ),
    )
    cards = "".join(
        f'<a class="example" href="{quote(path.name)}" target="_blank" rel="noopener noreferrer">{pic}'
        f"<div><h3>{title}{icon('arrow-up-right', 17)}</h3><p>{copy}</p></div></a>"
        for path, title, copy, pic in pictures
    )
    return f'<aside class="examples"><h2>交互评审示例</h2>{cards}<small>三组虚构数据，仅用于演示布局和取舍。</small></aside>'


def render(folder, blind):
    from visual_report import preview, publish

    target = local_folder(Path.cwd() / folder)
    cap, changes, path = (
        preview(target, key, blind) for key in ("captions", "changes", "path")
    )
    nav, content, rules = manual()
    extra = f'<span class="id-tag">{icon("lock-keyhole", 15)}离线导览</span><span class="sep"></span>'
    head = ui.topbar("软著产品设计与交付", badge="V7.0", extra=extra)
    main = (
        f'<main class="tour"><nav aria-label="选择本次委托">{nav}</nav><div class="content">'
        f'<div class="routes">{content}</div>{examples(cap, changes, path)}</div></main>'
    )
    html = ui.document(
        "软著产品设计与交付 · 使用导览",
        head + main,
        css=ui.asset("tour.css") + rules,
        body_class="intro",
        script_file="tour.js",
    )
    return publish(target, "使用导览", html)
