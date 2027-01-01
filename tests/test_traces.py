"""The reviewer must see which result, picture and source justify a feature."""

from pathlib import Path
import tempfile
import unittest

from test_product_flow import ready_spec
import batch
import dashboard
import research_review


class Traceability(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.base = Path(td.name).resolve()
        self.plan, _, self.spec, self.scenes = ready_spec(self.base)
        self.case = self.base / "batch/cases/alpha"
        self.chapters = [
            dict(title=f"章节 <{n}>", image=s["file"], evidence=f"unit {n}.js")
            for n, s in enumerate(self.scenes)
        ]
        files = {
            self.case / "project.json": dict(
                name="夹具", version="V1", manual=dict(chapters=self.chapters)
            ),
            self.case / "scenes.json": self.scenes,
            self.case / "probe.json": dict(replay=[dict(checks=2)]),
            self.plan / "release-draft.json": dict(
                file="a.zip",
                zip_sha256="c",
                stamp="f",
                unpacked=[],
                audit=dict(chapters=9),
            ),
            self.case / "review.json": dict(
                advantage=dict(observed=4, result="早班", scene="04.png")
            ),
        }
        for target, data in files.items():
            batch.save(target, data)

    def test_matrix_uses_actual_matching_sample_not_a_blocked_value(self):
        item = dashboard.describe(
            self.plan, self.case, "draft", "verified", "可用", "草稿包"
        )
        matrix = item["coverage"]
        self.assertEqual(len(matrix), 40)
        first = next(r for r in matrix if r["name"] == "安排班次")
        self.assertEqual(first["source"], "unit 3.js")
        self.assertEqual(first["chapter"], 4)
        self.assertEqual(first["flow"], "调整发车")
        self.assertNotIn("value", first)
        self.assertEqual(item["comparison"]["observed"], 4)
        self.assertEqual(item["comparison"]["before"], 6)
        self.assertEqual(item["comparison"]["gain"], 2)
        self.assertIn("04.png", item["comparison"]["image"])
        html = dashboard.article(item, "draft")
        for label in (
            "同题对照",
            "步骤",
            "验收依据",
            "unit 3.js",
            "安排班次",
            "1024-04.png",
        ):
            self.assertIn(label, html)
        self.assertNotIn("晚班", html)
        self.assertNotIn("<0>", html)
        self.assertEqual(html.count("安排班次"), 1)
        self.assertNotIn("独立交付", html)

    def test_unverified_never_exposes_a_coverage_claim(self):
        item = dashboard.describe(
            self.plan, self.case, "draft", "blocked", "未复核", "草稿包"
        )
        self.assertNotIn("coverage", item)
        self.assertNotIn("同题对照", dashboard.article(item, "draft"))

    def test_entry_point_and_display_units_are_not_reliable_feature_boundaries(self):
        names = [
            "导出原稿",
            "右键菜单导出原稿",
            "导出原稿（快捷键）",
            "工时（分钟）",
            "工时（小时）",
            "导出校样",
            "输出（PDF）",
            "输出（CSV）",
        ]
        self.assertEqual(research_review.repeated_paths(names), [names[:3], names[3:5]])

    def test_named_metrics_are_identified_as_possible_inflation(self):
        result = research_review.review(self.base, "alpha")
        flags = [r for r in result["findings"] if r["code"] == "R21"]
        self.assertEqual(len(flags), 1)
        self.assertIn("34", flags[0]["where"])
        self.assertEqual(
            research_review.numbered(["发票抬头", "校验双号", "项目1", "项目2"]), {}
        )
        self.assertEqual(
            len(research_review.numbered(["类别１", "类别2", "类别3", "类别4"])), 1
        )
