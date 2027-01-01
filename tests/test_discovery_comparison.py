"""Anonymized paired counterexamples for a trial mix-up and batch comparisons."""

from pathlib import Path
import tempfile
import unittest

from test_discovery import case_brief
import batch
import discovery
import dashboard
import flow
import research_review


class Comparison(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.plan, self.doc = case_brief(self.work)
        self.trials = self.doc["trials"]
        self.trial = self.trials["转写"]
        self.trial.update(
            after=4,
            gain=1,
            switching=dict(
                uses=2, before_setup=15, after_setup=8, basis="同批两份共用映射"
            ),
            alternatives=[dict(peer="另一个已有入口", url=self.trial["url"], before=8)],
        )

    def explain(self):
        batch.save(self.plan / "brief.json", self.doc)
        return flow.rank(self.work, self.plan, preview=True, explain=True)

    def test_crossed_trial_keys_even_when_both_lost(self):
        self.doc["topics"][1]["reason"] = "异文对照后生成差异清样"
        self.doc["topics"][2]["reason"] = "镜头序列调整后核算节奏"
        for name in ("编校", "分镜"):
            self.trials[name]["after"] = 6
        self.assertEqual(self.explain()["trial_mismatches"], [])
        self.trials["编校"], self.trials["分镜"] = (
            self.trials["分镜"],
            self.trials["编校"],
        )
        report = self.explain()
        self.assertEqual(report["trial_mismatches"], [["编校", "分镜"]])
        self.assertEqual(report["recommended"], "转写")
        self.assertNotIn("镜头序列", str(report))
        flow.rank(self.work, self.plan)
        notes = []
        research_review.choice_review(
            self.doc,
            batch.load(self.plan / "decision.json"),
            dict(method="4.1", topic="转写", features=[]),
            {},
            {},
            lambda code, *_: notes.append(code),
        )
        self.assertEqual(notes.count("R27"), 1)
        # With only one apparent match the trial pair is inconclusive.
        self.trials["分镜"]["task"] = "镜头序列重新分镜"
        self.assertEqual(self.explain()["trial_mismatches"], [])

    def test_unknown_setup_gives_a_bound_and_zero_cost_can_reverse_the_decision(self):
        unknown = self.trial["alternatives"][0]
        self.trial["alternatives"].append(dict(unknown, peer="较慢的入口", before=14))
        report = self.explain()
        item = report["candidates"][0]
        self.assertEqual(report["recommended"], "转写")
        self.assertEqual(item["switching"]["best_total"], 27)
        self.assertIsNone(item["switching"]["best_alternative"])
        self.assertTrue(item["switching"]["saving_window_incomplete"])
        self.assertIsNone(item["switching"]["first_saving_use"])
        self.assertIsNone(item["switching"]["last_saving_use"])
        self.assertEqual(item["switching"]["known_first_saving_use"], 1)
        self.assertIsNone(item["switching"]["known_last_saving_use"])
        self.assertEqual(
            item["switching"]["unresolved"],
            [
                dict(
                    alternative=1,
                    max_setup_to_beat_best=10,
                    max_setup_to_erase_saving=0,
                )
            ],
        )
        self.assertNotIn("另一个已有入口", str(report))
        # A legacy choice without explicit costs retains its original agreement.
        self.assertEqual(flow.rank(self.work, self.plan), "转写")
        self.assertNotIn(
            "alternatives", batch.load(self.plan / "decision.json")["agreement"]
        )
        self.assertEqual(flow.current(self.plan), "转写")

        unknown["setup"] = 0
        explicit = self.explain()
        first = explicit["candidates"][0]
        self.assertEqual(explicit["recommended"], "编校")
        self.assertTrue(first["recompare"])
        self.assertEqual(first["points"], item["points"])
        self.assertEqual(first["target"], 3)
        self.assertEqual(first["switching"]["best_total"], 16)
        self.assertEqual(first["switching"]["best_alternative"], 1)
        self.assertEqual(first["switching"]["best_net_saved"], 0)
        # The remaining unknown path takes at least 14 steps per use, so it
        # cannot change the interval starting at three uses.
        self.assertFalse(first["switching"]["saving_window_incomplete"])
        self.assertEqual(first["switching"]["first_saving_use"], 3)
        self.assertIsNone(first["switching"]["last_saving_use"])
        self.assertEqual(first["switching"]["max_after_setup"], 7)
        self.assertFalse(discovery.measured(self.trial, 4))
        self.assertEqual(flow.rank(self.work, self.plan), "编校")

    def test_dashboard_uses_the_same_best_path_as_the_shortlist(self):
        item = dict(metric="steps", before=6, observed=4, gain=1, image="scene.png")
        row = dict(coverage=[], comparison=item)
        item["switching"] = discovery.switching_estimate(self.trial, 4)
        self.assertIn("备选待查", dashboard.outcome(row))
        self.trial["alternatives"][0]["setup"] = 0
        item["switching"] = discovery.switching_estimate(self.trial, 4)
        self.assertIn("16 → 16 步", dashboard.outcome(row))
        self.assertIn("未达标", dashboard.outcome(row))
        self.assertIn("第 3 笔起", dashboard.comparison(row))
        self.trial["switching"]["uses"] = 3
        item["switching"] = discovery.switching_estimate(self.trial, 4)
        self.assertIn("24 → 20 步", dashboard.outcome(row))
        self.assertIn("达到目标", dashboard.outcome(row))

    def test_strict_window_across_fast_start_and_low_per_unit_rivals(self):
        # 8 + 4n beats 8n only after n=2. A rival with a smaller slope
        # can cap the interval, even if it isn't today's cheapest route.
        fast_start = self.trial["alternatives"][0]
        fast_start.update(setup=0)
        other = dict(fast_start, peer="长期复用的入口")
        self.trial["alternatives"].append(other)
        for unit, setup, expected in (
            (3, 14, (3, 5)),
            (3, 12, (3, 3)),
            (3, 11, (None, None)),
            (4, 8, (None, None)),
            (4, 9, (3, None)),
        ):
            with self.subTest(unit=unit, setup=setup):
                other.update(before=unit, setup=setup)
                result = discovery.switching_estimate(self.trial, 4)
                self.assertFalse(result["saving_window_incomplete"])
                self.assertEqual(
                    (result["first_saving_use"], result["last_saving_use"]), expected
                )

    def test_expensive_setup_does_not_create_an_imaginary_fast_incumbent(self):
        other = self.trial["alternatives"][0]
        other.update(before=4, setup=20)
        self.assertEqual(self.explain()["recommended"], "转写")
        self.assertEqual(flow.rank(self.work, self.plan), "转写")
        self.assertEqual(flow.current(self.plan), "转写")
        locked = batch.load(self.plan / "decision.json")["agreement"]
        self.assertEqual(locked["alternatives"], [other])
        self.assertEqual(discovery.step_target(locked), 5)
        other.update(setup=False)
        with self.assertRaisesRegex(ValueError, "setup"):
            self.explain()
        other.update(setup=0)
        del self.trial["switching"]
        with self.assertRaisesRegex(ValueError, "setup"):
            self.explain()

    def test_fallback_cannot_drop_a_stronger_sibling_baseline(self):
        self.trial["alternatives"][0].update(setup=0)
        name = "调整时间码"
        self.doc["topics"].append(dict(self.doc["topics"][0], name=name))
        self.trials[name] = dict(
            self.trial, evidence="合并两次定位操作", after=3, alternatives=[]
        )
        report = self.explain()
        self.assertEqual(report["recommended"], "编校")
        fallback = next(item for item in report["candidates"] if item["name"] == name)
        self.assertTrue(fallback["recompare"])
        self.assertEqual(fallback["group_best_total"], 16)
        self.assertEqual(fallback["target"], 3)
        self.assertEqual(fallback["switching"]["first_saving_use"], 2)
        self.assertEqual(report["trial_mismatches"], [])
