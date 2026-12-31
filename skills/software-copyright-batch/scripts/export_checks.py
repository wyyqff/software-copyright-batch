"""Check data formats offline. Uploads may use memory fixtures or this run's downloads only."""

import csv
import io
import json
import math
import mimetypes
import re
import xml.etree.ElementTree as ET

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


def validate(raw, rule):
    need(len(raw) <= LIMIT, "结构化导出超过 16 MiB，请使用小样本或专门的性能测试")
    if isinstance(rule, dict) and rule.get("format") == "png":
        return _png(raw, rule)
    readers = {"json": _json, "csv": _csv, "svg": _svg, "ini": _ini}
    need(
        isinstance(rule, dict) and rule.get("format") in readers,
        "导出核验仅支持 json、csv、svg、png 或 ini",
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
