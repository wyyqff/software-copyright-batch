"""Read existing V4 plans only. Hints are not a replacement for browser evidence."""

from decimal import Decimal
import re
import unicodedata

from scope_review import meaningful, verified

_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)")


def _numbers(value):
    if not isinstance(value, str) or len(value) > 320:
        return ()
    return tuple(
        Decimal(n) for n in _NUMBER.findall(unicodedata.normalize("NFKC", value))
    )


def _observed(scene):
    """Require one unambiguous complete field, with replay's whitespace rules."""
    seen = {}
    for q in scene["checks"]:
        key = q.get("selector", "").strip()
        for field in ("text", "value", "checked"):
            if field in q:
                value = q[field]
                if field == "text":
                    value = " ".join(value.split())
                seen[key] = (field, value) if key not in seen else None
    return {k: v for k, v in seen.items() if k and v is not None}


def _edits(scene):
    fields = {}
    for s in scene["steps"]:
        action = s["action"]
        if action in ("fill", "select"):
            fields[s["selector"]] = "value", s["value"]
        elif action in ("check", "uncheck"):
            fields[s["selector"]] = "checked", action == "check"
    return fields


def _echo(reading, edits):
    value = reading[1]
    if any(value == v for _, v in edits.values()):
        return True
    numbers = _numbers(value)
    return bool(numbers) and all(
        any(_numbers(v) == (n,) for _, v in edits.values()) for n in numbers
    )


def _contrast(first, second, source=None, result=None):
    """Return the one visibly isolated input, never the contents of that input."""
    a, b = _observed(first), _observed(second)
    old, new = _edits(first), _edits(second)
    if any(s["action"] in ("reload", "upload") for s in second["steps"]):
        return None
    for key in new:
        if key not in old and key not in a:
            return None
        if key in a:
            old[key] = a[key]
    changed = [k for k in new if new[k] != old[k]]
    if len(changed) != 1 or (source is not None and changed != [source]):
        return None
    if any(
        k != changed[0] and a[k][0] == "checked" and a[k] != b[k]
        for k in a.keys() & b.keys()
    ):
        return None
    for key in (a.keys() & b.keys()) - old.keys() - new.keys():
        if result is not None and result != key:
            continue
        if (
            a[key][0] in ("text", "value")
            and a[key][0] == b[key][0]
            and a[key] != b[key]
            and not (_echo(a[key], old) and _echo(b[key], new))
        ):
            return changed[0]
    return None


def _uploads(scene):
    return [
        (s["selector"], s.get("from_download"))
        for s in scene["steps"]
        if s["action"] == "upload"
    ]


def _rejection(first, current, rejected, rule, saved):
    left, mid, right = map(_observed, (first, current, rejected))
    result, verdict = rule["result"], rule["verdict"]
    if result == verdict or any(
        not row.get(key) or row[key][0] not in ("text", "value")
        for key, group in ((result, (left, mid, right)), (verdict, (left, right)))
        for row in group
    ):
        return (
            "分别在三幕核对当前业务值，在首末两幕核对独立结论，使用完整 text 或 value。"
        )
    if any(
        result in _edits(s) or verdict in _edits(s) for s in (first, current, rejected)
    ):
        return "当前业务值及拒绝结论应从独立输出读取，不能直接填入。"
    if (
        left[result][0] != mid[result][0]
        or left[result] == mid[result]
        or mid[result] != right[result]
    ):
        return "同一业务字段应先随条件变化，拒绝旧内容后仍保持变更后的值。"
    if left[verdict][0] != right[verdict][0] or left[verdict] == right[verdict]:
        return "接受与拒绝时请在同一控件核对不同结论。"
    uploads = _uploads(first)
    if uploads or _uploads(rejected):
        if (
            len(uploads) != 1
            or uploads != _uploads(rejected)
            or uploads[0][1] not in saved
        ):
            return "首末两幕请在同一入口重用同一份已核验下载，保留 save_as 和 from_download。"
        if any(
            s["action"] in ("reload", "fill", "select", "check", "uncheck")
            for s in rejected["steps"]
        ):
            return "拒绝旧文件时直接观察当前结果，不重新输入、改选或刷新。"
    return ""


def _explicit(row, scenes, index, saved):
    rule = row["contrast"]
    reject = isinstance(rule, dict) and "rejected" in rule
    keys = ["base", "changed"] + (["rejected"] if reject else [])
    fields = {*keys, "result", "verdict" if reject else "input"}
    if (
        not isinstance(rule, dict)
        or set(rule) != fields
        or not all(isinstance(v, str) and v.strip() for v in rule.values())
    ):
        return "请按单条件或拒绝案例填写 contrast 的场景名与控件。"
    refs = [index.get(rule[k], -1) for k in keys]
    if -1 in refs or any(y <= x for x, y in zip(refs, refs[1:])):
        return "请按实际发生顺序引用不同的场景文件，检查是否已改名。"
    selected = [scenes[i] for i in refs]
    for i in range(refs[0], refs[-1] + 1):
        scene = scenes[i]
        acted = any(meaningful(s) for s in scene["steps"])
        if i in refs:
            if (
                scene.get("flow") != row.get("flow")
                or not acted
                or scene.get("visual_only")
            ):
                return "对照场景须有同一流程的真实操作和可见结果。"
        elif acted or any(s["action"] == "reload" for s in scene["steps"]):
            return "两次观察之间还有其他操作，请在同一笔业务连续取证。"
    if reject:
        earlier = {slot for slot, pos in saved.items() if pos < refs[0]}
        return _rejection(*selected, rule, earlier)
    if not _contrast(*selected, rule["input"], rule["result"]):
        return "请固定其余输入，只改一项并核对同一处下游结果确实变化，排除输入回显。"
    return ""


def _joint(scene, isolated):
    edits = _edits(scene)
    edited = {k: v for k, v in edits.items() if len(_numbers(v[1])) == 1}
    if len(edited) < 2 or not edited.keys() - isolated:
        return ""
    reads = _observed(scene)
    echoes = {
        _numbers(v[1])
        for k, v in reads.items()
        if k not in edits and len(_numbers(v[1])) == 1 and _echo(v, edited)
    }
    if len(echoes) < 2:
        return ""
    derived = any(
        k not in edits
        and v[0] in ("text", "value")
        and _numbers(v[1])
        and not _echo(v, edits)
        for k, v in reads.items()
    )
    if not derived:
        return "多项输入与核对值逐项重合。请核对受影响的明细、数量或输出，避免只读设置回显。"
    return "多个条件一起改变，汇总可能掩盖某项失效。固定其他条件，在临界点两侧核对同一结果。"


def review(spec, scenes=None):
    """Only report ordinal references. Never print selectors, filenames or values."""
    if spec.get("edition", 4) != 4 or not isinstance(spec.get("capabilities"), dict):
        return []
    rows = spec.get("benchmarks", [])
    if scenes is None:
        for i, row in enumerate(rows, 1):
            if (
                row.get("failure_ref")
                and not row.get("factor")
                and "contrast" not in row
            ):
                return [
                    f"第 {i} 条流程已有失败案例。挑一个能翻转结论的条件，固定其余输入，先写出下游结果应怎样变化。"
                ]
        return []
    index, saved, used, isolated = {}, {}, {}, {}
    previous = None
    for i, scene in enumerate(scenes):
        index[scene.get("file")] = i
        flow = scene.get("flow")
        controls = isolated.setdefault(flow, set())
        if previous and previous.get("flow") == flow:
            control = _contrast(previous, scene)
            if control:
                controls.add(control)
        previous = scene
        for step in scene["steps"]:
            if (
                step["action"] == "download"
                and step.get("save_as")
                and not step.get("sample")
                and verified(step)
            ):
                saved[step["save_as"]] = i
            if step["action"] == "upload" and step.get("from_download"):
                used.setdefault(step["from_download"], []).append(i)
    hints = []
    declared = {row["flow"] for row in rows if "contrast" in row}
    for i, row in enumerate(rows, 1):
        if "contrast" in row:
            warning = _explicit(row, scenes, index, saved)
            if warning:
                hints.append(f"第 {i} 条流程的对照待核。{warning}")
    for i, scene in enumerate(scenes, 1):
        if scene.get("visual_only"):
            continue
        note = _joint(scene, isolated[scene.get("flow")])
        if note:
            hints.append(f"第 {i} 个场景{note}")
    for slot, positions in used.items():
        if slot not in saved or len(positions) != 1:
            continue
        i = positions[0]
        if i + 1 >= len(scenes) or saved[slot] >= i:
            continue
        flow = scenes[i].get("flow")
        following = scenes[i + 1]
        if (
            flow not in declared
            and flow == following.get("flow") == scenes[saved[slot]].get("flow")
            and not following.get("visual_only")
            and not _uploads(following)
            and any(meaningful(s) for s in following["steps"])
        ):
            hints.append(
                f"第 {i + 1} 个场景只读过一次下载物。若用于核对当前版本，沿用第 {i + 2} 个场景的变更，重读旧件并核对拒绝结论和当前数据。"
            )
    return hints[:4]
