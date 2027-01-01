"""A named commission keeps its scope, without weakening open-ended discovery."""

import json
from pathlib import Path
import tempfile
import unittest

from test_product_flow import call
from test_demand import attach_trial
from test_discovery import case_brief
import batch
import flow


class OneTopic(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.base = Path(td.name).resolve()
        _, sample = case_brief(self.base / "data")
        self.sample = sample

    def start(self):
        status, msg = call(
            "start",
            self.base,
            "--id",
            "sole",
            "--direction",
            "限定范围",
            "--fixed",
            "编校",
        )
        self.assertFalse(status, msg)
        self.plan = self.base / "plans" / "sole"
        self.path = self.plan / "brief.json"
        brief = batch.load(self.path)
        self.assertEqual(len(brief["topics"]), 1)
        self.assertEqual(brief["topics"][0]["name"], "编校")
        brief.update(sources=self.sample["sources"], topics=[self.sample["topics"][1]])
        trial = self.sample["trials"]["编校"]
        attach_trial(brief["topics"][0], trial)
        batch.save(self.path, brief)
        return brief

    def test_no_fake_alternatives_and_no_implicit_rating(self):
        brief = self.start()
        code, out = call("shortlist", self.base, "--id", "sole")
        self.assertFalse(code, out)
        self.assertEqual(list(json.loads(out)), ["编校"])
        self.assertNotEqual(call("rank", self.base, "--id", "sole")[0], 0)
        brief["trials"]["编校"] = self.sample["trials"]["编校"]
        batch.save(self.path, brief)
        self.assertEqual(flow.rank(self.base, self.plan), "编校")
        self.assertEqual(flow.current(self.plan), "编校")
        spec = batch.load(self.plan / "spec.json")
        self.assertTrue(all("failure_ref" in b for b in spec["benchmarks"]))

    def test_fixed_task_must_still_improve(self):
        brief = self.start()
        brief["trials"]["编校"] = dict(self.sample["trials"]["编校"], after=6)
        batch.save(self.path, brief)
        with self.assertRaisesRegex(ValueError, "优势|改进"):
            flow.rank(self.base, self.plan)

    def test_open_task_cannot_silently_change_into_fixed(self):
        plan, brief = case_brief(self.base)
        brief["fixed"] = "编校"
        brief["topics"] = [brief["topics"][1]]
        brief["trials"] = {"编校": brief["trials"]["编校"]}
        batch.save(plan / "brief.json", brief)
        with self.assertRaisesRegex(ValueError, "指定|格式|范围"):
            flow.rank(self.base, plan)

    def test_changed_topic_not_accepted(self):
        brief = self.start()
        brief["fixed"] = "分镜"
        brief.update(
            topics=[self.sample["topics"][2]],
            trials={"分镜": self.sample["trials"]["分镜"]},
        )
        batch.save(self.path, brief)
        with self.assertRaisesRegex(ValueError, "指定|范围|题目"):
            flow.rank(self.base, self.plan)
