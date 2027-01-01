"""Check data formats offline. Uploads may use memory fixtures or this run's downloads only."""

import csv
from datetime import datetime
from decimal import Decimal
import io
import json
import math
import mimetypes
import re
import stat
import struct
import unicodedata
import xml.etree.ElementTree as ET
from xml.parsers import expat
import zipfile
import zlib

from batch import clean, need

LIMIT = 16 * 1024 * 1024


def _pairs(items):
    data = dict(items)
    need(len(data) == len(items), "JSON 存在重名字段")
    return data


def _finite(value):
    raise ValueError("JSON 数值不是有限数")


def _float(value):
    result = float(value)
    return result if math.isfinite(result) else _finite(value)


def _csv(text, rule):
    need(
        set(rule) <= {"format", "columns", "rows", "cells", "delimiter"},
        "未知 CSV 检查项",
    )
    delimiter = rule.get("delimiter", ",")
    need(delimiter in (",", ";", "\t"), "不支持此分隔符")
    table = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    header = next(table, [])
    need(
        header and all(x.strip() for x in header) and len(set(header)) == len(header),
        "CSV 表头重复或缺失",
    )
    if "columns" in rule:
        need(header == rule["columns"], "CSV 列名或顺序不符")
    checks = rule.get("cells", [])
    need(isinstance(checks, list), "CSV 核对值需为数组")
    by_row = {}
    for cell in checks:
        index = cell["row"]
        need(
            type(index) is int and index > 0 and cell["column"] in header,
            "CSV 行号或列名无效",
        )
        by_row.setdefault(index, []).append(
            (header.index(cell["column"]), cell["value"])
        )
    count = 0
    for count, row in enumerate(table, 1):
        need(len(row) == len(header), f"CSV 数据第 {count} 行列数不一致")
        for col, value in by_row.pop(count, []):
            need(row[col] == value, f"CSV 数据第 {count} 行取值不符")
    need(not by_row, "CSV 缺少指定行")
    if "rows" in rule:
        need(type(rule["rows"]) is int and count == rule["rows"], "CSV 数据行数不符")


def _json(text, rule):
    need(set(rule) <= {"format", "expect", "required", "length"}, "未知 JSON 检查项")
    data = json.loads(
        text, object_pairs_hook=_pairs, parse_constant=_finite, parse_float=_float
    )
    if "required" in rule:
        keys = rule["required"]
        need(
            isinstance(data, dict)
            and isinstance(keys, list)
            and keys
            and set(keys) <= data.keys(),
            "JSON 缺少必需字段",
        )
    if "length" in rule:
        need(
            isinstance(data, list)
            and type(rule["length"]) is int
            and len(data) == rule["length"],
            "JSON 记录数不符",
        )
    for item in rule.get("expect", []):
        current = data
        need(isinstance(item["path"], list), "JSON 路径须为键或下标数组")
        for key in item["path"]:
            if isinstance(current, dict) and isinstance(key, str) and key in current:
                current = current[key]
            elif (
                isinstance(current, list)
                and type(key) is int
                and 0 <= key < len(current)
            ):
                current = current[key]
            else:
                raise ValueError("JSON 缺少指定路径")
        target = item["value"]
        need(
            json.dumps(current, sort_keys=True, allow_nan=False)
            == json.dumps(target, sort_keys=True, allow_nan=False),
            "JSON 取值或类型不符",
        )


def _svg(text, rule):
    need(set(rule) <= {"format", "attributes", "elements"}, "未知 SVG 检查项")
    need("<!DOCTYPE" not in text and "<!ENTITY" not in text, "SVG 不能含文档类型或实体")
    root = ET.fromstring(text)
    need(root.tag == "{http://www.w3.org/2000/svg}svg", "SVG 根元素或命名空间错误")
    for tag in root.iter():
        name = tag.tag.rsplit("}", 1)[-1].lower()
        need(
            name not in ("script", "foreignobject", "iframe", "object", "embed"),
            "SVG 含不受支持的活动内容",
        )
        for attr, value in tag.attrib.items():
            key = attr.rsplit("}", 1)[-1].lower()
            need(
                not key.startswith("on")
                and (key not in {"href", "src", "base"} or value.startswith("#")),
                "SVG 含事件或外部引用",
            )
    for k, v in rule.get("attributes", {}).items():
        need(isinstance(v, str) and root.get(k) == v, "SVG 根属性不符 " + k)
    for key, count in rule.get("elements", {}).items():
        need(
            re.fullmatch("[a-zA-Z][a-zA-Z0-9]*", key)
            and type(count) is int
            and sum(1 for _ in root.iter("{http://www.w3.org/2000/svg}" + key))
            == count,
            "SVG 元素数量不符 " + key,
        )


def _png(raw, rule):
    """Decode one bounded frame; verify the actual RGBA pixels, never resize it."""
    from PIL import Image

    need(
        set(rule) <= {"format", "size", "min_colors", "tile", "opaque"},
        "未知 PNG 检查项",
    )

    def pair(value):
        need(
            isinstance(value, list)
            and len(value) == 2
            and all(type(n) is int and 0 < n <= 16384 for n in value)
            and value[0] * value[1] <= 16_777_216,
            "PNG 尺寸参数不符",
        )
        return tuple(value)

    expected = pair(rule.get("size"))
    colors = rule.get("min_colors", 1)
    opaque = rule.get("opaque", False)
    need(
        type(opaque) is bool and type(colors) is int and 1 <= colors <= 4096,
        "PNG 核对项格式不符",
    )
    need(
        raw.startswith(b"\x89PNG\r\n\x1a\n")
        and raw.endswith(b"\0\0\0\0IEND\xaeB\x60\x82"),
        "PNG 格式损坏",
    )
    try:
        with Image.open(io.BytesIO(raw), formats=["PNG"]) as photo:
            need(photo.size == expected and photo.n_frames == 1, "PNG 尺寸或帧数不符")
            photo.verify()
        with Image.open(io.BytesIO(raw), formats=["PNG"]) as photo:
            pixels = photo.convert("RGBA")
    except (OSError, SyntaxError, Image.DecompressionBombError) as err:
        raise ValueError("PNG 数据损坏") from err
    with pixels:
        if opaque:
            need(pixels.getextrema()[3] == (255, 255), "PNG 意外出现透明区域")
        observed = pixels.getcolors(maxcolors=colors)
        need(observed is None or len(observed) >= colors, "PNG 颜色不足，可能为空白图")
        if "tile" in rule:
            w, h = expected
            a, b = pair(rule["tile"])
            need(
                w % a == h % b == 0 and (a, b) != expected,
                "PNG 重复单元不能整齐铺满画面",
            )
            # Two shifted comparisons cover every tile in constant passes.
            for dx, dy in ((a, 0), (0, b)):
                if dx == w or dy == h:
                    continue
                with (
                    pixels.crop((0, 0, w - dx, h - dy)) as left,
                    pixels.crop((dx, dy, w, h)) as right,
                ):
                    need(
                        left.tobytes() == right.tobytes(), "PNG 重复单元在像素层不一致"
                    )


def _ini(text, rule):
    """Strict section/key exports. Case is significant. No expansion or defaults."""
    need(
        set(rule) <= {"format", "fields", "sizes"}
        and isinstance(rule.get("fields"), dict)
        and rule["fields"]
        and isinstance(rule.get("sizes", {}), dict),
        "分节文本需核对实际字段",
    )
    sections = {}
    current = None
    for index, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith((";", "#")):
            continue
        if match := re.fullmatch(r"\[([^\[\]]+)\]", line):
            name = match[1].strip()
            need(
                name and name not in sections and name.casefold() != "default",
                f"分节文本第 {index} 行含重复段或保留段名",
            )
            current = sections[name] = {}
        else:
            left, eq, value = line.partition("=")
            name = left.strip()
            need(
                current is not None and eq and name and name not in current,
                f"分节文本第 {index} 行无效或含重复键",
            )
            current[name] = value.strip()
    for section, fields in rule["fields"].items():
        need(
            section in sections
            and isinstance(fields, dict)
            and fields
            and all(
                isinstance(v, str) and sections[section].get(k) == v
                for k, v in fields.items()
            ),
            "分节文本键值不符",
        )
    for section, total in rule.get("sizes", {}).items():
        need(
            section in sections
            and type(total) is int
            and len(sections[section]) == total,
            "分节文本记录数量不符",
        )


# Offline track interchange profile. Never resolve a schema, fetch links or build a DOM.
_GPX_NS = "http://www.topografix.com/GPX/1/1"
_GPX_COUNTS = {
    "trk": "tracks",
    "time": "times",
    "ele": "elevations",
    "wpt": "waypoints",
}
_GPX_FIELDS = {*_GPX_COUNTS.values(), "forbidden"}
_POINT = "ele time magvar geoidheight name cmt desc src link sym type fix sat hdop vdop pdop ageofdgpsdata dgpsid extensions"
_GPX_ORDER = {
    "gpx": "metadata wpt trk extensions",
    "metadata": "name desc author copyright link time keywords bounds extensions",
    "author": "name email link",
    "copyright": "year license",
    "link": "text type",
    "trk": "name cmt desc src link number type extensions trkseg",
    "trkseg": "trkpt extensions",
    "wpt": _POINT,
    "trkpt": _POINT,
}
_GPX_ORDER = {parent: names.split() for parent, names in _GPX_ORDER.items()}
_GPX_ATTRIBUTES = {
    "wpt": {"lat", "lon"},
    "trkpt": {"lat", "lon"},
    "link": {"href"},
    "email": {"id", "domain"},
    "copyright": {"author"},
    "bounds": {"minlat", "minlon", "maxlat", "maxlon"},
}
_GPX_XSI = "http://www.w3.org/2001/XMLSchema-instance}schemaLocation"
_GPX_MAX_MEMBERS = 128


def _decimal(s):
    need(
        isinstance(s, str)
        and len(s) <= 64
        and re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", s.strip()),
        "GPX 数值须为有限十进制文本",
    )
    return Decimal(s.strip())


def _coordinates(item):
    lat, lon = _decimal(item.get("lat")), _decimal(item.get("lon"))
    need(-90 <= lat <= 90 and -180 <= lon < 180, "GPX 经纬度越界")
    return lat, lon


def _tags(value):
    need(
        isinstance(value, list)
        and all(isinstance(x, str) and re.fullmatch(r"[\w.-]+", x) for x in value),
        "forbidden 只填本地名，不含前缀",
    )
    return {x.casefold() for x in value}


def _gpx_plan(rule, common):
    need(
        isinstance(rule, dict) and set(rule) <= _GPX_FIELDS | {"segments", "anchors"},
        "GPX 核对字段无效",
    )
    counts = {**common, **rule}
    blocked = _tags(common.get("forbidden", [])) | _tags(rule.get("forbidden", []))
    sizes = rule.get("segments")
    need(
        isinstance(sizes, list)
        and sizes
        and all(type(v) is int and v > 0 for v in sizes),
        "segments 按顺序列出每段的正整数点数",
    )
    for key in _GPX_COUNTS.values():
        if key in counts:
            need(type(counts[key]) is int and counts[key] >= 0, "GPX 数量须为非负整数")
    anchors = {}
    need(isinstance(rule.get("anchors", []), list), "GPX anchors 须为数组")
    for item in rule.get("anchors", []):
        need(
            isinstance(item, dict) and set(item) == {"segment", "point", "lat", "lon"},
            "GPX 指定点需给段号、点号和经纬度",
        )
        i, j = item["segment"], item["point"]
        need(
            type(i) is int
            and type(j) is int
            and 1 <= i <= len(sizes)
            and 1 <= j <= sizes[i - 1]
            and (i, j) not in anchors,
            "GPX 指定点重复或超出段内范围",
        )
        anchors[i, j] = _coordinates(item)
    return counts, blocked, anchors


def gpx_plans(rule):
    """Share the rule check with scope review. Exact member names, no wildcards."""
    fmt = rule.get("format")
    defaults = {k: v for k, v in rule.items() if k != "format"}
    if fmt == "gpx":
        return {None: _gpx_plan(defaults, {})}
    files = defaults.pop("files", None)
    need(
        fmt == "gpx-zip"
        and set(defaults) <= _GPX_FIELDS
        and isinstance(files, dict)
        and 1 <= len(files) <= _GPX_MAX_MEMBERS,
        "分段包需逐份列出 1 至 128 个 GPX 文件",
    )
    names = set()
    for filename in files:
        need(clean(filename).casefold().endswith(".gpx"), "分段包只核验根目录 GPX 文件")
        key = unicodedata.normalize("NFC", filename).casefold()
        need(key not in names, "GPX 文件名冲突")
        names.add(key)
    return {name: _gpx_plan(item, defaults) for name, item in files.items()}


def _gpx(raw, plan):
    expected, blocked, anchors = plan
    sizes = expected["segments"]
    counts = dict.fromkeys(_GPX_COUNTS.values(), 0)
    stack = []
    segment = point = 0
    scalar = ""

    def start(tag, attrs):
        nonlocal segment, point, scalar
        ns, _, name = tag.rpartition("}")
        need(
            len(stack) < 32 and len(attrs) <= 64 and len(tag) <= 512,
            "GPX 标签过长、属性过多或层级过深",
        )
        need(
            name.casefold() not in blocked
            and all(k.rsplit("}", 1)[-1].casefold() not in blocked for k in attrs),
            "GPX 仍含禁止的元素或属性",
        )
        parent = stack[-1][0] if stack else None
        if parent in ("extensions", "*"):
            need(
                ns
                and ns != _GPX_NS
                and name
                not in {
                    "gpx",
                    "trk",
                    "trkseg",
                    "trkpt",
                    "wpt",
                    "rte",
                    "rtept",
                    "ele",
                    "time",
                },
                "GPX 扩展不可冒充标准点、轨迹或时间字段",
            )
            stack.append(["*", -1])
            return
        need(ns == _GPX_NS, "GPX 命名空间不符")
        if parent is None:
            need(
                name == "gpx"
                and attrs.get("version") == "1.1"
                and attrs.get("creator", "").strip()
                and set(attrs) <= {"version", "creator", _GPX_XSI},
                "应为带 creator 的 GPX 1.1 轨迹文件",
            )
        else:
            order = _GPX_ORDER.get(parent, ())
            need(name in order, "GPX 元素层级错误或超出轨迹核对范围")
            index = order.index(name)
            repeat = name in {"trk", "trkseg", "trkpt", "wpt", "link"}
            need(
                index > stack[-1][1] or repeat and index == stack[-1][1],
                "GPX 子项顺序错误或字段重复",
            )
            stack[-1][1] = index
            need(
                set(attrs) == _GPX_ATTRIBUTES.get(name, set()),
                "GPX 必需属性缺失或有额外属性",
            )
        if name in _GPX_COUNTS:
            counts[_GPX_COUNTS[name]] += 1
        if name == "trkseg":
            segment += 1
            point = 0
            need(segment <= len(sizes), "GPX 段数过多")
        elif name in ("trkpt", "wpt"):
            coord = _coordinates(attrs)
            if name == "trkpt":
                point += 1
                need(point <= sizes[segment - 1], "GPX 段内点数过多")
                if (segment, point) in anchors:
                    need(coord == anchors[segment, point], "GPX 指定点位置不符")
        elif name in ("ele", "time"):
            scalar = ""
        stack.append([name, -1])

    def content(value):
        nonlocal scalar
        name = stack[-1][0] if stack else None
        if name in ("ele", "time"):
            need(len(scalar) + len(value) <= 64, "GPX 时间或高程过长")
            scalar += value
        elif name is None or name in _GPX_ORDER or name == "extensions":
            need(not value.strip(), "GPX 结构中夹有异常文本")

    def end(_):
        name, index = stack.pop()
        if name == "trkseg":
            need(point == sizes[segment - 1], "GPX 段内点数不符")
        elif name == "trk":
            need(index == len(_GPX_ORDER["trk"]) - 1, "GPX 有空轨迹")
        elif name == "ele":
            _decimal(scalar)
        elif name == "time":
            stamp = scalar.strip()
            need(
                re.fullmatch(
                    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
                    r"(?:\.[0-9]+)?(?:Z|[+-](?:(?:0[0-9]|1[0-3]):[0-5][0-9]|14:00))?",
                    stamp,
                ),
                "GPX 时间不是完整日期时间",
            )
            try:
                datetime.fromisoformat(stamp[:19])
            except ValueError:
                raise ValueError("GPX 日期时间无效") from None

    def reject(*_):
        raise ValueError("GPX 不接受 DTD、外部实体或处理指令")

    def declaration(version, encoding, standalone):
        need(
            version == "1.0" and (encoding or "UTF-8").lower() == "utf-8",
            "GPX 应为 UTF-8 XML 1.0",
        )

    parser = expat.ParserCreate("UTF-8", "}", intern=None)
    parser.XmlDeclHandler = declaration
    parser.StartDoctypeDeclHandler = parser.ExternalEntityRefHandler = reject
    parser.ProcessingInstructionHandler = reject
    parser.StartElementHandler = start
    parser.CharacterDataHandler = content
    parser.EndElementHandler = end
    need(b"\0" not in raw, "GPX 不接受 NUL 或 UTF-16")
    try:
        parser.Parse(raw, True)
    except expat.ExpatError as err:
        raise ValueError("GPX XML 损坏或并非 UTF-8") from err
    need(segment == len(sizes), "GPX 段数不符")
    for key, total in counts.items():
        need(key not in expected or expected[key] == total, f"GPX {key} 数量不符")


def _gpx_zip(raw, plans):
    # Bound the central directory before ZipFile allocates a ZipInfo for each entry.
    need(
        len(raw) >= 22
        and raw.startswith(b"PK\x03\x04")
        and raw[-22:-18] == b"PK\x05\x06",
        "分段包需为无附加内容的 ZIP",
    )
    disk, origin, local, total, size, offset, comment = struct.unpack_from(
        "<4H2LH", raw, -18
    )
    need(
        not (disk or origin or comment)
        and total == local == len(plans)
        and size <= 256 * 1024
        and offset + size == len(raw) - 22,
        "分段包目录大小、结构或文件数量不符",
    )
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            entries = archive.infolist()
            need(
                len(entries) == total
                and {i.orig_filename for i in entries} == set(plans),
                "分段包文件名重复、缺少或有额外文件",
            )
            need(
                sum(i.file_size for i in entries) <= LIMIT, "分段包解压总量超过 16 MiB"
            )
            for item in entries:
                need(
                    item.orig_filename == item.filename
                    and not item.comment
                    and stat.S_IFMT(item.external_attr >> 16) in {0, stat.S_IFREG}
                    and not item.external_attr & 0x10
                    and not item.flag_bits & 1
                    and item.compress_type
                    in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED),
                    "分段包只允许未加密的普通 GPX 文件",
                )
                with archive.open(item) as member:
                    data = member.read(item.file_size + 1)
                need(len(data) == item.file_size, "分段包内容不完整")
                _gpx(data, plans[item.filename])
    except (
        zipfile.BadZipFile,
        RuntimeError,
        OSError,
        EOFError,
        zlib.error,
        UnicodeError,
        struct.error,
    ) as err:
        raise ValueError("分段包 ZIP 数据损坏") from err


def validate(raw, rule):
    need(len(raw) <= LIMIT, "结构化导出超过 16 MiB，请使用小样本或专门的性能测试")
    if isinstance(rule, dict) and rule.get("format") in ("gpx", "gpx-zip"):
        plans = gpx_plans(rule)
        if rule["format"] == "gpx":
            return _gpx(raw, plans[None])
        return _gpx_zip(raw, plans)
    if isinstance(rule, dict) and rule.get("format") == "png":
        return _png(raw, rule)
    readers = {"json": _json, "csv": _csv, "svg": _svg, "ini": _ini}
    need(
        isinstance(rule, dict) and rule.get("format") in readers,
        "导出核验仅支持 json、csv、svg、png、ini、gpx 或 gpx-zip",
    )
    try:
        readers[rule["format"]](raw.decode("utf-8-sig"), rule)
    except (csv.Error, ET.ParseError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("导出格式损坏或并非 UTF-8") from exc


def slot(key):
    need(
        isinstance(key, str) and re.fullmatch("[a-zA-Z0-9_-]{1,32}", key),
        "导出引用名称无效",
    )
    return key


def remember(memory, key, name, raw):
    key = slot(key)
    need(key not in memory, "同一尺寸不能重复命名下载")
    need(
        sum(len(x["buffer"]) for x in memory.values()) + len(raw) <= LIMIT,
        "重导入样本总量超过 16 MiB",
    )
    memory[key] = payload(name, raw)


def payload(name, raw):
    name = clean(name)
    need(len(raw) <= LIMIT, "导入样本超过 16 MiB")
    return {
        "name": name,
        "mimeType": mimetypes.guess_type(name)[0] or "application/octet-stream",
        "buffer": raw,
    }


def upload(step, memory):
    if "from_download" in step:
        key = slot(step["from_download"])
        need(
            key in memory and not ({"text", "name"} & step.keys()),
            "只能引用本尺寸先前保存的下载",
        )
        return memory[key]
    need(
        isinstance(step.get("text"), str) and "name" in step,
        "仅允许本次下载或内联文本样本",
    )
    return payload(step["name"], step["text"].encode("utf-8"))
