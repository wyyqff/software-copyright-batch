"""Review duplicated implementation and instructions in explicitly listed cases.

This is a local lexical diagnostic, not an authorship or licensing decision.
Only source/chapter ordinals and positions, never text or paths, leave the reader.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import keyword
import re
import sys
import tokenize
import unicodedata
from collections import defaultdict
from pathlib import Path

from batch import checked, link, need, script_digest, slug

# Keep a near match only if two substantial runs border a single small edit.
WINDOW, STRIDE, MAX_GAP = 9, 4, 14
MIN_ARM = WINDOW + STRIDE - 1
MAX_FILE = 2_000_000
MAX_PEERS, MAX_ENTRIES, MAX_FINDINGS = 120, 512, 120
# Permit more small comparisons without increasing the original total file
# and chapter budgets (target plus twelve full-size peer manifests).
MAX_ITEMS = 13 * MAX_ENTRIES
MAX_BYTES, MAX_TOKENS, MAX_WORK = 16_000_000, 1_200_000, 4_000_000

# fmt: off
SCRIPT = {".py", ".pyw"}
BRACES = {
    ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".java", ".cs", ".kt",
    ".go", ".rs", ".swift", ".c", ".h", ".cc", ".cpp", ".hpp",
}
MARKUP = {".html", ".htm", ".vue", ".svelte"}
SURFACE = {".css", ".scss", ".less", ".xaml", ".xml", ".svg"}
FOUNDATION = {"ui", "shared", "common", "components", "fixtures", "tests", "test"}
FIXED = set(keyword.kwlist) | {
    "let", "var", "const", "do", "switch", "case", "default", "catch", "throw", "new",
    "function", "void", "of", "this", "true", "false", "null", "undefined", "export",
    "public", "protected", "private", "interface", "static", "match", "when",
}
ACTIVE = {
    "if", "else", "switch", "case", "for", "while", "except", "try", "catch", "match",
    "when", "+", "-", "*", "/", "%", "**", "+=", "-=", "*=", "/=", "&&", "||",
    "!", "<", ">", "<=", ">=", "==", "===", "!=", "!==", "?",
}
# fmt: on
NAME, NUMBER, LITERAL = "\0name", "\0number", "\0text"

# Linear tokenization of common C-style source. Keep quoted text as one token
# so a block of prose, markup or a commented-out function cannot impersonate code.
LEX = re.compile(
    r"(?P<skip>\s+|//[^\n]*|/\*[\s\S]*?\*/)"
    r'|(?P<string>"(?:[^"\\]|\\[\s\S])*"'
    r"|'(?:[^'\\]|\\[\s\S])*'|`(?:[^`\\]|\\[\s\S])*`)"
    r"""|(?P<unclosed>/\*|["'`])"""
    r"|(?P<number>\d[\w.]*)|(?P<name>[\w$]+)"
    r"|===|!==|=>|\+\+|--|\*\*|&&|\|\||[+\-*/!<>=]=|.",
)
# Skip quotes inside a JS regexp literal at common expression starts.
REGEXP = re.compile(r"/(?![*/])(?:[^/\\[\r\n]|\\.|\[(?:[^\]\\\r\n]|\\.)*\])+/[a-z]*")
TAGS = re.compile(r"<!--|<(/?)(script|style)\b[^<>]*>", re.IGNORECASE)
PY_KIND = {tokenize.NAME: NAME, tokenize.NUMBER: NUMBER, tokenize.STRING: LITERAL}
OTHER_KIND = {"name": NAME, "number": NUMBER, "string": LITERAL}

ADVICE = {
    "业务候选": "对照两处输入、规则和结果。仅在含义相同时提取共用逻辑，复测双方边界和回读。",
    "基础实现": "核对公共组件、样式、测试或许可范围。必要复用可保留，复查是否夹带业务规则。",
    "操作手册": "保留必要警告和统一术语，按真实界面核对本章操作、限制和实际结果，重走对应步骤。",
}


_VERBATIM = ('@"', '$@"', '@$"')


def _verbatim_end(body, start):
    """C# verbatim text escapes quotes by doubling them, never with backslashes."""
    interpolated = not body.startswith('@"', start)
    pos = start + (3 if interpolated else 2)
    while pos < len(body):
        char = body[pos]
        pos += 1
        if char == '"':
            if not body.startswith('"', pos):
                return pos
            pos += 1
        elif interpolated and char in "{}":
            if body.startswith(char, pos):
                pos += 1
                continue
            need(char == "{", "插值括号未配对")
            # Quotes or comment markers inside an expression do not delimit
            # the outer literal. Keep its contents out of the duplicate index.
            depth = 1
            while depth:
                if body.startswith(_VERBATIM, pos):
                    pos = _verbatim_end(body, pos)
                    continue
                m = LEX.match(body, pos)
                need(m and m.lastgroup != "unclosed", "插值或注释未闭合")
                depth += (m[0] == "{") - (m[0] == "}")
                pos = m.end()
    raise ValueError("逐字字符串未闭合")


def code_rows(body, python, *, csharp=False):
    if python:
        last = body.count("\n") + int(not body.endswith("\n"))
        for token in tokenize.generate_tokens(io.StringIO(body).readline):
            tag, value, (line, _), _, _ = token
            if tag in {
                tokenize.COMMENT,
                tokenize.NEWLINE,
                tokenize.NL,
                tokenize.ENDMARKER,
            }:
                continue
            if tag == tokenize.ERRORTOKEN and value.strip():
                raise ValueError("无法分词")
            if tag in {tokenize.INDENT, tokenize.DEDENT}:
                value = "\0+" if tag == tokenize.INDENT else "\0-"
            yield (
                value,
                value if value in FIXED else PY_KIND.get(tag, value),
                min(line, last),
            )
        return
    line, pos, prev = 1, 0, ""
    while pos < len(body):
        if csharp and body.startswith(_VERBATIM, pos):
            end = _verbatim_end(body, pos)
            value = body[pos:end]
            yield value, LITERAL, line
            line += value.count("\n")
            pos, prev = end, LITERAL
            continue
        m = LEX.match(body, pos)
        need(m and m.lastgroup != "unclosed", "引号或注释未闭合")
        if m[0] == "/" and prev in {"", "(", "=", ",", ":", "!", "return", "=>"}:
            literal = REGEXP.match(body, pos)
            if literal:
                yield literal[0], LITERAL, line
                pos, prev = literal.end(), LITERAL
                continue
        value, pos = m[0], m.end()
        if m.lastgroup != "skip":
            yield (
                value,
                value if value in FIXED else OTHER_KIND.get(m.lastgroup, value),
                line,
            )
            prev = value
        line += value.count("\n")


def parts(body, ext):
    """Keep inline scripts comparable to standalone JS, never join separate tags."""
    if ext not in MARKUP:
        yield ext, body
        return
    start, pos, opened = 0, 0, ""
    while tag := TAGS.search(body, pos):
        pos = tag.end()
        if tag[0] == "<!--":
            # JS strings may include this delimiter. Only skip real comments
            # outside raw-text elements, keeping the source's physical lines.
            if not opened:
                end = body.find("-->", pos)
                need(end >= 0, "标记注释未闭合")
                yield ".xml", body[start : tag.start()]
                yield None, body[tag.start() : end + 3]
                start = pos = end + 3
            continue
        name = tag[2].lower()
        if not tag[1] and not opened:
            yield ".xml", body[start : tag.end()]
            start, opened = tag.end(), name
        elif tag[1] and opened == name:
            yield ".js" if opened == "script" else ".css", body[start : tag.start()]
            start, opened = tag.start(), ""
    need(not opened, "嵌入标签未闭合")
    yield ".xml", body[start:]


def rows(text, ext):
    if ext == "manual":
        for line, raw in enumerate(text.split("\n"), 1):
            for char in unicodedata.normalize("NFKC", raw).casefold():
                if char.isalnum():
                    yield char, char, line
    elif ext in SURFACE:
        for line, raw in enumerate(text.split("\n"), 1):
            for t in re.finditer(r"[\w-]+|[^\s]", raw):
                yield t[0], t[0], line
    else:
        yield from code_rows(text, ext in SCRIPT, csharp=ext == ".cs")


class Fragment:
    def __init__(self, where, family, shared, offset):
        self.where, self.family, self.shared = where, family, shared
        self.offset = offset
        self.raw, self.shape, self.lines = [], [], []

    def locate(self, start, end):
        return {
            **self.where,
            "from": self.lines[start],
            "to": self.lines[end - 1] + self.raw[end - 1].count("\n"),
            "at": self.offset + start + 1,
            "through": self.offset + end,
        }


class Limit(Exception):
    pass


def local(path):
    # Avoid UNC/device paths and junctions, including in parent components.
    need(
        not str(path).startswith(("\\\\", "//")) and ".." not in path.parts, "路径无效"
    )
    path = path.absolute()
    need(not any(link(p) for p in (*reversed(path.parents), path)), "目录链接")
    return path


ERRORS = (
    OSError,
    TypeError,
    ValueError,
    KeyError,
    AttributeError,
    tokenize.TokenError,
    SyntaxError,
    RecursionError,
    OverflowError,
)


class Review:
    def __init__(self):
        self.index = defaultdict(list)
        self.findings, self.skipped = [], []
        self.counts = {"source": 0, "chapter": 0, "surface": 0, "tokens": 0}
        self.signature = hashlib.sha256(script_digest("reuse_review.py").encode())
        self.remaining, self.work = MAX_BYTES, MAX_WORK
        self.items = {"source": MAX_ITEMS, "chapter": MAX_ITEMS}
        self.bound = True
        self.roots = set()

    def read(self, path, *, source=False):
        """Hash a declared oversized source for supplemental review only."""
        size = path.stat().st_size
        need(size <= MAX_FILE or source, "配置超过上限")
        if size > self.remaining:
            raise Limit
        data = bytearray() if size <= MAX_FILE else None
        digest = hashlib.sha256()
        with path.open("rb") as fp:
            while chunk := fp.read(min(131072, self.remaining + 1)):
                self.remaining -= len(chunk)
                if self.remaining < 0:
                    raise Limit
                digest.update(chunk)
                if data is not None:
                    need(len(data) + len(chunk) <= MAX_FILE, "文件读取期间增大")
                    data.extend(chunk)
        self.signature.update(digest.digest())
        return data

    @staticmethod
    def text(data):
        need(b"\0" not in data, "非文本")
        return data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")

    def project(self, case, project):
        site = {"project": project}
        self.signature.update(project.encode("ascii") + b"\0")
        try:
            cfg = json.loads(self.text(self.read(checked(local(case), "project.json"))))
            need(
                isinstance(cfg["root"], str) and Path(cfg["root"]).is_absolute(),
                "项目根目录",
            )
            root = local(Path(cfg["root"]))
            need(root.is_dir() and root not in self.roots, "重复根目录")
            self.roots.add(root)
        except ERRORS:
            self.bound = False
            self.skipped.append(dict(site, reason="配置、项目根目录无效或重复"))
            return

        manual = cfg.get("manual")
        chapters = manual.get("chapters") if isinstance(manual, dict) else None
        seen = set()
        for field, items in (("source", cfg.get("source")), ("chapter", chapters)):
            if not isinstance(items, list) or not items or len(items) > MAX_ENTRIES:
                self.bound = False
                self.skipped.append(
                    dict(site, scope=field, reason="清单缺失、为空或超过上限")
                )
                continue
            self.items[field] -= len(items)
            if self.items[field] < 0:
                raise Limit
            for no, item in enumerate(items, 1):
                where = dict(site, **{field: no})
                captured = field == "chapter"  # Already hashed with project.json.
                try:
                    if field == "source":
                        need(isinstance(item, str) and len(item) <= 520, "路径无效")
                        path = checked(root, item)
                        need(path not in seen, "重复来源")
                        seen.add(path)
                        ext = path.suffix.lower()
                        # A manual check on an unsupported source must expire too.
                        raw = self.read(path, source=True)
                        captured = True
                        if raw is None:
                            self.skipped.append(
                                dict(where, reason="超过分词上限，仅核摘要，请另核内容")
                            )
                            continue
                        if ext not in SCRIPT | BRACES | MARKUP | SURFACE:
                            self.skipped.append(
                                dict(where, reason="未支持该源码格式，请另核")
                            )
                            continue
                        body = self.text(raw)
                        shared = any(
                            p.casefold() in FOUNDATION for p in Path(item).parts
                        ) or (
                            path.stem.casefold() in FOUNDATION
                            or path.name.casefold().endswith(
                                (".min.js", ".d.ts", ".test.js", ".test.ts")
                            )
                        )
                    else:
                        body, ext, shared = item["body"], "manual", False
                    need(
                        isinstance(body, str) and body.strip() and "\0" not in body,
                        "空文本",
                    )
                    self.consume(body, ext, where, shared)
                    self.counts[field] += 1
                except ERRORS:
                    if not captured:
                        self.bound = False
                    self.skipped.append(
                        dict(where, reason="未能读取、分词、路径重复或超限")
                    )

    def consume(self, body, ext, where, shared):
        offset, line = 0, 0
        for mode, part in parts(body, ext):
            if mode is None:
                line += part.count("\n")
                continue
            family = (
                "surface"
                if mode in SURFACE
                else "manual"
                if mode == "manual"
                else "code"
            )
            block = Fragment(where, family, shared or family == "surface", offset)
            for raw, shape, number in rows(part, mode):
                self.counts["tokens"] += 1
                if self.counts["tokens"] > MAX_TOKENS:
                    raise Limit
                block.raw.append(raw)
                block.shape.append(shape)
                block.lines.append(line + number)
            if family == "surface" and block.raw:
                self.counts["surface"] += 1
            if len(block.raw) >= WINDOW:
                self.compare(block)
            offset += len(block.raw)
            line += part.count("\n")

    def compare(self, right):
        # Index only this project's fragments. Probe every offset in the other
        # side, including earlier ranges of the same source, but never peer vs peer.
        target = right.where["project"] == "self"
        diagonal, ends, options = {}, defaultdict(list), []
        for i in range(len(right.shape) - WINDOW + 1):
            window = tuple(right.shape[i : i + WINDOW])
            if len(set(window)) < 4:
                continue
            key = right.family, window
            for left, j in self.index.get(key, ()):
                self.spend(1)
                span = i - j if left is right else len(left.shape)
                axis = left, i - j
                previous = diagonal.get(axis, 0)
                if span < WINDOW or i < previous:
                    continue
                # Extend this anchor to a maximal run without self-overlap.
                # Do not walk backwards into an already consumed strip. On
                # repeated column declarations that used to extend every
                # WINDOW-th candidate across the same prefix over and over.
                a, b, n = j, i, WINDOW
                while (
                    a
                    and b > previous
                    and n < span
                    and left.shape[a - 1] == right.shape[b - 1]
                ):
                    a, b, n = a - 1, b - 1, n + 1
                stop = min(span, len(left.shape) - a, len(right.shape) - b)
                while n < stop and left.shape[a + n] == right.shape[b + n]:
                    n += 1
                self.spend(n)
                diagonal[axis] = b + n
                if n >= 32:
                    options.append((left, a, a + n, b, b + n, n, False))
                if len(options) + len(ends) > 16_000:
                    raise Limit
                if right.family == "surface" or n < MIN_ARM:
                    continue
                # One short deletion, insertion or substitution may separate
                # two stable runs. Trim a shared delimiter at the join.
                for end in range(b - MAX_GAP, b + WINDOW):
                    for x, y, length in ends.get((left, end), ()):
                        self.spend(1)
                        trim = max(0, x + length - a, end - b)
                        matched = length - trim + n
                        if (
                            trim < WINDOW
                            and length - trim >= MIN_ARM
                            and matched >= 44
                            and max(a - x, b - y) - length + trim
                            <= min(MAX_GAP, matched // 4)
                            and (left is not right or a + n <= y)
                        ):
                            options.append((left, x, a + n, y, b + n, matched, True))
                            self.spend(matched)
                ends[left, b + n].append((a, b, n))
            if target and i % STRIDE == 0:
                self.index[key].append((right, i))

        # Prefer the longest coherent pair over many short overlapping windows.
        taken = defaultdict(list)
        for left, a, end, b, stop, n, edited in sorted(options, key=lambda c: -c[5]):
            if covered(taken[left], a, end, b, stop, left is right):
                continue
            kind = classify(left, a, end, right, b, stop, n, edited)
            if not kind:
                continue
            if len(self.findings) >= MAX_FINDINGS:
                raise Limit
            taken[left].append((a, end, b, stop))
            review = (
                "操作手册"
                if right.family == "manual"
                else "基础实现"
                if left.shared or right.shared
                else "业务候选"
            )
            finding = {
                "kind": kind,
                "left": left.locate(a, end),
                "right": right.locate(b, stop),
                "review": review,
                "advice": ADVICE[review],
            }
            # Include both spans and values. Replacing a rule at the same line
            # must not inherit the previous review, unlike unrelated edits.
            identity = [finding, left.raw[a:end], right.raw[b:stop]]
            key = hashlib.sha256(
                json.dumps(identity, sort_keys=True).encode()
            ).hexdigest()
            self.findings.append(dict(id="D-" + key[:20], **finding))

    def spend(self, n):
        self.work -= n
        if self.work < 0:
            raise Limit


def covered(ranges, a, end, b, stop, same):
    """Collapse repetitive strips, but keep a new occurrence at a new location."""
    for x, p, y, q in ranges:
        if x <= a and end <= p and y <= b and stop <= q:
            return True
        if same and p == y and x <= a and stop <= q:
            return True
    return False


def pipeline(tokens):
    """A return expression may call several transforms without any operator."""
    calls = None
    for current, following in zip(tokens, tokens[1:]):
        if current == "return":
            calls = 0
        elif current in {";", "}", "\0-", "function", "def"}:
            calls = None
        elif calls is not None and current == NAME and following == "(":
            calls += 1
            if calls >= 2:
                return True
    return False


def classify(left, a, end, right, b, stop, n, edited):
    if right.family == "manual":
        if n >= 40 and len(set(left.raw[a:end])) >= 12:
            return "manual-near" if edited else "manual-exact"
        return None
    if right.family == "surface":
        return "surface-exact" if n >= 72 and len(set(left.raw[a:end])) >= 18 else None
    # A long object literal or switch-free DTO with different fields can be
    # structurally identical to many unrelated ones. Require active logic.
    shape = set(left.shape[a:end])
    if edited:
        shape.intersection_update(right.shape[b:stop])
    if len(shape) < 7 or (
        not shape & ACTIVE
        and not (
            "return" in shape
            and pipeline(left.shape[a:end])
            and (not edited or pipeline(right.shape[b:stop]))
        )
    ):
        return None
    if edited:
        return "near"
    if left.raw[a:end] == right.raw[b:stop]:
        return "exact"
    if n < 40:
        return None
    names = [
        (left.raw[a + i], right.raw[b + i])
        for i in range(n)
        if left.shape[a + i] == NAME
    ]
    if len(names) > len(set(names)) and min(len(set(x)) for x in zip(*names)) >= 3:
        return "renamed"
    return None


def analyze(case: Path, peers: dict[str, Path]) -> dict:
    """Compare only explicit, authorized cases. Unread input is never a pass."""
    check = Review()
    project = "self"
    try:
        check.project(case, project)
        if not isinstance(peers, dict) or len(peers) > MAX_PEERS:
            check.bound = False
            check.skipped.append(
                {"project": "peers", "reason": "对照清单无效或超过上限，请分组复核"}
            )
        else:
            for key in sorted(peers, key=str):
                try:
                    need(key != "self", "保留 ID")
                    project = slug(key)
                except (ValueError, TypeError):
                    check.bound = False
                    check.skipped.append(
                        {"project": "peers", "reason": "对照 ID 无效或保留"}
                    )
                    continue
                check.project(peers[key], project)
    except Limit:
        check.bound = False
        check.skipped.append(
            {
                "project": project,
                "reason": "达到总量或比较上限，本项及后续范围未核完，请分组复核",
            }
        )
    return {
        "complete": not check.skipped,
        "bound": check.bound,
        "stamp": check.signature.hexdigest(),
        "counts": check.counts,
        "findings": check.findings,
        "skipped": check.skipped,
    }


def location(item):
    project = "本项目" if item["project"] == "self" else item["project"]
    part = (
        f"源码第{item['source']}项"
        if "source" in item
        else f"手册第{item['chapter']}章"
    )
    return f"{project} {part} 第{item['from']}–{item['to']}行"


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="本地复核已授权的源程序和手册，不运行软件"
    )
    parser.add_argument("case", type=Path, help="含 project.json 的项目资料目录")
    parser.add_argument(
        "--peer", action="append", default=[], help="可重复，格式为脱敏ID=资料目录"
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    peers = {}
    for item in args.peer:
        key, sep, path = item.partition("=")
        if not sep or not path.strip() or key in peers:
            parser.error("对照请使用不重复的脱敏ID=资料目录")
        peers[key] = Path(path)
    result = analyze(args.case, peers)
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        counts = result["counts"]
        print(
            f"已读源码 {counts['source']} 件、章节 {counts['chapter']} 段。"
            f"找到 {len(result['findings'])} 对候选，不判断原创性。"
        )
        labels = {
            "exact": "相同词元",
            "renamed": "标识符或值有变化",
            "near": "局部改动",
            "manual-exact": "相同正文",
            "manual-near": "近似正文",
            "surface-exact": "重复界面片段",
        }
        for f in result["findings"]:
            print(
                f["id"],
                f["review"],
                labels[f["kind"]],
                location(f["left"]),
                "与",
                location(f["right"]),
                f["advice"],
            )
        for skip in result["skipped"]:
            part = (
                "源码第" + str(skip["source"]) + "项"
                if "source" in skip
                else "手册第" + str(skip["chapter"]) + "章"
                if "chapter" in skip
                else ""
            )
            print("未核完", skip["project"], part, skip["reason"])
    return 0 if result["complete"] else 1


if __name__ == "__main__":
    sys.exit(main())
