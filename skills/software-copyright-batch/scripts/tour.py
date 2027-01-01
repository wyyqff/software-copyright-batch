"""Offline reader for the Skill's real task guide and the two bundled specimens."""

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
        "以小型展陈制作车间为方向，找出最容易返工的一项工作，做成一款{target}。先比较现成做法，再把核心功能和每一页界面做好，实测后按实际版本整理软著内部稿，最后只交一个中文压缩包。",
    ),
    "product": (
        "panels-top-left",
        "只做软件",
        "把一个问题做成能用的软件",
        "为展陈团队做一款{target}，解决改稿后反复核对费用的问题。你来选具体做法，保留可重置的演示区，交付能运行的版本和启动方法。这次不做登记材料。",
    ),
    "assess": (
        "compass",
        "选题建议",
        "先找出值得换工具的理由",
        "我想做印刷后道方面的工具。查一查成熟产品和用户的返工经历，给出最值得做的题目和能推翻它的反例。先给建议，不建项目。",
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
    "choose": "展陈团队用表格算总价。图纸标了门洞，报价却算了整面墙，客户因此退回了报价单。先看改一条公式或补一句交接说明能否解决。",
    "design": "把原报价、新尺寸和计价依据放在一起。改成扣除门洞时，金额条要与尺寸一起变，未改的运输费仍留在原来的位置。",
    "product": "从图纸更正到重开报价单，接手人要能看出费用为什么变了。若又收到旧图纸，应先提示版本差异，再让人决定。",
}
INTRO = {
    "screen": "联网查看本次登记表单和声明，核实开发经过、权属和可用材料。先说明哪些能填、哪些还缺依据。",
    "start": "确定谁来用、做几款和交什么。指定唯一题目时，只在题内比较不同做法。",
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
            if key == "assess":
                detail += adoption()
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


def adoption():
    """The lesson and the real shortlist use the same decision calculation."""
    from discovery import switching_estimate

    options = []
    figures = []
    samples = [(2, 4, "2 笔"), (4, 4, "4 笔"), (5, 4, "5 笔"), (5, 5, "5 笔，逐笔复核")]
    scale = max(max(6 * uses, 8 + per * uses) for uses, per, _ in samples)
    for i, (uses, per, label) in enumerate(samples):
        trial = {
            "metric": "steps",
            "before": 6,
            "switching": {
                "uses": uses,
                "before_setup": 0,
                "after_setup": 8,
                "basis": "虚构教学示例，字段映射仅在本批复用",
            },
        }
        calc = switching_estimate(trial, per)
        saved = calc["net_saved"]
        verdict = (
            f"省 {saved} 步"
            if saved > 0
            else "刚好持平"
            if saved == 0
            else f"多 {abs(saved)} 步"
        )
        if per > 4:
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
            ("原做法", calc["before_total"], 0, 6),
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
        "<small>选题推演 · 虚构例子</small></div>"
        "<p>原做法每笔 6 步。新工具每笔 4 步，第一次要先花 8 步设置字段。</p>"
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


def fees():
    rows = json.loads(ui.asset("changes.json"))["specimen"]["panels"]["差额"][1:]
    scale = max(abs(int(row[1])) for row in rows)
    return "".join(
        f'<div><span>{e(key)}</span><i><b style="width:{abs(int(v)) / scale * 50:.1f}%" class="{"plus" if int(v) > 0 else "minus"}"></b></i><strong>{e(v)}</strong></div>'
        for key, v in rows[:4]
    )


def examples(cap, changes):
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
            f'<div class="fees" aria-hidden="true">{fees()}</div>',
        ),
    )
    cards = "".join(
        f'<a class="example" href="{quote(path.name)}" target="_blank" rel="noopener noreferrer">{pic}'
        f"<div><h3>{title}{icon('arrow-up-right', 17)}</h3><p>{copy}</p></div></a>"
        for path, title, copy, pic in pictures
    )
    return f'<aside class="examples"><h2>交互评审示例</h2>{cards}<small>两组虚构数据，仅用于演示布局和取舍。</small></aside>'


def render(folder, blind):
    from visual_report import preview, publish

    target = local_folder(Path.cwd() / folder)
    cap, changes = (preview(target, key, blind) for key in ("captions", "changes"))
    nav, content, rules = manual()
    extra = f'<span class="id-tag">{icon("lock-keyhole", 15)}离线导览</span><span class="sep"></span>'
    head = ui.topbar("软著产品设计与交付", badge="V5.1", extra=extra)
    main = (
        f'<main class="tour"><nav aria-label="选择本次委托">{nav}</nav><div class="content">'
        f'<div class="routes">{content}</div>{examples(cap, changes)}</div></main>'
    )
    html = ui.document(
        "软著产品设计与交付 · 使用导览",
        head + main,
        css=ui.asset("tour.css") + rules,
        body_class="intro",
        script_file="tour.js",
    )
    return publish(target, "使用导览", html)
