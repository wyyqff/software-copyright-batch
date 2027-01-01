"""Exercise V4 through the public entry points, without manufacturing an application."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_discovery import case_brief
from test_capabilities import valid_case
from test_visual_plan import plan as visual_layout, evidence as visual_evidence

import batch
import discovery
import flow
import research_review


def ready_spec(base):
    plan, brief = case_brief(base)
    flow.rank(base, plan)
    spec = batch.load(plan / "spec.json")
    tasks, scenes = valid_case()
    spec.update(tasks)
    trial = brief["trials"][spec["topic"]]
    spec["benchmarks"][0].update(initial=trial["sample"], action=trial["task"])
    spec.update(
        name="仅为验收测试",
        version="V1.0",
        users="试验员",
        data="三条合成记录",
        layout="双栏",
        architecture="本地储存",
        difference="联动计算",
        design="行内操作",
        license_review="使用合成夹具",
        visual=visual_layout(),
    )
    batch.save(plan / "spec.json", spec)
    return plan, brief, spec, scenes


def call(*argv):
    with (
        patch.object(sys, "argv", ["flow.py", *map(str, argv)]),
        redirect_stdout(StringIO()) as log,
    ):
        code = flow.main()
        return code, log.getvalue()


class ProductFlow(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.work = Path(td.name).resolve()
        self.plan, self.brief, self.spec, self.scenes = ready_spec(self.work)
        self.case = self.work / "batch/cases/alpha"

    def save(self):
        batch.save(self.plan / "spec.json", self.spec)

    def test_spec_downgrade_is_rejected(self):
        self.spec.pop("edition")
        self.save()
        with self.assertRaisesRegex(ValueError, "版本|格式"):
            flow.validate_spec(self.work, self.plan)

    def test_hollow_features_never_reach_development(self):
        self.spec["capabilities"]["outcomes"]["调整发车"]["安排班次"] = "保存成功"
        self.save()
        with self.assertRaisesRegex(ValueError, "业务结果"):
            flow.validate_spec(self.work, self.plan)

    def test_same_layout_is_rejected_before_prepare(self):
        self.spec["visual"]["options"][2]["grid"] = "首列 主区 末列"
        self.save()
        with self.assertRaises(ValueError):
            flow.validate_spec(self.work, self.plan)

    def test_design_derives_list_only_after_valid_decision(self):
        self.spec["features"] = []
        self.save()
        before = batch.digest(self.plan / "spec.json")
        self.assertEqual(call("design", self.work, "--id", "alpha")[0], 0)
        record = batch.load(self.plan / "spec.json")
        self.assertEqual(len(record["features"]), 40)
        self.assertNotEqual(batch.digest(self.plan / "spec.json"), before)
        self.assertEqual(record, self.spec | {"features": record["features"]})
        reviewed = research_review.review(self.work, "alpha")
        self.assertFalse(reviewed["index"]["sources"]["missing"])
        self.assertFalse(reviewed["index"]["flows"]["missing"])
        self.assertNotIn("R09", {r["code"] for r in reviewed["findings"]})

    def test_design_does_not_write_bad_derived_list(self):
        self.spec["features"] = []
        self.spec["visual"]["choice"] = 0
        self.save()
        before = batch.digest(self.plan / "spec.json")
        self.assertNotEqual(call("design", self.work, "--id", "alpha")[0], 0)
        self.assertEqual(batch.digest(self.plan / "spec.json"), before)

    def test_rejected_claim_without_business_assertion(self):
        app = self.work / "fixtures"
        app.mkdir()
        (app / "x.html").write_text("test fixture", encoding="utf8")
        batch.save(
            self.case / "project.json",
            dict(
                name=self.spec["name"],
                version=self.spec["version"],
                root=str(app),
                entry="x.html",
                source=["x.html"],
                runtime=[],
            ),
        )
        batch.save(self.case / "scenes.json", self.scenes)
        self.assertTrue(flow.inputs(self.work, self.plan, self.case)[-1])
        self.scenes[-1]["checks"] = [dict(selector="#status", text="保存成功")]
        batch.save(self.case / "scenes.json", self.scenes)
        with self.assertRaisesRegex(ValueError, "独立结果"):
            flow.inputs(self.work, self.plan, self.case)

    def test_no_fake_validation_when_real_benefit_is_lost(self):
        row = dict(scene="01.png", observed=1, result="早班", record="复走约定动作")
        review, _ = visual_evidence(self.spec["visual"])
        review["advantage"] = row
        with self.assertRaisesRegex(ValueError, "下游业务结果"):
            discovery.verify_result(self.brief, self.spec, review, self.scenes)
        row.update(observed=4, scene="04.png")
        discovery.verify_result(self.brief, self.spec, review, self.scenes)
        row["observed"] = 6
        with self.assertRaisesRegex(ValueError, "立项优势"):
            discovery.verify_result(self.brief, self.spec, review, self.scenes)
        row.update(observed=3, scene="03.png")
        with self.assertRaisesRegex(ValueError, "断言"):
            discovery.verify_result(self.brief, self.spec, review, self.scenes)

    def test_reusing_an_unrelated_result_is_not_a_task_comparison(self):
        row = dict(scene="01.png", observed=3, result="2", record="无关数值")
        with self.assertRaisesRegex(ValueError, "核心"):
            discovery.verify_result(
                self.brief, self.spec, {"advantage": row}, self.scenes
            )

    def test_shortlist_prints_missing_cases_without_editing_brief(self):
        self.brief["trials"] = {}
        batch.save(self.plan / "brief.json", self.brief)
        stamp = batch.digest(self.plan / "brief.json")
        code, out = call("shortlist", self.work, "--id", "alpha")
        self.assertEqual(code, 0)
        self.assertIn("转写", out)
        self.assertNotIn("排期", out)
        self.assertEqual(stamp, batch.digest(self.plan / "brief.json"))
