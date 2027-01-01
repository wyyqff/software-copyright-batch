"""Release review must be tied to the evidence, not to a score on its own."""

from pathlib import Path
import tempfile
import unittest

from test_product_flow import ready_spec
from test_visual_plan import evidence

import batch
import discovery
import flow
import replay


def mini_case(base, key, repeated=True):
    case = base / "batch" / "cases" / key
    fixture = base / "fixtures" / key
    fixture.mkdir(parents=True)
    (fixture / "input.py").write_text(
        "def keep(x):\n    return x + 1\n"
        if not repeated
        else "def calculate(values):\n    counts = []\n    for row in values:\n"
        "        if row['day'] > row['limit']:\n"
        "            counts.append((row['day'] - row['limit']) * row['rate'])\n"
        "        else:\n            counts.append(row['day'] + row['charge'])\n"
        "    return max(counts) - min(counts) + len(values)\n",
        encoding="utf8",
    )
    batch.save(
        case / "project.json",
        {
            "root": str(fixture),
            "source": ["input.py"],
            "manual": {"chapters": [{"body": f"{key}核对数值"}]},
        },
    )
    return case


class ProductQuality(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.base = Path(td.name).resolve()
        self.plan, self.brief, self.spec, self.scenes = ready_spec(self.base)
        self.case = mini_case(self.base, "alpha")

    def test_step_claim_is_counted_in_same_task(self):
        row = {"scene": "04.png", "record": "现场操作", "result": "早班", "observed": 2}
        with self.assertRaisesRegex(ValueError, "步骤"):
            discovery.verify_result(
                self.brief, self.spec, {"advantage": row}, self.scenes
            )

    def test_finishing_on_a_contradicted_downstream_result_does_not_count(self):
        self.scenes.insert(
            4,
            dict(
                file="stale.png",
                flow="调整发车",
                features=["安排班次", "更新检票口"],
                steps=[dict(action="wait", selector="#gate")],
                checks=[
                    dict(feature="安排班次", selector="#route", text="早班"),
                    dict(feature="更新检票口", selector="#gate", text="西侧"),
                ],
            ),
        )
        claim = dict(scene="stale.png", result="早班", observed=4, record="仅保留主值")
        with self.assertRaisesRegex(ValueError, "计步终点"):
            discovery.verify_result(
                self.brief, self.spec, dict(advantage=claim), self.scenes
            )
        # Earlier valid evidence remains true of that exact capture.
        claim["scene"] = "04.png"
        discovery.verify_result(
            self.brief, self.spec, dict(advantage=claim), self.scenes
        )

    def test_benchmark_cannot_be_replaced_by_simpler_task(self):
        self.spec["benchmarks"][0]["initial"] = "不再使用原始样本"
        batch.save(self.plan / "spec.json", self.spec)
        with self.assertRaisesRegex(ValueError, "样本|同题"):
            flow.validate_spec(self.base, self.plan)

    def test_replay_is_bounded_for_modern_jobs_and_unchanged_for_old(self):
        self.assertEqual(
            len(flow.run_counts(self.scenes)), len(self.scenes) * len(replay.SIZES)
        )
        self.assertEqual(
            len(flow.run_counts(self.scenes, edition=4)), len(self.scenes) * 2
        )

    def test_clean_kit_has_no_review_or_signoff_by_default(self):
        import product_review

        kit, report = product_review.make(self.case, self.spec, self.scenes, [])
        self.assertFalse(report["findings"])
        self.assertEqual(kit["visual"]["states"]["after"], "02.png")
        self.assertFalse(kit["visual"]["critique"]["observation"])
        self.assertIsNone(kit["advantage"]["observed"])
        self.assertFalse((self.case / "review.json").exists())

    def test_comparison_cannot_be_acknowledged_by_count(self):
        import product_review

        mini_case(self.base, "beta")
        record, report = product_review.make(
            self.case, self.spec, self.scenes, ["beta"]
        )
        self.assertTrue(report["findings"])
        reuse = record["reuse"]
        with self.assertRaisesRegex(ValueError, "处理|复核"):
            product_review.resolve(self.case, reuse)
        reuse["decisions"] = {
            r["id"]: "同为测试夹具，观察行为一致" for r in report["findings"]
        }
        product_review.resolve(self.case, reuse)
        (self.base / "fixtures" / "beta" / "input.py").write_text(
            "print(1)", encoding="utf8"
        )
        with self.assertRaisesRegex(ValueError, "变化|已变"):
            product_review.resolve(self.case, reuse)

    def test_swapped_peers_or_different_case_cannot_be_silently_used(self):
        import product_review

        with self.assertRaises(ValueError):
            product_review.make(self.case, self.spec, self.scenes, ["../outside"])
        with self.assertRaises(ValueError):
            product_review.make(self.case, self.spec, self.scenes, ["alpha"])
        with self.assertRaises(ValueError):
            product_review.make(self.case, self.spec, self.scenes, ["beta", "beta"])

    def test_incomplete_scan_requires_explicit_scope(self):
        import product_review

        peer = mini_case(self.base, "missing")
        (self.base / "fixtures" / peer.name / "input.py").unlink()
        kit, report = product_review.make(
            self.case, self.spec, self.scenes, ["missing"]
        )
        self.assertFalse(report["complete"])
        with self.assertRaisesRegex(ValueError, "未核|补查"):
            product_review.resolve(self.case, kit["reuse"])

    def test_missing_peer_cannot_be_excused_by_a_sentence(self):
        import product_review

        peer = mini_case(self.base, "missing")
        (self.base / "fixtures" / peer.name / "input.py").unlink()
        kit, report = product_review.make(
            self.case, self.spec, self.scenes, ["missing"]
        )
        self.assertFalse(report["bound"])
        kit["reuse"]["supplement"] = "看过旧版源文件"
        with self.assertRaisesRegex(ValueError, "未核"):
            product_review.resolve(self.case, kit["reuse"])

    def test_approval_needs_visual_evidence_for_this_run(self):
        import product_review

        kit, _ = product_review.make(self.case, self.spec, self.scenes, [])
        kit["advantage"] = dict(
            observed=4, scene="04.png", result="早班", record="按实测走完一次"
        )
        with self.assertRaises(ValueError):
            product_review.check(self.plan, self.case, kit, self.scenes)
        visual = evidence(self.spec["visual"])[0]["visual"]
        visual["pages"] = {"校对": "01.png", "导出": "09.png"}
        visual["dialogs"]["冲突详情"]["file"] = "03.png"
        visual["states"] = kit["visual"]["states"] | {"empty": "01.png"}
        kit["visual"] = visual
        product_review.check(self.plan, self.case, kit, self.scenes)
        kit["visual"]["states"]["after"] = "09.png"
        with self.assertRaisesRegex(ValueError, "trial"):
            product_review.check(self.plan, self.case, kit, self.scenes)
