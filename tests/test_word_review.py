"""Fault injection into synthetic in-memory OfficeCLI-style parts."""

import hashlib
import io
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import word_review as wr


def ns(name):
    return getattr(wr, name)[1:-1]


class WordReviewTest(unittest.TestCase):
    def setUp(self):
        self.body = "word/document.xml"
        self.head = "word/header1.xml"
        self.core = "docProps/core.xml"
        self.links = "word/_rels/document.xml.rels"
        self.custom = "docProps/custom.xml"
        self.parts = {
            self.core: "<props><creator>OfficeCLI</creator><title>Demo V1</title></props>",
            self.custom: '<props><p name="OfficeCLI.Version"/></props>',
            self.links: '<rels><r Id="h" Target="header1.xml"/><r Id="photo" Target="/media/1.png"/></rels>',
            self.head: f'<w:hdr xmlns:w="{ns("W")}"><w:t>Demo V1　〔内部核对稿〕</w:t><w:instrText> PAGE </w:instrText></w:hdr>',
            self.body: f"""<w:document xmlns:w="{ns("W")}" xmlns:r="{ns("R")}" xmlns:a="{ns("A")}" xmlns:wp="{ns("WP")}">
            <w:body><w:p><w:t>正文</w:t></w:p><w:p><w:drawing><wp:extent cx="300000" cy="200000"/><a:blip r:embed="photo"/></w:drawing></w:p>
            <w:sectPr><w:headerReference r:id="h"/><w:pgSz w:w="11906" w:h="16838"/>
            <w:pgMar w:left="1134" w:right="1134" w:top="1191" w:bottom="1191"/>
            <w:pgNumType w:start="31"/></w:sectPr></w:body></w:document>""",
            "media/1.png": b"test",
        }
        self.rows = [("正文", None), ("", hashlib.sha256(b"test").hexdigest())]

    def check(self, data, manual=False):
        buf = io.BytesIO()
        with ZipFile(buf, "w") as z:
            for name, part in data.items():
                z.writestr(name, part)
        wr.audit_docx(buf.getvalue(), "Demo V1", 31, self.rows, manual)

    def change(self, key, old, new, error, manual=False):
        data = self.parts.copy()
        self.assertIn(old, data[key])
        data[key] = data[key].replace(old, new)
        with self.assertRaisesRegex(ValueError, error):
            self.check(data, manual)

    def test_normal(self):
        self.check(self.parts)

    def test_privacy(self):
        for key, error in [
            ("word/comments.xml", "批注"),
            ("word/vbaProject.bin", "嵌入"),
            ("word/embeddings/object.bin", "嵌入"),
            ("media/older.png", "未使用"),
            ("WORD/header1.xml", "重复"),
        ]:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, error):
                self.check(dict(self.parts, **{key: b"old"}))
        self.change(self.core, "OfficeCLI", "Example", "署名")
        self.change(self.core, "Demo V1", "Demo V2", "属性题名")
        self.change(self.custom, "OfficeCLI.Version", "Customer", "自定义")
        self.change(self.body, "<w:t>", "<w:ins/><w:t>", "修订")
        self.change(self.body, "<w:t>", "<w:vanish/><w:t>", "隐藏")

    def test_references(self):
        self.change(self.links, "header1.xml", "https://example.org/file", "外部")
        self.change(self.links, "header1.xml", "missing.xml", "丢失")
        self.change(self.links, 'Id="photo"', 'Id="h"', "冲突")
        self.change(self.body, 'r:id="h"', 'r:id="missing"', "关联页眉")

    def test_print(self):
        self.change(self.head, "Demo V1", "Other V1", "页眉名称")
        self.change(self.head, " PAGE ", " 1 ", "动态页码")
        self.change(self.body, 'start="31"', 'start="1"', "起始页")
        self.change(self.body, 'w:w="11906"', 'w:w="9990"', "A4")
        self.change(self.body, 'left="1134"', 'left="900"', "页边距")
        self.change(self.body, "<w:sectPr>", "<w:sectPr/><w:sectPr>", "多节")

    def test_content_and_images(self):
        self.change(self.body, "正文", "少一行", "源程序")
        self.change(self.body, "正文", "错字", "手册正文", True)
        self.change(self.body, "<w:sectPr>", "<w:p/><w:sectPr>", "段落数")
        self.change(self.body, '<a:blip r:embed="photo"/>', "", "配图位置")
        self.change(self.body, 'cx="300000"', 'cx="7000000"', "截图尺寸")
        self.change("media/1.png", b"test", b"unexpected", "实测截图")
