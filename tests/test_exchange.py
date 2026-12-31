"""Check actual pixel data and sectioned text, not just filenames."""

from io import BytesIO
from pathlib import Path
import sys
import unittest

from PIL import Image

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import export_checks
import scope_review


def picture(changed=False, blank=False, alpha=255, fmt="PNG"):
    data = BytesIO()
    with Image.new("RGBA", (12, 8), (255, 255, 255, alpha)) as img:
        if not blank:
            for x in (1, 7):
                for y in (2, 6):
                    img.putpixel((x, y), (50, 10, 60, alpha))
        if changed:
            img.putpixel((7, 6), (51, 10, 60, alpha))
        img.save(data, format=fmt)
    return data.getvalue()


class Exchange(unittest.TestCase):
    def test_real_pixels_and_tile_check(self):
        rule = dict(format="png", size=[12, 8], tile=[6, 4], min_colors=2, opaque=True)
        self.assertTrue(scope_review.verified({"verify": rule}))
        export_checks.validate(picture(), rule)
        for raw, msg in [
            (picture(True), "重复"),
            (picture(blank=True), "颜色"),
            (picture(alpha=0), "透明"),
            (picture()[:-20], "损坏"),
            (picture(fmt="BMP"), "PNG"),
            (b"x", "PNG"),
        ]:
            with self.subTest(msg=msg), self.assertRaisesRegex(ValueError, msg):
                export_checks.validate(raw, rule)

    def test_exact_geometry_required_for_pixels(self):
        for delta in (
            dict(size=[True, 8]),
            dict(size=[10, 8]),
            dict(tile=[4, 4]),
            dict(tile=[12, 8]),
            dict(tile=[7, 8]),
            dict(min_colors=0),
            dict(opaque="true"),
            dict(other=3),
        ):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                export_checks.validate(
                    picture(), {**dict(format="png", size=[12, 8]), **delta}
                )
        self.assertFalse(
            scope_review.verified({"verify": dict(format="png", size=[12, 8])})
        )

    def test_section_counts_and_exact_keys(self):
        rule = dict(
            format="ini",
            fields={"ORDER": {"Units": "yards"}, "ITEMS": {"2": "50,40"}},
            sizes={"ITEMS": 2},
        )
        doc = "[ORDER]\r\nUnits=yards\r\n\r\n[ITEMS]\r\n1=2\r\n2=50,40\r\n"
        self.assertTrue(scope_review.verified({"verify": rule}))
        export_checks.validate(doc.encode(), rule)
        for change in (
            doc.replace("yards", "meters"),
            doc.replace("2=50", "2=50\n2=50"),
            doc + "3=5",
            doc.replace("[ORDER]", "[order]"),
            doc.replace("40", "400"),
            doc + "[ITEMS]",
        ):
            with self.subTest(txt=change), self.assertRaisesRegex(ValueError, "分节"):
                export_checks.validate(change.encode(), rule)

    def test_reject_empty_and_interpolated_sample(self):
        for rule in (
            {"format": "ini"},
            {"format": "ini", "fields": {"DEFAULT": {"name": "abc"}}},
            {"format": "ini", "fields": {"a": {"name": "abc"}}},
            {"format": "ini", "sizes": {"a": True}},
        ):
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                export_checks.validate(b"[DEFAULT]\nname=abc\n[a]\nname=%(name)s", rule)

    def test_invalid_svg_nodes(self):
        for item in (
            "<script>alert(1)</script>",
            '<g onload="alert(1)"/>',
            "<foreignObject/>",
            '<image href="file:///outside"/>',
            '<use href="https://example.org"/>',
        ):
            raw = f'<svg xmlns="http://www.w3.org/2000/svg">{item}</svg>'
            with self.subTest(item=item), self.assertRaisesRegex(ValueError, "SVG"):
                export_checks.validate(raw.encode(), dict(format="svg"))
        export_checks.validate(
            b'<svg xmlns="http://www.w3.org/2000/svg"><path id="p"/><use href="#p"/></svg>',
            dict(format="svg"),
        )
