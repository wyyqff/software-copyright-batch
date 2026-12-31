"""Offline, read-only hints for explicitly trusted, existing PDF deposits."""

import argparse
import json
import os
import re
import stat
import sys
import unicodedata
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

MAX_BYTES = 64 * 1024 * 1024
MAX_PAGES = 300
MAX_CHARS = 100_000
LINES = {"source": 50, "manual": 30}
MODES = {
    "general": "一般交存。按第十条对照原件核实完整性或前后各连续 30 页，另核特定情况。",
    "exception": "例外交存。请按第十二条人工核实选段、遮盖等条件，未套用一般交存页数和行数。",
    "special": "特定情况。请人工核实适用范围和交存要求，未套用一般交存页数和行数。",
}
ERRORS = {
    "arguments": "请明确指定程序或文档 PDF，每类至多一份。参数用法见 --help。",
    "trust": "仅核对已确认可信且获授权的本地材料。来源不明时请勿使用 --trusted-local。",
    "local": "仅接受可读的本地普通 PDF 文件，不支持链接、网络路径或设备。",
    "size": "文件超过 64 MiB、页数超过 300 或单页字符超过 10 万，工具停止核对。",
    "dependency": "请核实当前 Python 环境中 requirements-bundle.txt 所列的 pypdfium2。",
    "encrypted": "文件有加密保护，未核对内容。",
    "pdf": "无有效页面、格式异常或读取未完成，请人工核实原件。",
}
HINTS = {
    "over_60": "物理页数超过 60。请核实交存方式、封面及选段。",
    "non_a4": "页面尺寸疑似偏离 A4，请核实实际版面。",
    "landscape": "疑似横向页面，请对照中心纵向排版指引核实。",
    "blank": "未检出文字或绘制对象，请查看是否为空白页。",
    "image_only": "含图片，未提取到可读正文。请查看图像内容和清晰度。",
    "unreadable": "正文无法可靠提取，可能有字形轮廓、编码或版面问题，请目检。",
    "short_text": "非空正文行估计偏少，请逐页核实行数、折行及特定情况。",
    "mixed_short": "图文页可提取文字偏少。图片信息未计入，请人工核实。",
    "repeat_page": "有页面的提取正文相同，请核对是否重页，图片未比较。",
    "repeat_lines": "多行文字完全重复，请核实是否为必要内容。",
    "number_unknown": "未能识别明确页码，请对照原件查看封面、页码和连续性。",
    "number_conflict": "页码或总页数与物理页序不符，请核实起始页和选段。",
    "name_unknown": "未在可识别的标题中确认给定名称，请人工核对全称或简称。",
    "name_conflict": "疑似标题与给定名称不符，请对照申请表核实。",
    "version_unknown": "未在可识别的标题中确认给定版本，请人工核对。",
    "version_conflict": "疑似标题中的版本与给定版本不符，请对照申请表核实。",
    "version_prefix": "版本数字相同，V 前缀有差异，请以申请表为准。",
}


class Refused(Exception):
    """Only codes from ERRORS may cross the CLI boundary."""


def local_bytes(value):
    # Reject remote/device paths before any filesystem probes, including on Windows.
    if not value.lower().endswith(".pdf") or value.replace("\\", "/").startswith("//"):
        raise Refused("local")
    drive, tail = os.path.splitdrive(value)
    if ":" in tail or (drive and not os.path.isabs(value)):
        raise Refused("local")
    path = Path(os.path.abspath(value))
    if os.name == "nt":
        import ctypes

        if path.drive.startswith("\\\\") or ctypes.windll.kernel32.GetDriveTypeW(
            path.anchor
        ) not in (2, 3, 5, 6):
            raise Refused("local")
        if any(
            re.fullmatch(
                r"(?:con|aux|prn|nul|com[1-9]|lpt[1-9])(?:\..*)?", part, re.IGNORECASE
            )
            for part in path.parts
        ):
            raise Refused("local")
    for part in (*reversed(path.parents), path):
        info = part.lstat()
        if (
            stat.S_ISLNK(info.st_mode)
            or getattr(info, "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise Refused("local")
    if not stat.S_ISREG(info.st_mode):
        raise Refused("local")
    if info.st_size > MAX_BYTES:
        raise Refused("size")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise Refused("size")
    if not raw.startswith(b"%PDF-"):
        raise Refused("pdf")
    return raw


@dataclass(frozen=True)
class Page:
    text: str
    image: bool = False
    painted: bool = False
    size: tuple = (595, 842)


def read_pages(raw):
    try:
        import pypdfium2 as pdf
    except (ImportError, OSError):
        raise Refused("dependency") from None
    try:
        doc = pdf.PdfDocument(raw)
    except pdf.PdfiumError as exc:
        code = getattr(exc, "err_code", None) or pdf.raw.FPDF_GetLastError()
        protected = code in (pdf.raw.FPDF_ERR_PASSWORD, pdf.raw.FPDF_ERR_SECURITY)
        raise Refused("encrypted" if protected else "pdf") from None
    with closing(doc):
        # Owner-only encryption can open with an empty password.
        if pdf.raw.FPDF_GetSecurityHandlerRevision(doc) != -1:
            raise Refused("encrypted")
        if not len(doc):
            raise Refused("pdf")
        if len(doc) > MAX_PAGES:
            raise Refused("size")
        for index in range(len(doc)):
            with closing(doc[index]) as page, closing(page.get_textpage()) as text:
                if text.count_chars() > MAX_CHARS:
                    raise Refused("size")
                image = next(
                    page.get_objects(filter=[pdf.raw.FPDF_PAGEOBJ_IMAGE]), None
                )
                yield Page(
                    text.get_text_bounded(errors="replace"),
                    image is not None,
                    pdf.raw.FPDFPage_CountObjects(page) != 0,
                    page.get_size(),
                )


def normalize(text):
    return unicodedata.normalize("NFKC", text).strip()


# Only look for explicit labels or isolated numbers at the edges. A version
# suffix, code line number or arbitrary decimal in the body is not a page label.
NUMBER = re.compile(
    r"(?:第\s*|\bpage\s+)(\d{1,5})\s*页?(?:\s*(?:[,/]?\s*共|/|of)\s*(\d{1,5})\s*页?)?$",
    re.IGNORECASE,
)
BARE = re.compile(r"[-—]?\s*(\d{1,5})(?:\s*/\s*(\d{1,5}))?\s*[-—]?")
EDITION = (
    r"(?P<v>[vV]?)\s*(?P<number>\d+(?:\s*\.\s*\d+)*(?:[-_+a-zA-Z][a-zA-Z0-9._+-]*)?)$"
)
VERSION = re.compile(r"(?:(?:软件)?版本(?:号)?\s*:?\s*|(?=[vV]))" + EDITION)
BARE_VERSION = re.compile(EDITION)
ROLE = re.compile(
    r"(?:源程序(?:代码)?|源代码|用户手册|操作手册|使用说明书|设计说明书|文档|〔内部核对稿〕)$"
)


def title_fields(line, name):
    """Recognize short title-like lines, never search arbitrary body substrings."""
    if len(line) > 200 or re.search(r'[=;{}"<>]', line):
        return None, None
    line = ROLE.sub("", line.strip(" |·-")).strip(" |·-")
    label = re.match(r"(?:软件)?(?:名称|全称|简称)\s*:\s*", line)
    if label:
        line = line[label.end() :]
    compact = re.sub(r"\s+", "", line)
    if name and compact == name:
        return name, None
    match = VERSION.search(line)
    if not match:
        # A decimal, a date or a numbered code line alone is not version evidence.
        bare = BARE_VERSION.search(line)
        if bare and "." in bare["number"]:
            prefix = re.sub(r"\s+", "", line[: bare.start()].strip(" |·-"))
            if prefix and (
                prefix == name or label or prefix.endswith(("软件", "系统", "平台"))
            ):
                match = bare
    if match:
        before = ROLE.sub("", line[: match.start()].strip(" |·-")).strip()
        version = match["v"].upper() + re.sub(r"\s+", "", match["number"])
        return re.sub(r"\s+", "", before) or None, version
    return (compact if label else None), None


def split_page(rows, name):
    labels, titles, body = [], [], []
    for i, row in enumerate(rows):
        if len(row) <= 300 and (i < 2 or i >= len(rows) - 2):
            match = NUMBER.search(row) or BARE.fullmatch(row)
            if match:
                labels.append((int(match[1]), int(match[2]) if match[2] else None))
                row = row[: match.start()].strip()
        if row and (i < 3 or i == len(rows) - 1):
            fields = title_fields(row, name)
            if any(fields):
                titles.append(fields)
                continue
        if row:
            body.append(row)
    return labels, titles, body


def review(pages, kind, mode="general", name=None, version=None):
    name = re.sub(r"\s+", "", normalize(name)) if name else None
    version = re.sub(r"\s+", "", normalize(version)) if version else None
    if version and version.startswith("v"):
        version = "V" + version[1:]
    findings = defaultdict(set)
    counts, images, numbers, seen = [], [], [], {}
    found_name = found_version = False
    for n, page in enumerate(pages, 1):
        w, h = page.size
        if abs(min(w, h) - 595) > 3 or abs(max(w, h) - 842) > 3:
            findings["non_a4"].add(n)
        if w > h:
            findings["landscape"].add(n)
        if page.image:
            images.append(n)
        rows = [line for line in map(normalize, page.text.splitlines()) if line]
        labels, titles, body = split_page(rows, name)
        numbers.append(labels)
        for title, edition in titles:
            if name and title:
                found_name = True
                if name != title:
                    findings["name_conflict"].add(n)
            if version and edition:
                found_version = True
                if version != edition:
                    same = version.removeprefix("V") == edition.removeprefix("V")
                    findings["version_prefix" if same else "version_conflict"].add(n)
        content = "\n".join(body)
        if not rows and not page.image and not page.painted:
            findings["blank"].add(n)
        elif not body and page.image:
            findings["image_only"].add(n)
        elif not body or "\ufffd" in content or not any(c.isalnum() for c in content):
            findings["unreadable"].add(n)
        else:
            counts.append(len(body))
            if mode == "general" and len(body) < LINES[kind]:
                findings["mixed_short" if page.image else "short_text"].add(n)
            digest = sha256(content.encode()).digest()
            first = seen.setdefault(digest, n)
            if first != n:
                findings["repeat_page"].update((first, n))
            common = Counter(line for line in body if len(line) >= 6)
            if max(common.values(), default=0) >= max(8, len(body) / 2):
                findings["repeat_lines"].add(n)
            continue
        counts.append(None)
    total = len(counts)
    if not total:
        raise Refused("pdf")
    if mode == "general" and total > 60:
        findings["over_60"].update(range(61, total + 1))
    for n, labels in enumerate(numbers, 1):
        if not labels and total > 1:
            findings["number_unknown"].add(n)
        if any(current != n or count not in (None, total) for current, count in labels):
            findings["number_conflict"].add(n)
    if name and not found_name:
        findings["name_unknown"].update(range(1, total + 1))
    if version and not found_version:
        findings["version_unknown"].update(range(1, total + 1))
    return {
        "pages": total,
        "estimated_lines": counts,
        "image_pages": images,
        "issues": [
            {"code": code, "pages": sorted(indices), "hint": HINTS[code]}
            for code, indices in findings.items()
        ],
    }


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # The default message can echo a sensitive path or business field.
        raise Refused("arguments")


def arguments(argv):
    parser = Parser(prog="pdf_audit.py", allow_abbrev=False, description=__doc__)
    parser.add_argument(
        "--trusted-local",
        action="store_true",
        help="确认输入来自可信且获授权的本地来源",
    )
    parser.add_argument("--source", action="append", metavar="PDF", help="已有源程序")
    parser.add_argument("--manual", action="append", metavar="PDF", help="已有文档")
    parser.add_argument("--name", help="用于比对的软件名称")
    parser.add_argument("--version", help="用于比对的版本号")
    parser.add_argument("--mode", choices=MODES, default="general")
    args = parser.parse_args(argv)
    if not args.trusted_local:
        raise Refused("trust")
    if (
        not (args.source or args.manual)
        or max(len(args.source or []), len(args.manual or [])) > 1
    ):
        raise Refused("arguments")
    if any(x is not None and not x.strip() for x in (args.name, args.version)):
        raise Refused("arguments")
    return args


def error(code):
    return {"error": code, "hint": ERRORS[code]}


def main(argv=None):
    try:
        args = arguments(argv)
    except Refused as exc:
        print(json.dumps(error(str(exc)), ensure_ascii=False))
        return 2
    files = {}
    status = int(args.mode != "general")
    for kind, values in (("source", args.source), ("manual", args.manual)):
        if not values:
            continue
        try:
            pages = read_pages(local_bytes(values[0]))
            files[kind] = review(pages, kind, args.mode, args.name, args.version)
            status = max(status, int(bool(files[kind]["issues"])))
            continue
        except Refused as exc:
            files[kind] = error(str(exc))
        except OSError:
            files[kind] = error("local")
        except Exception:  # noqa: BLE001
            # Third-party failures can include input data. Fail closed without echoing them.
            files[kind] = error("pdf")
        status = 2
    report = {
        "mode": args.mode,
        "manual_review": MODES[args.mode],
        "scope": "仅核对所给 PDF 的可提取信息。工具提示需目检，不作登记资格判断。",
        "expected_fields": [key for key in ("name", "version") if getattr(args, key)],
        "files": files,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return status


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
