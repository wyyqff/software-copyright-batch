"""Executable acceptance tests for the supplementary design book."""

import os
import sys
from pathlib import Path
import tempfile
import unittest

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import design_report as dr


def sample():
    return dict(
        sections=[
            dict(
                title=f"工单核验路径 {i + 1}",
                source="审核.js",
                anchor=f"function review{i}(",
                route=["读取样例", "比较占用", "确认余数", "落入台账"]
                if i % 3 == 0
                else [],
                paragraphs=[
                    (
                        f"第 {i + 1} 区第 {j + 1} 本台账保存每批实际发出与退回的件数。"
                        "设收到 120 件，已交 81 件，退还 3 件，应余 42 件。"
                        "操作员可选中批号复查日期、数量、经办备注和调整依据。"
                        "若一次申领 43 件，复核页给出尚缺 1 件的警示，关闭提示仍保留原稿。"
                        "只有领用量不大于余量才写入新的发出记录。"
                    )
                    for j in range(4)
                ],
            )
            for i in range(8)
        ]
    )


class DesignLayout(unittest.TestCase):
    def test_wrap_preserves_word_and_chinese_punctuation(self):
        text = "请核对 labelKey（货位名称），查验“120 件”后重试。复核说明按工单号查找。"
        lines = dr.wrap_text(text, 26)
        self.assertEqual("".join(lines), text)
        self.assertTrue(any("labelKey" in s for s in lines))
        self.assertTrue(
            all(not line.startswith(("）", "，", "。", "”")) for line in lines)
        )

    def test_pages_have_real_ink(self):
        data = sample()
        pages = dr.layout(data)
        self.assertGreater(len(pages), 2)
        for p in pages:
            self.assertGreaterEqual(sum(x.kind == "prose" for x in p), 30)
            self.assertEqual(p[-1].kind, "prose")
            self.assertLessEqual(sum(x.height for x in p), 721)
        self.assertEqual(
            "".join(
                r.text.strip() for p in pages for r in p if r.kind == "prose"
            ).replace(" ", ""),
            "".join(s for item in data["sections"] for s in item["paragraphs"]).replace(
                " ", ""
            ),
        )

    def test_no_padding_short_books(self):
        short = sample()
        short["sections"] = short["sections"][:1]
        with self.assertRaisesRegex(ValueError, "正文"):
            dr.layout(short)

    def test_a_single_source_anchor(self):
        code = {
            "审核.js": [
                f"export function review{i}(x) {{ return x; }}" for i in range(8)
            ]
        }
        design = sample()
        self.assertEqual([x["line"] for x in dr.check(design, code)], list(range(1, 9)))
        code["审核.js"].append("function review7(again){}")
        with self.assertRaisesRegex(ValueError, "唯一"):
            dr.check(design, code)

    def test_reject_generic_chapters_and_unsafe_source(self):
        data = sample()
        code = {
            "审核.js": [
                f"export function review{i}(x) {{ return x; }}" for i in range(8)
            ]
        }
        for field, value in (
            ("source", "../private.js"),
            ("paragraphs", ["这一句重复了"] * 4),
            ("route", ["x"] * 3),
            ("anchor", "function"),
            ("title", ""),
        ):
            with self.subTest(field=field):
                entry = sample()
                entry["sections"][0][field] = value
                with self.assertRaises(ValueError):
                    dr.check(entry, code)
        data["sections"][1]["paragraphs"][0] = data["sections"][0]["paragraphs"][0]
        with self.assertRaisesRegex(ValueError, "重复"):
            dr.check(data, code)

    @unittest.skipUnless(
        os.getenv("SCB_TEST_PRINT") == "1", "需安装 Windows Word 和固定 OfficeCLI"
    )
    def test_word_matches_pdf(self):
        import print_review

        with tempfile.TemporaryDirectory() as td:
            file = Path(td) / "核对.docx"
            title = "台账样例软件 V1.0"
            data = sample()
            pages = dr.write(file, title, data)
            raw = print_review.combine(print_review.export([file]), title)
            result = dr.audit(raw, title, pages)
            self.assertEqual(min(result["rows"]) >= 30, True)
            with self.assertRaises(ValueError):
                dr.audit(raw, "其他软件 V1.0", pages)


if __name__ == "__main__":
    unittest.main()
