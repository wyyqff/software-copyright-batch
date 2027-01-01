"""Compare row identity in recorded scroll clips. No source text leaves this module."""

from collections import defaultdict

_HINTS = {
    "unknown_viewport": "视口标识缺失或重复，无法判断内部可见范围。",
    "outside_viewport": "视口整体在窗口外。",
    "missing": "原表中没有该项，核对折叠、滚动和列表虚拟化。",
    "ambiguous": "行标识重复，先按对象分配稳定标识。",
    "outside": "行在视口之外，检查滚动锚点。",
    "partial": "只能看到部分行，检查当前项和操作入口。",
    "ambiguous_label": "标识文字重复采集，核对模板实例。",
    "label_cut": "部分标识文字跨出行或视口，优先保留差异段。",
    "no_label": "没有完整的标识文字框，需对照原图。",
    "narrow_label": "同一标识文字框变窄且未增高，查原图中差异段有无省略。",
    "no_name": "行名称为空，核对辅助技术能否分辨。",
    "state_hidden": "状态缺失或不完整，检查状态列与滚动位置。",
    "state_changed": "状态读数有变，核对选择和待处理项是否仍属于原对象。",
    "label_changed": "行内完整标识读数有变，核对同一项的关键信息。",
}


def _rect(control):
    x, y, w, h = control.rect
    return x, y, x + w, y + h


def _clip(a, b):
    edges = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    if edges[0] < edges[2] and edges[1] < edges[3]:
        return edges
    return None


def _text(control):
    return " ".join(control.name.split())


def _labels(frame, key, bounds, explicit, result):
    if explicit:
        for field in (".label", ".detail"):
            children = frame.controls.get(key + field, ())
            if len(children) > 1:
                result["issues"].append("ambiguous_label")
            elif children and children[0].kind == "Text":
                yield children[0]
    else:
        # Never infer identity from named badges, counts or the row's accessible name.
        result["inferred"] = True
        for child in frame.anonymous_text:
            x, y, w, h = child.rect
            if (
                bounds[0] <= x + w / 2 < bounds[2]
                and bounds[1] <= y + h / 2 < bounds[3]
            ):
                yield child


def _measure(frame, key, viewport, explicit, stateful, row):
    controls = frame.controls.get(key, ())
    issues = row["issues"]
    row["lines"] = [item.line for item in controls]
    if len(controls) != 1:
        issues.append("ambiguous" if controls else "missing")
        return {}
    if not viewport:
        return {}
    control = controls[0]
    bounds = _rect(control)
    visible = _clip(viewport, bounds)
    if not visible:
        issues.append("outside")
        return {}
    row["visible_px"] = visible
    if visible != bounds:
        issues.append("partial")
    if not _text(control):
        issues.append("no_name")
    readings = {"name": _text(control)}
    labels, values, sizes = [], [], []
    for child in _labels(frame, key, bounds, explicit, row):
        if not _text(child):
            continue
        box = _rect(child)
        intact = _clip(visible, box) == box
        labels.append({"line": child.line, "rect_px": box, "intact": intact})
        if intact:
            values.append(_text(child))
            sizes.append(tuple(frame.dip(v) for v in child.rect[2:]))
    row["labels"] = labels
    if len(values) != len(labels):
        issues.append("label_cut")
    if not values:
        issues.append("no_label")
    elif "ambiguous_label" not in issues:
        readings["label"] = tuple(values) if explicit else tuple(sorted(values))
        if explicit:
            readings["sizes"] = sizes
    if stateful:
        states = frame.controls.get(key + ".state", ())
        row["state_lines"] = [item.line for item in states]
        if (
            len(states) == 1
            and states[0].kind == "Text"
            and _text(states[0])
            and _clip(visible, _rect(states[0])) == _rect(states[0])
        ):
            readings["state"] = _text(states[0])
        else:
            issues.append("state_hidden")
    return readings


def _collisions(current, base):
    for field in ("label", "name"):
        groups = defaultdict(list)
        for index, readings in enumerate(current):
            if readings.get(field):
                groups[readings[field]].append(index)
        for group in groups.values():
            if len(group) > 1:
                old = [base[i].get(field) for i in group]
                yield {
                    "field": field,
                    "rows": [i + 1 for i in group],
                    "distinct_at_baseline": all(old) and len(set(old)) == len(group),
                }


def compare(frames, keys, viewport):
    """Return each phase separately. A missing clip must never mean full visibility."""
    ids = set().union(*(frame.controls for frame in frames))
    base = None
    for frame in frames:
        clip = (0, 0, *frame.size)
        report = {
            "issues": [],
            "rows": [],
            "scope": "viewport" if viewport else "window",
        }
        if viewport:
            panes = frame.controls.get(viewport, ())
            report["viewport_lines"] = [pane.line for pane in panes]
            if len(panes) != 1:
                clip = None
                report["issues"].append("unknown_viewport")
            else:
                clip = _clip(clip, _rect(panes[0]))
                if not clip:
                    report["issues"].append("outside_viewport")
        report["viewport_px"] = clip
        current = []
        for i, key in enumerate(keys):
            row = {"number": i + 1, "issues": []}
            explicit = key + ".label" in ids or key + ".detail" in ids
            values = _measure(frame, key, clip, explicit, key + ".state" in ids, row)
            if base is not None:
                for field in ("label", "state"):
                    if (
                        field in values
                        and field in base[i]
                        and values[field] != base[i][field]
                    ):
                        row["issues"].append(field + "_changed")
                if values.get("sizes") and values["label"] == base[i].get("label"):
                    if any(
                        w < bw - 1 and h <= bh + 1
                        for (w, h), (bw, bh) in zip(values["sizes"], base[i]["sizes"])
                    ):
                        row["issues"].append("narrow_label")
            report["rows"].append(row)
            current.append(values)
        if base is None:
            base = current
        report["collisions"] = list(_collisions(current, base))
        yield report


def describe(report):
    """Messages for the console and HTML share the same private-data boundary."""
    for issue in report["issues"]:
        yield _HINTS[issue]
    for match in report["collisions"]:
        numbers = "、".join(str(n) for n in match["rows"])
        field = "完整文字框读数" if match["field"] == "label" else "行名称"
        change = "基准可区分，此处" if match["distinct_at_baseline"] else ""
        yield f"第 {numbers} 项{field}{change}相同。请保留最短可辨来源。"
    for row in report["rows"]:
        lines = "、".join(map(str, row["lines"])) or "—"
        desc = f"第 {row['number']} 项 · 表行 {lines}。"
        if row.get("inferred"):
            desc += "按位置推测文字归属。"
        if row.get("labels"):
            desc += (
                "文字表行 " + "、".join(str(v["line"]) for v in row["labels"]) + "。"
            )
        if row.get("state_lines"):
            desc += "状态表行 " + "、".join(map(str, row["state_lines"])) + "。"
        yield desc + "".join(_HINTS[issue] for issue in row["issues"])
