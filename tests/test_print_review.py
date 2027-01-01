"""Review native Word exports by page, independently of estimated page counts."""

import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import print_review as pr


class PrintChecks(unittest.TestCase):
    def test_header_checks_start_and_exact_edition(self):
        pr.header("单据软件 V1.1 〔内部核对稿〕 第 31 页", "单据软件 V1.1", 31)
        for part in ("V1.11", "V1.0", "V 1.2"):
            with self.assertRaisesRegex(ValueError, "页眉"):
                pr.header(
                    f"单据软件 {part} 〔内部核对稿〕 第 31 页", "单据软件 V1.1", 31
                )
        with self.assertRaisesRegex(ValueError, "页眉"):
            pr.header("单据软件 V1.1 〔内部核对稿〕 第 1 页", "单据软件 V1.1", 31)

    def test_pdfium_discretionary_breaks_not_source_changes(self):
        pr.same_text("a b c\x02", "abc-", "第 11 行")
        for v in ["abc.", "ab", "ab c→", "ABc-"]:
            with self.assertRaisesRegex(ValueError, "第 11 行"):
                pr.same_text(v, "abc-", "第 11 行")

    def test_source_exact_grid(self):
        rows = ["def f():"] + ["  return '数据'"] * 54
        pr.code_page(rows, rows, 1)
        for bad in [rows[:-1], rows[1:] + [rows[0]], rows + ["x"]]:
            with self.assertRaisesRegex(ValueError, "源码"):
                pr.code_page(bad, rows, 1)
        with self.assertRaisesRegex(ValueError, "空"):
            pr.code_page(["   "], ["   "], 12)

    def test_short_source_not_inflated(self):
        from documents import line_grid

        for n in [
            1,
            49,
            50,
            55,
            56,
            99,
            101,
            107,
            180,
            499,
            500,
            501,
            1015,
            1596,
            1649,
            1650,
        ]:
            grid = line_grid(n)
            self.assertEqual(sum(grid), n)
            self.assertEqual(len(grid), (n + 54) // 55)
            if n >= 50 * len(grid):
                self.assertGreaterEqual(min(grid), 50)
                self.assertLessEqual(max(grid) - min(grid), 1)
            else:
                self.assertEqual(pr.density(grid), [len(grid)])
        self.assertEqual(line_grid(1650), [55] * 30)
        self.assertEqual(line_grid(100), [50, 50])

    def test_image_anchor_cannot_drift(self):
        chunks = ["演示 V1 操作手册一、说明", "二、领货领货成功", "三、退货退货成功"]
        names = ["二、领货", "三、退货"]
        self.assertEqual(pr.match_images(chunks, [0, 1, 1], names), [2, 3])
        for counts in ([1, 0, 1], [0, 1, 0], [0, 1, 2]):
            with self.assertRaisesRegex(ValueError, "插图"):
                pr.match_images(chunks, counts, names)

    @unittest.skipUnless(
        os.getenv("SCB_TEST_PRINT") == "1", "需 Word、OfficeCLI 与 PDF 依赖"
    )
    def test_manual_real_ink_must_match_its_chapter_instead_of_just_image_count(self):
        from PIL import Image
        from documents import make_doc

        title = "核图夹具 V1.0"
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            rows = [("title", title + " 操作手册", None)]
            sections = []
            for n, (label, color) in enumerate(
                [("进入", "#1b4f67"), ("离开", "#8e361e")]
            ):
                name = root / (label + ".png")
                canvas = Image.new("RGB", (960, 540), "#fcfcfe")
                canvas.paste(color, (30, 30, 290, 510))
                canvas.paste(color, (320, 75, 880, 115))
                canvas.save(name)
                photo = (name, name.name, *canvas.size)
                content = "核对本节的合成观测值。"
                sections.append((label, content, photo))
                rows.extend(
                    [
                        ("head", f"{pr.ordinal(n + 1)}、{label}", None),
                        ("step", content, None),
                        ("image", label, photo),
                    ]
                )
            target = root / "测试核图.docx"
            pages = make_doc(target, title, 1, rows, True, False)
            raw = pr.export([target])[0]
            current = pr.audit_manual(raw, title, sections, pages)
            self.assertEqual(len(current["images"]), 2)
            swapped = [
                (label, content, sections[1 - i][2])
                for i, (label, content, _) in enumerate(sections)
            ]
            with self.assertRaisesRegex(ValueError, "原图|图像|错图"):
                pr.audit_manual(raw, title, swapped, pages)
            with self.assertRaisesRegex(ValueError, "原图|图像|错图"):
                pr.audit_manual(
                    raw, title, [sections[0], (*sections[1][:2], sections[0][2])], pages
                )

    def test_short_last_page_must_be_flagged(self):
        self.assertEqual(pr.density([55, 55, 49]), [3])
        self.assertEqual(pr.density([52, 55, 50]), [])
        self.assertEqual(pr.density([31, 29, 30], 30), [2])

    @unittest.skipUnless(
        os.getenv("SCB_TEST_PRINT") == "1", "需安装 Windows Word 和固定 OfficeCLI"
    )
    def test_native_export_two_numbered_volumes(self):
        from documents import make_doc

        title = "测试单据软件 V1.0"
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            lines = ["const title = '测试';"] + ["  // 行 " + str(i) for i in range(54)]
            parts = [("前卷", 1, lines), ("后卷", 2, lines[::-1])]
            files = []
            for i, (_, start, contents) in enumerate(parts):
                path = root / f"卷 {i}.docx"
                self.assertEqual(
                    make_doc(
                        path,
                        title,
                        start,
                        [("code", x, None) for x in contents],
                        True,
                        True,
                    ),
                    1,
                )
                files.append(path)
            raw = pr.export(files)
            pdf = pr.combine(raw, title)
            proof = pr.audit_source(pdf, title, parts)
            self.assertEqual(proof["rows"], [55, 55])
            self.assertEqual(proof["short"], [])
            with self.assertRaises(ValueError):
                pr.audit_source(pr.combine(raw[::-1], title), title, parts)
