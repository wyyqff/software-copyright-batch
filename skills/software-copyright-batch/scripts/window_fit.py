"""Compare visible UIA rectangles across window sizes. Never interact with an app."""

import argparse
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from batch import checked
from native_index import _ORIGIN, _UIA, _WPF
from reuse_review import local

_ACTIONS = {
    "Button",
    "SplitButton",
    "Hyperlink",
    "Edit",
    "ComboBox",
    "RadioButton",
    "CheckBox",
    "Slider",
    "Spinner",
    "TabItem",
    "MenuItem",
}
_PHASES = ("基准", "受限", "恢复")
_HINT = {
    "missing": "可见表无此项。核对折叠入口、滚动位置和键盘路径。",
    "ambiguous": "同一标识重复。按容器查原图，跳过跨图比较。",
    "outside": "边界伸出窗口。先查裁切方向和滚动容器。",
    "disabled": "由可用变为禁用。核对选区或输入是否丢失。",
    "type": "控件类型变了。检查替代入口保留原语义。",
    "content": "名称或值变化。区分短标签、动态状态和数据丢失。",
    "narrower": "同内容控件变窄且未增高。核对最易混淆处、换行和完整值入口。",
}
_LIMIT = "仅定位可见控件。请结合原图和获准的程序化实测，核对文字、焦点、遮挡和恢复。"
_REFLOW = {
    "row": "原来左右分开。先给固定按钮留宽，再让输入区收缩或把低频操作收入更多。",
    "column": "原来上下分开。检查折行后行高和下方按钮的起点，按内容推开下一行。",
    "both": "原来错行分布。检查重排断点和固定坐标，按可用宽度重新分组。",
}


class FitError(ValueError):
    """Safe to report without echoing UI values."""


@dataclass
class Control:
    line: int
    rect: tuple
    kind: str
    name: str
    value: str
    enabled: bool


@dataclass
class Frame:
    size: tuple
    scale: int
    owner: tuple
    controls: dict
    unnamed: int
    anonymous_text: tuple = ()

    def dip(self, pixels):
        return round(pixels * 100 / self.scale, 1)


def _read(file, scale, phase, *, offscreen=False, include_text=False):
    path = local(Path(file))
    if path.suffix.lower() != ".txt" or (scale is not None and not 100 <= scale <= 500):
        raise FitError(f"{phase}需要 .txt 控件表和 100 至 500 的显示缩放百分数。")
    controls = defaultdict(list)
    anonymous = []
    unnamed = 0
    with checked(path.parent, path.name).open(encoding="utf-8-sig") as source:
        head = next(source, "").rstrip("\n")
        if offscreen:
            if not _WPF.fullmatch(head) or next(source, "").rstrip("\n") != _UIA:
                raise FitError(f"{phase}需要 WPF 离屏表，不能混用桌面采集表。")
            dpi = int(head.split(" | ")[2].split()[0])
            if scale is None:
                scale = dpi * 100 / 96
            if abs(dpi * 100 / 96 - scale) > 0.51:
                raise FitError(f"{phase}的位图 DPI 和 --scale 不符，请按 96 DPI 为 100% 换算。")
        elif not _ORIGIN.fullmatch(head) or next(source, "").rstrip("\n") != _UIA:
            raise FitError(f"{phase}缺完整表头，请用 capture_window.ps1 的原始控件表。")
        pid, dims, stamp, *_ = head.split(" | ")
        size = tuple(map(int, dims.split("x")))
        if min(size) < 1:
            raise FitError(f"{phase}窗口尺寸无效。")
        for line, row in enumerate(source, 3):
            cells = row.rstrip("\n").split("\t")
            if (
                len(cells) != 6
                or not cells[1]
                or cells[5] not in ("True", "False")
                or not re.fullmatch(r"-?\d+,-?\d+,[1-9]\d*,[1-9]\d*", cells[0])
            ):
                raise FitError(f"{phase}控件表第 {line} 行格式不符。")
            box, kind, key, name, value, enabled = cells
            if key.strip():
                bucket = controls[key]
            elif include_text and kind == "Text":
                bucket = anonymous
            else:
                unnamed += int(kind in _ACTIONS)
                continue
            bucket.append(
                Control(
                    line,
                    tuple(map(int, box.split(","))),
                    kind,
                    name,
                    value,
                    enabled == "True",
                )
            )
    if not controls and not unnamed:
        raise FitError(f"{phase}没有可定位控件，直接复核原图和键盘路径。")
    return Frame(
        size,
        scale if scale is not None else 100,
        (pid, stamp if stamp.startswith("startTicks") else None),
        controls,
        unnamed,
        tuple(anonymous),
    )


def _box(frame, rows):
    state = {"lines": [row.line for row in rows], "issues": []}
    if len(rows) != 1:
        state["issues"].append("ambiguous" if rows else "missing")
        return state
    control = rows[0]
    x, y, w, h = control.rect
    width, height = frame.size
    outside = {
        side: p
        for side, p in zip(
            ("左", "上", "右", "下"), (-x, -y, x + w - width, y + h - height)
        )
        if p > 0
    }
    state.update(size_dip=[frame.dip(w), frame.dip(h)], enabled=control.enabled)
    if outside:
        state.update(outside_px=outside)
        state["issues"].append("outside")
    return state


def _compare(state, before, after, first):
    issues = state["issues"]
    if before.enabled and not after.enabled:
        issues.append("disabled")
    if before.kind != after.kind:
        issues.append("type")
    if (before.name, before.value) != (after.name, after.value):
        issues.append("content")
    elif (before.name or before.value) and before.kind == after.kind:
        # Allow rounding of device-pixel bounds when comparing two displays.
        w, h = state["size_dip"]
        if w < first.dip(before.rect[2]) - 1 and h <= first.dip(before.rect[3]) + 1:
            issues.append("narrower")


def _bounds(frame, control):
    """Half-open visible pixel edges, in the capture's coordinate system."""
    x, y, w, h = control.rect
    return max(x, 0), max(y, 0), min(x + w, frame.size[0]), min(y + h, frame.size[1])


def _separation(a, b):
    across = a[2] <= b[0] or b[2] <= a[0]
    down = a[3] <= b[1] or b[3] <= a[1]
    if across:
        return "both" if down else "row"
    return "column" if down else None


def _conflicts(first, frame, selected):
    """Locate new intersections of formerly separate controls, never infer z-order."""
    candidates = []
    for key, rows in frame.controls.items():
        old = first.controls.get(key, ())
        if len(rows) != 1 or len(old) != 1:
            continue
        before, now = old[0], rows[0]
        if (
            not (before.enabled and now.enabled)
            or now.kind not in _ACTIONS
            or now.kind != before.kind
        ):
            continue
        a, b = _bounds(first, before), _bounds(frame, now)
        if any(r[2] <= r[0] or r[3] <= r[1] for r in (a, b)):
            continue
        candidates.append((b, a, now.line, before.line, key in selected))

    # Sweep the visible rows. On long forms, only compare overlapping y bands.
    active = []
    for item in sorted(candidates, key=lambda c: c[0][1]):
        box, original, line, start, tracked = item
        active = [other for other in active if other[0][3] > box[1]]
        for peer, prior, n, source, wanted in active:
            if not (tracked or wanted):
                continue
            arrangement = _separation(original, prior)
            if not arrangement:
                continue
            left, top = max(box[0], peer[0]), box[1]
            right, bottom = min(box[2], peer[2]), min(box[3], peer[3])
            w, h = right - left, bottom - top
            # Allow one DIP for pixel rounding. Nested buttons (e.g. combo box)
            # may intentionally be enclosed; equal boxes remain worth checking.
            if min(w, h) * 100 <= frame.scale:
                continue
            overlap = (left, top, right, bottom)
            if box != peer and overlap in (box, peer):
                continue
            pairs = sorted(((line, start), (n, source)))
            yield {
                "lines": [p[0] for p in pairs],
                "baseline_lines": [p[1] for p in pairs],
                "intersection_px": [left, top, w, h],
                "fix": _REFLOW[arrangement],
            }
        active.append(item)


def review(
    wide, narrow, scale, track=(), restored=None, restore_scale=None, *,
    layout=False, offscreen=False, queue=(), viewport=None,
):
    """Return only row references, geometry and changes. No paths, IDs or text."""
    if (restored is None) != (restore_scale is None):
        raise FitError("--restored 和 --restore-scale 需一起使用。")
    if (
        len(scale) != 2
        or any(not key.strip() for key in track)
        or len(set(track)) != len(track)
    ):
        raise FitError("需要两次显示缩放，跟踪标识不得重复或留空。")
    if queue and (len(queue) < 2 or len(set(queue)) != len(queue)
                  or not all(k.strip() for k in queue)):
        raise FitError("--queue 需要至少两个不同的非空行标识。")
    if viewport is not None and (not queue or not viewport.strip() or viewport in queue):
        raise FitError("--viewport 需配合 --queue，使用独立的非空视口标识。")
    options = {"offscreen": offscreen, "include_text": bool(queue)}
    frames = [
        _read(wide, scale[0], _PHASES[0], **options),
        _read(narrow, scale[1], _PHASES[1], **options),
    ]
    if restored is not None:
        frames.append(_read(restored, restore_scale, _PHASES[2], **options))
    first = frames[0]
    keys = track or [
        k for k, rows in first.controls.items() if any(r.kind in _ACTIONS for r in rows)
    ]
    views = [
        {
            "phase": p,
            "pixels": f.size,
            "scale": f.scale,
            "size_dip": [f.dip(v) for v in f.size],
            "unnamed_actions": f.unnamed,
        }
        for p, f in zip(_PHASES, frames)
    ]
    notes = []
    if queue:
        from window_queue import compare

        for view, report in zip(views, compare(frames, queue, viewport)):
            view["queue"] = report
        if not viewport:
            notes.append("队列只比对到窗口边缘。指定 --viewport 后才能排查滚动容器内的裁切。")
        notes.append("队列按传入顺序编号。文字框与行名称分别比较，需查原图确认实际字形和省略号。")
    if not keys:
        notes.append(
            "未匹配到带标识的常用操作控件。可用 --track 指定结果控件，或直接看原图。"
        )
    if any(f.unnamed for f in frames):
        notes.append("无标识的操作控件未比较。按原图补查。")
    if offscreen:
        notes.append("WPF 离屏。百分数指位图渲染比例，无法证明实屏缩放、系统输入或同一进程实例。")
    elif any(f.owner != first.owner or not f.owner[1] for f in frames):
        notes.append("无法确认同一进程实例。不可据此认定状态得到保留。")
    if all(b >= a - 1 for a, b in zip(views[0]["size_dip"], views[1]["size_dip"])):
        notes.append("第二幕逻辑尺寸未减小。可观察跨屏缩放，尚未覆盖紧凑窗口。")
    if restored is not None and any(
        abs(a - b) > 1 for a, b in zip(views[0]["size_dip"], views[2]["size_dip"])
    ):
        notes.append("恢复后的逻辑尺寸与基准不同，请核对实际工作区。")
    items = []
    for number, key in enumerate(keys, 1):
        rows = [frame.controls.get(key, []) for frame in frames]
        states = [_box(f, r) for f, r in zip(frames, rows)]
        if len(rows[0]) == 1:
            for snapshot, state in zip(rows[1:], states[1:]):
                if len(snapshot) == 1:
                    _compare(state, rows[0][0], snapshot[0], first)
        items.append({"number": number, "views": states})
    actions = {
        issue for item in items for state in item["views"] for issue in state["issues"]
    }
    selected = set(keys)
    if layout:
        # The standalone map never needs strings from the captured application.
        for view, frame in zip(views, frames):
            view["boxes"] = {
                row.line: _bounds(frame, row)
                for key, rows in frame.controls.items()
                for row in rows
                if row.kind in _ACTIONS or key in selected
            }
    for view, frame in zip(views[1:], frames[1:]):
        conflicts = list(_conflicts(first, frame, selected))
        if conflicts:
            view["new_intersections"] = conflicts
    return {
        **({"capture": "wpf_offscreen"} if offscreen else {}),
        "windows": views,
        "tracked": items,
        "notes": notes,
        "actions": {k: v for k, v in _HINT.items() if k in actions},
        "limit": _LIMIT,
    }


def _print(result, explicit):
    for v in result["windows"]:
        w, h = v["size_dip"]
        print(
            f"{v['phase']} {w:g}×{h:g} DIP（{v['scale']}%，"
            f"无标识操作控件 {v['unnamed_actions']}）"
        )
    for note in result["notes"]:
        print(note)
    for view in result["windows"]:
        if "queue" in view:
            from window_queue import describe

            for message in describe(view["queue"]):
                print(view["phase"], message)
        for pair in view.get("new_intersections", []):
            a, b = pair["lines"]
            p, q = pair["baseline_lines"]
            x, y, w, h = pair["intersection_px"]
            print(
                f"{view['phase']}表行{a}、{b}（基准行{p}、{q}）新增矩形交叠。"
                f"在本幕原图距左 {x}px、距上 {y}px 处看 {w}×{h}px 区域。"
                f"{pair['fix']}"
            )
    print(
        f"跟踪 {len(result['tracked'])} 项。序号按{'指定顺序' if explicit else '基准表首次出现顺序'}，行号对应各幕控件表。"
    )
    for item in result["tracked"]:
        if not explicit and not any(v["issues"] for v in item["views"]):
            continue
        parts = []
        for v in item["views"]:
            lines = ",".join(map(str, v["lines"])) or "—"
            size = "×".join(f"{n:g}" for n in v.get("size_dip", []))
            outside = " ".join(f"{k}{n}px" for k, n in v.get("outside_px", {}).items())
            parts.append(
                " ".join(filter(None, [f"行{lines}", size, outside, *v["issues"]]))
            )
        print(f"#{item['number']} " + " → ".join(parts))
    for issue, hint in result["actions"].items():
        print(issue, hint)
    print(result["limit"])


def _arguments(cli):
    cli.add_argument("wide", type=Path, help="基准控件表 .txt")
    cli.add_argument("narrow", type=Path, help="受限窗口控件表 .txt")
    cli.add_argument(
        "--scale",
        nargs=2,
        required=True,
        type=int,
        help="两次 Windows 显示缩放百分数，如 100 150",
    )
    cli.add_argument(
        "--track",
        nargs="+",
        default=[],
        help="按顺序指定 AutomationId，默认比较基准表中的操作控件",
    )
    cli.add_argument(
        "--offscreen", action="store_true",
        help="只读 WPF 离屏表。--scale 填渲染比例，144 dpi 填 150，禁止混用桌面采集表。",
    )
    cli.add_argument(
        "--queue", nargs="+", default=[], metavar="ID",
        help="比较至少两个行标识下的 .label、.detail 文字及 .state 状态",
    )
    cli.add_argument("--viewport", help="队列可见内容区的 AutomationId，缺省仅用窗口边缘")
    cli.add_argument("--restored", type=Path, help="恢复后控件表 .txt")
    cli.add_argument("--restore-scale", type=int, help="恢复后显示缩放百分数")
    output = cli.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="只输出脱敏定位信息")
    output.add_argument(
        "--map", action="store_true", help="输出脱敏 HTML 窗口和交叠局部图到标准输出"
    )


def attach(commands):
    _arguments(
        commands.add_parser(
            "window-fit", help="比较 Windows 宽窄窗、缩放和恢复时的控件变化"
        )
    )


def run(args):
    try:
        report = review(
            args.wide,
            args.narrow,
            args.scale,
            args.track,
            args.restored,
            args.restore_scale,
            layout=getattr(args, "map", False),
            offscreen=getattr(args, "offscreen", False),
            queue=getattr(args, "queue", ()),
            viewport=getattr(args, "viewport", None),
        )
    except (ValueError, OSError, OverflowError) as exc:
        message = (
            str(exc)
            if isinstance(exc, FitError)
            else "请核对本机路径、权限、尺寸和 UTF-8 编码。"
        )
        print(
            json.dumps({"error": message}, ensure_ascii=False)
            if args.json
            else message,
            file=sys.stderr,
        )
        return 1
    if args.json:
        print(json.dumps(report, ensure_ascii=False))
    elif getattr(args, "map", False):
        from window_map import render

        print(render(report))
    else:
        _print(report, bool(args.track))
    return 0


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    _arguments(cli)
    return run(cli.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
