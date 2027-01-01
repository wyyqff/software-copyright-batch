"""Verify the offline review, without opening a desktop application."""

import json
import sys
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts")
)
from test_product_flow import call


@unittest.skipUnless(find_spec("PIL"), "可选 PNG 原图核验需要 Pillow")
class LocalBoard(unittest.TestCase):
    def setUp(self):
        from PIL import Image

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.out = self.base / "本地评审"
        self.paths = []
        for index, amount in enumerate((11, 42, 42, 13)):
            f = self.base / f"private-record-{index}.txt"
            f.write_text(
                "WPF offscreen | 120x70 | 144 dpi\n"
                "x,y,w,h\tType\tId\tText\tValue\tEnabled\n"
                f"1,3,36,17\tText\tsource_key\t{amount}\t\tTrue\n"
                "3,30,80,28\tText\tprivate_identifier\tsecret_value\t\tTrue\n",
                encoding="utf8",
            )
            self.paths.append(f)
            Image.new("RGB", (120, 70), (amount, 20, 10)).save(f.with_suffix(".png"))

    def run_board(self, *args):
        code, data = call(
            "transition",
            *self.paths,
            "--offscreen",
            "--change",
            "source_key",
            "--keep",
            "private_identifier",
            "--json",
            *args,
        )
        return code, json.loads(data)

    def test_opt_in_and_escaped_text(self):
        _, report = self.run_board()
        self.assertNotIn("board", report)
        self.assertFalse(self.out.exists())
        args = ("--board", self.out, "--labels", '"><img src=x>', "邻项")
        code, data = self.run_board(*args)
        self.assertEqual(0, code, data)
        page = Path(data.pop("board"))
        self.assertEqual(data, report)
        html = page.read_text(encoding="utf-8")
        self.assertEqual(html.count("data:image/png;base64,"), 4)
        self.assertIn("script-src 'sha256-", html)
        self.assertIn("第 2 和第 3 幅图片文件完全相同", html)
        self.assertIn("ABBC", html)
        for private in (
            "private-record",
            "private_identifier",
            "secret_value",
            "source_key",
            "<img src=x>",
        ):
            self.assertNotIn(private, html)
        self.assertEqual(self.run_board(*args)[1]["board"], str(page))
        page.write_text("审阅中", encoding="utf-8")
        self.assertNotEqual(self.run_board(*args)[0], 0)
        self.assertEqual(page.read_text(encoding="utf-8"), "审阅中")

    def test_wrong_sizes_and_names(self):
        from PIL import Image

        self.assertIn("仅适用", self.run_board("--labels", "甲", "乙")[1]["error"])
        self.assertIn("依次", self.run_board("--board", self.out, "--labels", "甲")[1]["error"])
        png = self.paths[0].with_suffix(".png")
        Image.new("RGB", (70, 120)).save(png)
        self.assertIn("尺寸", self.run_board("--board", self.out)[1]["error"])
        self.assertFalse(self.out.exists())

    def test_common_directory_does_not_reuse_one_picture_for_multiple_stages(self):
        for i, f in enumerate(self.paths):
            p = self.base / str(i) / self.paths[0].name
            p.parent.mkdir()
            p.write_bytes(f.read_bytes())
            self.paths[i] = p
        result = self.run_board("--board", self.out, "--images", self.base)[1]
        self.assertIn("同一份图片", result["error"])
        self.assertFalse(self.out.exists())
