"""Offline layout studio and real screenshot review. Local images, no remote requests."""

from hashlib import sha256
from html import escape as e
import json
from pathlib import Path
import re
from urllib.parse import quote

from batch import checked, digest, link, load, need
import representations as views
import studio_ui as ui
from studio_ui import icon
import visual_plan
from visual_plan import regions

_NUMBER = re.compile(
    r"[+−-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:\s?[a-zA-Z%°℃元件箱µμ毫米²³/]{1,5})?"
)
_SHORT = re.compile(r"[\u3400-\u9fff]{1,3}|[A-Za-z0-9:./+#-]{1,10}")


def panel_content(rows, locator="", selection=None):
    def marker(row):
        if selection and selection.ref(row) is not None:
            return ' class="hit"' + selection.attrs(row)
        return " data-match" if locator and locator in row else ""

    if len(rows[0]) == 1:
        return "".join(f"<p{marker(row)}>{e(row[0])}</p>" for row in rows)
    numeric = {
        i
        for i, col in enumerate(zip(*rows[1:]))
        if all(_NUMBER.fullmatch(value.strip()) for value in col)
    }

    def cells(row, header=False):
        tag = "th" if header else "td"
        rendered = []
        for i, cell in enumerate(row):
            attrs = ' scope="col"' if header else ""
            if i in numeric:
                attrs += " data-number"
            if _SHORT.fullmatch(cell.strip()) or (i in numeric and len(cell) <= 12):
                attrs += " data-keep"
            content = e(cell)
            if (
                not header
                and i == 0
                and selection
                and (idx := selection.ref(row)) is not None
            ):
                content = f'<label for="track-{idx}">{content}</label>'
            rendered.append(f"<{tag}{attrs}>{content}</{tag}>")
        return "".join(rendered)

    headings = cells(rows[0], True)
    records = "".join(f"<tr{marker(row)}>{cells(row)}</tr>" for row in rows[1:])
    return f"<table><thead><tr>{headings}</tr></thead><tbody>{records}</tbody></table>"


def miniature(ctx, area, w, h, kind, source=None):
    """A reduced view uses only known values. Structure hints never invent a signal."""
    strokes = []
    if min(w, h) < 11:
        return ""
    item = ctx.views.get(area, {}) if ctx else {}
    if kind in {"bars", "path"} and source is None and area in ctx.changed:
        return views.alternatives(
            ctx, area, lambda rows: miniature(ctx, area, w, h, kind, rows), "g"
        )
    rows = views.entries(source or ctx.panels[area]) if ctx else []

    def line(x, y, length, weight=2, ink="var(--stripe)"):
        if length > 0:
            strokes.append(
                f'<rect x="{x:.2f}" y="{y:.2f}" width="{length:.2f}" height="{weight:.2f}" rx=".9" fill="{ink}"/>'
            )

    if kind == "path":
        strokes, nodes = views.path_shape(rows, ctx.extent(area), w, h, 3)
        dots = "".join(
            f'<circle cx="{x:.3f}" cy="{y:.3f}" r="1.25" fill="var(--stripe)"/>'
            for x, y, _ in nodes
        )
        overlay = views.path_layers(
            item,
            rows,
            ctx.extent(area),
            w,
            h,
            3,
            revised=source is ctx.changed.get(area),
            compact=True,
        )
        return (
            overlay
            + f'<path d="{strokes}" fill="none" stroke="var(--stripe)" stroke-width="1.3"/>{dots}'
        )
    if kind == "timeline":
        peaks = item.get("peaks", [])
        count = max(1, min(len(peaks), int((w - 6) / 1.45)))
        line(3, h / 2, w - 6, 0.55)
        if peaks:
            for i in range(count):
                peak = max(
                    peaks[i * len(peaks) // count : (i + 1) * len(peaks) // count]
                )
                height = max(0.7, (h - 5) * peak)
                line(3 + i * (w - 6) / count, (h - height) / 2, 0.84, height)
        else:
            marks = [views.seconds(row[0]) for row in rows]
            start = views.seconds(item["start"]) if "start" in item else marks[0]
            stop = views.seconds(item["end"]) if "end" in item else marks[-1]
            for stamp in marks:
                x = (stamp - start) / (stop - start) if stop > start else 0.5
                line(3 + (w - 7) * x, 3, 1, h - 6)
    elif kind == "bars":
        nums = [float(row[1]) for row in rows]
        low, high = ctx.scale(area)
        count = min(len(nums), max(1, int(h / 5)))
        scale = (w - 9) / (high - low or 1)
        zero = 4 - low * scale
        line(zero, 3, 0.7, h - 6)
        for i, value in enumerate(nums[:count]):
            line(
                zero + min(0, value) * scale,
                (i + 0.5) * h / count - 1,
                abs(value) * scale,
                2,
            )
    else:
        n = (
            min(max(1, int((h - 4) / 6)), len(rows) or 5, 7)
            if kind != "detail"
            else min(3, max(1, int(h / 7)))
        )
        for step in range(n):
            y = (step + 0.5) * (h - 4) / n + 1
            length = (w - 10) * (0.78 if step % 2 == 0 else 0.6)
            if kind in ("compare", "list") and w > 36:
                line(4, y, w * 0.12)
                if kind == "list":
                    line(7 + w * 0.12, y, length * 0.67)
                    line(w - 11, y, 7)
                else:
                    for x in (0.24, 0.62):
                        line(x * w, y, length * 0.45)
            else:
                line(5, y, length)
    return "".join(strokes)


def thumbnail(option, key, ctx):
    """Draw the actual track geometry at a reduced scale. Do not repeat sample text."""
    rows = visual_plan.tracks(option[key])
    unit_x, unit_y = 146 / len(rows[0]), 70 / len(rows)
    parts = [
        f'<svg class="thumb thumb-{key}" viewBox="0 0 148 72" aria-hidden="true" fill="currentColor">'
    ]
    for area, (y1, x1, y2, x2) in regions(rows):
        kind = ctx.views.get(area, {}).get("kind") if ctx else None
        w, h = (x2 - x1) * unit_x - 3, (y2 - y1) * unit_y - 3
        x, y = 2.5 + (x1 - 1) * unit_x, 2.5 + (y1 - 1) * unit_y
        if min(w, h) <= 0:
            continue
        role = (
            "subject"
            if area == "主区"
            else "music"
            if kind == "timeline"
            else "context"
        )
        parts.append(
            f'<g class="{role}" transform="translate({x:.2f} {y:.2f})"><rect width="{w:.2f}" height="{h:.2f}" rx="3"/>'
        )
        parts.append(miniature(ctx, area, w, h, kind))
        parts.append("</g>")
    return "".join(parts) + "</svg>"


def grid(option, key, ctx):
    rows = visual_plan.tracks(option[key])
    blocks = dict(regions(rows))
    out = [f'<div class="{key}" style="--cols:{len(rows[0])};--rows:{len(rows)}">']
    for label, area in blocks.items():
        position = "/".join(map(str, area))
        subject = "primary" if label == "主区" else "auxiliary"
        if ctx is None:
            out.append(
                f'<span class="legacy {subject}" style="grid-area:{position}">{e(label)}</span>'
            )
            continue
        item = ctx.views.get(label, {})
        kind = item.get("kind", "table")
        title = e(item.get("title", label))
        count = len(views.entries(ctx.panels[label]))
        counter = f'<span class="row-count">{count}</span>' if kind != "detail" else ""
        heading = f"<h3>{icon(views.ICONS[kind], 17)}<span>{title}</span>{counter}</h3>"
        raw = (
            ""
            if kind == "table"
            else f'<div class="data raw-data">{views.alternatives(ctx, label, lambda rows: panel_content(rows, ctx.locator, ctx))}</div>'
        )
        out.append(
            f'<div class="pane {subject} view-{kind}" role="region" aria-label="{title}" style="grid-area:{position}" tabindex="0">'
            f'{heading}<div class="data">{views.panel(ctx, label, panel_content)}</div>{raw}</div>'
        )
    out.append("</div>")
    if ctx and ctx.ids:
        # Explain which panels are linked to the actual selection. A partial
        # string match or a text-only pane does not imply a selectable record.
        out.append(f'<p class="linked current {key}-note">')
        for identity, index in ctx.ids.items():
            linked = [
                e(ctx.views[area].get("title", area))
                for area in blocks
                if area != "主区"
                and ctx.views.get(area, {}).get("kind", "table") != "table"
                and any(row[0] == identity for row in ctx.panels[area][1:])
            ]
            names = "、".join(linked) if linked else "此布局没有同时显示其他关联记录"
            out.append(f'<span data-ref="{index}">{e(identity)} · {names}</span>')
        out.append("</p>")
    elif ctx and ctx.locator:
        labels = [
            label
            for label in blocks
            if visual_plan.located(ctx.panels[label], ctx.locator)
        ]
        noun = "标准" if key == "grid" else "窄窗"
        positions = (
            "、".join(labels)
            if len(labels) > 1
            else ("仅主区，需另找相关依据" if labels == ["主区"] else "未找到关联区域")
        )
        out.append(
            f'<p class="linked {key}-note">{noun} · {e(ctx.locator)}　{e(positions)}</p>'
        )
    return "".join(out)


def map_plan(option, ctx, index):
    """Can all three layouts be compared without forcing text into slivers?"""
    guide = []
    zones = ["主区", *(area for area in ctx.panels if area != "主区")]
    key = ("one", "two", "three")[index]
    for variant, w, h in (("grid", 1440, 900), ("compact", 1024, 576)):
        rows = visual_plan.tracks(option[variant])
        ny, nx = len(rows), len(rows[0])
        tiles = []
        captions = {}
        for area, (a, b, c, d) in regions(rows):
            n = zones.index(area) + 1
            width = w * (d - b) / nx
            height = h * (c - a) / ny
            item = ctx.views.get(area, {})
            kind = item.get("kind", "table")
            name = e(item.get("title", area))
            role = (
                "front" if area == "主区" else "sound" if kind == "timeline" else "back"
            )
            measured = f"{round(width)} × {round(height)}"
            title = name if len(name) <= 8 else ""
            tiles.append(
                f'<span class="{role}" data-zone="{n}" style="grid-area:{a}/{b}/{c}/{d}">'
                f"<b>{n}</b><strong>{icon(views.ICONS[kind], 20)}{title}</strong></span>"
            )
            captions[n] = (
                f'<li data-zone="{n}"><b>{n}</b>{icon(views.ICONS[kind], 16)}<span>{name}</span><small>{measured}</small></li>'
            )
        matrix = f'<span class="map-cells" aria-hidden="true" style="--cols:{nx};--rows:{ny};aspect-ratio:{w}/{h}">{"".join(tiles)}</span>'
        guide.append(
            f'<div class="map-{variant}"><label for="{key}" title="放大方案 {"ABC"[index]}">{matrix}</label><ol>{"".join(captions[k] for k in sorted(captions))}</ol></div>'
        )
    return '<div class="map-plan">' + "".join(guide) + "</div>"


def comments(plan, ctx):
    lines = []
    if ctx and ctx.locator:
        hits = sum(
            ctx.locator in row for row in visual_plan.records(ctx.panels["主区"])
        )
        if hits > 1:
            lines.append(
                f'<p class="ambiguous"><b>复核定位</b>　主区有 {hits} 行包含同一标识「{e(ctx.locator)}」。确认应同时更新这些行，或增加版本、轨道等标识。</p>'
            )
    for index, opt in enumerate(plan["options"]):
        note = ""
        if ctx:
            wide, compact = (
                {x for row in visual_plan.tracks(opt[k]) for x in row}
                for k in ("grid", "compact")
            )
            if wide - compact:
                missing = e("、".join(sorted(wide - compact)))
                note = f"<small>窄窗未展示「{missing}」，复核返回入口和原选择。</small>"
        lines.append(
            f"<div><b>方案 {'ABC'[index]}</b><p>{e(opt['tradeoff'])}{note}</p></div>"
        )
    lines.append(
        f'<div class="rationale"><b>初选 {"ABC"[plan["choice"] - 1]}</b><p>{e(plan["reason"])}</p></div>'
    )
    return (
        '<details class="tradeoffs"><summary>'
        + icon("message-square-text")
        + "查看方案取舍"
        + icon("chevron-down", 16)
        + "</summary>"
        '<div class="decisions">' + "".join(lines) + "</div></details>"
    )


def variant(option, index, ctx, selected):
    key = ("one", "two", "three")[index]
    title = f"方案 {'ABC'[index]}"
    small = thumbnail(option, "compact", ctx) if ctx else ""
    flag = " checked" if selected else ""
    return (
        f'<label class="choice"><input type="radio" name="plan" id="{key}" aria-label="{title}"{flag}>'
        f'<span class="mini">{thumbnail(option, "grid", ctx)}{small}</span>'
        f'<span class="variant-name">{title}</span></label>'
    )


def controls(ctx):
    if ctx is None:
        return ""
    locate = ""
    if ctx.ids:
        locate = (
            f'<label class="tool locate"><input type="checkbox" id="spot" aria-label="突出所选">'
            f"{icon('scan', 17)}<span>突出所选</span></label>"
        )
    elif ctx.locator:
        locate = (
            f'<label class="tool locate"><input type="checkbox" id="locate" aria-label="标记关联位置">'
            f"{icon('scan', 17)}<span>标记关联位置</span></label>"
        )
    if any(view.get("kind") != "table" for view in ctx.views.values()):
        locate += (
            f'<label class="tool raw"><input type="checkbox" id="raw" aria-label="原表对照">'
            f"{icon('table-2', 16)}原表对照</label>"
        )
    if ctx.views:
        locate += (
            '<label class="tool density" title="缩短行距，查看同屏可比较的记录">'
            f'<input type="checkbox" id="dense">{icon("list", 16)}紧凑</label>'
        )
    pixel = " checked" if not ctx.views else ""
    return (
        f'<div class="tools"><fieldset class="segment"><legend class="sr">窗口尺寸</legend>'
        f'<label><input type="radio" name="size" id="wide" checked>{icon("monitor", 16)}标准<small>1440 × 900</small></label>'
        f'<label><input type="radio" name="size" id="narrow">{icon("laptop", 16)}窄窗<small>1024 × 576</small></label></fieldset>'
        f'<div class="group">{locate}<label class="tool pixels"><input id="pixels" type="checkbox"{pixel}>'
        f"{icon('maximize-2', 16)}原尺寸</label></div></div>"
    )


def compare(plan, specimen, blind, proof=""):
    ctx = (
        views.context(specimen, "" if blind else specimen.get("locator", ""))
        if specimen
        else None
    )
    options = plan["options"]
    focus = bool(ctx and ctx.views)
    menu = "".join(
        variant(opt, i, ctx, focus and i == 0) for i, opt in enumerate(options)
    )
    default = "" if focus else " checked"
    rail = (
        f'<aside class="switchboard"><fieldset class="chooser"><legend class="sr">布局方案</legend>{menu}'
        f'<label class="choice all-choice"><input type="radio" name="plan" id="all"{default}>{icon("layout-grid", 17)}三案总览</label></fieldset>'
        "</aside>"
    )
    deck = []
    for i, option in enumerate(options):
        cells = grid(option, "grid", ctx)
        if ctx:
            cells += grid(option, "compact", ctx)
        overview = map_plan(option, ctx, i) if focus else ""
        deck.append(
            f'<article class="card"><h2 id="variant-{i}">方案 {"ABC"[i]}</h2>'
            f'{overview}<div class="wire" tabindex="0" role="group" aria-labelledby="variant-{i}">{cells}</div></article>'
        )
    keys, styles = views.binding(ctx) if ctx else ("", "")
    if focus:
        for n in range(1, len(ctx.panels) + 1):
            zone = f'[data-zone="{n}"]'
            styles += (
                f".desk:has({zone}:hover) {zone}"
                + "{box-shadow:inset 0 0 0 2px var(--bright);border-radius:6px}"
            )
    task = e(specimen["task"]) if ctx else "比较三种工作区结构"
    note = (
        "选中一条记录，切换方案时保留该项。"
        if keys
        else "比较任务所需的信息能否同时看见。"
    )
    if ctx and ctx.changed:
        note = "切换条件，对照样片预设的变化。"
    overview_note = (
        '<p class="guide-all">悬停查看同一区域，点选布局放大。尺寸为网格估算值，单位为像素。</p>'
        if focus
        else ""
    )
    instructions = (
        '<div class="assignment"><h1>' + task + "</h1>"
        '<p class="guide-single">'
        + note
        + (" 原尺寸支持画面内滚动。" if ctx else "")
        + "</p>"
        + overview_note
        + "</div>"
    )
    if ctx and ctx.changed:
        first, second = map(e, specimen["change"]["labels"])
        picker = (
            f'<fieldset class="segment scenario"><legend class="sr">切换条件，核对预期变化</legend>'
            f'<label><input type="radio" name="scenario" id="initial" checked>{first}</label>'
            f'<label><input type="radio" name="scenario" id="revised">{second}</label></fieldset>'
        )
        instructions = f'<div class="scenario-title">{instructions}{picker}</div>'
    detail = "" if blind else comments(plan, ctx)
    foot = "适应预览用于比较结构，尺寸和交互以实际软件为准。"
    extra = " rich" if focus else ""
    return (
        f'<main class="desk{extra}"><style>{styles}</style>{keys}<div class="work">'
        f'{instructions}<div class="dock">{rail}{controls(ctx)}</div>'
        f'<div class="plans">{"".join(deck)}</div>'
        f"{detail}{proof}<footer>{foot}</footer></div></main>"
    )


PHASES = {
    "before": "变更前",
    "after": "变更后",
    "error": "拒绝错误输入",
    "recovered": "纠正后",
}


def state_labels(states, images):
    """Use four different real captures in order, and never infer a state from a title."""
    if not isinstance(states, dict):
        return {}
    iterator = iter(images)
    labels = {}
    for phase, title in PHASES.items():
        filename = states.get(phase)
        if (
            not isinstance(filename, str)
            or filename in labels
            or filename not in iterator
        ):
            return {}
        labels[filename] = title
    return labels


def platform_labels(case, scope):
    # A gallery is useful even before the reviewer finishes a native record.
    # Ignore incomplete or stale notes. Paths always come from the manual.
    if not scope.visual or not (case / "platform.json").is_file():
        return {}
    try:
        record = load(checked(case, "platform.json"))
    except (OSError, ValueError):
        return {}
    if not isinstance(record, dict) or record.get("stamp") != scope.stamp:
        return {}
    visual = record.get("visual")
    return (
        state_labels(visual.get("states"), scope.images)
        if isinstance(visual, dict)
        else {}
    )


def reel():
    """Read original images lazily. No field values, input steps or selectors."""
    return f"""
<dialog class="reel" aria-labelledby="reel-label">
 <div class="reel-bar">
   <div class="reel-title">{icon("panels-top-left")}<h2 id="reel-label">逐帧核对</h2><span id="reel-number"></span></div>
   <div class="reel-tools">
    <button id="reel-width" class="btn" type="button"></button>
    <button id="reel-scale" class="btn" type="button" aria-pressed="false">{icon("maximize-2", 16)}原尺寸</button>
    <button id="reel-close" class="btn" type="button" aria-label="关闭逐帧核对" autofocus>{icon("x", 18)}</button>
   </div>
 </div>
 <div class="reel-body">
  <div class="reel-index" role="group" aria-label="选择要检查的画面"></div>
  <div class="reel-stage">
   <div class="reel-data"><strong id="reel-scene"></strong><span id="reel-summary"></span></div>
   <div class="reel-screen" tabindex="0" role="region" aria-label="截图，可滚动查看原尺寸">
    <div class="reel-image"></div>
   </div>
   <div class="reel-controls">
     <div class="group"><button id="reel-back" type="button" class="btn">上一幕</button>
     <button id="reel-next" type="button" class="btn">下一幕</button></div>
     <div class="group"><button id="reel-pin" type="button" class="btn">{icon("layers", 16)}设为参照</button>
     <button id="reel-peek" type="button" aria-pressed="false" class="btn" disabled>切到参照</button></div>
   </div>
   <p class="reel-status" role="status"></p>
  </div>
 </div>
</dialog>"""


def scene_hints(scenes):
    """Business names are useful navigation. Never echo actions or assertion values."""
    result = []
    for scene in scenes:
        items = list(dict.fromkeys(scene.get("features", [])))
        summary = "、".join(items)
        if not summary and scene.get("visual_only"):
            summary = "界面状态"
        result.append(summary)
    return result


def pictures(base, case, rows, states, hints):
    prefix = case.relative_to(base).as_posix()
    out = []
    for i, (title, paths) in enumerate(rows, 1):
        layout = "pair" if len(paths) == 2 else "one"
        figures = []
        for caption, path in paths:
            checked(case, path)
            ref = quote(prefix + "/" + path)
            dimensions = ""
            if layout == "pair":
                dimensions = (
                    'width="1440" height="900" '
                    if path.startswith("images/")
                    else 'width="1024" height="576" '
                )
            figures.append(
                f"<figure><figcaption>{e(caption)}{icon('expand', 15)}</figcaption>"
                f'<a href="{ref}"><img {dimensions}alt="第 {i} 项 {e(caption)}原图" loading="lazy" src="{ref}"></a></figure>'
            )
        label = states.get(paths[0][1].removeprefix("images/"))
        tag = " data-phase" if label else ""
        hint = (
            f'<p class="jobs">{e(hints[i - 1])}</p>' if hints and hints[i - 1] else ""
        )
        caption = f'<span class="phase">{e(label)}</span>' if label else ""
        out.append(
            f'<section id="scene-{i}"{tag}><h2><b>{i:02}</b><span>{e(title)}</span>{caption}</h2>{hint}'
            f'<div class="{layout}">{"".join(figures)}</div></section>'
        )
    return "".join(out)


def gallery(base, case, rows, platform, states=None, hints=None):
    """A contact sheet and a scene index over the exact same verified files."""
    modes = (
        [("single", "逐场查看", "eye"), ("wide", "全部总览", "layout-grid")]
        if platform
        else [
            ("single", "逐场对照", "columns-2"),
            ("wide", "标准总览", "monitor"),
            ("compact", "窄窗总览", "laptop"),
        ]
    )
    states = states or {}
    items = []
    for key, title, pictogram in modes:
        flag = "checked" if key == "single" else 'class="overview"'
        items.append(
            f'<label><input type="radio" name="view" id="{key}" {flag}>{icon(pictogram, 16)}{title}</label>'
        )
    control = ""
    if states and len(rows) > len(states):
        control = f'<label class="tool"><input type="checkbox" id="transition">{icon("list-filter", 17)}只看联动四幕</label>'
    if states:
        story = (
            f'<label class="tool story" title="隐藏场景名称与判断，只看动作前后的画面">'
            f'<input id="story" type="checkbox">{icon("eye", 17)}隐去说明</label>'
        )
        control = f'<div class="group">{control}{story}</div>'
    start = f'<button type="button" id="reel-open" class="btn" hidden>{icon("scan", 16)}逐帧核对</button>'
    nav = []
    for i, (title, paths) in enumerate(rows, 1):
        tag = " data-phase" if paths[0][1].removeprefix("images/") in states else ""
        nav.append(
            f'<a href="#scene-{i}"{tag}><b>{i:02}</b><span>{e(title)}</span></a>'
        )
    return (
        f'<div class="tools"><fieldset class="segment"><legend class="sr">查看方式</legend>{"".join(items)}</fieldset>{control}{start}</div>'
        f'<p class="story-hint">看完四张图，能说出改了哪一项、哪里被拒绝、纠正后从哪继续吗？再打开说明核对。</p>'
        f'<div class="contact"><nav aria-label="实图索引"><h2>场景目录</h2>{"".join(nav)}</nav>'
        f'<div class="views">{pictures(base, case, rows, states, hints)}</div></div>{reel()}'
    )


def publish(base, name, raw):
    """Immutable filenames prevent replacing an annotated copy."""
    data = raw.encode("utf-8")
    sha = sha256(data).hexdigest()
    target = base / f"{name}-{sha[:12]}.html"
    if target.exists() or target.is_symlink():
        need(
            not link(target) and target.is_file() and digest(target) == sha,
            "本地评审页已有修改，保留原件",
        )
    else:
        with target.open("xb") as handle:
            handle.write(data)
    return target


def identity_proof(plan):
    """Use only the checked project values. Never infer them from a title or its type."""
    import art

    values = plan["identity"]
    art.validate(values)
    import adaptive

    fit = adaptive.derive(plan)
    space = f"<p>{e(fit.describe())}</p>" if fit else ""
    labels = {
        "surface": "工作面",
        "on_surface": "正文",
        "primary": "主操作",
        "on_primary": "主操作文字",
        "error": "错误文字",
        "focus": "焦点外框",
    }
    swatches = "".join(
        f'<li><span style="--swatch:{values[key]}"></span>{caption}<code>{values[key]}</code></li>'
        for key, caption in labels.items()
    )
    order = [
        f"{title} {art.contrast(values[fg], values[bg]):.2f}∶1"
        for fg, bg, _, title in art.PAIRS
    ]
    note = f"{e(values['font'])} · 字号 {values['size']}，行高 {values['line']}，组内间距 {values['gap']}，控件圆角 {values['radius']}"
    card = (
        f'<details class="tradeoffs palette"><summary>{icon("palette")}项目用色与排版{icon("chevron-down", 16)}</summary>'
        f"<div><ul>{swatches}</ul><p>{note}</p><p>{'　'.join(order)}</p>"
        f"{space}<small>试排使用本机可用字体。色彩比值只对应指定的四组纯色，成品的主题、缩放与控件状态另核。</small>{art.role_preview(plan)}</div></details>"
    )
    control = (
        f'<label class="tool" title="切换当前样片的项目样式与中性样式">'
        f'<input type="checkbox" id="identity" checked aria-label="项目样式">{icon("swatch-book")}'
        '<span class="tool-caption">项目样式</span></label>'
    )
    return control, card, art.css(values) + ui.asset("identity.css")


def layout_page(visual, *, modern, blind, example=False, existing=False, tune=False):
    visual_plan.validate_layout(visual, modern=modern, distinct=not existing)
    specimen = visual["specimen"] if modern else None
    choice = visual.get("choice")
    notes = [visual.get("reason"), *(o.get("tradeoff") for o in visual["options"])]
    # The absence of an editorial decision must never hold up the first comparison.
    blind = blind or not (
        type(choice) is int
        and 1 <= choice <= 3
        and all(isinstance(s, str) and s.strip() for s in notes)
    )
    head = specimen["task"] if modern else "工作区布局"
    tag = "匿名比选" if blind else "布局比选"
    extra = (
        f'<label class="tool" title="显示或收起方案栏"><input type="checkbox" id="focus" aria-label="收起方案栏">'
        f'{icon("columns-2")}<span class="tool-caption">方案栏</span></label><span class="sep"></span>'
    )
    label = ("虚构样片  /  " if example else "") + tag
    control, proof, custom = (
        identity_proof(visual)
        if modern and not blind and "identity" in visual
        else ("", "", "")
    )
    editor = ""
    if tune:
        need(modern and not blind and "identity" in visual,
             "试排需先确定布局、写清取舍和 visual.identity。匿名比选不加载项目样式。")
        from proofroom import panel

        editor = panel(visual["identity"])
        proof = proof.replace("项目用色与排版", "原始项目用色与排版", 1)
        custom += ui.asset("proofroom.css")
    top = ui.topbar("设计评审", badge=label, extra=control + extra)
    page = ui.document(
        "布局比选 · " + head,
        top + compare(visual, specimen, blind, proof) + editor,
        script_file="proofroom.js" if tune else None,
        css=ui.asset("workbench.css") + custom,
        body_class="layouts",
    )
    return page, blind


def preview(folder, sample, blind, *, source=None, images=None, task=None, tune=False):
    """Review a bundled example or one explicit local design. No other files are inspected."""
    from delivery import local_folder

    dest = local_folder(Path.cwd() / folder)
    need(not tune or (images is None and not blind), "试排只用于已定案布局，不能修改实图或匿名比选")
    if images is not None:
        import screenshot_compare

        need(source is None and not sample, "请选择一类输入")
        raw = screenshot_compare.build(images, task, blind)
        dest.mkdir(parents=True, exist_ok=True)
        return publish(dest, "实图对照", raw)
    need(task is None, "--task 只用于比较已有实图。布局样片的任务写在 specimen.task。")
    if source is not None:
        path = Path.cwd() / source
        parent = local_folder(path.parent)
        need(
            not sample and path.suffix.lower() == ".json",
            "请选择一份脱敏布局 JSON 或内置样片",
        )
        data = load(checked(parent, path.name))
        need(isinstance(data, dict), "布局文件应是 JSON 对象")
        visual = data.get("visual", data)
    else:
        sample = sample or "captions"
        need(sample in {"captions", "changes", "path"}, "未知的预览样片")
        visual = json.loads(ui.asset(f"{sample}.json"))
    raw, _ = layout_page(
        visual,
        modern=True,
        blind=blind,
        example=source is None,
        existing=source is not None,
        tune=tune,
    )
    dest.mkdir(parents=True, exist_ok=True)
    return publish(dest, "布局比选示例" if source is None else "布局比选", raw)


def sheet(base, plan, case, layout, platform, *, blind=False, tune=False):
    need(not tune or layout and not blind, "试排只用于已定案的 --layout，不与 --blind 同用")
    import flow

    need(not (layout and platform), "比较规划线框用 --layout，不同时指定平台实图")
    need(not blind or layout, "--blind 仅用于 --layout 布局比选")
    if layout:
        spec, modern = flow.plan_spec(plan)
        need(spec.get("edition") == 4, "只有 V4 及以后的计划有三种线框")
        page, anonymous = layout_page(spec.get("visual"), modern=modern, blind=blind, tune=tune)
        return publish(base, "布局比选" if anonymous else f"布局比选-{plan.name}", page)
    if platform:
        import platform_review

        spec_file, _ = flow.platform_spec(base, plan)
        scope = platform_review._inspect(case, spec_file)
        cfg = load(checked(case, "project.json"))
        rows = [
            (ch["title"], [("原生界面", "images/" + ch["image"])])
            for ch in cfg["manual"]["chapters"]
        ]
        evidence = scope.images
        states = platform_labels(case, scope)
    else:
        cfg, _, scenes, files, stamp = flow.inputs(base, plan, case)
        proof = flow.check_probe(case, scenes, stamp, files, **flow.profile_args(plan))
        rows = [
            (
                s["flow"],
                [
                    ("标准窗口  ·  1440 × 900", "images/" + s["file"]),
                    ("窄窗口  ·  1024 × 576", "screens/1024-" + s["file"]),
                ],
            )
            for s in scenes
        ]
        evidence = proof["proof"]
        order, observed = visual_plan._evidence(scenes)
        states = state_labels(observed, order)
    name = cfg["name"]
    hints = None if platform else scene_hints(scenes)
    body = gallery(base, case, rows, platform, states, hints)

    tag = flow.hash_data(evidence)[:12]
    top = ui.topbar(
        "设计评审",
        badge="界面实图",
        extra=f'<span class="id-tag">{tag}</span><span class="sep"></span>',
    )
    content = (
        f'<main class="gallery"><header><h1>{e(name)}</h1>'
        f"<p>{len(rows)} 个场景。点图查看原件，核对选择、反馈和纠错。</p></header>{body}"
        "<footer>本地实图可能含敏感信息。资料变化后重新生成，请勿对外发送。</footer></main>"
    )
    page = ui.document(
        "界面核对 · " + name,
        top + content,
        css=ui.asset("gallery.css") + ui.asset("reel.css"),
        body_class="screens",
        script_file="reel.js",
    )
    return publish(base, f"界面核对-{plan.name}", page)
