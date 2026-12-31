"""Read-only review of verified Word files. Inspect the exported PDF, not a page estimate."""

from contextlib import contextmanager
from io import BytesIO
from itertools import zip_longest
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from batch import need
from documents import ordinal, leading, line_grid

# Word runs in an isolated, noninteractive instance only against the tool's
# own reviewed outputs. No input paths are interpolated into PowerShell.
_WORD = r"""
$ErrorActionPreference = 'Stop'
$word = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $word.AutomationSecurity = 3
    foreach ($source in Get-ChildItem -LiteralPath $env:SCB_PRINT_DIR -Filter '*.docx' -File) {
        $file = $source.FullName
        $output = [IO.Path]::ChangeExtension($file, '.pdf')
        $doc = $null
        try {
            $doc = $word.Documents.Open($file, $false, $true, $false)
            $doc.Repaginate()
            $doc.ExportAsFixedFormat($output, 17, $false, 0, 0, 1, 1, 0, $false, $false, 0, $true, $true, $false)
        } finally {
            if ($null -ne $doc) {
                if ($PSVersionTable.PSVersion.Major -lt 6) { $doc.Close([ref]0) } else { $doc.Close(0) }
                [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($doc)
            }
        }
    }
} finally {
    if ($null -ne $word) {
        if ($PSVersionTable.PSVersion.Major -lt 6) { $word.Quit([ref]0) } else { $word.Quit(0) }
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($word)
    }
}
"""


def dependencies():
    try:
        import pypdfium2
        import pypdf
    except ImportError as exc:
        raise ValueError("合订需要 requirements-bundle.txt 所列 PDF 依赖") from exc
    return pypdfium2, pypdf


def export(files):
    """Only use on the internally built and validated volumes from preflight."""
    exe = shutil.which("powershell.exe") or shutil.which("pwsh.exe")
    need(os.name == "nt" and exe, "打印核对需要 Windows PowerShell 和桌面 Word")
    dependencies()
    need(
        files and all(p.suffix.lower() == ".docx" for p in files),
        "缺少可核对的 Word 稿",
    )
    with TemporaryDirectory(prefix="scb-print-") as directory:
        sources = []
        for i, doc in enumerate(files):
            staged = Path(directory) / f"part{i:03}.docx"
            shutil.copyfile(doc, staged)
            sources.append(staged)
        result = subprocess.run(
            [exe, "-NoProfile", "-NonInteractive", "-Command", _WORD],
            env={**os.environ, "SCB_PRINT_DIR": directory},
            capture_output=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            timeout=240,
        )
        need(
            result.returncode == 0
            and all(p.with_suffix(".pdf").is_file() for p in sources),
            "桌面 Word 导出 PDF 失败，请检查本机 Word 许可、可用性与文件锁",
        )
        return [p.with_suffix(".pdf").read_bytes() for p in sources]


def combine(documents, title, bookmarks=()):
    """Rebuild only the PDF's page tree; strip office profile metadata and references."""
    _, lib = dependencies()
    writer = lib.PdfWriter()
    need(documents, "没有待合并的 PDF")
    for raw in documents:
        book = lib.PdfReader(BytesIO(raw))
        need(not book.is_encrypted and len(book.pages) > 0, "PDF 加密或没有页面")
        for page in book.pages:
            # These documents contain no interactive forms or executable actions.
            writer.add_page(
                page, excluded_keys=("/Annots", "/AA", "/PieceInfo", "/Metadata")
            )
    for label, page in bookmarks:
        need(
            isinstance(label, str)
            and label.strip()
            and type(page) is int
            and 0 < page <= len(writer.pages),
            "PDF 书签缺少章节或页号越界",
        )
        writer.add_outline_item(label, page - 1)
    writer.add_metadata({"/Title": title, "/Subject": "内部核对稿"})
    buf = BytesIO()
    writer.write(buf)
    writer.close()
    return buf.getvalue()


def compact(s):
    # PDFium returns U+0002 for an actual end-of-line hyphen before a letter.
    return re.sub(r"\s+", "", s.replace("\x02", "-"))


def same_text(actual, expected, location):
    left, right = compact(actual), compact(expected)
    if left != right:
        at = next(i for i, (a, b) in enumerate(zip_longest(left, right)) if a != b)
        raise ValueError(
            f"PDF {location} 与原稿不同，首个差异在第 {at + 1} 个非空白字符"
        )


def header(line, title, number):
    same_text(line, f"{title} 〔内部核对稿〕 第 {number} 页", f"第 {number} 页页眉")


def code_page(actual, expected, number):
    need(
        len(actual) == len(expected) <= 55 and actual,
        f"源码 PDF 第 {number} 页行数异常",
    )
    for row, (a, b) in enumerate(zip(actual, expected), 1):
        need(a.strip() and b.strip(), f"源码 PDF 第 {number} 页第 {row} 行为空")
        same_text(a, b, f"源码第 {number} 页第 {row} 行")


def density(counts, minimum=50):
    return [i for i, lines in enumerate(counts, 1) if lines < minimum]


@contextmanager
def reviewed_pdf(raw, pages):
    pdf, _ = dependencies()
    doc = pdf.PdfDocument(raw)
    try:
        need(len(doc) == pages > 0, "实际 PDF 页数与预期不符")
        yield doc, pdf
    finally:
        doc.close()


@contextmanager
def inspect_page(doc, idx):
    page = doc[idx]
    try:
        w, h = page.get_size()
        need(abs(w - 595.28) < 2 and abs(h - 841.89) < 2, f"第 {idx + 1} 页不是纵向 A4")
        block = page.get_textpage()
        try:
            yield page, block, w, h
        finally:
            block.close()
    finally:
        page.close()


def audit_source(raw, title, parts):
    candidates = []
    for _, start, lines in parts:
        need(start == len(candidates) + 1, "源码分卷起始页不连续")
        pos = 0
        for count in line_grid(len(lines)):
            candidates.append(lines[pos : pos + count])
            pos += count
    counts = []
    with reviewed_pdf(raw, len(candidates)) as (book, _):
        for i, expected in enumerate(candidates):
            with inspect_page(book, i) as (_, text, w, h):
                header(text.get_text_bounded(0, h - 50, w, h), title, i + 1)
                # Word's Chinese A4 template places the baseline in a fixed grid,
                # 21 mm from the top. Reading each band also catches hidden wraps.
                top = h - 59.5
                spacing = leading(len(expected))
                actual = [
                    text.get_text_bounded(
                        0, top - spacing * (j + 1), w, top - spacing * j
                    )
                    for j in range(len(expected))
                ]
                code_page(actual, expected, i + 1)
                same_text(
                    text.get_text_bounded(0, 0, w, h - 50),
                    "".join(expected),
                    f"源码第 {i + 1} 页整页",
                )
                counts.append(len(actual))
    return dict(rows=counts, short=density(counts))


def match_images(chunks, counts, names):
    need(len(chunks) == len(counts), "插图页数缺失")
    pages = [i + 1 for i, k in enumerate(counts) for _ in range(k)]
    need(len(pages) == len(names), "插图数量与操作章节不符")
    for i, heading in zip(pages, names):
        need(
            compact(heading) in compact(chunks[i - 1]),
            f"插图与操作章节不在同一页，第 {i} 页",
        )
    return pages


def audit_manual(raw, title, sections, pages):
    expected = [title + " 操作手册"]
    headings = []
    for i, (name, content, shot) in enumerate(sections, 1):
        label = f"{ordinal(i)}、{name}"
        expected.extend([label, content])
        if shot:
            headings.append(label)
    counts = []
    chunks = []
    with reviewed_pdf(raw, pages) as (book, pdf):
        for i in range(pages):
            with inspect_page(book, i) as (page, text, w, h):
                header(text.get_text_bounded(0, h - 50, w, h), title, i + 1)
                body = text.get_text_bounded(0, 0, w, h - 50)
                need(compact(body), f"手册第 {i + 1} 页没有说明文字")
                chunks.append(body)
                images = list(page.get_objects(filter=[pdf.raw.FPDF_PAGEOBJ_IMAGE]))
                counts.append(len(images))
                for obj in images:
                    l, b, r, t = obj.get_bounds()
                    need(
                        48 < l < r < w - 48 and 45 < b < t < h - 50,
                        f"手册第 {i + 1} 页截图超出页边距",
                    )
    same_text("".join(chunks), "".join(expected), "操作手册全文")
    return dict(pages=pages, images=match_images(chunks, counts, headings))


def print_pair(paths, title, parts, sections, pages):
    need(len(paths) == len(parts) + 1, "打印卷次不完整")
    exports = export(paths)
    source = combine(exports[:-1], title + " 源程序")
    manual = combine([exports[-1]], title + " 操作手册")
    checks = dict(
        source=audit_source(source, title, parts),
        manual=audit_manual(manual, title, sections, pages),
    )
    return source, manual, checks
