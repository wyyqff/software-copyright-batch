"""Synthetic plans only. Compare planned coverage with later replay declarations."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import batch
import research_review as rr


class ResearchAlignment(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = self.root / "plans/a"
        self.case = self.root / "batch/cases/a"
        self.groups = {
            "开单": ["单价换算", "批量登记", "装箱汇总"],
            "复核": ["负数拦截", "超额提示", "异常撤销"],
            "交接": ["导出清单", "恢复备份"],
        }
        self.spec = {
            "topic": "分箱",
            "data": "箱数和单价",
            "features": [f for group in self.groups.values() for f in group],
            "benchmarks": [
                {
                    "flow": name,
                    "initial": "当前单据",
                    "action": name,
                    "expected": result,
                    "failure": "不得覆盖原始记录",
                }
                for name, result in zip(
                    self.groups, ["12 件", "拒收负数", "已恢复 3 箱"]
                )
            ],
        }
        sources = [
            ("official", "https://www.ncac.gov.cn/a", "rule"),
            ("industry", "https://example.org/b", "need"),
            ("failure", "https://example.org/c", "incident"),
            ("github", "https://github.com/example/demo", "reference"),
        ]
        brief = {
            "sources": [{"kind": k, "url": u, "finding": p} for k, u, p in sources],
            "topics": [{"name": "分箱", "scores": [10] * 7, "reason": "复算件数"}],
        }
        batch.save(self.plan / "brief.json", brief)
        decision = {
            "brief": batch.digest(self.plan / "brief.json"),
            "selected": "分箱",
            "ranking": [{"name": "分箱", "points": 70, "similar": []}],
        }
        batch.save(self.plan / "decision.json", decision)
        batch.save(self.plan / "spec.json", self.spec)
        self.notes = rr.template(brief, self.spec, decision)
        for kind, url, purpose in sources:
            item = self.notes["sources"][url]
            item.update(
                access="read", checked_on=date.today().isoformat(), purpose=purpose
            )
            if kind == "github":
                self.repo = item
                item["use"] = "ideas"
        self.notes["shortlist"]["分箱"].update(
            evidence=[sources[1][1]], trial="按单复算", switch_if="无法拆箱"
        )
        for name, group in self.groups.items():
            self.notes["flows"][name]["features"] = group
        self.notes["flows"]["复核"]["failure_ref"] = sources[2][1]

    def findings(self, scenes=None):
        batch.save(self.plan / rr.NOTES, self.notes)
        if scenes is not None:
            batch.save(self.case / "scenes.json", scenes)
        return rr.review(self.root, "a")["findings"]

    def test_before_development_and_many_images_per_flow(self):
        self.assertEqual(self.findings(), [])
        self.assertFalse(self.case.exists())
        self.assertEqual(
            self.findings(
                [
                    {"flow": "交接", "features": ["恢复备份", "装箱汇总"]},
                    {"flow": "开单", "features": self.groups["开单"]},
                    {"flow": "复核", "features": self.groups["复核"]},
                    {"flow": "交接", "features": ["导出清单"]},
                ]
            ),
            [],
        )

    def test_rotating_every_feature_preserves_totals_but_loses_all_flows(self):
        scenes = [
            {"flow": "开单", "features": self.groups["复核"]},
            {"flow": "复核", "features": self.groups["交接"]},
            {"flow": "交接", "features": self.groups["开单"]},
        ]
        findings = self.findings(scenes)
        self.assertEqual({item["where"] for item in findings}, set(self.groups))
        for item in findings:
            self.assertEqual(item["code"], "R17")
            for feature in self.groups[item["where"]]:
                self.assertIn(feature, item["advice"])
        # A review finding is visible to the caller, not a failed CLI invocation.
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            result = rr.main([str(self.root), "--id", "a", "--json"])
        self.assertEqual(result, 0)
        self.assertEqual(json.loads(stream.getvalue())["findings"], findings)

    def test_missing_one_planned_feature_despite_coverage_elsewhere(self):
        scenes = [
            {"flow": name, "features": list(fs)} for name, fs in self.groups.items()
        ]
        scenes[2]["features"].append(scenes[0]["features"].pop())
        findings = self.findings(scenes)
        self.assertEqual(len(findings), 1)
        finding = findings[0]
        self.assertEqual((finding["code"], finding["where"]), ("R17", "开单"))
        self.assertIn("装箱汇总", finding["advice"])
        self.assertNotIn("单价换算", finding["advice"])

    def test_unreadable_mapping_is_not_treated_as_predevelopment(self):
        with self.assertRaisesRegex(ValueError, "场景"):
            self.findings([{"flow": "开单", "features": "单价换算"}])

    def test_linked_scene_parent_rejected_before_file_access(self):
        self.case.mkdir(parents=True)
        with (
            patch.object(rr, "link", side_effect=lambda path: path == self.case.parent),
            self.assertRaisesRegex(ValueError, "链接"),
        ):
            self.findings()

    def test_overlap_after_prepare_with_different_data_and_examples(self):
        batch.save(self.case / "project.json", {"name": "分箱软件"})
        old = {
            "data": "其他数据",
            "benchmarks": [],
            "features": self.spec["features"] + ["归档", "标记"],
        }
        batch.save(self.plan.parent / "b/spec.json", old)
        findings = self.findings()
        self.assertEqual(len(findings), 1)
        finding = findings[0]
        self.assertEqual((finding["code"], finding["where"]), ("R15", "b"))
        self.assertIn("8/10", finding["advice"])
        old["features"].append("复印")
        batch.save(self.plan.parent / "b/spec.json", old)
        self.assertEqual(self.findings(), [])

    def test_license_uncertainty_is_local_to_reuse(self):
        self.repo.update(use="reuse", revision="b" * 40)
        for license_text, obligations in [
            ("未授权", "保留声明"),
            ("MIT", "尚未核实"),
            ("许可证待确认", "按协议保留说明"),
            ("NOASSERTION", "保留说明"),
            ("UNLICENSED", "待核实履约办法"),
            ("MIT（待核验）", "复制许可文本"),
        ]:
            with self.subTest(license_text=license_text, obligations=obligations):
                self.repo.update(license=license_text, obligations=obligations)
                self.assertEqual([x["code"] for x in self.findings()], ["R08"])
        self.repo.update(license="MIT", obligations="保留版权声明，排除未授权图片")
        self.assertEqual(self.findings(), [])
        self.repo.update(use="ideas", license="未授权", obligations="待确认")
        self.assertEqual(self.findings(), [])

    def test_missing_revision_and_unverified_permission_are_independent(self):
        self.repo.update(
            use="reuse", revision=None, license="未授权", obligations="未核实"
        )
        self.assertEqual([x["code"] for x in self.findings()], ["R07", "R08"])
