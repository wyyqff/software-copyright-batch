"""Synthetic comparisons only. Never create a product or run its code."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_discovery import case_brief
import batch
import discovery
import flow


class TrialIntegrity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.plan, self.brief = case_brief(self.work)
        self.trials = self.brief["trials"]

    def rank(self):
        batch.save(self.plan / "brief.json", self.brief)
        return flow.rank(self.work, self.plan)

    def test_shortlist_stops_at_a_winner_or_requests_one_more_trial(self):
        self.assertEqual(flow.rank(self.work, self.plan, preview=True), {})
        for trial in self.trials.values():
            trial["after"] = 5
        batch.save(self.plan / "brief.json", self.brief)
        self.assertEqual(list(flow.rank(self.work, self.plan, preview=True)), ["排期"])

    def test_need_and_refutation_require_separate_evidence(self):
        trial = self.trials["编校"]
        trial["need_url"] = self.brief["sources"][2]["url"]
        with self.assertRaisesRegex(ValueError, "需求"):
            self.rank()
        trial["need_url"] = trial["url"]
        trial["switch_if"] = trial["tradeoff"] + "。"
        with self.assertRaisesRegex(ValueError, "推翻"):
            self.rank()

    def test_an_already_working_alternative_cannot_be_ignored(self):
        trial = self.trials["编校"]
        for metric, baseline, best in (
            ("steps", 6, 2),
            ("errors", 2, 0),
            ("blocked", 1, 0),
        ):
            with self.subTest(metric=metric):
                other = dict(peer="现有批量入口", url=trial["url"], before=best)
                trial.update(
                    metric=metric,
                    before=baseline,
                    after=1 if metric == "steps" else 0,
                    gain=1,
                    alternatives=[other],
                )
                with self.assertRaisesRegex(ValueError, "基线"):
                    self.rank()
                trial.update(
                    peer=other["peer"],
                    before=best,
                    alternatives=[
                        dict(peer="原入口", url=trial["url"], before=baseline)
                    ],
                )
                self.assertEqual(self.rank(), "编校" if metric == "steps" else "分镜")

    def test_fallback_cannot_skip_an_untried_higher_candidate(self):
        for trial in self.trials.values():
            trial["after"] = 5
        self.trials["调音"] = dict(
            self.trials["分镜"],
            object="音轨",
            rule="峰值限制",
            output="混音",
            task="降低峰值",
            sample="两段录音",
            evidence="复核峰值",
            after=2,
        )
        with self.assertRaisesRegex(ValueError, "排期"):
            self.rank()
        self.brief["topics"][3]["exclude"] = "缺值班数据"
        self.assertEqual(self.rank(), "调音")

    def test_same_sample_can_support_distinct_trials_but_not_a_clone(self):
        trial = self.trials["编校"]
        trial["evidence"] = "复查 1.5 mA"
        other = dict(trial, **discovery.profile(self.trials["分镜"]))
        self.trials["分镜"] = other
        with self.assertRaisesRegex(ValueError, "重复|复用"):
            self.rank()
        for reading in ("15 mA", "1.5 MA"):
            other["evidence"] = "复查 " + reading
            self.assertEqual(self.rank(), "编校")

    def test_prepared_features_keep_their_topic_while_research_is_refreshed(self):
        self.assertEqual(self.rank(), "编校")
        spec = self.plan / "spec.json"
        batch.save(spec, dict(batch.load(spec), features=["定位异文"]))
        # The briefing is mid-edit and does not match the frozen decision yet.
        batch.save(self.plan / "brief.json", dict(self.brief, reviewed_on="2020-01-01"))
        other, _ = case_brief(self.work, "another")
        self.assertEqual(dict(flow.history(self.work, "another")), {"alpha": "编校"})
        result = flow.rank(self.work, other, preview=True, explain=True)
        self.assertIn("历史", result["candidates"][1]["reason"])
        self.assertEqual(self.rank(), "编校")

    def test_later_projects_do_not_reopen_other_shortlist_slots_during_refresh(self):
        self.assertEqual(self.rank(), "编校")
        spec = self.plan / "spec.json"
        batch.save(spec, dict(batch.load(spec), features=["核实异文"]))
        other, doc = case_brief(self.work, "later")
        doc["trials"]["排期"] = dict(
            doc["trials"].pop("编校"),
            object="出勤单",
            rule="工时计算",
            output="轮班表",
            task="补班",
            sample="两个请假单",
            evidence="复核工时",
            after=5,
        )
        batch.save(other / "brief.json", doc)
        self.assertEqual(flow.rank(self.work, other), "分镜")
        self.trials["编校"]["evidence"] += "，更新复核依据"
        self.assertEqual(self.rank(), "编校")
        self.assertEqual(flow.current(self.plan), "编校")
        self.assertEqual(batch.load(self.plan / "decision.json")["titles"], {})

    def test_interrupted_reselection_retries_without_overwriting_user_edits(self):
        self.assertEqual(self.rank(), "编校")
        self.trials["转写"]["after"] = 2
        decision = self.plan / "decision.json"
        spec = self.plan / "spec.json"

        def interrupted(path, body):
            if path == decision:
                raise OSError("interrupted")
            batch.save(path, body)

        with patch.object(flow, "save", interrupted), self.assertRaises(OSError):
            self.rank()
        self.assertEqual(batch.load(decision)["selected"], "编校")
        self.assertEqual(self.rank(), "转写")
        self.assertEqual(batch.load(spec)["topic"], flow.current(self.plan))
        self.trials["转写"]["after"] = 6

        def editing(path, body):
            batch.save(path, body)
            if path.name == "spec.json":
                batch.save(spec, dict(batch.load(spec), name="编辑器刚保存的名称"))

        with (
            patch.object(flow, "save", editing),
            self.assertRaisesRegex(ValueError, "刚被编辑"),
        ):
            self.rank()
        self.assertEqual(batch.load(spec)["name"], "编辑器刚保存的名称")
        self.assertEqual(batch.load(decision)["selected"], "转写")

    def test_reranking_preserves_the_original_comparison(self):
        self.assertEqual(self.rank(), "编校")
        decision = self.plan / "decision.json"
        before = decision.read_bytes()
        batch.save(self.work / "batch/cases/alpha/project.json", {})
        trial = self.trials["编校"]
        trial["gain"] = 1
        with self.assertRaisesRegex(ValueError, "约定|基线"):
            self.rank()
        self.assertEqual(decision.read_bytes(), before)
        trial["gain"] = 2
        for row, key in [
            (trial, "switch_if"),
            (trial, "rule"),
            (self.brief["topics"][1], "opportunity"),
        ]:
            original = row[key]
            row[key] = "改换了问题边界"
            with self.assertRaisesRegex(ValueError, "约定|基线"):
                self.rank()
            self.assertEqual(decision.read_bytes(), before)
            row[key] = original
        trial.update(evidence="原样本复走，补记操作路径")
        self.assertEqual(self.rank(), "编校")
        self.assertEqual(flow.current(self.plan), "编校")
