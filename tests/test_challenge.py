"""A counterexample is advice, never a fresh success receipt or a plan rewrite."""

import argparse
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts")
)
import challenge


class Challenge(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.spec = self.root / "spec.json"
        self.observed = self.root / "observed.json"

    def save(self, path, data):
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def call(self, *argv):
        parser = argparse.ArgumentParser()
        challenge.attach(parser.add_subparsers(dest="cmd", required=True))
        output = StringIO()
        with redirect_stdout(output):
            rc = challenge.run(parser.parse_args(["challenge", *map(str, argv)]))
        return rc, output.getvalue()

    def table(self, name, *lines):
        header = "WPF offscreen | 800x600 | 96 dpi\nx,y,w,h\tType\tId\tText\tValue\tEnabled\n"
        (self.root / (name + ".txt")).write_text(
            header + "\n".join(lines) + "\n", encoding="utf-8-sig"
        )

    def test_task_before_spec_distinguishes_missing_branch_from_negative_scope(self):
        rc, raw = self.call("--task", "同名资料补交后发给接收人，不支持批量。", "--json")
        self.assertEqual(rc, 0)
        doc = json.loads(raw)
        self.assertEqual(doc["features"], 0)
        self.assertEqual({t["code"] for t in doc["cards"]}, {"identity", "revision", "handoff"})
        self.assertFalse(list(self.root.iterdir()))

    def test_prioritize_what_is_only_a_title_or_count_use_feature_order(self):
        self.save(
            self.spec,
            {
                "features": ["汇总缺项", "交付凭据", "辨认同名文件"],
                "benchmarks": [{"initial": "隔日有一份更正"}],
                "capabilities": {
                    "outcomes": {
                        "甲": {
                            "辨认同名文件": "已加入 3 份",
                            "汇总缺项": "差一项",
                            "交付凭据": "履约.csv",
                        }
                    }
                },
            },
        )
        before = self.spec.read_bytes()
        report = challenge.inspect(self.spec)
        cards = {t["code"]: t for t in report["cards"]}
        self.assertEqual(cards["identity"]["features"], [3])
        self.assertEqual(cards["handoff"]["features"], [2])
        self.assertEqual(cards["revision"]["features"], [])
        self.assertIn("名称未直接对应", cards["revision"]["basis"])
        self.assertEqual(before, self.spec.read_bytes())
        rc, raw = self.call(self.spec, "--limit", 1, "--json")
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(raw)["remaining"], len(cards) - 1)

    def test_same_position_and_unchanged_filter_without_echoing_contents(self):
        case = [
            ("核对订单", "首笔", 3, "H4"),
            ("按关键字搜索", "筛后", 3, "H4"),
            ("筛选一组", "筛后", 4, "未处理"),
            ("比较单价", "筛后", 5, "13元"),
            ("汇总金额", "筛后", 5, "39元"),
        ]
        self.save(
            self.spec, {"capabilities": {"outcomes": {"业务": {k: v for k, _, _, v in case}}}}
        )
        self.save(
            self.observed,
            {
                "results": {
                    k: {
                        "image": img + ".png",
                        "control": f"表内第 3 行，控件表第 {n} 行",
                        "observed": v,
                    }
                    for k, img, n, v in case
                }
            },
        )
        row = "0,40,80,20\tText\tinternal-id\t隐私记录 H4\t\tTrue"
        self.table("首笔", row)
        self.table(
            "筛后",
            row,
            "0,25,60,20\tButton\tgroup\t未处理\t\tTrue",
            "0,62,200,20\tText\tstats\t13元 · 39元\t\tTrue",
        )
        rc, raw = self.call(
            self.spec, "--observed", self.observed, "--controls", self.root, "--json"
        )
        self.assertEqual(rc, 0)
        cards = {c["code"]: c for c in json.loads(raw)["cards"]}
        self.assertEqual(cards["control"]["features"], [3])
        self.assertEqual(cards["shared"]["features"], [4, 5])
        self.assertIn("#2 与另一图 #1", cards["scope"]["basis"])
        self.assertNotIn("status", cards)
        for secret in ("internal-id", "H4", "13元", "39元", "隐私记录", "核对订单", "筛后.png"):
            self.assertNotIn(secret, raw)
        self.table("筛后", row.replace("internal-id", "other-id"))
        result = challenge.inspect(self.spec, observed=self.observed, controls=self.root)
        self.assertNotIn(
            "另一图", next(c for c in result["cards"] if c["code"] == "scope")["basis"]
        )

    def test_do_not_guess_numeric_substrings_hidden_ids_or_rows_outside_the_window(self):
        vals = ["3", "A4", "15", "2", "3.5", "001"]
        self.save(
            self.spec, {"capabilities": {"outcomes": {"业务": {"检查" + v: v for v in vals}}}}
        )
        self.save(
            self.observed,
            {
                "results": {
                    "检查" + v: {"observed": v, "image": "a.png", "control": "控件表第 %d 行" % i}
                    for i, v in enumerate(vals, 3)
                }
            },
        )
        self.table(
            "a",
            "1,10,88,20\tText\ta\t-3\t\tTrue",
            "1,20,88,20\tText\tb\tA40\t\tTrue",
            "1,30,88,20\tText\t15\t低于 150\t\tTrue",
            "850,40,88,20\tText\td\t2\t\tTrue",
            "1,50,88,20\tText\te\t23.50\t\tTrue",
            "1,60,88,20\tText\tf\t\t001\tTrue",
        )
        report = challenge.inspect(self.spec, observed=self.observed, controls=self.root)
        self.assertEqual(report["cards"][0]["features"], [1, 2, 3, 4, 5])
        self.assertEqual(report["inspected"], 6)

    def test_control_paths_are_explicit_and_local(self):
        self.save(self.spec, {"capabilities": {"outcomes": {"甲": {"处置": "确认"}}}})
        self.save(
            self.observed,
            {
                "results": {
                    "处置": {
                        "image": "../secret.png",
                        "control": "控件表第 3 行",
                        "observed": "确认",
                    }
                }
            },
        )
        for args in [
            (self.spec, "--controls", self.root),
            (self.spec, "--observed", self.observed, "--controls", self.root),
            (self.spec, "--limit", 0),
            (),
        ]:
            rc, note = self.call(*args)
            self.assertEqual(rc, 1)
            self.assertNotIn("secret", note)
