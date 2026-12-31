"""Independent arithmetic cannot be replaced by repeating the displayed total."""

import sys
from pathlib import Path
import unittest

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import reckon


def row(label, expr, result):
    return dict(label=label, expr=expr, result=result)


class Recompute(unittest.TestCase):
    def test_line_items_and_cancellation(self):
        checks = [
            row("毛重", "3*2.5", "7.50"),
            row("包装", "5*0.1", "0.50"),
            row("净重", "r1-r2", "7"),
        ]
        reckon.verify(checks, "7 kg")
        checks[0]["result"] = "7.1"
        checks[1]["result"] = "0.1"
        with self.assertRaisesRegex(ValueError, "毛重"):
            reckon.verify(checks, "7 kg")

    def test_denominator_cannot_cover_the_wrong_measured_value(self):
        calc = [row("完成", "3+7", "10")]
        for target in (None, 0, -1, True, 1, 3, "2"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                reckon.verify(calc, "已完成 9 / 10 场", target=target)
        self.assertEqual(reckon.verify(calc, "9 / 10 场", target=2), 1)
        self.assertEqual(reckon.verify(calc, "10 / 10 场", target=1), 1)

    def test_exact_ceil_and_decimal(self):
        for expression, total in [
            ("ceil(0.07*100)", "7"),
            ("floor(-5/6)", "-1"),
            ("cent(1.005)", "1.01"),
            ("cent(-2.015)", "-2.02"),
            ("0.1+0.2", "0.3"),
        ]:
            with self.subTest(expression):
                reckon.verify([row("结果", expression, total)], "金额 " + total)

    def test_reject_host_calls_unbounded_computation_and_forged_rows(self):
        for expr in (
            "7",
            "r1",
            "2 ** 9",
            "r2+1",
            "x+1",
            "2+False",
            "3e0+4",
            "010+1",
            "7/0",
            "(7).real",
            "float(7)",
            "7 # test",
            "1 + 1 " * 200,
            "max(6,7)",
            "open('file')",
            "7_0/10",
            "(1+2j).real+6",
        ):
            with self.subTest(expr), self.assertRaises(ValueError):
                reckon.verify([row("产量", expr, "7")], "7")

    def test_no_partial_matches_or_orphans(self):
        for obs in ("117 元", "0.7", "-7", "7.1", "7,200", "七元"):
            with self.assertRaises(ValueError):
                reckon.verify([row("总数", "3+4", "7")], obs)
        with self.assertRaisesRegex(ValueError, "未参与"):
            reckon.verify([row("数量", "1+2", "3"), row("总数", "3+4", "7")], "7")
        with self.assertRaises(ValueError):
            reckon.verify([row("总数", "3+4", "7"), row("总数", "r1*2", "14")], "14")
        reckon.verify([row("总数", "3600*2", "7200")], "7,200.00 元")
