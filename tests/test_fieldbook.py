"""Research records have to connect each action with a distinct source."""

import sys
from copy import deepcopy
from datetime import date
from pathlib import Path
import unittest

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import fieldbook


def sample():
    return dict(
        reviewed_on=date.today().isoformat(),
        entries=[
            dict(
                kind="规章",
                title="主管机构发布的登记办法",
                area="交存",
                observation="正文说明程序与文档的交存方式。",
                use="把程序和说明文档分别计算页数。",
                url="https://example.org/p/11?id=42",
            ),
            dict(
                kind="经验",
                title="小周的修改记录",
                area="版本",
                observation="手册与程序标注不一致，退回后又发了旧附件。",
                use="从包内重查版本并记下比对依据。",
                url="https://example.org/p/12",
            ),
        ],
        decisions=[
            dict(
                question="如何区分经验和要求？",
                answer="按适用条件逐项复核。",
                sources=[1, 2],
            )
        ],
    )


class ReadingNotes(unittest.TestCase):
    def test_preserve_reading_order(self):
        data = sample()
        self.assertEqual(fieldbook.review(data, 2), data)

    def test_exclude_near_duplicate_records(self):
        for key, change in (
            ("url", "https://EXAMPLE.org/p/11/?utm_campaign=xx&id=42#main"),
            ("title", "主管机构 发布的登记办法"),
            ("observation", "正文说明程序与文档的交存方式。"),
            ("use", "把程序和说明文档分别计算页数。"),
        ):
            data = sample()
            data["entries"][1][key] = change
            with self.subTest(field=key), self.assertRaisesRegex(ValueError, "重复"):
                fieldbook.review(data, 0)

    def test_public_article_under_home_controller(self):
        doc = sample()
        doc["entries"][0]["url"] = "https://example.org/index.php/Home/Article/42"
        self.assertIs(fieldbook.review(doc, 2), doc)

    def test_encoded_spaces_are_valid_in_document_names(self):
        self.assertEqual(
            fieldbook.key("https://example.org/guide%2025.pdf")[1], "/guide 25.pdf"
        )
        for url in (
            "https://example.org/bad file.pdf",
            "https://example.org/home#access_token=q",
            "https://example.org",
            "https://example.org/search?q=a",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                fieldbook.key(url)

    def test_same_decision_does_not_count_twice(self):
        row = sample()
        row["decisions"].append(
            dict(row["decisions"][0], question="如何区分 经验和要求？")
        )
        with self.assertRaisesRegex(ValueError, "问题重复"):
            fieldbook.review(row, 2)

    def test_canonical_urls(self):
        self.assertEqual(
            fieldbook.key("http://www.example.org/path?z=2&id=3&userCode=z"),
            fieldbook.key("https://example.org/path/?id=3&z=2#text"),
        )
        self.assertNotEqual(
            fieldbook.key("https://example.org/a?article=3"),
            fieldbook.key("https://example.org/a?article=4"),
        )

    def test_reject_private_or_script_links(self):
        for url in (
            "file:///notes.pdf",
            "javascript:alert(1)",
            "https://127.0.0.1/test",
            "https://localhost/",
            "https://host:pwd@example.org/",
            "https://example.org/a?access_token=private",
            "https://example.org/abc\\join",
            "//example.org",
            "https://example.org/%0aX",
        ):
            with self.subTest(link=url), self.assertRaises(ValueError):
                fieldbook.key(url)

    def test_required_quantity_and_valid_source_index(self):
        with self.assertRaisesRegex(ValueError, "数量"):
            fieldbook.review(sample(), 3)
        for indexes in ([], [0], [1, 1], [1, False], [3], ["2"]):
            data = sample()
            data["decisions"][0]["sources"] = indexes
            with self.assertRaisesRegex(ValueError, "出处"):
                fieldbook.review(data, 0)

    def test_fields_reviewed_and_not_raw_dump(self):
        base = sample()
        for key, val in (
            ("reviewed_on", "2099-12-30"),
            ("reviewed_on", "2000-01-01"),
            ("decisions", []),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                fieldbook.review(dict(base, **{key: val}), 1)
        for key, val in (
            ("body", "全文"),
            ("area", ""),
            ("kind", "TODO"),
            ("title", "C:\\Users\\someone\\draft"),
        ):
            data = deepcopy(base)
            data["entries"][0][key] = val
            with self.subTest(key=key), self.assertRaises(ValueError):
                fieldbook.review(data, 1)

    def test_linked_decisions_and_html_escape(self):
        data = sample()
        data["entries"][0]["title"] = "<script>alert(1)</script>登记办法"
        raw = fieldbook.page(data, "../00_打开交接台.html")
        self.assertNotIn("<script>alert", raw)
        self.assertIn('href="#ref-2"', raw)
        self.assertIn('id="ref-2"', raw)
        self.assertIn("noopener", raw)
        self.assertIn("noreferrer", raw)
        self.assertIn("search", raw)
        self.assertIn("小周的修改记录", raw)
        self.assertNotIn("innerHTML", raw)
