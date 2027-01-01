"""Same-task comparisons must change the decision, not just decorate the brief."""

import contextlib
from datetime import date
import io
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import batch
import discovery
import flow


def source(kind, url, finding):
    return dict(
        kind=kind,
        url=url,
        finding=finding,
        access="read",
        checked_on=date.today().isoformat(),
    )


def case_brief(base, key="alpha"):
    with contextlib.redirect_stdout(io.StringIO()):
        flow.start(base, key, "虚构的选题评测")
    plan = base / "plans" / key
    doc = batch.load(plan / "brief.json")
    # Frozen pre-V7 fixtures must retain their own three-seat eligibility rules.
    marker = batch.load(plan / "edition.json")
    marker.pop("policy", None)
    marker.pop("market", None)
    marker.pop("demand_review", None)
    batch.save(plan / "edition.json", marker)
    doc.pop("policy", None)
    doc.pop("market", None)
    doc.pop("demand_review", None)
    doc["edition"] = 4
    doc["sources"] = [
        source(
            "official", "https://www.ncac.gov.cn/example", "假数据，登记规定分项核实"
        ),
        source("failure", "https://example.org/issues/1", "导出时漏记末尾项"),
        dict(
            source("github", "https://github.com/acme/mock", "分开记录操作和结果"),
            use="ideas",
        ),
    ]
    doc["topics"] = [
        dict(
            name=name,
            opportunity=problem,
            reason=f"{name}带来的实际收益",
            scores=[20 - i, 18, 14, 14, 10, 8, 8],
            exclude="",
        )
        for i, (name, problem) in enumerate(
            [
                ("转写", "删减片段后字幕时间错位"),
                ("编校", "合并改稿后遗漏异文"),
                ("分镜", "重排镜头后节奏失衡"),
                ("排期", "临时请假后漏排替班人员"),
                ("调音", "合并音轨后峰值超限"),
                ("计量", "更换量具后遗漏校正"),
                ("组卷", "替换题目后总分不符"),
                ("照明", "更换灯具后局部照度不足"),
                ("铸造", "改变材料后收缩预留不足"),
                ("挡拆", "换防后漏人"),
                ("测距", "移动测站后基准丢失"),
                ("养护", "交班后漏做保养"),
                ("建模", "修改尺寸后装配干涉"),
                ("点货", "分箱后重复计数"),
                ("织样", "换纱后花纹错行"),
            ]
        )
    ]
    doc["trials"] = {}
    for i, (name, obj, rule, product) in enumerate(
        [
            ("转写", "剧场字幕", "字幕对时", "校准时间表"),
            ("编校", "稿件版本", "异文对照", "差异清样"),
            ("分镜", "镜头序列", "镜头节奏", "分镜清单"),
        ]
    ):
        ref = source(
            "industry",
            f"https://example.org/guide/{i}",
            f"{doc['topics'][i]['opportunity']}，需逐个复核{obj}",
        )
        doc["sources"].append(ref)
        doc["trials"][name] = dict(
            object=obj,
            rule=rule,
            output=product,
            peer=f"对照方法{i}",
            url=ref["url"],
            need_url=ref["url"],
            switch_if=f"若原工具可在四步内交付{product}则放弃此方案",
            task=f"{name}现有片段并交付{product}",
            sample=f"两条{obj}，一条修订",
            metric="steps",
            before=6,
            after=[6, 3, 4][i],
            gain=2,
            evidence=f"用{obj}重走六次操作，再试合并确认步骤",
            tradeoff=f"暂不支持{name}云端共享",
        )
    batch.save(plan / "brief.json", doc)
    return plan, doc


class Direction(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.base = Path(td.name)
        self.plan, self.doc = case_brief(self.base)

    def pick(self):
        batch.save(self.plan / "brief.json", self.doc)
        return flow.rank(self.base, self.plan)

    def test_control_qualified_leader(self):
        self.doc["trials"]["转写"]["after"] = 2
        self.assertEqual(self.pick(), "转写")
        self.assertEqual(flow.current(self.plan), "转写")

    def test_control_domain_impersonation(self):
        self.doc["sources"][0]["url"] = "https://www.gov.cn.example.org/source"
        with self.assertRaises(ValueError):
            self.pick()

    def test_control_exclude_changes_rank(self):
        self.doc["topics"][0]["exclude"] = "无法取得设备"
        self.doc["trials"]["排期"] = dict(
            self.doc["trials"]["分镜"],
            object="值班表",
            rule="班次冲突",
            output="替班单",
            task="处理请假单",
            sample="临时缺人",
            evidence="重新排班",
        )
        self.assertEqual(self.pick(), "编校")

    def test_control_invalid_scores(self):
        self.doc["topics"][0]["scores"][0] = 21
        with self.assertRaises(ValueError):
            self.pick()

    def test_new_cli_defaults_cover_shortlist_not_legacy(self):
        with contextlib.redirect_stdout(io.StringIO()):
            flow.start(self.base, "second", "方向")
        doc = batch.load(self.base / "plans/second/brief.json")
        self.assertEqual(len(doc["topics"]), 1)
        self.assertEqual(doc["policy"], "utility-1")
        self.assertEqual(doc["market"], "中国大陆")
        self.assertIn("reach", doc["topics"][0]["demand"])
        self.assertIn("demand", doc["topics"][0])
        self.assertEqual(doc["edition"], 4)
        self.assertEqual(doc["method"], "4.1")
        self.assertIn("opportunity", doc["topics"][0])
        self.assertIn("trials", doc)

    def test_new_method_cannot_be_removed_but_old_v4_still_opens(self):
        self.doc.pop("method")
        for item in self.doc["topics"]:
            item.pop("opportunity")
        for trial in self.doc["trials"].values():
            trial.pop("need_url")
            trial.pop("switch_if")
        with self.assertRaisesRegex(ValueError, "方法版本"):
            self.pick()
        batch.save(self.plan / "edition.json", 4)
        self.assertEqual(self.pick(), "编校")
        self.assertEqual(flow.current(self.plan), "编校")

    def test_same_problem_uses_one_slot_even_when_names_differ(self):
        topics = self.doc["topics"]
        topics.append(
            dict(topics[0], name="另行对时", opportunity="删减片段后，字幕时间错位。")
        )
        trial = self.doc["trials"].pop("分镜")
        batch.save(self.plan / "brief.json", self.doc)
        pending = flow.rank(self.base, self.plan, preview=True)
        self.assertEqual(list(pending), ["分镜"])
        self.assertIn("need_url", pending["分镜"])
        self.assertIn("switch_if", pending["分镜"])
        self.doc["trials"]["分镜"] = trial
        self.assertEqual(self.pick(), "编校")
        self.assertEqual(flow.current(self.plan), "编校")
        rows = batch.load(self.plan / "decision.json")["ranking"]
        self.assertIn("转写", rows[1]["hold"])
        topics.pop(-2)
        with self.assertRaisesRegex(ValueError, "独立问题"):
            self.pick()

    def test_same_problem_falls_back_to_a_measured_route_at_its_actual_rank(self):
        topics = self.doc["topics"]
        alt = dict(topics[0], name="按段对时")
        topics.append(alt)
        trial = self.doc["trials"]
        trial["按段对时"] = dict(trial["转写"], after=2, evidence="先按片段重排再核对")
        self.assertEqual(self.pick(), "按段对时")
        self.assertEqual(flow.current(self.plan), "按段对时")
        alt["scores"] = [15, 18, 14, 14, 10, 8, 8]
        self.assertEqual(self.pick(), "编校")
        # An apparently successful lead cannot rely on a weaker known peer.
        trial["转写"]["after"] = 3
        trial["按段对时"].update(before=3, after=2)
        self.assertEqual(self.pick(), "编校")
        rows = batch.load(self.plan / "decision.json")["ranking"]
        self.assertIn("更低的基线", rows[0]["hold"])

    def test_another_goal_does_not_invalidate_a_better_peer_measurement(self):
        topics = self.doc["topics"]
        topics.append(dict(topics[0], name="另一种定位"))
        trial = self.doc["trials"]
        trial["转写"].update(metric="errors", before=3, after=1, gain=2)
        trial["另一种定位"] = dict(
            trial["转写"], before=0, after=0, gain=1, evidence="现有校时已无误差"
        )
        self.assertEqual(self.pick(), "编校")
        self.assertEqual(flow.current(self.plan), "编校")
        item = flow.rank(self.base, self.plan, preview=True, explain=True)[
            "candidates"
        ][0]
        self.assertEqual(item["best_before"], 0)
        self.assertFalse(item["attainable"])
        self.assertTrue(item["recompare"])

    def test_explanation_distinguishes_one_peer_from_an_accidental_mix_of_two(self):
        self.doc["history"] = [
            dict(object="稿件版本", rule="展品估价", output="脱敏清册"),
            dict(object="货单", rule="件数计算", output="差异清样"),
        ]
        batch.save(self.plan / "brief.json", self.doc)
        review = flow.rank(self.base, self.plan, preview=True, explain=True)
        info = review["candidates"][1]
        self.assertEqual((review["recommended"], info["target"]), ("编校", 4))
        self.assertEqual(info["shared_with_history"], ["object"])
        self.assertNotIn("脱敏清册", str(review))
        self.doc["history"][0]["rule"] = "异文对照"
        batch.save(self.plan / "brief.json", self.doc)
        review = flow.rank(self.base, self.plan, preview=True, explain=True)
        self.assertEqual(review["recommended"], "分镜")
        self.assertEqual(
            review["candidates"][1]["shared_with_history"], ["object", "rule"]
        )

    def test_excluded_route_can_keep_an_incomplete_note(self):
        import research_review

        self.doc["topics"][3]["exclude"] = "未能取得原始排班表"
        self.doc["trials"]["排期"] = {"evidence": "验证条件暂时不具备"}
        self.assertEqual(self.pick(), "编校")
        decision = batch.load(self.plan / "decision.json")
        spec = batch.load(self.plan / "spec.json")
        spec["benchmarks"] = []
        notes = research_review.template(self.doc, spec, decision)
        self.assertEqual(set(notes["shortlist"]), {"编校", "分镜"})

    def test_explanation_reports_margin_and_uncertain_advantage_before_design(self):
        from test_product_flow import call
        import json

        def explain():
            batch.save(self.plan / "brief.json", self.doc)
            code, output = call("shortlist", self.base, "--id", "alpha", "--explain")
            self.assertEqual(code, 0, output)
            self.assertNotIn("两条稿件版本", output)
            self.assertFalse((self.plan / "decision.json").exists())
            self.assertFalse((self.plan / "spec.json").exists())
            return json.loads(output)

        item = self.doc["trials"].pop("分镜")
        pending = explain()
        self.assertEqual(pending["pending"], ["分镜"])
        self.assertIsNone(pending["recommended"])
        self.doc["trials"]["分镜"] = item
        completed = explain()
        self.assertEqual(completed["next"], "rank")
        self.assertEqual(completed["recommended"], "编校")
        self.assertEqual(
            completed["sensitive"], [dict(factor="需求", challenger="分镜")]
        )
        self.assertEqual([r["margin"] for r in completed["candidates"][:3]], [-2, 1, 0])

    def test_rephrased_losses_are_one_review_hint_without_forcing_a_merge(self):
        topics = self.doc["topics"]
        topics[1]["opportunity"] = "合并改稿后遗漏异文引起漏印"
        topics[2]["opportunity"] = "合并改稿后漏异文引起漏印"
        batch.save(self.plan / "brief.json", self.doc)
        report = flow.rank(self.base, self.plan, preview=True, explain=True)
        self.assertEqual(report["similar_problems"], [["编校", "分镜"]])
        self.assertNotIn("漏印", str(report))
        self.assertEqual(report["recommended"], "编校")
        self.assertEqual(self.pick(), "编校")

    def test_problem_keys_preserve_industry_units_and_numeric_thresholds(self):
        for other in ("压力为10MPa", "压力为1.0mPa", "压力为-1.0MPa"):
            self.assertNotEqual(
                discovery.problem_key("压力为1.0MPa"), discovery.problem_key(other)
            )

    def test_zero_difference_or_depth_cannot_be_offset_by_other_scores(self):
        for axis in (1, 3):
            with self.subTest(axis=axis):
                for item in self.doc["topics"]:
                    item["scores"] = [5, 1, 1, 1, 1, 1, 1]
                top = self.doc["topics"][0]
                top["scores"] = [20, 20, 15, 15, 10, 10, 10]
                top["scores"][axis] = 0
                batch.save(self.plan / "brief.json", self.doc)
                pending = flow.rank(self.base, self.plan, preview=True)
                self.assertEqual(list(pending), ["排期"])

    def test_real_advantage_beats_unhelpful_high_scorer(self):
        self.assertEqual(self.pick(), "编校")
        self.assertEqual(flow.current(self.plan), "编校")
        self.assertTrue(batch.load(self.plan / "decision.json")["ranking"][0]["hold"])

    def test_underexplored_shortlist_and_too_few_topics(self):
        self.doc["trials"].pop("分镜")
        with self.assertRaisesRegex(ValueError, "分镜|三项"):
            self.pick()
        self.doc["topics"].pop()
        with self.assertRaisesRegex(ValueError, "15|十五"):
            self.pick()

    def test_no_unverified_fallback(self):
        for row in self.doc["trials"].values():
            row.update(after=5)
        with self.assertRaisesRegex(ValueError, "换题|优势|对照"):
            self.pick()

    def test_unread_claim_and_copied_trial_are_not_evidence(self):
        self.doc["sources"][-2]["access"] = "snippet"
        with self.assertRaisesRegex(ValueError, "原文|全文"):
            self.pick()
        self.doc["sources"][-2]["access"] = "read"
        self.doc["trials"]["编校"] = self.doc["trials"]["分镜"].copy()
        with self.assertRaisesRegex(ValueError, "重复|雷同|同一"):
            self.pick()

    def test_cannot_turn_boolean_into_numeric_improvement(self):
        self.doc["trials"]["编校"]["after"] = False
        with self.assertRaisesRegex(ValueError, "整数"):
            self.pick()

    def test_prior_core_work_disqualifies_renamed_product(self):
        self.doc["history"] = [
            {"object": "其他稿件", "rule": "异文对照", "output": "差异清样"}
        ]
        self.assertEqual(self.pick(), "分镜")
        self.assertEqual(flow.current(self.plan), "分镜")

    def test_another_solution_to_the_selected_problem_does_not_use_a_new_slot(self):
        self.assertEqual(self.pick(), "编校")
        plan, other = case_brief(self.base, "second")
        other["topics"][1].update(name="文档巡检", opportunity="合并改稿后，遗漏异文。")
        other["trials"].pop("编校")
        batch.save(plan / "brief.json", other)
        pending = flow.rank(self.base, plan, preview=True, explain=True)
        self.assertEqual(pending["pending"], ["排期"])
        self.assertIn("本批", pending["candidates"][1]["reason"])
        self.assertFalse((plan / "decision.json").exists())
        self.assertEqual(flow.current(self.plan), "编校")

    def test_metric_specific_bounds(self):
        self.doc["trials"]["编校"].update(metric="blocked", before=1, after=0, gain=1)
        self.assertEqual(self.pick(), "编校")
        self.doc["trials"]["编校"]["before"] = 7
        with self.assertRaisesRegex(ValueError, "阻碍|0 或 1"):
            self.pick()

    def test_edited_selection_cannot_bypass_value_check(self):
        self.pick()
        path = self.plan / "decision.json"
        decision = batch.load(path)
        decision["selected"] = "转写"
        decision["ranking"][0]["hold"] = ""
        batch.save(path, decision)
        with self.assertRaisesRegex(ValueError, "重新 rank|取舍"):
            flow.current(self.plan)

    def test_third_party_reuse_requires_specific_license(self):
        self.doc["sources"][2]["use"] = "reuse"
        with self.assertRaisesRegex(ValueError, "许可|复用"):
            self.pick()
