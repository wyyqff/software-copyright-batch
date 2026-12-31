"""Typeset evidence-backed technical chapters, separate from the illustrated guide."""

from dataclasses import dataclass, replace
from functools import lru_cache
import re
import unicodedata

import batch
from batch import need
import documents
import print_review
import word_review

CLOSE = frozenset("）、〕〉》】”’」』，。！？；：％·),.!?%]…")
OPEN = frozenset("（〔〈《【“‘「『([")
TOKEN = re.compile(r"[A-Za-z0-9_./%+-]")


def cols(text):
    return sum(
        0
        if unicodedata.combining(c)
        else 2
        if unicodedata.east_asian_width(c) in "WF"
        else 1
        for c in text
    )


def single(s):
    return (
        isinstance(s, str)
        and s.strip() == s
        and bool(s)
        and not re.search(r"[\x00-\x1f\u200b-\u200f\u2028-\u202e\ufeff]", s)
    )


def check(data, sources):
    """Validate title, body, optional business flow, and unique line references."""
    need(
        isinstance(data, dict)
        and set(data) == {"sections"}
        and isinstance(data["sections"], list)
        and data["sections"],
        "设计说明缺少章节",
    )
    references = []
    unique = set()
    seen = set()
    for i, item in enumerate(data["sections"], 1):
        need(
            isinstance(item, dict)
            and set(item) <= {"title", "paragraphs", "route", "source", "anchor"},
            f"第 {i} 节字段无效",
        )
        title = item.get("title")
        need(
            single(title)
            and cols(title) <= 62
            and not title.startswith(("【待", "{{")),
            f"第 {i} 节标题无效",
        )
        paras = item.get("paragraphs")
        need(
            isinstance(paras, list)
            and len(paras) >= 2
            and all(single(s) for s in paras),
            f"第 {i} 节需写清设计和边界",
        )
        for field in [title, *paras]:
            normalized = print_review.compact(
                unicodedata.normalize("NFKC", field)
            ).casefold()
            need(normalized not in seen, f"第 {i} 节标题或段落重复")
            seen.add(normalized)
        route = item.get("route", [])
        if route:
            need(
                isinstance(route, list)
                and 2 <= len(route) <= 6
                and all(single(s) for s in route)
                and cols(" → ".join(route)) <= 76
                and len(set(route)) == len(route),
                f"第 {i} 节流程需为简短且不同的节点",
            )
        key = item.get("source")
        needle = item.get("anchor")
        need(
            key in sources and single(needle) and len(needle) >= 4,
            f"第 {i} 节需指向实际业务源码",
        )
        lines = [n for n, s in enumerate(sources[key], 1) if needle in s]
        need(
            len(lines) == 1 and (key, lines[0]) not in unique,
            f"第 {i} 节源码锚点不能唯一定位或与另一节相同",
        )
        unique.add((key, lines[0]))
        references.append(dict(title=title, source=key, line=lines[0]))
    batch.check_handoff({"manual": data})
    return references


def wrap_text(text, limit):
    """Move an unbroken Latin token or a Chinese closing mark to a legal break."""
    chunks = []
    start = 0
    width = limit - 4  # two em first-line indent
    while start < len(text):
        n = start
        used = 0
        breaks = []
        while n < len(text):
            used += cols(text[n])
            if used > width:
                break
            n += 1
            if n == len(text):
                breaks.append(n)
                break
            a, b = text[n - 1], text[n]
            if a in OPEN or b in CLOSE or b.isspace() or unicodedata.combining(b):
                continue
            if TOKEN.fullmatch(a) and TOKEN.fullmatch(b):
                continue
            breaks.append(n)
        need(n > start, "无法排版设计正文")
        pos = breaks[-1] if breaks and breaks[-1] - start >= 0.55 * (n - start) else n
        # Avoid a final line consisting of two characters and a full stop.
        if pos < len(text) and len(text) - pos < 13 and cols(text[pos:]) < 14:
            choices = [
                p
                for p in breaks
                if 14 <= cols(text[p:]) <= limit and cols(text[start:p]) >= width * 0.55
            ]
            if choices:
                pos = choices[-1]
        chunks.append(text[start:pos])
        start = pos
        width = limit
    return chunks


@dataclass(frozen=True)
class Line:
    kind: str
    text: str
    first: int = 0
    remaining: int = 0
    height: float = 0
    size: float = 11


def lines(data, limit):
    # 17 cm type area. Reserve space for automatic Latin/CJK kerning.
    size = min(12.5, (1810 // limit) / 2)
    result = [Line("book", "软件设计说明书")]
    for i, item in enumerate(data["sections"], 1):
        result.append(Line("heading", f"{documents.ordinal(i)}、{item['title']}"))
        if item.get("route"):
            result.append(Line("route", " → ".join(item["route"])))
        for paragraph in item["paragraphs"]:
            parts = wrap_text(paragraph, limit)
            for j, s in enumerate(parts):
                result.append(
                    Line("prose", s.strip(), j, len(parts) - 1 - j, size=size)
                )
    return result


def distribute(items):
    # Choose whole paragraph breaks first. Never strand a heading, first line or
    # last line. Counts exclude all headings and path captions.
    @lru_cache(None)
    def best(a):
        if a == len(items):
            return 0, ()
        count = 0
        overhead = 0
        answer = None
        for i in range(a, len(items)):
            row = items[i]
            if row.kind != "prose":
                overhead += dict(book=35, heading=30, route=23)[row.kind]
                continue
            count += 1
            if count < 30:
                continue
            if overhead + count * 17.5 > 718 or count > 39:
                break
            if row.remaining == 1 or (row.remaining and row.first == 0):
                continue
            following = best(i + 1)
            if not following:
                continue
            space = min(22.5, int((718 - overhead) * 20 / count) / 20)
            cost = (
                following[0]
                + (8 if row.remaining else 0)
                + (space - 19.6) ** 2
                + (max(0, 700 - overhead - count * space) / 15) ** 2
            )
            candidate = (cost, ((i + 1, space), *following[1]))
            if not answer or cost < answer[0]:
                answer = candidate
        return answer

    plan = best(0)
    if not plan:
        return None
    cost, ends = plan
    pages = []
    start = 0
    for end, spacing in ends:
        heights = dict(book=35, heading=30, route=23, prose=spacing)
        pages.append(
            [replace(row, height=heights[row.kind]) for row in items[start:end]]
        )
        start = end
    return cost, pages


def layout(data):
    choices = []
    for limit in (82, 84, 80, 78, 76, 74, 72, 70, 68):
        plan = distribute(lines(data, limit))
        if plan:
            score, pages = plan
            choices.append((score + (82 - limit) ** 2 * 0.36, pages))
    need(
        choices,
        "设计正文无法自然排成每页至少 30 行。查漏补足实际设计或单独留作内部说明，禁止复制凑页",
    )
    pages = min(choices, key=lambda c: c[0])[1]
    need(len(pages) < 60, "长篇设计需另行核对交存范围")
    return pages


def write(file, title, data):
    pages = layout(data)
    rows = []
    for n, page in enumerate(pages):
        for j, row in enumerate(page):
            rows.append(
                (
                    "design",
                    row.text,
                    (row.kind, row.height, n > 0 and j == 0, row.first == 0, row.size),
                )
            )
    actual = documents.make_doc(file, title, 1, rows, True, False)
    need(
        actual == len(pages),
        f"设计 Word 实有 {actual} 页，预排 {len(pages)} 页，请复核行宽",
    )
    word_review.audit_docx(
        file.read_bytes(), title, 1, [(s, None) for _, s, _ in rows], True
    )
    return pages


def audit(raw, title, pages):
    counts = []
    with print_review.reviewed_pdf(raw, len(pages)) as (book, _):
        for i, rows in enumerate(pages):
            with print_review.inspect_page(book, i) as (_, text, w, h):
                print_review.header(
                    text.get_text_bounded(0, h - 50, w, h), title, i + 1
                )
                ink = text.get_text_bounded(0, 0, w, h - 50)
                print_review.same_text(
                    ink, "".join(row.text for row in rows), f"设计第 {i + 1} 页"
                )
                top = h - 59.5
                count = 0
                for j, row in enumerate(rows):
                    actual = text.get_text_bounded(0, top - row.height, w, top)
                    print_review.same_text(
                        actual, row.text, f"设计第 {i + 1} 页第 {j + 1} 行"
                    )
                    top -= row.height
                    if row.kind == "prose":
                        count += 1
                need(count >= 30, f"设计第 {i + 1} 页正文行不足")
                counts.append(count)
    return dict(rows=counts)
