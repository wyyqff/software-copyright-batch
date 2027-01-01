"""Pressure cases found by reviewers and regressions for separate task histories."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest

from test_discovery import case_brief
from test_product_flow import ready_spec
import batch
import discovery
import flow


class Admission(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.work = Path(td.name).resolve()

    def test_omitted_edition_does_not_make_new_plan_legacy(self):
        plan, doc = case_brief(self.work)
        for key in ["edition", "history", "trials"]:
            doc.pop(key)
        batch.save(plan / "brief.json", doc)
        with self.assertRaisesRegex(ValueError, "版本|格式"):
            flow.rank(self.work, plan)

    def test_history_catches_suffix_even_with_legacy_project(self):
        old = self.work / "plans/legacy"
        batch.save(old / "decision.json", dict(selected="编校"))
        batch.save(self.work / "batch/cases/legacy/project.json", {})
        plan, doc = case_brief(self.work)
        name = "编　校管理系统"
        doc["topics"][1]["name"] = name
        doc["trials"][name] = doc["trials"].pop("编校")
        doc["trials"]["排期"] = doc["trials"]["分镜"] | dict(
            object="人员",
            rule="排班约束",
            output="班表",
            task="调整值班并复核",
            sample="互换两个夜班",
            evidence="调整后少两次确认",
        )
        batch.save(plan / "brief.json", doc)
        self.assertEqual(flow.rank(self.work, plan), "分镜")

    def test_cannot_claim_rejected_or_demo_result_as_winning_task(self):
        plan, brief, spec, scenes = ready_spec(self.work)
        for number, metric in [(3, "steps"), (3, "blocked"), (3, "errors")]:
            trial = brief["trials"][spec["topic"]]
            trial.update(metric=metric)
            if metric == "blocked":
                trial.update(before=1, gain=1)
            row = {
                "result": "晚班",
                "observed": 3 if metric == "steps" else 0,
                "record": "仍显示前次结果",
                "scene": f"{number:02}.png",
            }
            with self.assertRaisesRegex(ValueError, "拒绝|成功|有效"):
                discovery.verify_result(brief, spec, {"advantage": row}, scenes)

    def test_shorter_initial_state_is_not_the_promised_outcome(self):
        _, brief, spec, scenes = ready_spec(self.work)
        flow_name = spec["benchmarks"][0]["flow"]
        spec["capabilities"]["outcomes"][flow_name].update(
            {"安排班次": "晚班", "更新检票口": "西侧"}
        )
        import capabilities

        capabilities.check(spec, scenes)
        row = dict(scene="01.png", observed=1, result="早班", record="只做第一步")
        with self.assertRaisesRegex(ValueError, "预期|约定"):
            discovery.verify_result(brief, spec, {"advantage": row}, scenes)
        row.update(scene="02.png", observed=2, result="晚班", record="完成改班")
        discovery.verify_result(brief, spec, {"advantage": row}, scenes)
        scenes[1]["checks"][1]["workspace"] = "demo"
        with self.assertRaisesRegex(ValueError, "演示|拒绝"):
            discovery.verify_result(brief, spec, {"advantage": row}, scenes)

    def test_old_match_cannot_be_deleted_from_ranking(self):
        old = self.work / "plans/old"
        batch.save(old / "decision.json", dict(selected="编校"))
        batch.save(self.work / "batch/cases/old/project.json", {})
        plan, doc = case_brief(self.work)
        doc["trials"]["排期"] = doc["trials"]["分镜"] | dict(
            object="人员",
            rule="排班约束",
            output="班表",
            task="调整值班并复核",
            sample="互换夜班",
            evidence="省两次确认",
        )
        batch.save(plan / "brief.json", doc)
        self.assertEqual(flow.rank(self.work, plan), "分镜")
        decision = batch.load(plan / "decision.json")
        decision["ranking"][1]["similar"] = []
        decision["selected"] = "编校"
        decision["profile"] = discovery.profile(doc["trials"]["编校"])
        batch.save(plan / "decision.json", decision)
        with self.assertRaisesRegex(ValueError, "历史|重新 rank"):
            flow.current(plan)

    def test_tampered_history_user_file_cannot_be_mistaken_for_a_catalog(self):
        file = self.work / "foreign.json"
        batch.save(
            file,
            [
                dict(
                    object="表",
                    rule="去重",
                    output="清单",
                    path="not an approved field",
                )
            ],
        )
        with self.assertRaises(ValueError):
            flow.start(self.work, "new", "方向", catalog=file)
        self.assertFalse((self.work / "plans").exists())

    def test_history_rejects_obvious_contact_or_file_references_before_copy(self):
        history = self.work / "history.json"
        for phrase in (
            "someone@example.org",
            "D:/some/file",
            "1234567890",
            "https://example.org",
            "用户\n其他",
        ):
            batch.save(history, [dict(object=phrase, rule="调整班次", output="任务表")])
            with (
                self.subTest(phrase=phrase),
                self.assertRaisesRegex(ValueError, "脱敏"),
            ):
                flow.start(self.work, "new", "方向", catalog=history)
        self.assertFalse((self.work / "plans").exists())

    def test_history_on_new_work_excludes_anonymous_prior_rule_and_result(self):
        history = self.work / "行业历史.json"
        descriptor = dict(object="稿件", rule="异文对照", output="差异清样")
        batch.save(history, [descriptor])
        plan, doc = case_brief(self.work)
        with redirect_stdout(StringIO()):
            flow.start(self.work, "new", "其他方向", catalog=history)
        other = self.work / "plans/new"
        previous = batch.load(other / "brief.json")
        from test_demand import attach_trial

        doc["history"] = previous["history"]
        doc["policy"] = previous["policy"]
        doc["market"] = previous["market"]
        doc["demand_review"] = previous["demand_review"]
        for i, item in enumerate(doc["topics"][:3]):
            attach_trial(item, doc["trials"][item["name"]], str(i))
        batch.save(other / "brief.json", doc)
        self.assertEqual(flow.rank(self.work, other), "分镜")
        self.assertNotIn(str(history), str(batch.load(other / "brief.json")))
