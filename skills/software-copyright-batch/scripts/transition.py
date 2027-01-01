"""Find missing changes and unexpected changes across four authorized control tables."""

import json
from pathlib import Path

import window_fit as frame

PHASES = ("起点", "生效", "拒绝", "纠正")
TIPS = {
    "missing": "控件缺失，请按原图确认是否移出视区",
    "ambiguous": "同一标识对应多行，请先确认同一对象",
    "outside": "控件越界，请核对原图裁切",
    "different_kind": "控件类型改变，请核验标识是否复用",
    "empty": "缺少读数，空白不可推作零",
    "row_name": "辅助名称只标识列表项，请查该行可见结果",
    "action_only": "只有按钮标题，改查结果字段",
    "no_change": "操作后没有可见变化，检查是否只命中了固定表头",
    "lost_on_error": "拒绝后没有保留上次的有效读数",
    "no_recovery": "纠正后仍是上次结果，核对纠正输入与刷新",
    "protected_changed": "要求保持的字段发生了变化",
}


def trace(paths, change, keep, *, offscreen=False, _frames=None):
    ids = list(change) + list(keep)
    if len(paths) != 4 or len(set(Path(p).resolve() for p in paths)) != 4:
        raise frame.FitError("按起点、生效、拒绝和纠正的顺序给出四张不同的控件表。")
    if not change or any(not k.strip() for k in ids) or len(set(ids)) != len(ids):
        raise frame.FitError("指定至少一个应变字段，标识不可空白、重复或跨组。")
    frames = [frame._read(p, None, name, offscreen=offscreen) for p, name in zip(paths, PHASES)]
    if _frames is not None:
        _frames.extend(frames)
    tracks = []
    for i, key in enumerate(ids):
        changed = i < len(change)
        groups = [f.controls.get(key, []) for f in frames]
        boxes = [frame._box(f, rows) for f, rows in zip(frames, groups)]
        flags = [x for box in boxes for x in box["issues"]]
        pattern = []
        if not flags:
            cells = [g[0] for g in groups]
            if any(item.kind == "ListItemName" for item in cells):
                flags.append("row_name")
            if len({item.kind for item in cells}) != 1:
                flags.append("different_kind")
            if all(
                item.kind in ("Button", "Hyperlink", "SplitButton") and not item.value
                for item in cells
            ):
                flags.append("action_only")
            # Value is the actual input in a named Edit. A changing label must not
            # hide a constant value, nor should an empty input fall back to a hint.
            values = (
                [item.value for item in cells]
                if any(item.value for item in cells) or cells[0].kind == "Edit"
                else [item.name for item in cells]
            )
            if any(not v.strip() for v in values):
                flags.append("empty")
            if not flags:
                alphabet = list(dict.fromkeys(values))
                pattern = [chr(65 + alphabet.index(v)) for v in values]
                if changed:
                    if values[1] == values[0]:
                        flags.append("no_change")
                    if values[1] != values[2]:
                        flags.append("lost_on_error")
                    if values[1] == values[3]:
                        flags.append("no_recovery")
                elif len(set(values)) > 1:
                    flags.append("protected_changed")
        tracks.append(
            {
                "index": i + 1,
                "expected": "change" if changed else "keep",
                "lines": [box["lines"] for box in boxes],
                "pattern": "".join(pattern),
                "issues": list(dict.fromkeys(flags)),
            }
        )
    notes = ["字母相同仅表示同一控件读数相同。须回看四张原图，核实对象、数值和实际交付结果。"]
    if offscreen:
        notes.append("WPF 离屏记录，不证明用户输入、系统缩放或同一进程。")
    elif any(f.owner != frames[0].owner or not f.owner[1] for f in frames):
        notes.append("无法确认同一进程实例，请核对实测范围。")
    return {"mode": "review_only", "fields": tracks, "notes": notes}


def attach(commands):
    cli = commands.add_parser("transition", help="比对四张控件表，找出静态标题、拒绝丢值与邻项误改")
    cli.add_argument(
        "tables", nargs=4, type=Path, metavar="控件表", help="起点、生效、拒绝、纠正，按顺序给出"
    )
    cli.add_argument(
        "--change", nargs="+", required=True, help="应随有效输入改变的主值、联动结果等控件标识"
    )
    cli.add_argument("--keep", nargs="+", default=[], help="应始终不变的标识")
    cli.add_argument("--offscreen", action="store_true", help="仅使用 WPF 离屏表")
    cli.add_argument("--board", type=Path, help="在此目录生成含四张原始 PNG 的本地复盘页")
    cli.add_argument("--images", type=Path, help="同名 PNG 所在目录，默认在控件表旁查找")
    cli.add_argument("--labels", nargs="+", help="按应变、保持顺序给出的公开字段名")
    cli.add_argument("--json", action="store_true")


def run(args):
    try:
        if not args.board and (args.images or args.labels):
            raise frame.FitError("--images 和 --labels 仅适用于 --board。")
        captured = []
        result = trace(
            args.tables, args.change, args.keep, offscreen=args.offscreen, _frames=captured
        )
        if args.board:
            from state_board import write

            result["board"] = str(
                write(args.board, args.tables, captured, result, args.labels, args.images)
            )
    except (ValueError, OSError, OverflowError, RuntimeError) as exc:
        msg = (
            str(exc) if isinstance(exc, frame.FitError) else "请核实表头、本机路径和文件读取权限。"
        )
        print(json.dumps({"error": msg}, ensure_ascii=False) if args.json else msg)
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        for f in result["fields"]:
            group = "应变" if f["expected"] == "change" else "保持"
            nums = " / ".join(",".join(map(str, n)) or "—" for n in f["lines"])
            hint = "。".join(TIPS[k] for k in f["issues"])
            print(f"#{f['index']} {group}  {f['pattern'] or '待查'}  表行 {nums}  {hint}".rstrip())
        print(*result["notes"], sep="\n")
        if args.board:
            print(result["board"])
    return 0
