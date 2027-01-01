"""Local, script-free review sheets. No remote assets, raw samples or automatic grades."""

from hashlib import sha256
from html import escape as e
import re
from urllib.parse import quote

from batch import checked, digest, link, load, need
import visual_plan

STYLE = """
*{box-sizing:border-box}
html{color:#192e2c;background:#f3f6f5;font:16px/1.6 'Segoe UI','Microsoft YaHei UI','PingFang SC','Microsoft YaHei',sans-serif;
  line-break:strict;text-spacing-trim:space-first}
body{margin:0;overflow-wrap:anywhere;font-variant-numeric:tabular-nums}
main{max-width:1420px;margin:auto;padding:24px clamp(16px,4vw,56px) 42px}
header{padding-top:2px}
.top{display:flex;align-items:baseline;justify-content:space-between;gap:8px;flex-wrap:wrap;
  padding-bottom:12px;border-bottom:1px solid #bdccc7;color:#355750;font-size:14px;font-weight:600}
.top span:first-child{display:flex;align-items:center;gap:10px;letter-spacing:.06em;color:#14554b}
.top span:first-child:before{content:"";display:inline-block;width:16px;height:16px;
  border:1px solid currentColor;background:linear-gradient(90deg,transparent 30%,currentColor 30% 38%,transparent 38%),
  linear-gradient(currentColor 24%,transparent 24%);border-radius:2px}
.top span:last-child{color:#526963;font-weight:400;font-size:13px}
h1,h2,p{margin:0}
h1{font-size:clamp(22px,2.35vw,32px);font-weight:650;line-height:1.34;margin:22px 0 8px;text-wrap:balance}
h2{font-size:19px;font-weight:600}
header p{max-width:60em;color:#415c56}
b{color:#15534e}
.plans,.pair,.one{display:grid;gap:18px;margin:22px 0;align-items:start}
.plans{grid-template-columns:repeat(3,minmax(0,1fr))}
.pair{grid-template-columns:minmax(0,1.4fr) minmax(0,1fr)}
.one{grid-template-columns:minmax(0,1fr)}
.card,details{background:white;border:1px solid #cedad5;border-radius:8px}
.card{padding:14px;min-width:0}
figcaption,footer{color:#4d645e}
.wire{margin-top:14px;display:grid;grid-template-columns:repeat(var(--cols),minmax(0,1fr));grid-template-rows:repeat(var(--rows),minmax(46px,1fr));gap:5px;min-height:218px}
.wire span{display:grid;place-items:center;background:#ebefec;color:#415955;border-radius:3px;font-size:14px;padding:5px 2px;text-align:center}
.wire span.primary{background:#195d54;color:#fff;font-weight:700}
details{margin:18px 0;padding:14px 18px}
summary{cursor:pointer;color:#164c46;font-weight:600}
details p{margin:10px 0 0;max-width:56em}
section{margin:28px 0 18px;padding-top:20px;border-top:1px solid #bfcfc7}
section b{margin-right:12px}
.phase{display:inline-block;font-size:14px;color:#295951;margin-left:12px;padding-left:12px;border-left:1px solid #95b7ac}
section .pair,section .one{margin-top:10px}
figure{margin:0;min-width:0}
figure a{display:block;background:white;border:1px solid #c3cdc7;border-radius:4px;overflow:hidden}
figure img{display:block;width:100%;height:auto}
figcaption{font-size:14px;margin:0 0 7px}
a:hover{border-color:#165c55}
a:focus-visible,summary:focus-visible{outline:3px solid #985213;outline-offset:3px}
footer{border-top:1px solid #bccfc6;margin-top:28px;padding-top:14px;font-size:14px}
fieldset{display:none}
@supports selector(fieldset:has(input:checked)){
  fieldset{display:flex;flex-wrap:wrap;gap:6px;border:0;margin:20px 0 0;padding:0;min-inline-size:0}
  legend{padding:0 0 7px;font-size:14px;font-weight:600;color:#415951}
  label{display:flex;gap:8px;align-items:center;padding:8px 11px;min-height:39px;max-width:100%;font-size:14px;
    border:1px solid #bdcec6;border-radius:5px;cursor:pointer;background:white}
  label:hover{border-color:#155849;background:#f3fbf8}
  @media (prefers-reduced-motion:no-preference){label{transition:background-color .12s,border-color .12s}}
  input{width:16px;height:16px;flex-shrink:0;accent-color:#155849;margin:0}
  label:has(:checked){background:#e0eee9;border-color:#155849;color:#143d36}
  label:has(:focus-visible){outline:3px solid #985213;outline-offset:3px}
  fieldset:has(.overview:checked) + .views{
    display:grid;gap:24px 20px;margin-top:24px;grid-template-columns:repeat(auto-fill,minmax(min(300px,100%),1fr))}
  fieldset:has(.overview:checked) + .views section{margin:0;padding-top:10px;min-width:0}
  fieldset:has(.overview:checked) + .views h2{font-size:17px}
  fieldset:has(.overview:checked) + .views :is(.pair,.one){grid-template-columns:minmax(0,1fr);margin:4px 0}
  fieldset:has(#wide:checked) + .views .pair figure:last-child,
  fieldset:has(#compact:checked) + .views .pair figure:first-child,
  fieldset:has(#transition:checked) + .views section:not([data-phase]){display:none}
  @media(min-width:760px){
    fieldset:has(.overview:checked):has(#transition:checked) + .views{grid-template-columns:repeat(2,minmax(0,1fr))}
  }
}
@media(max-width:900px){.plans,.pair{grid-template-columns:minmax(0,1fr)}.wire{min-height:160px}}
@media print{section,.card{break-inside:avoid}body{background:white}details:not([open]){display:none}}
"""


LAYOUT_STYLE = """
main{max-width:1620px;--gutter:clamp(16px,4vw,56px);padding-inline:var(--gutter)}
.switches{display:flex;flex-wrap:wrap;gap:0 28px}
.card h2{display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:16px;color:#243f39}
  .card h2 small{font-size:13px;color:#55706a;font-weight:400}
  .card h2 small:last-child{display:none}
  .card{box-shadow:0 2px 4px rgb(33 65 59 / 4%)}
  .samples .plans .card{border-radius:10px}
  .samples .card h2{padding-bottom:10px}
  .samples .wire{margin-top:0}
  .samples .pane{border-radius:4px}
  .samples .pane h3{letter-spacing:.035em}
.plans .wire{display:block;min-height:0;overflow:auto;overscroll-behavior-inline:contain}
.wire:focus-visible,.pane:focus-visible{outline:3px solid #985213;outline-offset:-3px}
.grid,.compact{display:grid;gap:5px;grid-template-columns:repeat(var(--cols),minmax(0,1fr));
  grid-template-rows:repeat(var(--rows),minmax(84px,1fr));min-height:220px}
.compact{margin-top:12px}
.pane{overflow:auto;min-width:0;background:#f0f3f1;color:#384d49;line-height:22px;font-size:15px}
.pane h3{margin:0;background:#e1e9e5;padding:7px 10px;font:inherit;font-weight:600}
.pane.primary{background:#fff;box-shadow:inset 0 0 0 1px #a9c6bf;color:#152d28}
.primary h3{background:#195d54;color:white}
.pane p,.pane th,.pane td{padding:7px 10px;border-bottom:1px solid #dce6e1;text-align:start;vertical-align:top}
.pane table{border-collapse:collapse;width:100%;font:inherit}
.pane :is(td,th){text-wrap:balance}
.pane [data-keep]{white-space:nowrap}
.pane [data-number]{text-align:end;font-variant-numeric:tabular-nums}
.pane th{background:#e8f2ee;position:sticky;top:0;font-weight:600}
.pane tbody tr:hover{background:#f9f3e3}
.samples :is(.grid,.compact){height:clamp(270px,34vh,410px);grid-template-rows:repeat(var(--rows),minmax(0,1fr))}
.linked{display:none;color:#794015;font-size:14px;margin:10px 0 0}
@supports selector(fieldset:has(input:checked)){
  .samples:has(#wide:checked) .compact,.samples:has(#narrow:checked) .grid{display:none}
  .samples .compact{margin:0}
  .samples:has(#narrow:checked) h2 small:last-child{display:inline}
  .samples:has(#narrow:checked) h2 small:first-of-type{display:none}
  .samples:has(#all:checked) .plans{align-items:stretch}
  .samples:has(#all:checked) .card{display:grid;grid-template-rows:auto 1fr}
  .samples:has(#all:checked) .wire{display:grid;grid-template-columns:minmax(0,1fr);grid-template-rows:1fr auto}
  .samples:has(#all:checked) :is(.grid,.compact){
    height:auto;min-height:clamp(330px,42vh,470px);grid-template-rows:repeat(var(--rows),minmax(min-content,1fr))}
  .samples:has(#all:checked) .pane{font-size:14px;line-height:21px;min-height:min-content}
  .samples:has(#all:checked) .pane :is(h3,p,th,td){padding:6px}
  .samples:has(#all:checked) .pane table{table-layout:auto}
  @media(max-width:1150px){
    .samples:has(#all:checked) .plans{grid-template-columns:minmax(0,1fr)}
    .samples:has(#all:checked) :is(.grid,.compact){min-height:275px}
  }
  @media(min-width:1151px){
    .samples:has(#all:checked) .plans{gap:14px}
    .samples:has(#all:checked) .card{padding:12px}
    .samples:has(#all:checked) .pane :is(th,td){padding:6px 5px}
  }
  .samples:has(#one:checked) .card:not(:nth-child(1)),
  .samples:has(#two:checked) .card:not(:nth-child(2)),
  .samples:has(#three:checked) .card:not(:nth-child(3)){display:none}
  .samples:has([name=plan]:checked:not(#all)) .plans{
    grid-template-columns:minmax(0,1fr);margin-inline:calc(-1 * var(--gutter))}
  .samples:has([name=plan]:checked:not(#all)) .card{border-inline:0;border-radius:0;padding-inline:0}
  .samples:has([name=plan]:checked:not(#all)) :is(.card h2,.linked){padding-inline:var(--gutter)}
  .samples:has([name=plan]:checked:not(#all)) :is(.grid,.compact){margin-inline:auto}
  .samples:has([name=plan]:checked:not(#all)) .grid{width:1440px;height:900px}
  .samples:has([name=plan]:checked:not(#all)) .compact{width:1024px;height:576px}
  .samples:has(#locate:checked) [data-match]{background:#ffedc2;color:#59310d;outline:2px solid #a35b16;outline-offset:-2px}
  .samples:has(#locate:checked):has(#wide:checked) .grid-note,
  .samples:has(#locate:checked):has(#narrow:checked) .compact-note{display:block}
  label:has(#locate:checked){background:#ffedc2;color:#59310d;border-color:#a35b16}
  #locate{accent-color:#875021}
}
"""


_NUMBER = re.compile(
    r"[+−-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:\s?[a-zA-Z%°℃元件箱µμ毫米²³/]{1,5})?"
)
_SHORT = re.compile(r"[\u3400-\u9fff]{1,3}|[A-Za-z0-9:./+#-]{1,10}")


def panel_content(rows, locator=""):
    def marker(row):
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
            rendered.append(f"<{tag}{attrs}>{e(cell)}</{tag}>")
        return "".join(rendered)

    headings = cells(rows[0], True)
    records = "".join(f"<tr{marker(row)}>{cells(row)}</tr>" for row in rows[1:])
    return f"<table><thead><tr>{headings}</tr></thead><tbody>{records}</tbody></table>"


def grid(option, key, panels, locator=""):
    rows = visual_plan.tracks(option[key])
    regions = {}
    for i, row in enumerate(rows, 1):
        for j, label in enumerate(row, 1):
            regions.setdefault(label, []).append((i, j))
    out = f'<div class="{key}" style="--cols:{len(rows[0])};--rows:{len(rows)}">'
    for label, points in regions.items():
        ys, xs = zip(*points)
        area = f"{min(ys)}/{min(xs)}/{max(ys) + 1}/{max(xs) + 1}"
        kind = "primary" if label == "主区" else ""
        if panels is None:
            out += f'<span class="{kind}" style="grid-area:{area}">{e(label)}</span>'
        else:
            out += (
                f'<div class="pane {kind}" role="region" aria-label="{e(label)}" '
                f'style="grid-area:{area}" tabindex="0">'
                f"<h3>{e(label)}</h3>{panel_content(panels[label], locator)}</div>"
            )
    out += "</div>"
    if locator:
        labels = [
            label for label in regions if visual_plan.located(panels[label], locator)
        ]
        noun = "标准" if key == "grid" else "窄窗"
        if len(labels) < 2:
            positions = (
                "仅主区，需另找相关依据" if labels == ["主区"] else "未找到关联区域"
            )
        else:
            positions = "、".join(labels)
        out += f'<p class="linked {key}-note">{noun} · {e(locator)}　{e(positions)}</p>'
    return out


def compare(plan, specimen, blind):
    controls = locator = ""
    panels = None
    if specimen:
        panels = specimen["panels"]
        locator = "" if blind else specimen.get("locator", "")
        controls = """
        <div class="switches">
        <fieldset><legend>窗口尺寸</legend>
        <label><input type="radio" name="size" id="wide" checked>标准 1440 × 900</label>
        <label><input type="radio" name="size" id="narrow">窄窗 1024 × 576</label>
        </fieldset>
        <fieldset><legend>查看方式</legend>
        <label><input type="radio" name="plan" id="all" checked>三案总览</label>
        <label><input type="radio" name="plan" id="one">原尺寸 01</label>
        <label><input type="radio" name="plan" id="two">原尺寸 02</label>
        <label><input type="radio" name="plan" id="three">原尺寸 03</label>
        </fieldset>"""
        if locator:
            controls += (
                "<fieldset><legend>关联位置</legend><label>"
                '<input type="checkbox" id="locate">标记关联位置</label></fieldset>'
            )
        controls += "</div>"
    cards = []
    for n, option in enumerate(plan["options"], 1):
        content = grid(option, "grid", panels, locator)
        size = ""
        if panels is not None:
            content += grid(option, "compact", panels, locator)
            for key in ("grid", "compact"):
                rows = visual_plan.tracks(option[key])
                count = len({cell for row in rows for cell in row})
                size += f"<small>{count} 个区域</small>"
        cards.append(
            f'<article class="card"><h2 id="variant-{n}">方案 {n:02}{size}</h2>'
            f'<div class="wire" tabindex="0" role="group" aria-labelledby="variant-{n}">{content}</div></article>'
        )
    body = controls + '<div class="plans">' + "".join(cards) + "</div>"
    if specimen:
        body = '<div class="samples">' + body + "</div>"
    if blind:
        return body
    comments = ""
    if locator:
        hits = sum(locator in row for row in visual_plan.records(panels["主区"]))
        if hits > 1:
            comments += (
                f"<p><b>复核定位</b>　主区有 {hits} 行包含同一标识「{e(locator)}」。"
                "确认它们应当一起变化。若只操作一行，请加上轨道、版本或行号区分。</p>"
            )
    for n, opt in enumerate(plan["options"], 1):
        note = ""
        if specimen:
            wide, narrow = [
                {cell for row in visual_plan.tracks(opt[k]) for cell in row}
                for k in ("grid", "compact")
            ]
            if wide - narrow:
                hidden = e("、".join(sorted(wide - narrow)))
                note = f"　窄窗未展示「{hidden}」，复核返回入口和原选择。"
        comments += f"<p><b>方案 {n:02}</b>　{e(opt['tradeoff'])}{note}</p>"
    comments += f"<p><b>初选 {plan['choice']:02}</b>　{e(plan['reason'])}</p>"
    return body + f"<details><summary>查看原有取舍</summary>{comments}</details>"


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


def pictures(base, case, rows, states):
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
                f"<figure><figcaption>{e(caption)}</figcaption>"
                f'<a href="{ref}"><img {dimensions}alt="第 {i} 项 {e(caption)}原图" loading="lazy" src="{ref}"></a></figure>'
            )
        label = states.get(paths[0][1].removeprefix("images/"))
        tag = " data-phase" if label else ""
        caption = f'<span class="phase">{e(label)}</span>' if label else ""
        out.append(
            f"<section{tag}><h2><b>{i:02}</b>{e(title)}{caption}</h2>"
            f'<div class="{layout}">{"".join(figures)}</div></section>'
        )
    return "".join(out)


def gallery(base, case, rows, platform, states=None):
    """Switch between full evidence and a compact overview of the same local files."""
    modes = (
        [("single", "逐场查看"), ("wide", "全部总览")]
        if platform
        else [("single", "逐场对照"), ("wide", "标准总览"), ("compact", "窄窗总览")]
    )
    items = []
    for key, title in modes:
        flag = "checked" if key == "single" else 'class="overview"'
        items.append(
            f'<label><input type="radio" name="view" id="{key}" {flag}>{title}</label>'
        )
    if states and len(rows) > len(states):
        items.append(
            '<label><input type="checkbox" id="transition">只看联动四幕</label>'
        )
    return (
        "<fieldset><legend>查看方式</legend>" + "".join(items) + "</fieldset>"
        '<div class="views">' + pictures(base, case, rows, states or {}) + "</div>"
    )


def sheet(base, plan, case, layout, platform, *, blind=False):
    import flow

    need(not (layout and platform), "比较规划线框用 --layout，不同时指定平台实图")
    need(not blind or layout, "--blind 仅用于 --layout 布局比选")
    if layout:
        spec, modern = flow.plan_spec(plan)
        need(spec.get("edition") == 4, "只有 V4 计划有三种线框")
        visual = spec.get("visual")
        visual_plan.validate_layout(visual, modern=modern)
        specimen = visual["specimen"] if modern else None
        choice = visual.get("choice")
        notes = [visual.get("reason"), *(o.get("tradeoff") for o in visual["options"])]
        blind = blind or not (
            type(choice) is int
            and 1 <= choice <= 3
            and all(isinstance(s, str) and s.strip() for s in notes)
        )
        label = "布局比选"
        name = (
            specimen["task"]
            if modern
            else ("工作区布局" if blind else spec.get("name") or "工作区布局")
        )
        hint = (
            "比较同一份样片。切到原尺寸，核对任务所需的信息能否同时看到。窗口较窄时可在评审框内横向滚动。"
            if modern
            else "按同一任务比较三种布局。"
        )
        if not blind:
            hint += "先独立选择，再展开原有取舍。"
        body = compare(visual, specimen, blind)
        # In blind mode even the report identifier must be independent of the decision.
        evidence = [name, body]
    else:
        label = "界面核对"
        hint = "切到总览，比较各页的视觉重心和版面密度。逐场核对操作与纠错，点开原图检查文字和焦点。"
        if platform:
            import platform_review

            spec_file, _ = flow.platform_spec(base, plan)
            scope = platform_review._inspect(case, spec_file)
            cfg = load(checked(case, "project.json"))
            rows = [
                (ch["title"], [("原生实测", "images/" + ch["image"])])
                for ch in cfg["manual"]["chapters"]
            ]
            evidence = scope.images
            states = platform_labels(case, scope)
        else:
            cfg, _, scenes, files, stamp = flow.inputs(base, plan, case)
            proof = flow.check_probe(
                case, scenes, stamp, files, **flow.profile_args(plan)
            )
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
        body = gallery(base, case, rows, platform, states)
    tag = flow.hash_data(evidence)[:12]
    raw = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'self' file:; base-uri 'none'">
    <title>{label} · {e(name)}</title><style>{STYLE}{LAYOUT_STYLE if layout else ""}</style></head>
    <body><main><header><div class="top"><span>{label}</span><span>内部评审　{tag}</span></div>
    <h1>{e(name)}</h1><p>{hint}</p></header>{body}
    <footer>仅供本地复核，请勿外发。依据变更后请重新生成。</footer>
    </main></body></html>""".encode()
    # An immutable report name cannot accidentally replace a user's annotations.
    sha = sha256(raw).hexdigest()
    identity = "" if blind else f"{plan.name}-"
    target = base / f"{label}-{identity}{sha[:12]}.html"
    if target.exists() or target.is_symlink():
        need(
            not link(target) and target.is_file() and digest(target) == sha,
            "本地评审页已有修改，保留原件",
        )
    else:
        with target.open("xb") as handle:
            handle.write(raw)
    return target
