"""Offline reader for the Skill's real task guide and the bundled specimens."""

import json
from html import escape as e
from pathlib import Path
from urllib.parse import quote

import route
import studio_ui as ui
from delivery import local_folder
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
        "优先从国内办公、学习或家庭生活里，找多类用户反复手工处理的常见任务，做成一款{target}。先查国内独立求助、常用输入、使用周期和采纳回复。现成工具能做或只有少数平台交集就换题。先比较两种操作方式，拿实际数据改到窄窗也能用。通过代码隔离导入和测试，不动用户键鼠。把例外、纠错、撤销和交接都做全，实测后按实际版本整理软著内部稿，最后只交一个中文压缩包。",
    ),
    "product": (
        "panels-top-left",
        "只做软件",
        "把一个问题做成能用的软件",
        "从国内常用文件流转中找一个跨岗位的重复问题，做成{target}。先比较实际任务和按钮状态，保留本地代码导入与无头测试。跳过已有工具能做的事，保留可重置的演示区，交付能运行的版本和启动方法。这次不做登记材料。",
    ),
    "assess": (
        "compass",
        "选题建议",
        "这件事，已有工具能做吗？",
        "优先找国内日常办公中反复出现的共性需要。先查真实求助和最新解法，有工具能做就淘汰。找不到合格题目时说明原因，继续换任务找。先给建议，不建项目。",
    ),
    "upgrade": (
        "pen-tool",
        "改已有软件",
        "沿着真实操作改版",
        "只优化我提供的{target}。先看现有数据和快捷键，把容易选错行、改完后找不到原位置的问题解决，再统一相邻页面和弹窗。保留数据格式，只通过隔离代码验证，不重做材料。",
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
        "只整理我提供的定稿版本。根据实际功能制作填表参考、源程序和带实际程序画面的手册，给可编辑稿和可核页的 PDF。权属等未核实项留空，不改软件。",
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
    "platform-draft": "核对程序结果与内部稿",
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
            if key == "assess":
                detail = (
                    '<p class="shortcut"><a href="#domestic">回看国内求助和已有解法 ↗</a></p>'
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
    scale = max(max(6 * uses + 15, 8 * uses, 8 + per * uses) for uses, per, _ in samples)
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
        strokes.append(f"M{(i + 0.5) * 285 / len(values):.1f} {41 - amp:.1f}v{2 * amp:.1f}")
    return (
        f'<svg aria-hidden="true" viewBox="0 0 285 84" preserveAspectRatio="none"><path d="{"".join(strokes)}" '
        'stroke="#a3d9e5" fill="none" stroke-linecap="round" stroke-width="1.5"/></svg>'
    )


def fees(changed=False):
    data = json.loads(ui.asset("changes.json"))["specimen"]
    rows = data["panels"]["差额"][1:]
    scale = max(abs(int(row[1])) for row in rows)
    if changed:
        updates = {key: v for area, key, _, v in data["change"]["cells"] if area == "差额"}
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
    return f'<aside class="examples"><h2>更多交互样片</h2>{cards}<small>三组虚构数据，仅用于演示布局和取舍。</small></aside>'


def link_case():
    """Historical posts. A shared noun cannot turn separate outcomes into repeat use."""
    examples = (
        ("90113", "分发前移除外部依赖", "收到多份表，想省去逐一打开和断开的操作。"),
        ("49703", "找到引用外链的单元格", "先找引用位置，再判断是否继续更新。"),
        ("42305", "打开时确认数据刷新", "从超链接打开后，担心外部数据没有更新。"),
    )
    targets = ["判定使用了哪版底表", "批量断开", "定位到格", "确认刷新"]
    actions = [
        "三条帖子都没说发帖人同时持有几版底表，还得反复判定来源。继续找直接求助，不能合并计为三人。",
        "第一条提到了批量清除。继续核实回复中的现成办法是否覆盖实际文件和引用类型。",
        "第二条要定位。先查宿主的链接查找能力，不能从查找位置推断出判定版本。",
        "第三条关心更新提示。要追查后续修复与触发方式，不能当作今天仍存在的普遍故障。",
    ]
    options = "".join(
        f'<label><input type="radio" id="need-{i}" name="need"{"" if i else " checked"}>{item}</label>'
        for i, item in enumerate(targets)
    )
    posts = "".join(
        f'<dt><a target="_blank" rel="noopener noreferrer" href="https://bbs.wps.cn/topic/{key}">原帖 {i} ↗</a></dt>'
        f'<dd data-post="{i}"><strong>{title}</strong><br>{text}</dd>'
        for i, (key, title, text) in enumerate(examples, 1)
    )
    decisions = "".join(
        f'<div data-need="{i}"><h3>{"只有 1 条对应" if i else "没有直接依据"}</h3><p>{act}</p></div>'
        for i, act in enumerate(actions)
    )
    return f"""
    <article class="finding request-match" data-case="4">
      <div class="finding-text"><h2>同样都提到外链，想做的是同一件事吗？</h2>
        <fieldset><legend class="sr">切换预期结果</legend>{options}</fieldset>
        <dl>{posts}</dl></div>
      <section><span>对照这三条历史求助</span>{decisions}
        <a class="research-link" target="_blank" rel="noopener noreferrer" href="https://support.microsoft.com/zh-cn/excel/manage-workbook-links">核实 Excel 内置路径 ↗</a>
      </section>
    </article>"""


def field_cases():
    """The same task goes through the public-evidence veto used at selection."""
    from datetime import date

    import scout

    rows = [
        (
            "表格合并",
            "几张大表，能不能批量合成一张？",
            "WPS 社区",
            "https://bbs.wps.cn/topic/85547",
            "发帖人手工粘贴多份数据表时遇到困难，希望简化合并。",
            "WPS 合并表格",
            "https://bbs.wps.cn/topic/10190",
            "求助者已采纳包含「工具 → 合并表格」的回复。按现有工作表合并路径即可继续。",
            "已有办法，淘汰",
            "拿同一批表试内置合并。不能靠增加一个导出按钮重新立项。",
        ),
        (
            "照片归档",
            "数万张照片，如何按规则改名归档？",
            "小众软件论坛",
            "https://meta.appinn.net/t/topic/90417",
            "照片和视频散落不同目录，希望按指定规则命名、归类。",
            "轻羽归档",
            "https://meta.appinn.net/t/topic/90417",
            "后续回复中，提问者明确说明已经用现成软件解决。首帖中的工作量再大，也要读到最后。",
            "当事人已解决，淘汰",
            "这只证明这一单有解。其他需求仍要重新对照输入、规则和输出。",
        ),
        (
            "表内图片",
            "按表格编号导出图片，谁在重复做？",
            "小众软件论坛",
            "https://meta.appinn.net/t/topic/93201",
            "发帖人正在调研，询问别人处理了多少图片、花了多久。",
            "调研帖",
            "https://meta.appinn.net/t/topic/93201",
            "尚不能把提问算作用户遇到困难的证据。先找实际操作过的人，确认卡在批量提取还是编号错配。",
            "只有调研，待查",
            "跨渠道追查复发场景。查不到独立求助及覆盖面，继续换方向。",
        ),
        (
            "双面打印",
            "合并成 PDF 后，能让每份文件从正面开始吗？",
            "WPS 社区",
            "https://bbs.wps.cn/topic/79356",
            "有人希望奇数页文件结束后自动补空白页，防止下份资料印到背面。",
            "云智科技操作说明",
            "https://www.openyunzhi.cn/articles/pdf-tool.html",
            "合并时可为奇数页文档补白，再生成一份 PDF。说明中还列出了可自动转换的输入格式。",
            "合并补白已有，淘汰",
            "只淘汰合并补白这项任务。原帖另提到按原文件名分别保存，需要另查。",
        ),
    ]
    gaps = [
        "这是一次合并求助。无需继续统计使用人次，现成路径已经命中。",
        "几万份文件也可能只整理一次。本帖不能证明下个月还会重复。",
        "找会反复收货品表的仓管和商品运营，核实两次独立批次里对应关系在哪一步出错。",
        "只查“批量打印”容易漏掉“合并补白”。沿着需要交付的 PDF 反查操作，比只查打印机设置更准确。",
    ]
    menu = ['<label><input name="case" type="radio" id="case-4" checked><i>01</i>表格外链</label>']
    facts = [link_case()]
    for n, (
        label,
        task,
        site,
        post,
        signal,
        tool,
        url,
        finding,
        state,
        next_step,
    ) in enumerate(rows):
        checks = []
        covered = n != 2
        if covered:
            checks.append(
                dict(
                    kind="utility" if n else "builtin",
                    name=tool,
                    result="covered",
                    finding=finding,
                    url=url,
                    # Offline illustration only. Never saved as live evidence.
                    checked_on=date.today().isoformat(),
                )
            )
        result = scout.screen([dict(name=label, demand=dict(task=task, checks=checks))])[0][
            "state"
        ]
        if result != ("covered" if covered else "research"):
            raise ValueError("国内选题样例与当前筛选规则不符，请检查原始证据")
        menu.append(
            f'<label><input name="case" type="radio" id="case-{n}"><i>0{n + 2}</i>{label}</label>'
        )
        facts.append(f"""
        <article class="finding" data-case="{n}">
          <div class="finding-text"><h2>{task}</h2>
          <dl><dt>原始诉求</dt><dd>{signal} <a target="_blank" rel="noopener noreferrer" href="{post}">{site}原帖 ↗</a></dd>
          <dt>解法核对</dt><dd>{finding} <a target="_blank" rel="noopener noreferrer" href="{url}">{tool} ↗</a></dd>
          <dt>使用范围</dt><dd>{gaps[n]}</dd></dl></div>
          <section><span>立项意见</span><h3>{state}</h3><p>{next_step}</p>
          <a class="research-link" href="#assess">查看调研委托和步骤 ↗</a></section></article>""")
    return f"""
    <div class="spread"><div class="deck-title"><div><p>国内用户调研　/　公开案例回放</p><h1>有人求助，就值得做吗？</h1></div>
      <a href="#assess" class="inline">查看选题步骤 {icon("chevron-right", 16)}</a></div>
      <div class="cases"><fieldset><legend class="sr">选择求助案例</legend>{"".join(menu)}</fieldset>
      <div aria-live="polite">{"".join(facts)}</div></div>
      <div class="filters"><dl><dt>01　谁会反复用</dt><dd>找到独立求助，分清每月都在做和一次导入几万行。一次迁移不能证明日常需求。</dd></dl>
      <dl><dt>02　多少人能用上</dt><dd>先看国内常用输入和交接对象。必须同时使用两款小众软件时，分别有多少用户也说明不了交集。</dd></dl>
      <dl><dt>03　为什么还在手工做</dt><dd>先试内置办法、主流产品、插件和开源工具。解决同一问题就换题，证据不足就继续查。</dd></dl></div>
      <div class="guide-link"><a class="inline" href="#pilot">试算取数和回填会花多少步骤 →</a></div>
      <details class="drawer"><summary>已有办法都不够用时，怎样算换工具的成本？</summary>{adoption()}</details></div>"""


def drawing():
    """Dimensioned elevation. The hatched opening takes up two of nine bays."""
    divisions = "".join(
        f'<path d="M{70 + 60 * i} 100V{167 if i == 6 else 300}"/>' for i in range(1, 9)
    )
    return f"""
<svg class="elevation" viewBox="0 0 680 378" role="img" aria-label="入口展墙立面图，总宽九米，门洞位于左起第五至第七米，宽两米">
<defs>
 <pattern id="hatch" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(38)">
 <path stroke="currentColor" stroke-width="2" d="M1 0V9"/></pattern>
 <pattern id="vent" width="6" height="6" patternUnits="userSpaceOnUse">
 <path d="M3 0V6" class="outline" opacity=".55"/></pattern>
</defs>
<g class="guides"><path d="M70 90V42M610 90V42M66 58H614M70 184H610M45 300H640M370 302V356M490 302V356M364 341H495"/>
<path stroke-width="2.4" d="M64 64l12 -12M604 64l12 -12M364 347l12 -12M484 347l12 -12"/></g>
<g class="drawing-text" text-anchor="middle">
<rect x="275" y="41" width="130" height="30"/><text x="340" y="63">总宽 9.00 m</text>
<rect x="391" y="326" width="78" height="26"/><text x="430" y="346">2.00 m</text></g>
<path class="shadow" d="M70 300L610 300 638 314H98Z"/>
<path class="frame" d="M70 100H610V300H490V167H370V300H70Z"/>
<g class="outline">{divisions}<path d="M70 109H610M70 288H370M490 288H610M525 149H581M525 157H581M525 165H569M525 179H559M525 187H571"/></g>
<g class="brick"><path d="M70 100l13 -9H622L610 100ZM610 100l12 -9v200L610 300ZM370 167h13v125l-13 8Z"/></g>
<rect x="82" y="114" width="35" height="169" fill="url(#vent)"/>
<g class="sign"><text x="151" y="195" font-size="62" font-family="Georgia,serif" font-style="italic">01</text>
<text x="235" y="173" font-size="17" font-weight="600" letter-spacing="5">序厅</text>
<text x="236" y="192" font-size="10" letter-spacing="1">ENTRANCE</text>
<path d="M153 219h174M153 227h98M153 235h121" class="outline"/>
<path d="M309 185h25m-10 -10 10 10 -10 10" fill="none" stroke="currentColor" stroke-width="2"/></g>
<rect x="371" y="168" width="118" height="131" class="opening"/>
<rect x="371" y="168" width="118" height="131" fill="url(#hatch)" class="pattern"/>
<path class="cut" d="M370 300V167H490V300"/>
<g class="flag" text-anchor="middle"><rect x="396" y="218" width="68" height="29" rx="3"/><text x="430" y="238">门洞</text></g>
<path class="baseline" d="M45 300H640"/>
</svg>"""


def review():
    specimen = json.loads(ui.asset("changes.json"))["specimen"]
    money = {r[0]: int(r[1]) for r in specimen["panels"]["差额"][1:]}
    names = {r[0]: r[1] for r in specimen["panels"]["依据"][1:]}
    original = money["E-04"]
    displays = []
    for state in range(2):
        if state:
            for area, item, _, value in specimen["change"]["cells"]:
                if area == "差额":
                    money[item] = int(value)
        leader = max(money, key=money.get)
        parts = []
        for item, value in money.items():
            signed = "+" if value > 0 else "−"
            parts.append(
                f'<li><span>{item}</span><b>{names[item]}</b><div aria-hidden="true"><i class="{"growth" if value > 0 else "saving"}" style="width:{abs(value) * 50 / original:.3f}%"></i></div><strong>{signed}{abs(value):,}</strong></li>'
            )
        displays.append(f"""
        <div class="ledger" data-price="{state}">
          <p>增费最多<span>单位　元</span></p>
          <h2>{names[leader]} <em>+{money[leader]:,}</em></h2>
          <ol>{"".join(parts)}</ol>
          <div class="total"><span>六项合计变化</span><b>{sum(money.values()):+,} 元</b></div>
        </div>""")
    return f"""
<div class="spread">
  <div class="deck-title"><div><p>界面改版示例　/　同一组数据，两种布局</p><h1>扣除门洞，哪项增费最多？</h1></div>
   <fieldset class="versions"><legend class="sr">比较界面</legend>
   <label><input id="old" type="radio" name="revision">数字卡片</label><label><input id="revised" type="radio" name="revision" checked>图纸对照</label></fieldset>
  </div>
  <section class="worktable">
   <div class="draft">
    <div class="drawing-bar"><b><span>E-04</span>入口展墙</b><small>立面图　/　单位 m</small></div>
    <div class="plot">{drawing()}</div>
    <div class="calc-bar"><div><small>原报价 6 米　·　每米 450 元</small>
     <div class="math">{"".join(f'<span data-price="{i}">{desc}</span>' for i, desc in enumerate(["(9 − 6) × 450 = 1,350 元", "(9 − 2 − 6) × 450 = 450 元"]))}</div></div>
     <label class="subtract"><input type="checkbox" id="deduct"><span>{icon("check", 17)}</span><b>扣除 2 米门洞</b></label>
    </div>
   </div>
   <div class="balance" aria-live="polite">{"".join(displays)}</div>
  </section>
  <p class="margin-note"><span>{icon("eye", 17)}评审笔记</span>
    <b class="prior-note">数字卡片只列结果，要找最高项就得逐个比。试试切到图纸对照。</b>
    <b class="current-note">改动位置、计价依据和排名放在同一屏。切换计价，检查运输费是否保持 +680 元。</b>
    <a class="inline" href="#controls">看按钮和错误反馈 {icon("chevron-right", 15)}</a></p>
  <div class="guide-link"><a href="#domestic" class="inline">下一步　从国内高频需求选题 {icon("chevron-right", 15)}</a><a class="inline" href="#new/windows">按任务选择工作流程 {icon("chevron-right", 15)}</a></div>
  <details class="drawer"><summary>核价规则的反例　·　为什么两次算出来一样，也可能算错？</summary>
   {capped_wall(original, money["E-04"], money["T-21"])}</details>
</div>"""


def controls():
    return """
<div class="spread tools-demo">
 <div class="deck-title"><div><p>控件试排　/　数值输入</p><h1>输入有误，怎样保住原结果？</h1></div>
  <a class="inline" href="#review">返回展墙核价 ↗</a></div>
 <div class="action-lab">
  <section><h2>修改门洞宽度</h2><p>试填 10 米，看看为什么无法应用。再改回 2 米。</p>
   <label for="meters">门洞净宽</label>
   <div class="field"><input id="meters" type="text" inputmode="decimal" maxlength="10" value="2" aria-describedby="field-status" autocomplete="off"><span>米</span></div>
   <p role="status" id="field-status">待应用 2 米。当前按整墙计算，可填 0 至 9 米，最多两位小数。</p>
   <div class="commit"><button id="apply-width" type="button">应用本次试算</button><button type="button" id="undo-width" disabled>撤销</button></div>
  </section>
  <section class="tally"><div>当前结果　/　E-04　·　已扣 <span id="last-width">0</span> 米</div>
   <h2><span id="charged">9</span> 米</h2><p>已计入的展墙长度</p><hr>
   <div class="price">本项增减<strong id="price">+1,350 元</strong></div>
   <div class="price">进场运输<strong>+680 元</strong></div>
   <div class="price">全部六项增减<strong id="sum">+1,110 元</strong></div>
  </section>
 </div>
 <p class="margin-note"><span>局部试算</span>输入、拒绝、应用、撤销和重试都只影响这幅样片。数值出错时，保留原结果和输入。</p>
 <div class="filters"><dl><dt>主动作说清结果</dt><dd>同一组里保留一个最显眼的动作。把“确定”换成具体动作，说明作用范围。</dd></dl><dl><dt>错误紧挨输入</dt><dd>说明哪里错、允许填多少。修正前保持上次有效的结果。</dd></dl><dl><dt>撤销回到原对象</dt><dd>记录上次核定值，确认无关的运输费没有跟着变化。</dd></dl></div>
</div>"""


def batch_pilot():
    """Optional local calculator for the single-path pilot example."""
    costs = []
    for key, label, default in (("setup", "首次配置", 0), ("open", "每批开工", 5)):
        costs.append(f"""
          <span>{label}</span>
          <input id="jp-manual-{key}" aria-label="手工{label}步数" value="0" inputmode="numeric"/>
          <input id="jp-tool-{key}" aria-label="工具{label}步数" value="{default}" inputmode="numeric"/>""")
    return f"""
    <div id="jp-bench" hidden>
      <label class="jp-toggle">
        <input type="checkbox" id="jp-expand" aria-controls="jp-extra"/>
        <b>按批试算</b><span>换一批原件，重新开工还省步骤吗？</span>
      </label>
      <div id="jp-extra" hidden>
        <div class="jp-prices">
          <label for="jp-sizes">每批处理几笔</label>
          <input id="jp-sizes" value="2,1" aria-describedby="jp-sizes-note"/>
          <small id="jp-sizes-note">用逗号分隔。2,1 表示第一批两笔，下一批一笔。</small>
          <div class="jp-pricing">
            <span>步数</span><b>手工</b><b>工具</b>
            {"".join(costs)}
            <span>每笔全程</span><b>11</b><b id="jp-unit"></b>
          </div>
          <small>每批开工含首批。每笔全程沿用上方两项选择，不重复计入配置和开工。</small>
        </div>
        <div class="jp-forecast">
          <div id="jp-alert" role="alert"></div>
          <div id="jp-output" aria-live="polite" aria-atomic="true">
            <div class="jp-tally"><b id="jp-volume"></b><strong id="jp-balance"></strong></div>
            <table aria-label="计入配置和开工的步数">
              <thead><tr><th scope="col">比较范围</th><th scope="col">手工</th><th scope="col">工具</th></tr></thead>
              <tbody>
                <tr><th scope="row">首笔含准备</th><td id="jp-first-before"></td><td id="jp-first-after"></td></tr>
                <tr id="jp-later"><th scope="row" id="jp-small"></th><td id="jp-next-before"></td><td id="jp-next-after"></td></tr>
                <tr><th scope="row">全批合计</th><td id="jp-sum-before"></td><td id="jp-sum-after"></td></tr>
              </tbody>
            </table>
            <p id="jp-guidance"></p>
          </div>
        </div>
      </div>
    </div>"""


def render(folder, blind):
    import proofroom
    import state_board
    from design_library import bookshelf
    from interaction_atlas import render as atlas
    from journey import lesson
    from visual_report import preview, publish

    target = local_folder(Path.cwd() / folder)
    cap, changes, path = (
        preview(target, key, blind, tune=key == "changes" and not blind)
        for key in ("captions", "changes", "path")
    )
    nav, content, rules = manual()
    tabs = (
        ("sequence", "交互复盘"),
        ("proof", "界面试排"),
        ("atlas", "操作比选"),
        ("domestic", "国内选题"),
        ("pilot", "全程试算"),
        ("review", "界面评审"),
        ("controls", "按钮反馈"),
        ("guide", "工作流程"),
        ("sources", "设计资料"),
    )
    tabs = "".join(f'<a href="#{k}" data-section="{k}">{text}</a>' for k, text in tabs)
    header = ui.topbar(
        "软著设计室",
        badge=ui.version(),
        extra=f'<span class="id-tag">{icon("lock-keyhole", 14)}本地导览</span>',
    )
    main = f"""
<nav class="sections" aria-label="评审视图">{tabs}</nav>
<main class="tour">
<section id="sequence" class="sheet">{state_board.demo()}</section>
<section id="proof" class="sheet">{proofroom.demo(None if blind else changes)}</section>
<section id="atlas" class="sheet">{atlas()}</section>
<section id="pilot" class="sheet">{lesson()}{batch_pilot()}</section>
<section id="review" class="sheet">{review()}{examples(cap, changes, path)}</section>
<section id="domestic" class="sheet">{field_cases()}</section>
<section id="controls" class="sheet">{controls()}</section>
<section id="guide" class="sheet"><div class="spread workflow"><nav aria-label="选择本次委托">{nav}</nav>
<div class="routes">{content}</div></div></section>
<section id="sources" class="sheet">{bookshelf()}</section>
</main>
"""
    html = ui.document(
        "软著设计室 · 使用导览",
        header + main,
        css=ui.asset("tour.css") + ui.asset("interaction-atlas.css") + ui.asset("journey.css") + ui.asset("proofroom.css") + ui.asset("state-board.css") + rules,
        body_class="intro",
        script_file="tour.js",
    )
    return publish(target, "使用导览", html)
