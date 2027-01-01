"""Group advice by finding, freeze the checked version, never auto-complete it."""

import tempfile
import unittest
from pathlib import Path

import test_quality
import batch
import diagnostics
import product_review


class ActionableAudit(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        base = Path(td.name).resolve()
        self.plan, _, self.spec, self.scenes = test_quality.ready_spec(base)
        self.case = test_quality.mini_case(base, "alpha")
        batch.save(self.case / "probe.json", dict(stamp="f"))
        batch.save(self.case / "scenes.json", self.scenes)
        self.record = dict(
            complete=True,
            stamp=diagnostics.fingerprint(self.plan, self.case, "f"),
            notes={
                "选题": ["R08　图标许可待查"],
                "界面": ["窄窗遮挡", "窄窗遮挡"],
                "手册": [],
            },
        )
        self.file = self.plan / diagnostics.FILE
        batch.save(self.file, self.record)

    def preview(self):
        return product_review.actions(self.plan, self.case, "f")

    def resolve(self):
        out = self.preview()
        for item in out["resolutions"]:
            item["resolution"] = (
                "原图标已移除，窄窗改用文字"
                if item["group"] == "选题"
                else "窄窗复测可见"
            )
            if "reuse" in item:
                item["reuse"] = "removed"
        return out

    def test_preview_links_back_to_one_decision_per_finding(self):
        out = self.preview()
        self.assertEqual(len(out["resolutions"]), 2)
        self.assertTrue(all(item["resolution"] == "" for item in out["resolutions"]))
        with self.assertRaises(ValueError):
            product_review.check_actions(self.plan, self.case, "f", out)
        product_review.check_actions(self.plan, self.case, "f", self.resolve())

    def test_licence_or_skipped_finding_needs_resolution(self):
        out = self.resolve()
        out["resolutions"][0]["reuse"] = ""
        with self.assertRaisesRegex(ValueError, "许可"):
            product_review.check_actions(self.plan, self.case, "f", out)
        out = self.resolve()
        out["resolutions"].pop()
        with self.assertRaisesRegex(ValueError, "建议"):
            product_review.check_actions(self.plan, self.case, "f", out)

    def test_no_diagnostics_or_incomplete_run_cannot_imply_no_issues(self):
        self.file.unlink()
        with self.assertRaisesRegex(ValueError, "diagnose"):
            self.preview()
        batch.save(self.file, dict(self.record, complete=False))
        with self.assertRaisesRegex(ValueError, "diagnose"):
            self.preview()

    def test_new_sibling_only_expires_new_advice(self):
        out = self.resolve()
        batch.save(self.plan.parent / "second" / "spec.json", {"name": "下一项"})
        with self.assertRaisesRegex(ValueError, "diagnose"):
            self.preview()
        product_review.check_actions(self.plan, self.case, "f", out)
        batch.save(self.case / "project.json", {})
        with self.assertRaisesRegex(ValueError, "diagnose"):
            product_review.check_actions(self.plan, self.case, "f", out)

    def test_removing_reported_issue_does_not_count_as_repair(self):
        out = self.resolve()
        self.record["notes"]["界面"] = []
        batch.save(self.file, self.record)
        with self.assertRaisesRegex(ValueError, "诊断|复核"):
            product_review.check_actions(self.plan, self.case, "f", out)
