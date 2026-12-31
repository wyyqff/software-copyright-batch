"""Check final OfficeCLI Word parts against verified source, manual and screenshots."""

import hashlib
import io
import posixpath
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from documents import ordinal

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"


def require(value, message):
    if not value:
        raise ValueError("Word 核对失败，" + message)


def xml(z, key):
    data = z.read(key)
    require(b"<!DOCTYPE" not in data and b"<!ENTITY" not in data, "不支持外部定义")
    return ET.fromstring(data)


def text(p):
    return "".join(n.text or "" for n in p.iter(W + "t"))


def relationships(z):
    links = {}
    for name in z.namelist():
        if not name.endswith(".rels"):
            continue
        parent = posixpath.dirname(posixpath.dirname(name))
        for rel in xml(z, name):
            target = rel.attrib["Target"]
            require(
                rel.get("TargetMode", "Internal") == "Internal"
                and not re.match(r"^(?:[a-z]+:|//)", target, re.I),
                "存在外部关系",
            )
            part = posixpath.normpath(posixpath.join(parent, target)).lstrip("/")
            require(part in z.namelist(), "引用目标丢失")
            if name == "word/_rels/document.xml.rels":
                identifier = rel.attrib["Id"]
                require(identifier not in links, "关系标识冲突")
                links[identifier] = part
    return links


def envelope(z, title):
    names = z.namelist()
    require(len({n.casefold() for n in names}) == len(names), "重复的文档部件")
    require(
        not any(
            re.search(r"(^|/)(vbaProject|activeX|embeddings)(/|\.|$)", n, re.I)
            for n in names
        ),
        "存在嵌入对象或宏",
    )
    require(
        not any(re.search(r"(^|/)(comments|people)", n, re.I) for n in names),
        "存在批注或协作者记录",
    )
    core = xml(z, "docProps/core.xml")
    require(core.findtext("{*}title") == title, "文档属性题名与版本不符")
    for key in ("creator", "lastModifiedBy"):
        require(
            core.findtext("{*}" + key) in (None, "", "OfficeCLI"),
            "文档属性可能包含个人署名",
        )
    if "docProps/custom.xml" in names:
        require(
            all(
                x.get("name") in {"OfficeCLI.Version", "OfficeCLI.LastModified"}
                for x in xml(z, "docProps/custom.xml")
            ),
            "存在未审查的自定义属性",
        )
    return relationships(z)


def layout(z, doc, links, title, start):
    sections = doc.findall(".//" + W + "sectPr")
    require(len(sections) == 1, "存在多节或缺少节设置")
    section = sections[0]
    ref = section.find(W + "headerReference")
    require(ref is not None and ref.get(R + "id") in links, "正文缺少关联页眉")
    header = xml(z, links[ref.get(R + "id")])
    require(
        text(header).startswith(title + "　〔内部核对稿〕"),
        "页眉名称、版本或核对稿标识不符",
    )
    require(
        any((tag.text or "").strip() == "PAGE" for tag in header.iter(W + "instrText")),
        "页眉缺少动态页码",
    )
    page = section.find(W + "pgNumType")
    require(
        page is not None and page.get(W + "start") == str(start), "分卷起始页码不符"
    )
    size = section.find(W + "pgSz")
    require(
        size is not None
        and all(
            abs(int(size.get(W + k, "0")) - v) <= 2
            for k, v in (("w", 11906), ("h", 16838))
        ),
        "纸张不是预期的纵向 A4",
    )
    margins = section.find(W + "pgMar")
    require(
        margins is not None
        and all(
            abs(int(margins.get(W + k, "0")) - v) <= 2
            for k, v in (
                ("top", 1191),
                ("bottom", 1191),
                ("left", 1134),
                ("right", 1134),
            )
        ),
        "页边距偏离核页模板",
    )
    for root in (doc, header):
        require(
            not any(
                e.tag
                in {W + t for t in ("del", "ins", "moveFrom", "moveTo", "delText")}
                for e in root.iter()
            ),
            "发现未处理的修订",
        )
        require(
            not any(
                e.tag in {W + "vanish", W + "webHidden"}
                and e.get(W + "val", "1") not in ("0", "false", "off")
                for e in root.iter()
            ),
            "发现隐藏文字",
        )


def compare(z, doc, links, rows, manual):
    body = doc.find(W + "body")
    paragraphs = body.findall(W + "p")
    require(
        len(paragraphs) == len(rows)
        and all(p.tag in (W + "p", W + "sectPr") for p in body),
        "段落数异常或含额外正文",
    )
    used = set()
    for i, (p, (expected, shot)) in enumerate(zip(paragraphs, rows), 1):
        require(
            text(p) == expected, ("手册正文" if manual else "源程序") + f"第 {i} 段不符"
        )
        images = list(p.iter(A + "blip"))
        require(len(images) == int(shot is not None), f"第 {i} 段配图位置错误")
        if shot is None:
            continue
        part = links.get(images[0].get(R + "embed"))
        require(
            part and hashlib.sha256(z.read(part)).hexdigest() == shot,
            "嵌入图片与实测截图不符",
        )
        size = p.find(".//" + WP + "extent")
        require(
            size is not None
            and all(0 < int(size.get(axis, 0)) <= 17 * 360000 for axis in ("cx", "cy")),
            "截图尺寸超出模板",
        )
        used.add(part)
    require(
        used == {k for k in z.namelist() if "media" in k.split("/")[:-1]},
        "存在未使用的媒体资源",
    )


def audit_docx(data, title, start, rows, manual=False):
    with ZipFile(io.BytesIO(data)) as z:
        links = envelope(z, title)
        doc = xml(z, "word/document.xml")
        layout(z, doc, links, title, start)
        compare(z, doc, links, rows, manual)


def audit_documents(archive, prefix, cfg, parts, sections):
    form = prefix + "01_登记材料（内部核对稿）/"
    title = f"{cfg['name']} {cfg['version']}"
    for i, (label, start, lines) in enumerate(parts, 2):
        code = archive.read(form + f"{i:02}_源程序_{label}.docx")
        audit_docx(code, title, start, [(line, None) for line in lines])
    rows = [(title + " 操作手册", None)]
    for i, (name, body, shot) in enumerate(sections, 1):
        rows.append((f"{ordinal(i)}、{name}", None))
        rows.extend((s, None) for s in body.splitlines() if s.strip())
        if shot:
            rows.append(("", shot))
    manual = archive.read(form + f"{len(parts) + 2:02}_操作手册.docx")
    audit_docx(manual, title, 1, rows, True)
