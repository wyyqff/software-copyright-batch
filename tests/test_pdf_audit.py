"""Only synthetic input. No Office, application, upload or project inventory."""

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import pdf_audit as audit


def lines(count, prefix="测试正文"):
    return "\n".join(f"{prefix} | {index}" for index in range(count))


def issues(report):
    return {issue["code"]: issue["pages"] for issue in report["issues"]}


def cli(*args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        status = audit.main(list(args))
    if err.getvalue() or "PRIVATE" in out.getvalue():
        raise AssertionError(
            "diagnostics should contain neither private values nor raw errors"
        )
    return status, json.loads(out.getvalue())


class AuditHints(unittest.TestCase):
    def test_internal_review_header_is_not_body_or_part_of_the_edition(self):
        for kind, count in (("source", 50), ("manual", 30)):
            for edition in ("V2.0", "V2.01", "V12.0"):
                header = f"虚构示例系统 {edition} 〔内部核对稿〕 第 1 页"
                page = audit.Page(header + "\n" + lines(count))
                result = audit.review([page], kind, name="虚构示例系统", version="V2.0")
                self.assertEqual(result["estimated_lines"], [count])
                self.assertEqual(
                    issues(result),
                    {} if edition == "V2.0" else {"version_conflict": [1]},
                )

    def test_general_thresholds_include_last_page_and_no_forced_header(self):
        for kind, minimum in (("source", 50), ("manual", 30)):
            with self.subTest(kind=kind):
                pages = [
                    audit.Page(lines(minimum) + "\n第 1 页，共 2 页"),
                    audit.Page(lines(minimum - 1) + "\n2/2"),
                ]
                result = audit.review(pages, kind)
                self.assertEqual(result["estimated_lines"], [minimum, minimum - 1])
                self.assertEqual(issues(result), {"short_text": [2]})
                self.assertEqual(
                    issues(audit.review([audit.Page(lines(minimum))], kind)), {}
                )

    def test_do_not_infer_selection_from_page_count(self):
        pages = [audit.Page(f"第 {n} 页\n正文 {n}") for n in range(1, 62)]
        self.assertNotIn("over_60", issues(audit.review(pages[:60], "source")))
        self.assertEqual(issues(audit.review(pages, "source"))["over_60"], [61])
        for mode in ("exception", "special"):
            self.assertEqual(issues(audit.review(pages, "source", mode)), {})
            with (
                patch.object(audit, "local_bytes", return_value=b""),
                patch.object(audit, "read_pages", return_value=pages),
            ):
                status, data = cli(
                    "--trusted-local", "--source", "PRIVATE.pdf", "--mode", mode
                )
            self.assertEqual(status, 1)
            self.assertIn("人工", data["manual_review"])

    def test_picture_vector_blank_and_mixed_are_distinct(self):
        pages = [
            audit.Page("第 1 页", image=True),
            audit.Page("", painted=True),
            audit.Page("   "),
            audit.Page("短说明", image=True),
            audit.Page("\ufffd错误字形"),
            audit.Page("正文", size=(720, 540)),
        ]
        result = audit.review(pages, "manual")
        self.assertEqual(result["image_pages"], [1, 4])
        self.assertEqual(result["estimated_lines"], [None, None, None, 1, None, 1])
        hints = issues(result)
        self.assertEqual(hints["blank"], [3])
        self.assertEqual(hints["unreadable"], [2, 5])
        self.assertEqual(hints["image_only"], [1])
        self.assertEqual(hints["mixed_short"], [4])
        for code in ("non_a4", "landscape", "short_text"):
            self.assertEqual(hints[code], [6])

    def test_content_repeats_ignore_labels_and_report_physical_pages(self):
        rows = "同一行测试数据\n" * 50
        pages = [
            audit.Page("软件 V1.0 第1页\n" + rows),
            audit.Page("软件 V1.0 第3页\n" + rows),
            audit.Page(lines(50)),
            audit.Page("Page 4 of 6\n" + lines(50, "其他内容")),
        ]
        self.assertEqual(
            issues(audit.review(pages, "source")),
            {
                "repeat_page": [1, 2],
                "repeat_lines": [1, 2],
                "number_unknown": [3],
                "number_conflict": [2, 4],
            },
        )

    def test_compare_whole_version_and_name_not_numeric_substrings(self):
        pages = [
            audit.Page(f"{header} 第{i}页\n" + lines(50, f"内容{i}"))
            for i, header in enumerate(
                (
                    "系统2 V1.0",
                    "系统20 V1.01",
                    "系统2 V11.0",
                    "系统2 V1.0.0",
                    "系统2 V1.0-beta",
                    "系统2 1.0",
                    "系统２ Ｖ１．０",
                    "系统2V1.0",
                ),
                1,
            )
        ]
        result = audit.review(pages, "source", name="系统2", version="V1.0")
        self.assertEqual(
            issues(result),
            {
                "name_conflict": [2],
                "version_conflict": [2, 3, 4, 5],
                "version_prefix": [6],
            },
        )

    def test_missing_titles_not_inferred_from_body_or_required_on_every_page(self):
        first = audit.Page("软件名称：示例系统\n版本号：V1.0\n" + lines(30) + "\n第1页")
        second = audit.Page(lines(30, "常规文字") + "\n第2页")
        self.assertEqual(
            issues(
                audit.review([first, second], "manual", name="示例系统", version="V1.0")
            ),
            {},
        )
        page = audit.Page(lines(29) + '\nversion = "示例系统 V1.0"')
        result = audit.review([page], "manual", name="示例系统", version="V1.0")
        self.assertEqual(issues(result), {"version_unknown": [1], "name_unknown": [1]})

    def test_decimal_dates_and_numbered_lines_do_not_confirm_versions(self):
        text = "1.0\n2026.12.31\nvalue 1.0\n" + lines(27)
        report = audit.review([audit.Page(text)], "manual", version="1.0")
        self.assertEqual(issues(report), {"version_unknown": [1]})
        self.assertEqual(report["estimated_lines"], [30])

    def test_unknown_source_and_bad_arguments_do_not_probe_files(self):
        with patch.object(audit, "local_bytes") as read:
            for args in (
                ["--source", "PRIVATE.pdf"],
                ["--trusted-local"],
                ["--trusted-local", "--source", "a.pdf", "--source", "PRIVATE.pdf"],
                ["--trusted-local", "--source", "a.pdf", "--mode", "PRIVATE"],
                ["--trusted-local", "--source", "a.pdf", "--PRIVATE"],
            ):
                self.assertEqual(cli(*args)[0], 2)
            read.assert_not_called()

    def test_remote_paths_devices_and_non_pdf_rejected_before_stat(self):
        with patch.object(Path, "lstat") as probe:
            for path in (
                r"\\server\share\PRIVATE.pdf",
                "//server/share/a.pdf",
                "https://example.com/a.pdf",
                "file:///a.pdf",
                r"\\?\C:\a.pdf",
                "PRIVATE.docx",
                "file:stream.pdf",
            ):
                status, data = cli("--trusted-local", "--source", path)
                self.assertEqual(status, 2)
                self.assertEqual(data["files"]["source"]["error"], "local")
            probe.assert_not_called()

    def test_invalid_oversize_and_unavailable_parser_are_private(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "PRIVATE.pdf"
            run = ("--trusted-local", "--manual", str(p))
            for content, code in (
                (None, "local"),
                (b"PRIVATE", "pdf"),
                (b"%PDF-PRIVATE", "dependency"),
            ):
                if content:
                    p.write_bytes(content)
                with patch.dict(sys.modules, {"pypdfium2": None}):
                    status, data = cli(*run)
                self.assertEqual(status, 2)
                self.assertEqual(data["files"]["manual"]["error"], code)
            with (
                patch.object(audit, "MAX_BYTES", 5),
                patch.object(audit, "read_pages") as parse,
            ):
                self.assertEqual(cli(*run)[1]["files"]["manual"]["error"], "size")
                parse.assert_not_called()
            with patch.object(audit, "read_pages", side_effect=RuntimeError("PRIVATE")):
                self.assertEqual(cli(*run)[1]["files"]["manual"]["error"], "pdf")


def make_pdf(pages, password=None):
    """Generate minimal in-memory test pages with real PDF objects."""
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = PdfWriter()
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    for text, paint in pages:
        page = writer.add_blank_page(595, 842)
        if text or paint:
            page[NameObject("/Resources")] = DictionaryObject(
                {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
            )
            stream = DecodedStreamObject()
            data = b"BT /F1 10 Tf 45 800 Td 14 TL\n"
            for row in text.splitlines():
                data += b"(" + row.encode("ascii") + b") Tj T*\n"
            stream.set_data(data + b"ET\n" + paint)
            page[NameObject("/Contents")] = writer._add_object(stream)
    if password is not None:
        writer.encrypt(password, owner_password="PRIVATE")
    buffer = io.BytesIO()
    writer.write(buffer)
    writer.close()
    return buffer.getvalue()


@unittest.skipUnless(
    find_spec("pypdfium2") and find_spec("pypdf"), "可选的 PDF 依赖未安装"
)
class AuditRealPdf(unittest.TestCase):
    def test_pair_is_read_only_private_and_independent(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "PRIVATE 源程序.pdf"
            manual = Path(directory) / "PRIVATE 文档.PDF"
            source.write_bytes(
                make_pdf([("PRIVATE V1.0 Page 1 of 1\n" + lines(50, "PRIVATE"), b"")])
            )
            manual.write_bytes(
                make_pdf([("PRIVATE V1.01 Page 1 of 1\n" + lines(29, "PRIVATE"), b"")])
            )
            before = {
                p: (p.read_bytes(), p.stat().st_mtime_ns)
                for p in Path(directory).iterdir()
            }
            command = [
                sys.executable,
                "-B",
                audit.__file__,
                "--trusted-local",
                "--name",
                "PRIVATE",
                "--version",
                "V1.0",
                "--source",
                str(source),
            ]
            for extra, status in (([], 0), (["--manual", str(manual)], 1)):
                result = subprocess.run(
                    command + extra,
                    check=False,
                    capture_output=True,
                    encoding="utf-8",
                    timeout=20,
                )
                self.assertEqual(result.returncode, status, result.stdout)
                self.assertEqual(result.stderr, "")
                self.assertNotIn("PRIVATE", result.stdout)
                files = json.loads(result.stdout)["files"]
                self.assertEqual(files["source"]["estimated_lines"], [50])
                self.assertFalse(issues(files["source"]))
                if extra:
                    self.assertEqual(
                        issues(files["manual"]),
                        {"short_text": [1], "version_conflict": [1]},
                    )
            self.assertEqual(
                before,
                {
                    p: (p.read_bytes(), p.stat().st_mtime_ns)
                    for p in Path(directory).iterdir()
                },
            )

    def test_image_vector_and_blank_actual_pages(self):
        image = (
            b"q 100 0 0 100 44 44 cm BI /W 1 /H 1 /BPC 8 /CS /RGB ID \x10\x20\x30 EI Q"
        )
        raw = make_pdf([("", image), ("", b"30 30 300 200 re f"), ("", b"")])
        result = audit.review(audit.read_pages(raw), "manual")
        self.assertEqual(result["image_pages"], [1])
        for code, n in (("image_only", 1), ("unreadable", 2), ("blank", 3)):
            self.assertEqual(issues(result)[code], [n])

    def test_encryption_including_empty_password_and_page_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "PRIVATE.pdf"
            args = ("--trusted-local", "--source", str(path))
            for password in ("", "PRIVATE"):
                path.write_bytes(make_pdf([("", b"")], password))
                status, data = cli(*args)
                self.assertEqual(status, 2)
                self.assertEqual(data["files"]["source"]["error"], "encrypted")
            path.write_bytes(make_pdf([("PRIVATE", b""), ("", b"")]))
            for key in ("MAX_PAGES", "MAX_CHARS"):
                with patch.object(audit, key, 1):
                    self.assertEqual(cli(*args)[1]["files"]["source"]["error"], "size")

    def test_first_failure_does_not_hide_second_file_findings(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "PRIVATE.pdf"
            path.write_bytes(make_pdf([("", b"")]))
            status, data = cli(
                "--trusted-local",
                "--source",
                str(path.with_name("PRIVATE-missing.pdf")),
                "--manual",
                str(path),
            )
            self.assertEqual(status, 2)
            self.assertEqual(data["files"]["source"]["error"], "local")
            self.assertEqual(issues(data["files"]["manual"]), {"blank": [1]})
