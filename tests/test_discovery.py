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
            reason=f"{name}带来的实际收益",
            scores=[20 - i, 18, 14, 14, 10, 8, 8],
            exclude="",
        )
        for i, name in enumerate(
            [
                "转写",
                "编校",
                "分镜",
                "排期",
                "调音",
                "计量",
                "组卷",
                "照明",
                "铸造",
                "挡拆",
                "测距",
                "养护",
                "建模",
                "点货",
                "织样",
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
            "industry", f"https://example.org/guide/{i}", f"{name}流程需逐个处理"
        )
        doc["sources"].append(ref)
        doc["trials"][name] = dict(
            object=obj,
            rule=rule,
            output=product,
            peer=f"对照方法{i}",
            url=ref["url"],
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
        self.assertGreaterEqual(len(doc["topics"]), 15)
        self.assertEqual(doc["edition"], 4)
        self.assertIn("trials", doc)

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
