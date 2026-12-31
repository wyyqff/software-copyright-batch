"""Independent OfficeCLI adapter for internal review copies (tested with 1.0.151)."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET


def office(*args):
    exe = shutil.which("officecli")
    if not exe:
        raise RuntimeError("未安装 OfficeCLI 1.0.151，可选 --mode draft")
    env = dict(os.environ, OFFICECLI_SKIP_UPDATE="1", OFFICECLI_NO_AUTO_RESIDENT="1")
    raw = args == ("--version",)
    cmd = [exe, *map(str, args)]
    if not raw:
        cmd.append("--json")
    result = subprocess.run(
        cmd, capture_output=True, encoding="utf-8", env=env, timeout=300
    )
    if result.returncode:
        raise RuntimeError(
            f"OfficeCLI {args[0]} 失败：" + (result.stderr or result.stdout)[-400:]
        )
    if raw:
        return result.stdout.strip()
    answer = json.loads(result.stdout)
    if not answer.get("success", True):
        raise RuntimeError(str(answer)[:300])
    return answer.get("data", answer)


def theme(path):
    xml = office("raw", path, "/theme")

    def revise(match):
        face = "SimSun" if match[1] == "ea" else "Times New Roman"
        return re.sub(r'typeface="[^"]*"', f'typeface="{face}"', match[0])

    pattern = r"<(?:\w+:)?(ea|latin|cs)\b[^>]*>"
    updated = re.sub(pattern, revise, xml)
    if updated != xml:
        office(
            "raw-set",
            path,
            "/theme",
            "--action",
            "replace",
            "--xpath",
            "/*",
            "--xml",
            re.sub(r"^\s*<\?xml[^>]*>\s*", "", updated),
        )
    root = ET.fromstring(office("raw", path, "/theme"))
    for family in ("majorFont", "minorFont"):
        for slot, font in [
            ("latin", "Times New Roman"),
            ("cs", "Times New Roman"),
            ("ea", "SimSun"),
        ]:
            node = root.find(".//{*}" + family + "/{*}" + slot)
            if node is None or node.get("typeface") != font:
                raise ValueError("主题字体复核失败")


def ordinal(n):
    units = "零一二三四五六七八九"
    if n < 10:
        return units[n]
    if n >= 100:
        return str(n)
    tens, ones = divmod(n, 10)
    return (units[tens] if tens > 1 else "") + "十" + (units[ones] if ones else "")


def line_grid(n):
    """Rebalance real rows only. A short volume may physically have a short tail."""
    if n <= 0:
        raise ValueError("没有可排版的源码行")
    pages = (n + 54) // 55
    q, r = divmod(n, pages)
    if q < 50:
        return [55] * (pages - 1) + [n - 55 * (pages - 1)]
    return [q + 1] * r + [q] * (pages - r)


def leading(rows):
    """Exact twips, leaving the unused part of 255 mm below one line."""
    return 13.0 if rows >= 55 or rows < 50 else (720 * 20 // rows) / 20


def make_doc(path, title, start, rows, strict, code):
    office("create", path, "--locale", "zh-CN")
    actions = []

    def set_at(address, **fields):
        actions.append(dict(command="set", path=address, props=fields))

    def add(address, kind, **fields):
        actions.append(dict(command="add", parent=address, type=kind, props=fields))

    set_at(
        "/",
        title=title,
        **{"docDefaults.font": "SimSun", "docDefaults.color": "#000000"},
    )
    set_at(
        "/section[1]",
        pageStart=str(start),
        pageWidth="21cm",
        pageHeight="29.7cm",
        marginLeft="2cm",
        marginRight="2cm",
        marginTop="2.1cm",
        marginBottom="2.1cm",
        marginHeader="0.9cm",
        marginFooter="0.9cm",
    )
    normal = {"font": "SimSun", "color": "#000000"}
    add(
        "/",
        "header",
        text=title + "　〔内部核对稿〕",
        size="9pt",
        type="default",
        **normal,
    )
    head = "/header[1]/p[1]"
    add(head, "ptab", align="right", relativeTo="margin")
    add(head, "run", text="第 ", size="9pt", **normal)
    add(head, "field", fieldType="page", size="9pt", **normal)
    add(head, "run", text=" 页", size="9pt", **normal)
    expected = []
    spacing = (
        iter(leading(k) for k in line_grid(len(rows)) for _ in range(k))
        if code
        else None
    )
    for i, (kind, text, shot) in enumerate(rows, 1):
        if kind == "image":
            add("/body", "paragraph", align="center", text="")
            img, _, w, h = shot
            width = min(16.8, 17 * w / h)
            add(
                f"/body/p[{i}]",
                "picture",
                src=str(img.resolve()),
                alt=text,
                width=f"{width:.2f}cm",
            )
            expected.append("")
            continue
        style = dict(
            normal,
            **{
                "font.ea": "SimSun",
                "lineRule": "exact",
                "spaceBefore": "0pt",
                "spaceAfter": "0pt",
            },
        )
        if code:
            style.update(
                size="8pt",
                lineSpacing=f"{next(spacing):g}pt",
                widowControl="false",
                keepNext="false",
                keepLines="false",
            )
        elif kind == "design":
            role, height, new_page, indent, prose_size = shot
            style.update(
                size={
                    "book": "17pt",
                    "heading": "14pt",
                    "route": "10.5pt",
                    "prose": f"{prose_size:g}pt",
                }[role],
                lineSpacing=f"{height:g}pt",
                widowControl="false",
                keepNext="false",
                keepLines="false",
                align="center" if role == "book" else "left",
            )
            if role in ("book", "heading"):
                style.update(bold="true", font="SimHei", **{"font.ea": "SimHei"})
            if new_page:
                style["pageBreakBefore"] = "true"
            if role == "prose" and indent:
                style["firstLineChars"] = "200"
        elif kind in ("title", "head"):
            style.update(
                font="SimHei",
                size="17pt" if kind == "title" else "15pt",
                lineSpacing="24pt",
                keepNext="true",
                spaceBefore="10pt",
                spaceAfter="7pt",
                bold="true",
                align="center" if kind == "title" else "left",
            )
        else:
            style.update(
                size="12pt",
                lineSpacing="22pt",
                spaceAfter="8pt",
                firstLineChars="200",
                keepLines="true",
            )
        if kind == "step":
            style.update(keepNext="true", keepLines="true")
        if (
            kind == "head"
            and i > 1
            and rows[i - 2][0] == "image"
            and not any(r[0] == "image" for r in rows[i:])
        ):
            # Begin the reference appendix together, away from the last operation.
            style["pageBreakBefore"] = "true"
        add("/body", "paragraph", text=text, **style)
        expected.append(text)
    instructions = path.with_suffix(".batch.json")
    instructions.write_text(json.dumps(actions, ensure_ascii=False), encoding="utf8")
    office("batch", path, "--input", instructions, "--stop-on-error")
    theme(path)
    status = office("validate", path)
    if status.get("count") != 0 or status.get("errors"):
        raise ValueError(f"{path.name} 结构检查未通过")
    doc = ET.fromstring(office("raw", path, "/document"))
    paragraphs = doc.findall(".//{*}body/{*}p")
    actual = ["".join(x.text or "" for x in p.findall(".//{*}t")) for p in paragraphs]
    if actual != expected:
        delta = next(
            (n for n, (x, y) in enumerate(zip(actual, expected), 1) if x != y),
            len(actual) + 1,
        )
        raise ValueError(
            f"{path.name} 回读不一致，检查段落 {delta}（实际 {len(actual)}，应有 {len(expected)}）"
        )
    if len(doc.findall(".//{*}drawing")) != sum(row[0] == "image" for row in rows):
        raise ValueError(f"{path.name} 嵌图数量与操作章节不符")
    if not strict:
        return None
    count = office("view", path, "stats", "--page-count").get("pages")
    if not isinstance(count, int) or count <= 0:
        raise RuntimeError("未取得 Word 实际页数")
    if code and count != (len(rows) + 54) // 55:
        raise ValueError(f"{path.name} 实测 {count} 页，检查字体、换行或页边距")
    return count


def render(folder, title, parts, sections, strict):
    if not re.search(r"(?<![\d.])1\.0\.151(?![\d.])", office("--version")):
        raise RuntimeError("本版适配 OfficeCLI 1.0.151，请核对版本或先生成 draft")
    files = []
    counts = []
    for i, (label, first, lines) in enumerate(parts, 2):
        path = folder / f"{i:02}_源程序_{label}.docx"
        counts.append(
            make_doc(
                path, title, first, [("code", x, None) for x in lines], strict, True
            )
        )
        files.append(path)
    rows = [("title", title + " 操作手册", None)]
    for n, (section, body, pic) in enumerate(sections, 1):
        rows.append(("head", f"{ordinal(n)}、{section}", None))
        rows.extend(
            ("step" if pic else "text", s, None) for s in body.splitlines() if s.strip()
        )
        if pic:
            rows.append(("image", section, pic))
    manual = folder / f"{len(files) + 2:02}_操作手册.docx"
    manual_pages = make_doc(manual, title, 1, rows, strict, False)
    return files + [manual], counts, manual_pages
