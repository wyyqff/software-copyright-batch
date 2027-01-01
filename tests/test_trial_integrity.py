"""Synthetic comparisons only. Never create a product or run its code."""

from pathlib import Path
import tempfile
import unittest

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
        trial.update(gain=2, evidence="原样本复走，补记操作路径")
        self.assertEqual(self.rank(), "编校")
        self.assertEqual(flow.current(self.plan), "编校")
