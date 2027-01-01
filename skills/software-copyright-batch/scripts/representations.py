"""Content-aware views for the same redacted rows. Never infer a data type from a label."""

import math
import re
from dataclasses import dataclass
from decimal import Decimal
from difflib import SequenceMatcher
from html import escape as e
from itertools import pairwise

from batch import need

ICONS = {
    "table": "table-2",
    "list": "list",
    "detail": "message-square-text",
    "timeline": "audio-lines",
    "bars": "chart-bar",
    "path": "compass",
    "compare": "file-diff",
}
OPTIONS = {
    "list": {"tones"},
    "detail": {"pair"},
    "bars": {"unit"},
    "path": {"unit", "ranges", "links"},
    "timeline": {"start", "end", "peaks"},
}
LINKED = {"list", "compare", "bars", "timeline", "path"}
COORDINATE = re.compile(r"[+-]?(?:\d{1,12}(?:\.\d{1,12})?|\.\d{1,12})", re.ASCII)
TONES = {"quiet", "success", "attention", "error"}
TIME = re.compile(r"(?:(\d{1,3}):)?(\d{1,3}):([0-5]\d(?:\.\d{1,3})?)")


def seconds(text):
    match = TIME.fullmatch(text) if isinstance(text, str) else None
    need(match, "时间轴使用完整分秒或时分秒，可保留至毫秒")
    hours, minutes, second = match.groups()
    need(hours is None or int(minutes) < 60, "时分秒中的分不能超过 59")
    return int(hours or 0) * 3600 + int(minutes) * 60 + float(second)


def entries(rows):
    return rows[1:] if len(rows[0]) > 1 else rows


def scenario(specimen):
    """Overlay the predicted effects of one assumption. Never mutate the original rows."""
    if "change" not in specimen:
        return {}
    choice = specimen["change"]
    need(
        isinstance(choice, dict) and set(choice) == {"labels", "cells"},
        "change 只需两种条件 labels 和对应的变化 cells",
    )
    labels = choice["labels"]
    need(
        isinstance(labels, list)
        and len(labels) == 2
        and all(isinstance(s, str) and s.strip() and len(s) <= 48 for s in labels)
        and labels[0].strip() != labels[1].strip(),
        "请给出两个不同的简短条件，不要写布局优劣",
    )
    cells = choice["cells"]
    need(isinstance(cells, list) and cells, "请提供条件改变时会变化的格子")
    result = {}
    seen = set()
    for cell in cells:
        need(
            isinstance(cell, list)
            and len(cell) == 4
            and all(isinstance(s, str) and s.strip() for s in cell),
            "每处变化依次填写区域、首列标识、列名和预期新值",
        )
        area, key, column, value = cell
        rows = specimen["panels"].get(area)
        need(
            rows
            and len(rows[0]) >= 2
            and column != rows[0][0]
            and rows[0].count(column) == 1,
            "变化只指向一列已有内容，不能改写首列标识或表头",
        )
        coords = (area, key, column)
        need(coords not in seen, "同一个格子只能指定一个预期新值")
        seen.add(coords)
        if area not in result:
            result[area] = [row.copy() for row in rows]
        targets = [r for r in result[area][1:] if r[0] == key]
        need(len(targets) == 1, f"请用「{area}」内唯一的首列标识定位变化")
        pos = rows[0].index(column)
        need(
            targets[0][pos].strip() != value.strip(),
            "预期新值与原值相同，请仅列出有变化的内容",
        )
        targets[0][pos] = value
    return result


def _check_layers(view, data, paired):
    """An overlay can refer to a real point or a supplied centre, never arbitrary SVG."""
    keys = {row[0] for row in data}
    unit = view.get("unit", "")
    need(isinstance(unit, str) and len(unit) <= 14, "请核对路径的平面单位")
    if "ranges" in view:
        need(unit.strip(), "有范围时须填写横纵坐标和半径共用的平面单位 unit")

    def coordinate(value):
        return isinstance(value, str) and COORDINATE.fullmatch(value)

    def point(value):
        return isinstance(value, str) and value in keys

    for group, fields in (("ranges", {"center", "radius"}), ("links", {"from", "to"})):
        if group not in view:
            continue
        items = view[group]
        need(isinstance(items, list) and items, f"{group} 应逐项列出，未使用时请省略")
        for item in items:
            need(
                isinstance(item, dict)
                and set(item) - {"when"} == fields | {"label"}
                and isinstance(item["label"], str)
                and item["label"].strip()
                and len(item["label"]) <= 48,
                f"请核对 {group} 的字段和简短图例 label",
            )
            if "when" in item:
                need(
                    paired and type(item["when"]) is int and item["when"] in (1, 2),
                    "仅在已有 change 的两种条件中可用 when，取整数 1 或 2",
                )
            if group == "links":
                a, b = item["from"], item["to"]
                need(
                    point(a) and point(b) and a != b, "假设连线需引用两个不同的现有点号"
                )
            else:
                centre, radius = item["center"], item["radius"]
                need(
                    point(centre)
                    or (
                        isinstance(centre, list)
                        and len(centre) == 2
                        and all(coordinate(n) for n in centre)
                    ),
                    "圆心 center 应引用点号或填写两个平面坐标",
                )
                need(coordinate(radius) and Decimal(radius) > 0, "半径应为正十进制文本")


def validate(specimen):
    changed = scenario(specimen)
    _validate(specimen, changed)
    if changed:
        panels = specimen["panels"]
        _validate({**specimen, "panels": panels | changed}, panels)


def _validate(specimen, other):
    """Old untyped samples keep their original cell semantics."""
    panels = specimen["panels"]
    views = specimen.get("views", {})
    need(
        isinstance(views, dict) and set(views) <= set(panels),
        "views 按 panels 中已有的区域名填写",
    )
    for area, item in views.items():
        need(
            isinstance(item, dict)
            and isinstance(item.get("kind"), str)
            and item["kind"] in ICONS,
            f"{area} 需使用支持的内容类型",
        )
        kind = item["kind"]
        need(
            set(item) <= {"kind", "title"} | OPTIONS.get(kind, set()),
            f"{area} 含有不符合该类型的字段",
        )
        label = item.get("title", area)
        need(
            isinstance(label, str) and label.strip() and len(label) <= 48,
            f"{area} 缺少简短区域标题",
        )
        if kind == "table":
            continue
        rows = panels[area]
        head, data = rows[0], rows[1:]
        need(data and len(head) >= 2, f"{area} 需要列名和数据行")
        if kind == "detail":
            need(area != "主区", "详情应对照主区中的对象，不能代替主区")
            if "pair" in item:
                pair = item["pair"]
                need(
                    isinstance(pair, list)
                    and len(pair) == 2
                    and all(
                        isinstance(k, str) and head[1:].count(k) == 1 and k != head[0]
                        for k in pair
                    )
                    and pair[0] != pair[1],
                    f"{area} 的 pair 需指定两个不同的详情列名",
                )
                need(
                    all(len(row[head.index(k)]) <= 650 for row in data for k in pair),
                    f"{area} 的并排文字每格最多 650 字",
                )
        if kind == "list":
            need(len(head) in (2, 3), f"{area} 列表依次填写标识、内容及可选状态")
            tones = item.get("tones", {})
            need(
                isinstance(tones, dict)
                and all(isinstance(v, str) and v in TONES for v in tones.values())
                and (
                    not tones
                    or (
                        len(head) == 3
                        and set(tones)
                        <= {row[2] for row in data + other.get(area, [])[1:]}
                    )
                ),
                f"{area} 只为样片已有状态指定 quiet、success、attention 或 error",
            )
        if kind == "compare":
            need(
                len(head) == 3 and all(len(s) <= 650 for row in data for s in row[1:]),
                f"{area} 应有标识、原值和修改值，单格最多 650 字",
            )
        if kind == "bars":
            need(
                len(head) == 2
                and all(
                    re.fullmatch(r"[+-]?\d{1,12}(?:\.\d{1,8})?", row[1], re.ASCII)
                    for row in data
                ),
                f"{area} 用标识和原始数值两列，单位另填",
            )
            unit = item.get("unit", "")
            need(isinstance(unit, str) and len(unit) <= 14, f"{area} 请核对单位")
        if kind == "path":
            need(
                len(head) in (3, 4)
                and all(COORDINATE.fullmatch(v) for row in data for v in row[1:3]),
                f"{area} 路径按标识、横坐标、纵坐标和可选段号填写，坐标为十进制数",
            )
            need(
                len({row[0].strip() for row in data}) == len(data)
                and all(row[0] == row[0].strip() for row in data),
                f"{area} 路径点的首列标识须唯一且没有首尾空白",
            )
            _check_layers(item, data, "change" in specimen)
        if kind == "timeline":
            need(len(head) == 2, f"{area} 应提供时码和事件名两列")
            stops = [seconds(row[0]) for row in data]
            need(
                all(b > a for a, b in pairwise(stops)),
                f"{area} 时码需按时间递增，不同轨道同一时码请分别展示",
            )
            if "start" in item:
                need(
                    seconds(item["start"]) <= stops[0],
                    f"{area} 的起点不能晚于第一个入点",
                )
            if "end" in item:
                need(
                    seconds(item["end"]) > stops[-1], f"{area} 的终点应晚于最后一个入点"
                )
            if "peaks" in item:
                samples = item["peaks"]
                need(
                    "end" in item
                    and isinstance(samples, list)
                    and 2 <= len(samples) <= 1200
                    and all(
                        type(k) in (float, int) and 0 <= k <= 1 and math.isfinite(k)
                        for k in samples
                    ),
                    f"{area} 的等距峰值须在 0 到 1 内且指定真实终点",
                )
    if views.get("主区", {}).get("kind") in LINKED:
        keys = [r[0] for r in panels["主区"][1:]]
        need(
            len(set(keys)) == len(keys) and all(s == s.strip() for s in keys),
            "主区首列标识须唯一，重名请使用组合标识",
        )
        for label, view in views.items():
            if view["kind"] == "detail":
                need(
                    any(row[0] in keys for row in panels[label][1:]),
                    f"{label} 首列未关联到主区的实际标识",
                )


@dataclass
class Context:
    panels: dict
    views: dict
    ids: dict
    locator: str
    changed: dict

    def scale(self, area):
        values = [
            float(row[1])
            for row in self.panels[area][1:] + self.changed.get(area, [])[1:]
        ]
        return min(0, *values), max(0, *values)

    def extent(self, area):
        x, y = [], []
        for revised, source in ((False, self.panels), (True, self.changed)):
            if area not in source:
                continue
            rows = source[area][1:]
            coords = _coordinates(rows)
            x.extend(p[0] for p in coords.values())
            y.extend(p[1] for p in coords.values())
            for circle in _active(self.views.get(area, {}), "ranges", revised):
                cx, cy = _centre(circle, coords)
                r = Decimal(circle["radius"])
                x.extend((cx - r, cx + r))
                y.extend((cy - r, cy + r))
        return min(x), min(y), max(x), max(y)

    def ref(self, row):
        return self.ids.get(row[0])

    def attrs(self, row):
        ref = self.ref(row)
        parts = [f' data-ref="{ref}"'] if ref is not None else []
        if self.locator and self.locator in row:
            parts.append(" data-match")
        return "".join(parts)

    def target(self, row, contents, cls):
        ref = self.ref(row)
        if ref is not None:
            return f'<label class="{cls} hit" for="track-{ref}"{self.attrs(row)}>{contents}</label>'
        return f'<div class="{cls}"{self.attrs(row)}>{contents}</div>'


def context(specimen, locator):
    panels, views = specimen["panels"], specimen.get("views", {})
    ids = {}
    if views.get("主区", {}).get("kind") in LINKED:
        # Finite, small samples. Outsize sets keep every record visible, without
        # expanding the selector list or hiding any evidence on page load.
        data = panels["主区"][1:]
        if 1 < len(data) <= 40:
            ids = {row[0]: i for i, row in enumerate(data)}
    changed = scenario(specimen)
    for area, view in views.items():
        if view["kind"] == "path" and any(
            "when" in item for k in ("ranges", "links") for item in view.get(k, [])
        ):
            # The consequence may change in a neighbouring panel only.
            # Keep two independently identifiable paths with the same coordinates.
            changed.setdefault(area, panels[area].copy())
    return Context(panels, views, ids, locator, changed)


def binding(ctx):
    """One selection for every viewport and layout. Only integer ids enter selectors."""
    if not ctx.ids:
        return "", ""
    controls = [
        '<fieldset class="record-switch sr"><legend>跟随对象，方向键切换</legend>'
    ]
    styles = []
    has_path = any(view["kind"] == "path" for view in ctx.views.values())
    for key, i in ctx.ids.items():
        start = " checked" if i == 0 else ""
        controls.append(
            f'<input type="radio" name="record" id="track-{i}" aria-label="跟随 {e(key)}"{start}>'
        )
        prefix = f".desk:has(#track-{i}:checked)"
        ref = f'[data-ref="{i}"]'
        if has_path:
            styles.extend(
                [
                    f"{prefix} .path-point{ref}" + "{z-index:2}",
                    f"{prefix} .path-point{ref}::before"
                    + "{width:13px;height:13px;background:var(--accent);"
                    + "box-shadow:0 0 0 2px var(--paper),0 0 0 5px var(--accent)}",
                    f"{prefix} .path-reading span:not({ref})" + "{display:none}",
                    f"{prefix}:has(#spot:checked) .path-point:not({ref})"
                    + "{opacity:.55}",
                ]
            )
        styles.extend(
            [
                f"{prefix} .hit{ref}"
                + "{background:var(--select);box-shadow:inset 3px 0 var(--accent)}",
                f"{prefix} .hit{ref} .stamp" + "{color:var(--accent);font-weight:650}",
                f"{prefix} .pin{ref}" + "{opacity:1;z-index:3}",
                f"{prefix} .tight .pin{ref} b" + "{display:block}",
                f"{prefix} .pin{ref} i" + "{width:2px;background:var(--play)}",
                f"{prefix} .pin{ref} b" + "{background:var(--play);color:#201a32}",
                f"{prefix} .pin{ref} em" + "{color:var(--play);font-weight:600}",
                f"{prefix}:has(#spot:checked) .data .hit:not({ref})" + "{opacity:.57}",
                f"{prefix}:has(#spot:checked) .pin:not({ref})" + "{opacity:.57}",
                f"{prefix}:has(#spot:checked) .data .hit:not({ref}):hover"
                + "{opacity:1}",
                f"{prefix} .linked span:not({ref})" + "{display:none}",
                f"{prefix} .detail-list .datum[data-ref]:not({ref})" + "{display:none}",
                f"{prefix} .detail-list:not(:has({ref})) .missing" + "{display:block}",
                f".desk:has(#track-{i}:focus-visible) .primary .hit{ref}"
                + "{outline:3px solid var(--outline);outline-offset:-3px}",
            ]
        )
    controls.append("</fieldset>")
    return "".join(controls), "\n".join(styles)


def badges(ctx, head, rows, view):
    out = []
    for row in rows:
        label = f'<span class="stamp">{e(row[0])}</span><span class="entry">{e(row[1])}</span>'
        if len(row) == 3:
            tone = view.get("tones", {}).get(row[2], "quiet")
            label += f'<span class="badge {tone}">{e(row[2])}</span>'
        out.append(ctx.target(row, label, "cue"))
    return '<div class="list-view">' + "".join(out) + "</div>"


def detail(ctx, head, rows, view):
    cards = []
    for row in rows:
        pair = view.get("pair", [])
        content = ""
        if pair:
            values = differences(
                *(row[head.index(k)] for k in pair), tags=("mark", "mark")
            )
            content = (
                '<div class="reading-pair">'
                + "".join(
                    f"<div><small>{e(k)}</small><b>{value}</b></div>"
                    for k, value in zip(pair, values, strict=True)
                )
                + "</div>"
            )
        fields = "".join(
            f"<div><dt>{e(name)}</dt><dd>{e(value)}</dd></div>"
            for name, value in zip(head[1:], row[1:], strict=True)
            if name not in pair
        )
        content += f"<dl>{fields}</dl>" if fields else ""
        # A note for a reference outside the selection must not be mistaken
        # for the current selection. Retain it as a separate, labelled note.
        kind = "datum" if not ctx.ids or ctx.ref(row) is not None else "unlinked"
        cards.append(
            f'<section class="{kind}"{ctx.attrs(row)}><h4>{e(head[0])}<b>{e(row[0])}</b></h4>{content}</section>'
        )
    return (
        '<div class="detail-list"><p class="missing">当前对象没有关联记录</p>'
        + "".join(cards)
        + "</div>"
    )


def differences(old, new, tags=("del", "ins")):
    result = [[], []]
    for op, i, j, x, y in SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        for index, (item, tag) in enumerate(((old[i:j], tags[0]), (new[x:y], tags[1]))):
            if item:
                text = e(item)
                result[index].append(
                    text if op == "equal" else f"<{tag}>{text}</{tag}>"
                )
    return tuple("".join(value) for value in result)


def compare(ctx, head, rows, view):
    collect = [
        '<div class="versions headings">'
        + "".join("<span>" + e(col) + "</span>" for col in head)
        + "</div>"
    ]
    for row in rows:
        old, new = differences(row[1], row[2])
        cells = f'<span class="stamp">{e(row[0])}</span><span>{old}</span><span>{new}</span>'
        collect.append(ctx.target(row, cells, "versions"))
    return "".join(collect)


def bars(ctx, head, rows, view):
    values = [float(row[1]) for row in rows]
    low, high = view["scale"]
    distance = high - low or 1
    origin = -low / distance * 100
    unit = e(view.get("unit", ""))
    out = [
        f'<div class="bar-head"><span>{e(head[0])}</span><span>{e(head[1])}</span></div>'
    ]
    for row, value in zip(rows, values, strict=True):
        x = min(value, 0) / distance * 100 + origin
        width = abs(value) / distance * 100
        mode = "minus" if value < 0 else "plus"
        line = (
            f'<span class="stamp">{e(row[0])}</span>'
            f'<span class="meter" style="--zero:{origin:.6f}%"><i class="{mode}" style="left:{x:.6f}%;width:{width:.6f}%"></i></span>'
            f"<strong>{e(row[1])}<small>{unit}</small></strong>"
        )
        out.append(ctx.target(row, line, "bar-line"))
    return "".join(out)


def _coordinates(rows):
    return {r[0]: (Decimal(r[1]), Decimal(r[2])) for r in rows}


def _centre(circle, coords):
    anchor = circle["center"]
    if isinstance(anchor, str):
        return coords[anchor]
    return Decimal(anchor[0]), Decimal(anchor[1])


def _active(view, group, revised):
    for item in view.get(group, []):
        if "when" not in item or item["when"] == (2 if revised else 1):
            yield item


def _projection(extent, width, height, rim):
    x0, y0, x1, y1 = extent
    scale = (
        min(
            (length - rim * 2) / float(span)
            for length, span in ((width, x1 - x0), (height, y1 - y0))
            if span
        )
        if x1 != x0 or y1 != y0
        else 1
    )

    def project(x, y):
        # Subtract before conversion so a short span at a large offset is not lost.
        return (
            width / 2 + float(x - (x0 + x1) / 2) * scale,
            height / 2 - float(y - (y0 + y1) / 2) * scale,
        )

    return project, scale


def path_shape(rows, extent, width, height, rim):
    """Fit both scenarios on a common Cartesian plane without folding gap edges."""
    project, _ = _projection(extent, width, height, rim)
    points = []
    strokes = []
    for i, row in enumerate(rows):
        x, y = project(Decimal(row[1]), Decimal(row[2]))
        start = i == 0 or row[3:] != rows[i - 1][3:]
        points.append((x, y, start))
        strokes.append(f"{'M' if start else 'L'}{x:.4f} {y:.4f}")
    return "".join(strokes), points


def path_layers(
    view, rows, extent, width, height, rim, *, revised=False, compact=False
):
    """SVG underlay in exactly the same frame as the supplied path. No extra edges."""
    if not (view.get("ranges") or view.get("links")):
        return ""
    coords = _coordinates(rows)
    project, scale = _projection(extent, width, height, rim)
    ink = "var(--stripe)" if compact else "var(--mark)"
    circle_width, link_width, dash = (0.8, 1, "2 2") if compact else (1.5, 2, "6 5")
    items = []
    for item in _active(view, "ranges", revised):
        x, y = project(*_centre(item, coords))
        radius = float(Decimal(item["radius"])) * scale
        items.append(
            f'<circle class="path-range" cx="{x:.4f}" cy="{y:.4f}" r="{radius:.9g}" '
            f'stroke="{ink}" fill="{ink}" fill-opacity=".11" stroke-width="{circle_width}" '
            'vector-effect="non-scaling-stroke"/>'
        )
    for item in _active(view, "links", revised):
        a, b = project(*coords[item["from"]]), project(*coords[item["to"]])
        items.append(
            f'<line class="path-assumption" x1="{a[0]:.4f}" y1="{a[1]:.4f}" '
            f'x2="{b[0]:.4f}" y2="{b[1]:.4f}" stroke-width="{link_width}" '
            f'stroke="{ink}" stroke-dasharray="{dash}" vector-effect="non-scaling-stroke"/>'
        )
    return "".join(items)


def _path_legend(view, revised):
    if not (view.get("ranges") or view.get("links")):
        return ""
    parts = ['<span class="path-original">实线 · 原路径</span>']
    for item in _active(view, "ranges", revised):
        anchor = item["center"]
        centre = "、".join(anchor) if isinstance(anchor, list) else anchor
        text = f"{item['label']} · 圆心 {centre} · 半径 {item['radius']} {view['unit']}"
        parts.append(f'<span class="path-area">{e(text)}</span>')
    for item in _active(view, "links", revised):
        text = f"假设 · {item['label']} · {item['from']} 与 {item['to']}"
        parts.append(f'<span class="path-link">{e(text)}</span>')
    return '<div class="path-legend">' + "".join(parts) + "</div>"


def path(ctx, head, rows, view):
    strokes, points = path_shape(rows, view["extent"], 600, 360, 16)
    revised = view.get("revised", False)
    overlay = path_layers(view, rows, view["extent"], 600, 360, 16, revised=revised)
    markers = []
    keys = []
    details = []
    for row, (x, y, start) in zip(rows, points, strict=True):
        ref = ctx.ref(row)
        tag = "label" if ref is not None else "span"
        target = f' for="track-{ref}"' if ref is not None else ""
        at = f"left:{x / 6:.6f}%;top:{y / 3.6:.6f}%"
        first = " begins" if start else ""
        caption = e(" · ".join(row))
        markers.append(
            f'<{tag} class="path-point{first}" style="{at}" title="{caption}"'
            f"{target}{ctx.attrs(row)}></{tag}>"
        )
        mark = f'<span class="stamp" title="{caption}">{e(row[0])}</span>'
        keys.append(ctx.target(row, mark, "path-key" + first))
        if ref is not None:
            details.append(f"<span{ctx.attrs(row)}>{caption}</span>")
    count = sum(start for _, _, start in points)
    heading = f"{e(head[1])} →　{e(head[2])} ↑"
    if view.get("unit"):
        heading += f"（{e(view['unit'])}）"
    readout = "".join(details)
    return (
        '<div class="path-view">'
        f'<div class="path-axis"><span>{heading}</span><b>等比例 · {count} 段</b></div>'
        '<div class="path-field"><div class="path-plane" aria-hidden="true">'
        '<svg viewBox="0 0 600 360" preserveAspectRatio="xMidYMid meet">'
        f'{overlay}<path d="{strokes}" vector-effect="non-scaling-stroke"/></svg>'
        f"{''.join(markers)}</div></div>"
        f"{_path_legend(view, revised)}"
        f'<div class="path-reading">{readout}</div>'
        f'<div class="path-keys">{"".join(keys)}</div></div>'
    )


def timeline(ctx, head, rows, view):
    # Event labels represent instants, not inferred durations. Only draw a
    # waveform if the sample supplied its own normalised peaks and end time.
    stamps = [seconds(row[0]) for row in rows]
    start = seconds(view["start"]) if "start" in view else stamps[0]
    end = seconds(view["end"]) if "end" in view else stamps[-1]
    span = end - start
    ticks = [100 * (s - start) / span if span else 50 for s in stamps]
    peaks = view.get("peaks")
    visual = ""
    if peaks:
        lines = []
        for n, p in enumerate(peaks):
            h = 44 * p
            if p:
                lines.append(f"M{n + 0.5} {50 - h:.2f}v{2 * h:.2f}")
        visual = (
            f'<svg class="wave" viewBox="0 0 {len(peaks)} 100" preserveAspectRatio="none" aria-hidden="true">'
            f'<path d="{"".join(lines)}" stroke="currentColor" stroke-width=".65" stroke-linecap="round" fill="none"/></svg>'
        )
    points = []
    for row, x in zip(rows, ticks, strict=True):
        name = e(" · ".join(row))
        ref = ctx.ref(row)
        tag = "label" if ref is not None else "span"
        target = f' for="track-{ref}"' if ref is not None else ""
        points.append(
            f'<{tag} class="pin" style="left:{x:.6f}%"{ctx.attrs(row)}{target} title="{name}"><i></i><b>{e(row[0])}</b><em>{e(row[1])}</em></{tag}>'
        )
    # The shared legend keeps close timestamps distinguishable even when their
    # labels cannot fit above the waveform without inventing time gaps.
    text = max(len(row[0]) for row in rows)
    gap = min((b - a for a, b in pairwise(ticks)), default=100)
    width = max(280, (text * 8 + 24) * 100 / max(gap, 0.001))
    crowded = width > 1600
    # Short captions can sit on the actual mark. In a dense view the index
    # remains independent without implying that a caption is a time interval.
    spread = gap >= 12.5 and text <= 8 and all(len(row[1]) <= 5 for row in rows)
    klass = " tight" if crowded else " spread" if spread else ""
    accessible = "".join(
        ctx.target(row, f'<span class="stamp">{e(row[0])}</span> {e(row[1])}', "event")
        for row in rows
    )
    return (
        f'<div class="track{klass}"><div class="rail" style="min-width:{min(width, 1600):.0f}px">'
        f'{visual}{"".join(points)}</div></div><div class="events"><span class="event-title">片段索引</span>{accessible}</div>'
    )


RENDER = {
    "list": badges,
    "detail": detail,
    "bars": bars,
    "path": path,
    "compare": compare,
    "timeline": timeline,
}


def alternatives(ctx, area, render, tag="div"):
    initial = render(ctx.panels[area])
    if area not in ctx.changed:
        return initial
    revised = render(ctx.changed[area])
    return (
        f'<{tag} class="scenario-first">{initial}</{tag}>'
        f'<{tag} class="scenario-second">{revised}</{tag}>'
    )


def panel(ctx, area, table):
    item = ctx.views.get(area, {})
    kind = item.get("kind", "table")
    if kind == "table":
        return alternatives(ctx, area, lambda rows: table(rows, ctx.locator, ctx))
    if kind == "bars":
        item = {**item, "scale": ctx.scale(area)}
    if kind == "path":
        extent = ctx.extent(area)

        def draw(rows):
            view = {**item, "extent": extent, "revised": rows is ctx.changed.get(area)}
            return path(ctx, rows[0], rows[1:], view)

        return alternatives(ctx, area, draw)
    return alternatives(
        ctx, area, lambda rows: RENDER[kind](ctx, rows[0], rows[1:], item)
    )
