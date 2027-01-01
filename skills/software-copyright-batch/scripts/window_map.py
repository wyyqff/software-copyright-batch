"""Render only redacted geometry from window_fit. No screenshot or DOM access."""

from html import escape


STYLE = """
*{box-sizing:border-box}
:root{color-scheme:light dark;--paper:#fff;--ink:#242622;--sub:#585e62;--rule:#c9cfce;
--blue:#175c86;--red:#af3520;--shade:#eff2f1;--box:#929c99}
@media(prefers-color-scheme:dark){
 :root{--paper:#1e2222;--ink:#f0f3ef;--sub:#b3c0bc;--rule:#48504f;--blue:#84cdf8;
 --red:#ff9f83;--shade:#292f31;--box:#95a6a7}
}
body{margin:0 auto;max-width:1220px;padding:clamp(16px,4vw,46px);background:var(--paper);
color:var(--ink);font:15px/1.6 "Segoe UI","Microsoft YaHei UI",sans-serif;font-variant-numeric:tabular-nums}
h1,h2,h3,p,figure{margin:0}
h1{font-size:clamp(22px,3vw,30px)}
h2{font-size:19px}
h3{font-size:16px}
p,figcaption{color:var(--sub)}
section,article{border-top:1px solid var(--rule);padding:20px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,288px),1fr));gap:20px;margin:20px 0}
article .grid{margin:12px 0}
svg{width:100%;height:auto;max-height:320px;display:block;background:var(--shade);
     border:1px solid var(--rule);margin-top:6px}
article svg{height:132px;border:0}
rect{vector-effect:non-scaling-stroke;stroke:var(--box);fill:var(--box);fill-opacity:.12}
rect.a{stroke:var(--blue);fill:var(--blue);stroke-width:2}
rect.b{stroke:var(--ink);fill:none;stroke-width:2;stroke-dasharray:6 4}
rect.hit{stroke:var(--red);fill:var(--red);fill-opacity:.65;stroke-width:2}
strong{color:var(--red)}
.queue svg{height:168px;margin-bottom:8px}
.queue p{margin:.5em 0;overflow-wrap:anywhere}
.queue p:first-of-type{color:var(--ink)}
.queue rect.cut{stroke:var(--red);fill:none;stroke-width:3;stroke-dasharray:3 3}
@media(forced-colors:active){rect{stroke:CanvasText!important}rect.hit{fill:Highlight!important}}
"""


def _box(bounds, style):
    left, top, right, bottom = bounds
    if left >= right or top >= bottom:
        return ""
    return (
        f'<rect class="{style}" x="{left}" y="{top}" '
        f'width="{right-left}" height="{bottom-top}"/>'
    )


def _hit(pair):
    x, y, w, h = pair["intersection_px"]
    return _box((x, y, x + w, y + h), "hit")


def _figure(label, area, drawing):
    size = " ".join(str(x) for x in area)
    caption = escape(label)
    return (
        f'<figure><figcaption>{caption}</figcaption>'
        f'<svg role="img" aria-label="{caption}" viewBox="{size}">{drawing}</svg>'
        "</figure>"
    )


def _overview(window):
    w, h = window["pixels"]
    pairs = window.get("new_intersections", ())
    affected = {line for pair in pairs for line in pair["lines"]}
    drawing = "".join(
        _box(box, "a" if line in affected else "other")
        for line, box in window["boxes"].items()
    )
    drawing += "".join(_hit(pair) for pair in pairs)
    label = f"{window['phase']}　{w} × {h} px　{window['scale']}%"
    return _figure(label, (0, 0, w, h), drawing)


def _zoom(view, lines, pair=None):
    a, b = (view["boxes"][n] for n in lines)
    left, top = min(a[0], b[0]), min(a[1], b[1])
    width, height = max(a[2], b[2]) - left, max(a[3], b[3]) - top
    pad = max(4, max(width, height) // 30)
    area = (left - pad, top - pad, width + 2 * pad, height + 2 * pad)
    drawing = _box(a, "a") + _box(b, "b") + (_hit(pair) if pair else "")
    label = f"{view['phase']}　实线第 {lines[0]} 行　虚线第 {lines[1]} 行"
    return _figure(label, area, drawing)


def _queue(windows):
    if "queue" not in windows[0]:
        return ""
    from window_queue import describe

    panels = []
    for window in windows:
        report = window["queue"]
        clip = report["viewport_px"]
        heading = escape(window["phase"])
        panel = f"<h3>{heading}</h3>"
        if clip:
            drawing = ""
            for row in report["rows"]:
                if "visible_px" not in row:
                    continue
                drawing += _box(row["visible_px"], "other")
                for label in row["labels"]:
                    drawing += _box(label["rect_px"], "a" if label["intact"] else "cut")
            drawing += _box(clip, "b")
            x, y, right, bottom = clip
            pad = max(6, min(right - x, bottom - y) // 16)
            area = x - pad, y - pad, right - x + 2 * pad, bottom - y + 2 * pad
            region = "视口" if report["scope"] == "viewport" else "窗口"
            panel += _figure(f"{heading}{region}　{right-x} × {bottom-y} px", area, drawing)
        panel += "".join(f"<p>{escape(msg)}</p>" for msg in describe(report))
        panels.append("<div>" + panel + "</div>")
    return (
        '<section class="queue"><h2>相近项能否分清</h2>'
        '<p>长虚线标出比较范围，实线标出完整文字框，短虚线标出超出行或范围的文字框。'
        '按指定顺序找项，再按行号看原表。范围外的内容可能未画出。</p>'
        '<div class="grid">' + "".join(panels) + "</div></section>"
    )


def render(result):
    """Produce a local static HTML document. All labels are fixed or numeric."""
    base, *later = result["windows"]
    overview = "".join(_overview(view) for view in result["windows"])
    details = []
    for view in later:
        for pair in view.get("new_intersections", []):
            x, y, w, h = pair["intersection_px"]
            details.append(
                f"<article><h3>{escape(view['phase'])}　距左 {x}px、距上 {y}px"
                f"　<strong>交叠 {w} × {h} px</strong></h3>"
                '<div class="grid">'
                + _zoom(base, pair["baseline_lines"])
                + _zoom(view, pair["lines"], pair)
                + f"</div><p>{escape(pair['fix'])}</p></article>"
            )
    if not details:
        details.append(
            "<p>所比控件没有新增交叠记录。仍需核对缺失项、原有重叠和未采样的窗口宽度。</p>"
        )
    notes = "".join(f"<p>{escape(note)}</p>" for note in result["notes"])
    return f"""<!doctype html>
<html lang="zh-CN"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>窗口交叠定位</title><style>{STYLE}</style>
<body><main><h1>窗口交叠定位</h1>
<p>浅色轮廓是控件表里的可见范围。实心标记提示新增交叠，按原图像素回查。</p>
<div class="grid">{overview}</div>
{_queue(result["windows"])}
<section><h2>对照原表行号</h2>
<p>同一对控件用实线和虚线区分。下图各自放大，实际尺寸以原图为准。</p></section>
{''.join(details)}
<section><h2>复核范围</h2>{notes}
<p>仅示意控件外框，无法判断实际层次或点击结果。完整变化与缺失项见常规文字报告。</p>
</section></main></body></html>"""
