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
from native_index import _ORIGIN, _UIA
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
_LIMIT = "仅定位可见控件。请看对应原图并实按，确认文字、焦点、遮挡和恢复。"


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

    def dip(self, pixels):
        return round(pixels * 100 / self.scale, 1)


def _read(file, scale, phase):
    path = local(Path(file))
    if path.suffix.lower() != ".txt" or not 100 <= scale <= 500:
        raise FitError(f"{phase}需要 .txt 控件表和 100 至 500 的显示缩放百分数。")
    controls = defaultdict(list)
    unnamed = 0
    with checked(path.parent, path.name).open(encoding="utf-8-sig") as source:
        head = next(source, "").rstrip("\n")
        if not _ORIGIN.fullmatch(head) or next(source, "").rstrip("\n") != _UIA:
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
            if not key.strip():
                unnamed += int(kind in _ACTIONS)
                continue
            controls[key].append(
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
        scale,
        (pid, stamp if stamp.startswith("startTicks") else None),
        controls,
        unnamed,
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


def review(wide, narrow, scale, track=(), restored=None, restore_scale=None):
    """Return only row references, geometry and changes. No paths, IDs or text."""
    if (restored is None) != (restore_scale is None):
        raise FitError("--restored 和 --restore-scale 需一起使用。")
    if (
        len(scale) != 2
        or any(not key.strip() for key in track)
        or len(set(track)) != len(track)
    ):
        raise FitError("需要两次显示缩放，跟踪标识不得重复或留空。")
    frames = [_read(wide, scale[0], _PHASES[0]), _read(narrow, scale[1], _PHASES[1])]
    if restored is not None:
        frames.append(_read(restored, restore_scale, _PHASES[2]))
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
    if not keys:
        notes.append(
            "未匹配到带标识的常用操作控件。可用 --track 指定结果控件，或直接看原图。"
        )
    if any(f.unnamed for f in frames):
        notes.append("无标识的操作控件未比较。按原图补查。")
    if any(f.owner != first.owner or not f.owner[1] for f in frames):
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
    return {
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
    cli.add_argument("--restored", type=Path, help="恢复后控件表 .txt")
    cli.add_argument("--restore-scale", type=int, help="恢复后显示缩放百分数")
    cli.add_argument("--json", action="store_true", help="只输出脱敏定位信息")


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
    else:
        _print(report, bool(args.track))
    return 0


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    _arguments(cli)
    return run(cli.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
