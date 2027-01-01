"""Index whole UI Automation fields for a human reviewer. No app access or receipts."""

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from batch import checked, clean, load
from reuse_review import local

_UIA = "x,y,w,h\tType\tId\tText\tValue\tEnabled"
_ORIGIN = re.compile(
    r"PID \d+ \| \d+x\d+ \| (?:origin -?\d+,-?\d+|"
    r"startTicks \d+ \| UTC \d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z \| (?:background|foreground))"
)
_WPF = re.compile(r"WPF offscreen \| \d+x\d+ \| [1-9]\d* dpi")


class GuideError(ValueError):
    """Only our messages, never data or underlying paths, can be printed."""


def _require(condition, message):
    if not condition:
        raise GuideError(message)


def _expected(spec):
    source = local(Path(spec))
    _require(source.suffix.casefold() == ".json", "请提供本地规格 JSON。")
    doc = load(checked(source.parent, source.name))
    grouped = doc["capabilities"]["outcomes"]
    names = {}
    for group in grouped.values():
        for key, value in group.items():
            _require(
                key not in names
                and key.strip()
                and isinstance(value, str)
                and value.strip(),
                "能力名重复或缺少可比对的预期文字。",
            )
            names[key] = value
    order = doc.get("features") or list(names)
    _require(
        isinstance(order, list)
        and names
        and len(order) == len(names)
        and set(order) == names.keys(),
        "请核对 features 与 capabilities.outcomes 的对应关系。",
    )
    return {i: names[key] for i, key in enumerate(order, 1)}, dict(enumerate(order, 1))


def _selection(only, expected):
    numbers, captures = set(), set()
    for part in only:
        if re.fullmatch(r"#[0-9]+", part):
            number = int(part[1:])
            _require(number in expected, "能力序号超出规格范围。")
            numbers.add(number)
        else:
            key = clean(part).casefold()
            captures.add(Path(key).stem if key.endswith((".txt", ".png")) else key)
    return numbers or set(expected), captures


def _files(directory, ext, selected):
    root = local(Path(directory))
    files = {}
    for child in root.iterdir():
        stem = child.stem.casefold()
        if child.suffix.casefold() != ext or (selected and stem not in selected):
            continue
        _require(stem not in files, "存在大小写容易混淆的同名文件。")
        files[stem] = checked(root, child.name)
    return files


def _canvas(header):
    # Keep WPF metadata separate from _ORIGIN, which window_fit uses for PID checks.
    if not (_ORIGIN.fullmatch(header) or _WPF.fullmatch(header)):
        return None
    size = tuple(map(int, header.split(" | ")[1].split("x")))
    _require(min(size) > 0, "控件表画布尺寸无效。")
    return size


def _rows(path):
    """Never search IDs, captions in metadata, fragments, or joined columns."""
    with path.open(encoding="utf-8-sig") as source:
        lines = enumerate(source, 1)
        _, head = next(lines, (0, ""))
        size = _canvas(head.rstrip("\n"))
        if size:
            _, head = next(lines, (0, ""))
        header = head.rstrip("\n")
        _require(
            header in ("Text", "Text\tValue", _UIA),
            "表头不符。请用 --only 选择控件表。",
        )
        for number, line in lines:
            if line == "\n":
                continue
            cells = line.rstrip("\n").split("\t")
            message = f"控件表第 {number} 行格式不符。"
            _require(len(cells) == header.count("\t") + 1, message)
            loc = {"line": number}
            if header == _UIA:
                box, kind, _, text, value, enabled = cells
                _require(
                    re.fullmatch(r"-?\d+,-?\d+,[1-9]\d*,[1-9]\d*", box)
                    and enabled in ("True", "False"),
                    message,
                )
                if kind == "ListItemName":
                    # Accessibility context can identify a row, never its visible result.
                    continue
                if size:
                    # Coordinates are already in image pixels, including at high DPI.
                    x, y, w, h = map(int, box.split(","))
                    width, height = size
                    if x >= width or y >= height or x + w <= 0 or y + h <= 0:
                        continue
                    loc["partial"] = x < 0 or y < 0 or x + w > width or y + h > height
                loc.update(bounds=box, enabled=enabled == "True")
                cells = [text, value]
            # One row is one control, even if Name and Value coincide.
            fields = defaultdict(list)
            for key, value in zip(("Text", "Value"), cells):
                if value:
                    fields[value].append(key)
            for value, labels in fields.items():
                yield value, dict(loc, fields=labels)


def inspect_frames(pairs):
    """Find repeated captures and unusable frames before writing the manual."""
    from hashlib import sha256

    try:
        from PIL import Image, ImageStat
    except ImportError:
        raise GuideError(
            "原图检查需 Pillow，去掉 --inspect-images 仍可按文字定位。"
        ) from None
    fingerprints = defaultdict(list)
    concerns = []
    for table, png in pairs:
        name = png.name
        try:
            with Image.open(png) as im:
                if (
                    im.format != "PNG"
                    or min(im.size) < 300
                    or max(im.size) < 600
                    or im.width * im.height > 40_000_000
                ):
                    concerns.append({"image": name, "reason": "格式或尺寸不适合手册"})
                    continue
                with table.open(encoding="utf-8-sig") as src:
                    header = src.readline().strip()
                size = _canvas(header)
                if size and size != im.size:
                    concerns.append({"image": name, "reason": "截图尺寸与控件表头不同"})
                if ImageStat.Stat(im.convert("L")).stddev[0] <= 2.0:
                    concerns.append({"image": name, "reason": "疑似空白画面"})
                key = sha256(im.convert("RGB").tobytes()).digest()
                fingerprints[key].append(name)
        except (OSError, ValueError, Image.DecompressionBombError):
            concerns.append({"image": name, "reason": "无法读取完整原图"})
    return dict(
        duplicates=[names for names in fingerprints.values() if len(names) > 1],
        concerns=concerns,
    )


def _assigned(record):
    source = local(Path(record))
    _require(source.suffix.casefold() == ".json", "请提供本机平台记录 JSON。")
    assignments = load(checked(source.parent, source.name))["results"]
    _require(isinstance(assignments, dict), "请核对平台记录的 results。")
    return assignments


def _where(row, value, seen, candidates):
    if not isinstance(row, dict) or not row.get("image"):
        return "not_linked"
    if row.get("observed") != value:
        return "value_differs"
    name = row["image"]
    if name not in seen:
        return "outside_selection"
    count = sum(item["image"] == name for item in candidates)
    if count:
        return "check_multiple" if count > 1 else "locate"
    return "other_frame" if candidates else "visual_only"


def index(spec, directory, *, images=None, only=(), inspect_images=False, record=None):
    expected, names = _expected(spec)
    _require(not record or images is not None, "--record 需要同时指定 --images。")
    assignments = _assigned(record) if record else {}
    numbers, selected = _selection(only, expected)
    peers = defaultdict(list)
    for number, value in expected.items():
        peers[value].append(number)
    tables = _files(directory, ".txt", selected)
    _require(
        tables and selected <= tables.keys(), "未找到指定控件表，请检查目录和 --only。"
    )
    paired = images is not None
    _require(
        paired or not inspect_images, "使用 --inspect-images 时请指定 --images 目录。"
    )
    pics = _files(images, ".png", set(tables)) if paired else {}
    skipped = []
    hits = {expected[i]: [] for i in numbers}
    for key, table in sorted(tables.items()):
        if paired and key not in pics:
            skipped.append(table.name)
            continue
        try:
            for value, loc in _rows(table):
                if value in hits:
                    hits[value].append(
                        dict(
                            file=table.name,
                            image=pics[key].name if paired else None,
                            **loc,
                        )
                    )
        except GuideError as exc:
            raise GuideError(f"{table.name}　{exc}") from None
    entries = []
    seen = {p.name for p in pics.values()}
    for number in sorted(numbers):
        value = expected[number]
        candidates = hits[value]
        files = {item["file"] for item in candidates}
        entries.append(
            {
                "number": number,
                "status": "missing"
                if not files
                else "multiple_images"
                if len(files) > 1
                else "multiple_controls"
                if len(candidates) > 1
                else "single",
                "shared_with": [i for i in peers[value] if i != number],
                "candidates": candidates,
            }
        )
        if record:
            entries[-1]["assigned"] = _where(
                assignments.get(names[number]), value, seen, candidates
            )
    audit = {}
    if inspect_images:
        audit["frames"] = inspect_frames(
            (tables[key], pics[key]) for key in sorted(tables.keys() & pics.keys())
        )
    return {
        **audit,
        "mode": "locate_only",
        "paired": paired,
        "scanned": len(tables) - len(skipped),
        "skipped": skipped,
        "entries": entries,
    }


def _print(info):
    labels = {
        "missing": "未命中",
        "single": "单处",
        "multiple_images": "多图",
        "multiple_controls": "同图多处",
    }
    print(
        "只定位控件，不判断结果。",
        "按同名截图筛选。" if info["paired"] else "未核对同名截图。",
    )
    if info["skipped"]:
        print("缺同名 PNG，已略过", "、".join(info["skipped"]))
    if "frames" in info:
        for names in info["frames"]["duplicates"]:
            print("画面内容相同，请合并引用或核查操作差异", "、".join(names))
        for item in info["frames"]["concerns"]:
            print("原图待核", item["image"], item["reason"])
    notes = {
        "not_linked": "未关联实图",
        "value_differs": "记录值与规格不同",
        "outside_selection": "未纳入本次图表",
        "locate": "指定图有一处，核对对象",
        "check_multiple": "指定图有多处，核对控件",
        "other_frame": "仅在其他图找到，需看指定原图",
        "visual_only": "控件表未见该值，需看指定原图",
    }
    for row in info["entries"]:
        shared = "、".join(f"#{i}" for i in row["shared_with"])
        status = labels[row["status"]]
        if shared:
            status += f"　与 {shared} 同值"
        if "assigned" in row:
            status += "　" + notes[row["assigned"]]
        print(f"#{row['number']}　{status}")
        for loc in row["candidates"]:
            point = loc.get("bounds", "")
            if loc.get("partial"):
                point += "　部分越界，请核实原图中的完整读数"
            elif "partial" not in loc:
                point += "　无完整坐标或画布尺寸，需看原图"
            disabled = "禁用" if loc.get("enabled") is False else ""
            print(
                " ",
                loc["image"] or loc["file"],
                f"控件表第 {loc['line']} 行",
                "/".join(loc["fields"]),
                point,
                disabled,
            )


def _arguments(cli):
    cli.add_argument("spec", type=Path, help="包含 capabilities.outcomes 的规格 JSON")
    cli.add_argument("directory", type=Path, help="本次控件导出目录")
    cli.add_argument("--images", type=Path, help="只比较有同名 PNG 的记录")
    cli.add_argument(
        "--only",
        action="extend",
        nargs="+",
        default=[],
        help="只读指定图名或 '#序号'，可组合",
    )
    cli.add_argument("--json", action="store_true", help="输出脱敏定位索引")
    cli.add_argument(
        "--record", type=Path, help="已有平台记录时，区分指定画面和其他画面的命中"
    )
    cli.add_argument(
        "--inspect-images",
        action="store_true",
        help="仅对配对的原图检查重复像素、尺寸和空白",
    )


def attach(commands):
    _arguments(
        commands.add_parser(
            "evidence", help="按规格逐项定位原生窗口实测图，选查重复画面"
        )
    )


def main(argv=None):
    cli = argparse.ArgumentParser(description="用桌面端控件表查找规格原值，仅供定位。")
    _arguments(cli)
    return run(cli.parse_args(argv))


def run(args):
    try:
        result = index(
            args.spec,
            args.directory,
            images=args.images,
            only=args.only,
            inspect_images=args.inspect_images,
            record=args.record,
        )
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        RecursionError,
    ) as exc:
        error = (
            str(exc)
            if isinstance(exc, GuideError)
            else "请核对本机路径、权限、UTF-8 编码和规格结构。"
        )
        print(
            json.dumps({"error": error}, ensure_ascii=False) if args.json else error,
            file=sys.stderr,
        )
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        _print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
