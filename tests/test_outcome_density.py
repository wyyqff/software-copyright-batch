"""Product review should flag a weak demonstration, never disqualify a valid value."""

from pathlib import Path
import tempfile
import unittest

from test_product_flow import ready_spec
import batch
import capabilities
import research_review


def example(values, *, file="sample.png", actions=1, flow="核对差异"):
    names = ["识别缺件", "核对发货", "核对实收", "发现错发", "处理破损", "检查补发"]
    checks = [
        dict(feature=name, selector=f"#field{i}", text=value)
        for i, (name, value) in enumerate(zip(names, values))
    ]
    return dict(
        file=file,
        flow=flow,
        features=[q["feature"] for q in checks],
        checks=checks,
        steps=[dict(action="click", selector=f"#trigger{i}") for i in range(actions)],
    )


class DensityReview(unittest.TestCase):
    def warnings(self, *scenes):
        flags = []
        research_review.outcome_density(scenes, lambda *args: flags.append(args))
        return flags

    def test_unnumbered_equal_columns_need_one_review_per_flow_without_raw_values(self):
        row = example(["虚构内容"] * 4 + ["左", "右"])
        row["steps"] += [
            dict(action="wait", selector="#summary"),
            dict(action="key", value="Tab"),
            dict(action="reload"),
        ]
        row["checks"][1]["value"] = row["checks"][1].pop("text")
        again = example(["虚构内容"] * 4, file="again.png")
        flags = self.warnings(row, again)
        self.assertEqual(len(flags), 1)
        code, where, advice = flags[0]
        self.assertEqual(code, "R22")
        self.assertIn("核对差异", where)
        self.assertIn("4", where)
        self.assertIn("sample.png", where)
        self.assertNotIn("虚构内容", str(flags))
        self.assertIn("样本", advice)

    def test_valid_pairs_distinct_actions_and_minority_groups_are_quiet(self):
        for scene in (
            example(["2", "2"]),
            example(["2"] * 4, actions=4),
            example(["2", "2", "2", "3", "4", "5"]),
            example(["+2", "-2", "2", "2.0", "２", "2%"]),
        ):
            with self.subTest(scene=scene):
                self.assertEqual(self.warnings(scene), [])

    def test_a_different_result_elsewhere_can_demonstrate_the_individual_rules(self):
        same = example(["0", "0", "0", "0"])
        changed = example(["1", "3", "4", "0"], file="change.png")
        self.assertEqual(self.warnings(same, changed), [])
        changed["flow"] = "无关流程"
        self.assertEqual(len(self.warnings(same, changed)), 1)

    def test_only_declared_results_can_trigger_an_advisory(self):
        small = example(["0", "0"])
        small["checks"] += [dict(selector=f"#more{i}", text="0") for i in range(8)]
        small["checks"] += [small["checks"][0]] * 3
        visual = dict(example(["0"] * 6), visual_only=True, features=[])
        self.assertEqual(self.warnings(small, visual), [])
        self.assertEqual(self.warnings(dict(flow="计划中", features=["示例"])), [])

    def test_v4_report_uses_each_scene_once_and_keeps_real_equal_observations(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work).resolve()
            _, _, spec, scenes = ready_spec(root)
            self.assertNotIn(
                "R22", str(research_review.review(root, "alpha")["findings"])
            )
            source = root / "batch/cases/alpha/scenes.json"
            batch.save(source, scenes)
            before = batch.digest(source)
            capabilities.check(spec, scenes)
            report = research_review.review(root, "alpha")
            flags = [row["where"] for row in report["findings"] if row["code"] == "R22"]
            self.assertEqual(len(flags), 3)
            self.assertEqual(len(set(flags)), 3)
            self.assertEqual(batch.digest(source), before)

    def test_v41_spots_copied_workflow_and_unrelated_ui_without_exposing_samples(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work).resolve()
            plan, brief, spec, _ = ready_spec(root)
            jobs = spec["capabilities"]["outcomes"]["调整发车"]
            jobs["更新检票口"] = "已保存！"
            jobs["安排班次"] = "安排班次成功。"
            spec["visual"]["specimen"]["task"] = "复核装配图的配合公差"
            panels = spec["visual"]["specimen"]["panels"]
            for key in panels:
                panels[key] = [["图纸编号"], ["内部样本不可出现在报告中"]]
            notes = []
            trial = brief["trials"][spec["topic"]]
            research_review.outcome_review(
                spec, trial, lambda *args: notes.append(args)
            )
            self.assertEqual([n[0] for n in notes], ["R25", "R26", "R26"])
            self.assertNotIn("内部样本", str(notes))
            self.assertIn("安排班次", notes[0][1])
            jobs["安排班次"] = "安排班次成功，晚班 19:30"
            jobs["更新检票口"] = "西侧"
            trial["object"] = "发车班次"
            spec["visual"]["specimen"]["task"] = "确认发车班次"
            notes.clear()
            research_review.outcome_review(
                spec, trial, lambda *args: notes.append(args)
            )
            self.assertEqual(notes, [])

    def test_legacy_research_does_not_gain_a_new_review_item(self):
        from test_research_review import ResearchChecks

        old = ResearchChecks()
        old.setUp()
        self.addCleanup(old.doCleanups)
        batch.save(old.base / "batch/cases/a/scenes.json", [example(["0"] * 6)])
        self.assertNotIn("R22", old.codes())
