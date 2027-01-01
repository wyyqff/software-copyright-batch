"""Small paired controls for the native evidence locator. No UI session required."""

import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import native_index


class NativeIndex(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.spec = self.folder / "spec.json"
        self.spec.write_text(
            json.dumps(
                {
                    "features": ["核对余额", "状态", "核对余量", "保留前导零"],
                    "capabilities": {
                        "outcomes": {
                            "甲": {
                                "状态": "待确认",
                                "核对余额": "12",
                                "保留前导零": "0012",
                            },
                            "乙": {"核对余量": "12"},
                        }
                    },
                }
            ),
            encoding="utf-8",
        )
        self.table(
            "01",
            "PID 870 | 800x600 | origin -10,55\n"
            "x,y,w,h\tType\tId\tText\tValue\tEnabled\n"
            "-1,5,20,8\tEdit\tprivate-id\t12\t12\tTrue\n"
            "0,40,21,8\tText\t12\t112\t\tTrue\n"
            "5,20,30,8\tText\t\t待确认\t\tFalse\n"
            "5,80,25,8\tText\t\t待确认\t\tTrue\n"
            "5,15,50,8\tEdit\t0012\t保密\t 0012\tTrue\n",
        )
        self.table("02", "Text\tValue\n保密\t12\n")
        self.table("03", "Text\n0012\n")

    def table(self, key, data):
        (self.folder / (key + ".txt")).write_text(data, encoding="utf-8-sig")

    def run_cli(self, *args):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = native_index.main([str(self.spec), str(self.folder), *args])
        for private in ("private-id", "待确认", "保密", "核对余额", str(self.folder)):
            self.assertNotIn(private, out.getvalue() + err.getvalue())
        return code, out.getvalue(), err.getvalue()

    def test_whole_fields_not_numeric_substrings_ids_or_trimmed_values(self):
        # Only names matter. No screenshot content is interpreted.
        for filename in ("01.png", "02.PNG"):
            (self.folder / filename).touch()
        before = {p.name: p.read_bytes() for p in self.folder.iterdir()}
        code, out, err = self.run_cli("--images", str(self.folder), "--json")
        self.assertEqual(code, 0, err)
        doc = json.loads(out)
        self.assertEqual(doc["skipped"], ["03.txt"])
        one, two, three, four = doc["entries"]
        self.assertEqual(one["status"], "multiple_images")
        self.assertEqual([x["image"] for x in one["candidates"]], ["01.png", "02.PNG"])
        self.assertEqual(one["shared_with"], [3])
        self.assertEqual(three["shared_with"], [1])
        self.assertEqual(one["candidates"][0]["fields"], ["Text", "Value"])
        self.assertEqual(one["candidates"][0]["line"], 3)
        self.assertEqual(two["status"], "multiple_controls")
        self.assertFalse(two["candidates"][0]["enabled"])
        self.assertEqual(four["status"], "missing")
        self.assertEqual(
            before, {p.name: p.read_bytes() for p in self.folder.iterdir()}
        )

    def test_scope_ignores_unselected_files_but_keeps_shared_values(self):
        self.table("other", "secret label\n")
        code, out, err = self.run_cli("--only", "01.png", "#3")
        self.assertEqual(code, 0, err)
        self.assertIn("#3　单处", out)
        self.assertIn("与 #1 同值", out)
        self.assertIn("01.txt", out)
        self.assertNotIn("02.txt", out)
        code, out, err = self.run_cli("--only", "03", "#4", "--json")
        self.assertEqual(code, 0, err)
        self.assertEqual(
            json.loads(out)["entries"][0]["candidates"],
            [{"file": "03.txt", "image": None, "fields": ["Text"], "line": 2}],
        )

    def test_pixels_and_assigned_frame_are_not_replaced_by_any_matching_value(self):
        from PIL import Image, ImageDraw, PngImagePlugin

        frame = Image.new("RGB", (800, 600), "black")
        ImageDraw.Draw(frame).rectangle((10, 10, 100, 200), fill="white")
        frame.save(self.folder / "01.png")
        self.table(
            "02",
            "PID 81 | 800x600 | startTicks 143 | UTC 2026-09-01T17:12:25.0000120Z | background\nText\n12\n",
        )
        meta = PngImagePlugin.PngInfo()
        meta.add_text("caption", "unrelated")
        frame.save(self.folder / "02.png", pnginfo=meta)
        frame.resize((220, 100)).save(self.folder / "03.png")
        record = self.folder / "platform.json"
        record.write_text(
            json.dumps(
                {
                    "results": {
                        "核对余额": {"image": "01.png", "observed": "12"},
                        "状态": {"image": "02.png", "observed": "待确认"},
                        "保留前导零": {"image": "01.png", "observed": "12"},
                    }
                }
            ),
            encoding="utf-8",
        )
        result = native_index.index(
            self.spec,
            self.folder,
            images=self.folder,
            inspect_images=True,
            record=record,
        )
        self.assertEqual(result["frames"]["duplicates"], [["01.png", "02.png"]])
        self.assertEqual(result["frames"]["concerns"][0]["image"], "03.png")
        self.assertEqual(
            [row["assigned"] for row in result["entries"]],
            ["locate", "other_frame", "not_linked", "value_differs"],
        )
        self.assertNotIn("待确认", str(result))

    def test_malformed_record_does_not_leak_or_return_earlier_hits(self):
        self.table("bad", "Text\tValue\n12\t保密\nsecret label\n")
        for name in ("bad.txt", "../01.txt", "missing.png", "#99"):
            with self.subTest(name=name):
                code, out, err = self.run_cli("--only", name, "--json")
                self.assertEqual(code, 1)
                self.assertFalse(out)
                self.assertNotIn("secret label", err)
                self.assertIn("error", json.loads(err))


if __name__ == "__main__":
    unittest.main()
