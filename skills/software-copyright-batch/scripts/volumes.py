"""Assemble the printed volumes solely from a verified native release."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import zipfile

import batch
from batch import clean, need, checked, digest
import design_report
import print_review
import replay

GUIDE = "00_请先阅读.txt"
FORM = "01_登记材料（内部核对稿）/"
APP = "02_软件本体/"
SUPPORT = "03_中间材料/"
EDIT = SUPPORT + "可编辑文档/"
EXAMPLES = SUPPORT + "试用样例/"
REFERENCE = FORM + "01_填表参考.txt"
SOURCE = FORM + "02_源程序.pdf"
DESIGN = FORM + "03_软件设计说明书.pdf"
MANUAL = SUPPORT + "图解操作手册.pdf"
DETAIL = SUPPORT + "验收与溯源.html"
OWNER = SUPPORT + "权属与经办变量.json"
COVER = "00_打开交接台.html"
LESSONS = "00_复盘/批量制作可行性.html"
LIBRARY = "00_复盘/登记资料研读.html"


def title(row):
    return row["cfg"]["name"] + " " + row["cfg"]["version"]


def label(row, n):
    return clean(f"{n:02}_{row['cfg']['name']}_{row['cfg']['version']}")


def store(root, name, raw):
    path = root
    for part in name.split("/"):
        path = path / clean(part)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as file:
        file.write(raw.encode("utf8") if isinstance(raw, str) else raw)
    return path


def specimen(row):
    samples = replay.samples(row["scenes"])
    return {k: (EXAMPLES + step["sample"]["name"], step) for k, step in samples.items()}


def original_captures(row):
    for item in row["cfg"]["manual"]["chapters"]:
        key = "images/" + clean(item["image"])
        data = checked(row["case"], key).read_bytes()
        need(
            sha256(data).hexdigest() == row["proof"]["proof"][key],
            "核图时原始截图有变化",
        )
        yield data


def pdf_check(row, raw, *, design=True):
    cfg = row["cfg"]
    name = title(row)
    parts, _ = batch.select(row["code"], cfg["selection"])
    heads = cfg["manual"]["chapters"]
    manual = batch.manual_sections(cfg["manual"], [True] * len(heads))
    pages = row["receipt"]["audit"]["manual_pages"]
    source = print_review.audit_source(raw[SOURCE], name, parts)
    need(
        len(source["rows"]) == sum(row["receipt"]["audit"]["pages"]),
        "印刷页数与程序物理分页不一致",
    )
    result = dict(
        source=source,
        manual=print_review.audit_manual(
            raw[MANUAL], name, manual, pages, originals=original_captures(row)
        ),
    )
    if design:
        result["design"] = design_report.audit(raw[DESIGN], name, row["design_pages"])
    return result


def blank(value):
    if isinstance(value, dict):
        return all(blank(x) for x in value.values())
    if isinstance(value, list):
        return all(blank(x) for x in value)
    return value == ""


def image_paths(z, prefix, cfg):
    """Native archives number images by chapter, independent of scene file names."""
    packed = [
        k[len(prefix + SUPPORT) :]
        for k in z.namelist()
        if k.startswith(prefix + SUPPORT + "images/")
    ]
    chapters = cfg["manual"]["chapters"]
    need(len(packed) == len(chapters), "章节与图像清单不匹配")
    return {"images/" + clean(c["image"]): k for c, k in zip(chapters, packed)}


def unpack(zipfile_path, row, root):
    cfg = row["cfg"]
    receipt = row["receipt"]
    need(
        not batch.link(zipfile_path) and digest(zipfile_path) == receipt["zip_sha256"],
        "单项核对包与回执不符",
    )
    files = row["proof"]["files"]
    result = []
    with zipfile.ZipFile(zipfile_path) as archive:
        prefix = cfg["name"] + "_" + cfg["version"] + "/"
        docs = sorted(
            k
            for k in archive.namelist()
            if k.startswith(prefix + FORM) and k.endswith(".docx")
        )
        need(
            len(docs) == len(receipt["audit"]["pages"]) + 1
            and docs[-1].endswith("_操作手册.docx")
            and all("_源程序_" in k for k in docs[:-1]),
            "原包 Word 卷次有误",
        )
        for name in docs:
            result.append(store(root, EDIT + Path(name).name, archive.read(name)))
        for path in (REFERENCE, OWNER):
            raw = archive.read(prefix + path)
            if path == OWNER:
                need(blank(json.loads(raw)), "变量文件意外填入个人资料")
            store(root, path, raw)
        image_keys = image_paths(archive, prefix, cfg)
        for group in (
            files,
            {k: d for k, d in row["proof"]["proof"].items() if k.startswith("images/")},
        ):
            for path, expected in group.items():
                part = (APP if group is files else SUPPORT) + path
                stored = part if group is files else SUPPORT + image_keys[path]
                raw = archive.read(prefix + stored)
                need(sha256(raw).hexdigest() == expected, "成品文件与证据不符 " + path)
                store(root, part, raw)
    for path, step in specimen(row).values():
        name = step["sample"]["name"]
        source = checked(row["case"], "samples/" + name)
        data = replay.sample_bytes(source.read_bytes(), step)
        need(
            sha256(data).hexdigest() == row["proof"]["samples"][name], "交接样例已变化"
        )
        store(root, path, data)
    return result


def bind_pages(row):
    chapters = [
        (item.text, i)
        for i, lines in enumerate(row["design_pages"], 1)
        for item in lines
        if item.kind == "heading"
    ]
    need(len(chapters) == len(row["refs"]), "设计章节位置核对失败")
    for ref, (_, p) in zip(row["refs"], chapters):
        ref["design_page"] = p
    return chapters


def design_file(root, row):
    # OfficeCLI stores its own action file beside the DOCX. Only the checked
    # document may cross the boundary into the staged directory.
    with TemporaryDirectory(prefix="scb-design-") as td:
        target = Path(td) / "01_软件设计说明书.docx"
        actual = design_report.write(target, title(row), row["design"])
        need(actual == row["design_pages"], "设计排版发生变化")
        return store(root, EDIT + target.name, target.read_bytes())


def generate(base, row, root, *, include_design=True):
    docs = unpack(
        row.get(
            "native_file", base / "outputs" / "交付" / clean(row["receipt"]["file"])
        ),
        row,
        root,
    )
    name = title(row)
    extras = [design_file(root, row)] if include_design else []
    frozen = {path: digest(path) for path in docs + extras}
    exports = print_review.export(docs + extras)
    need(
        all(
            not batch.link(path) and digest(path) == sha for path, sha in frozen.items()
        ),
        "打印期间可编辑稿发生变化，请从核对包重新生成",
    )
    if include_design:
        row["design_digest"] = frozen[extras[0]]
    need(len(exports) == len(docs) + len(extras), "缺少 Word 打印结果")
    manual = exports[len(docs) - 1]
    parts, _ = batch.select(row["code"], row["cfg"]["selection"])
    code_marks = [(part, first) for part, first, _ in parts] + [
        (e["title"], e["page"]) for e in row.get("refs", []) if e["page"]
    ]
    code_marks.sort(key=lambda t: t[1])
    pdfs = {
        SOURCE: print_review.combine(
            exports[: len(docs) - 1], name + " 源程序", code_marks
        ),
        MANUAL: print_review.combine([manual], name + " 操作手册"),
    }
    if include_design:
        pdfs[DESIGN] = print_review.combine(
            [exports[-1]], name + " 软件设计说明书", bind_pages(row)
        )
    checks = pdf_check(row, pdfs, design=include_design)
    images = checks["manual"]["images"]
    captions = [
        (c["title"], p) for c, p in zip(row["cfg"]["manual"]["chapters"], images)
    ]
    pdfs[MANUAL] = print_review.combine([manual], name + " 操作手册", captions)
    for path, data in pdfs.items():
        store(root, path, data)
    row["print"] = checks
    return checks
