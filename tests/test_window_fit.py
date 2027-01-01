"""Tiny synthetic UIA tables. No desktop session, application or customer data."""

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

import window_fit


class WindowFit(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.button = "Button\tapplyPrivate\t提交私密结果\t\tTrue\n"
        self.result = "Text\tresult\t结果\t原始值\tTrue\n"
        self.wide = self.table(
            "宽", "800x400", "8,8,80,32\t" + self.button + "8,60,700,32\t" + self.result
        )

    def table(self, name, size, rows):
        path = self.root / (name + ".txt")
        path.write_text(
            f"PID 2255 | {size} | startTicks 7211 | UTC 2026-08-12T02:23:34.1234567Z | foreground\n"
            "x,y,w,h\tType\tId\tText\tValue\tEnabled\n" + rows,
            encoding="utf-8-sig",
        )
        return path

    def test_wpf_render_scale_is_not_system_zoom(self):
        def rendered(name, size, dpi):
            p = self.table(name, size, "20,20,100,36\t" + self.button)
            content = p.read_text("utf-8-sig").split("\n", 1)[1]
            p.write_text(f"WPF offscreen | {size} | {dpi} dpi\n" + content, "utf-8")
            return p

        large = rendered("原布局", "1800x1050", 144)
        small = rendered("重排", "870x510", 96)
        report = window_fit.review(large, small, [150, 100], offscreen=True)
        self.assertEqual(report["windows"][0]["size_dip"], [1200, 700])
        self.assertEqual(report["capture"], "wpf_offscreen")
        self.assertIn("离屏", "".join(report["notes"]))
        self.assertNotIn("applyPrivate", str(report))
        with self.assertRaises(window_fit.FitError):
            window_fit.review(large, small, [150, 100])
        with self.assertRaisesRegex(window_fit.FitError, "DPI"):
            window_fit.review(large, small, [100, 100], offscreen=True)
        with self.assertRaisesRegex(window_fit.FitError, "混用"):
            window_fit.review(large, self.wide, [150, 100], offscreen=True)

    def test_physical_scale_is_not_a_layout_change(self):
        other = self.table("缩放", "1200x600", "12,12,120,48\t" + self.button)
        data = window_fit.review(self.wide, other, [100, 150])
        self.assertEqual(data["windows"][1]["size_dip"], [800, 400])
        self.assertEqual(len(data["tracked"]), 1)
        self.assertEqual(data["actions"], {})
        self.assertIn("逻辑尺寸未减小", str(data["notes"]))

    def test_resize_and_restore_track_by_id_without_exposing_text(self):
        small = self.table(
            "紧凑",
            "600x400",
            "12,90,440,48\t"
            + self.result
            + "488,12,120,48\t"
            + self.button.replace("True", "False"),
        )
        back = self.table(
            "恢复", "800x400", "8,60,700,32\t" + self.result.replace("原始值", "变更值")
        )
        stream = StringIO()
        with redirect_stdout(stream):
            self.assertEqual(
                0,
                window_fit.main(
                    [
                        str(self.wide),
                        str(small),
                        "--scale",
                        "100",
                        "150",
                        "--track",
                        "applyPrivate",
                        "result",
                        "--restored",
                        str(back),
                        "--restore-scale",
                        "100",
                        "--json",
                    ]
                ),
            )
        rendered = stream.getvalue()
        for private in (
            "applyPrivate",
            "提交私密结果",
            "原始值",
            "变更值",
            str(self.root),
            "7211",
        ):
            self.assertNotIn(private, rendered)
        button, label = json.loads(rendered)["tracked"]
        self.assertEqual(button["views"][1]["outside_px"], {"右": 8})
        self.assertIn("disabled", button["views"][1]["issues"])
        self.assertEqual(button["views"][2]["issues"], ["missing"])
        self.assertEqual(label["views"][1]["lines"], [3])
        self.assertEqual(label["views"][1]["issues"], ["narrower"])
        self.assertEqual(label["views"][2]["issues"], ["content"])

    def test_duplicate_or_unidentified_controls_are_not_assumed_matches(self):
        repeated = self.table(
            "重复",
            "620x400",
            "10,10,80,30\t"
            + self.button
            + "10,40,80,30\t"
            + self.button
            + "10,70,80,30\tEdit\t\t名称\t秘密\tFalse\n",
        )
        data = window_fit.review(self.wide, repeated, [100, 100])
        self.assertEqual(
            data["tracked"][0]["views"][1], {"lines": [3, 4], "issues": ["ambiguous"]}
        )
        self.assertEqual(data["windows"][1]["unnamed_actions"], 1)

    def test_plain_cli_prints_unnamed_counts_across_resize_and_restore(self):
        small = self.table(
            "小窗", "600x300", "8,8,90,30\tEdit\t\t输入\t示例内容\tTrue\n"
        )
        output = StringIO()
        with redirect_stdout(output):
            code = window_fit.main(
                [
                    str(self.wide),
                    str(small),
                    "--scale",
                    "100",
                    "150",
                    "--track",
                    "applyPrivate",
                    "--restored",
                    str(self.wide),
                    "--restore-scale",
                    "100",
                ]
            )
        self.assertEqual(code, 0)
        text = output.getvalue()
        self.assertIn("基准 800×400 DIP（100%，无标识操作控件 0）", text)
        self.assertIn("受限 400×200 DIP（150%，无标识操作控件 1）", text)
        self.assertIn("恢复 800×400 DIP（100%，无标识操作控件 0）", text)
        self.assertIn("missing", text)
        for private in ("applyPrivate", "示例内容", str(self.root)):
            self.assertNotIn(private, text)

    def test_bad_capture_and_missing_scale_are_sanitized(self):
        malformed = self.table("失效", "500x400", "1,2,-1,32\t" + self.button)
        with self.assertRaises(window_fit.FitError):
            window_fit.review(self.wide, self.wide, [100, 100], restored=self.wide)
        stream = StringIO()
        with redirect_stderr(stream):
            self.assertEqual(
                1,
                window_fit.main(
                    [str(self.wide), str(malformed), "--scale", "100", "100"]
                ),
            )
        self.assertIn("第 3 行", stream.getvalue())
        self.assertNotIn("applyPrivate", stream.getvalue())

    def test_localise_new_overlap_in_an_untracked_neighbor_and_restore(self):
        edit = "Edit\tprivateSearch\t搜索客户\t内部值\tTrue\n"
        other = "Button\tother\t隐藏命令\t\tTrue\n"
        baseline = self.table(
            "正常",
            "800x400",
            f"8,8,200,32\t{edit}220,8,80,32\t{self.button}320,8,80,32\t{other}",
        )
        compact = self.table(
            "紧凑",
            "600x400",
            f"294,12,120,48\t{self.button}12,12,300,48\t{edit}402,12,120,48\t{other}",
        )
        report = window_fit.review(
            baseline, compact, [100, 150], ["privateSearch"], baseline, 100
        )
        _, narrow, restored = report["windows"]
        (conflict,) = narrow["new_intersections"]
        self.assertEqual(conflict["lines"], [3, 4])
        self.assertEqual(conflict["baseline_lines"], [4, 3])
        self.assertEqual(conflict["intersection_px"], [294, 12, 18, 48])
        self.assertIn("左右", conflict["fix"])
        self.assertNotIn("new_intersections", restored)
        printed = StringIO()
        with redirect_stdout(printed):
            window_fit._print(report, True)
        self.assertIn("受限表行3、4", printed.getvalue())
        page = StringIO()
        with redirect_stdout(page):
            code = window_fit.main(
                [
                    str(baseline),
                    str(compact),
                    "--scale",
                    "100",
                    "150",
                    "--track",
                    "privateSearch",
                    "--map",
                ]
            )
        self.assertEqual(code, 0)
        html = page.getvalue()
        self.assertIn("基准　实线第 4 行　虚线第 3 行", html)
        self.assertIn('class="hit" x="294" y="12" width="18" height="48"', html)
        self.assertNotIn("<script", html)
        self.assertNotIn("src=", html)
        self.assertNotIn(str(self.root), html)
        self.assertNotIn("boxes", narrow)
        for secret in ("内部值", "搜索客户", "privateSearch", "applyPrivate", "隐藏命令"):
            self.assertNotIn(secret, str(report) + printed.getvalue() + html)

    def test_ignore_containment_rounding_and_preexisting_overlap(self):
        pair = "Button\tother\t保存\t\tTrue\n"
        base = self.table("大窗", "800x400", f"8,8,80,32\t{self.button}8,64,80,32\t{pair}")
        for box in ("8,39,80,32", "32,10,18,20", "8,40,80,32"):
            small = self.table("小窗", "500x400", f"8,8,80,32\t{self.button}{box}\t{pair}")
            data = window_fit.review(base, small, [100, 100])
            self.assertNotIn("new_intersections", data["windows"][1])
        stacked = self.table("挤压", "500x400", f"8,8,80,32\t{self.button}8,30,80,32\t{pair}")
        new = window_fit.review(base, stacked, [100, 100])
        old = window_fit.review(stacked, stacked, [100, 100])
        self.assertIn("上下", new["windows"][1]["new_intersections"][0]["fix"])
        self.assertNotIn("new_intersections", old["windows"][1])


if __name__ == "__main__":
    unittest.main()
