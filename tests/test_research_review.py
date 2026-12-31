"""Fixtures describe fake local plans only. No requests, product runs or edits to real projects."""

import contextlib
from datetime import date, timedelta
import io
import json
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
import research_review as rr


class ResearchChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="选题 复核 ")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.plan = self.base / "plans" / "a"
        self.plan.mkdir(parents=True)
        self.rule = "https://www.ncac.gov.cn/x/y"
        self.repo = "https://github.com/example/sample"
        self.need = "https://example.org/tasks/4"
        self.bug = "https://example.org/issues/6"
        self.sources = [
            dict(url=self.rule, kind="official", finding="主管机构要求"),
            dict(url=self.repo, kind="github", finding="比较实现方式"),
            dict(url=self.need, kind="industry", finding="用户手工核算"),
            dict(url=self.bug, kind="failure", finding="负值误收"),
        ]
        self.topics = [
            dict(
                name="核算软件",
                reason="可重算金额",
                scores=[20, 20, 15, 15, 10, 10, 10],
            ),
            dict(
                name="分析工具", reason="依赖原数据", scores=[12, 12, 10, 10, 7, 7, 7]
            ),
        ]
        self.brief = dict(topics=self.topics, sources=self.sources)
        self.decision = dict(
            selected="核算软件",
            ranking=[
                dict(name=t["name"], points=sum(t["scores"]), similar=[], exclude="")
                for t in self.topics
            ],
        )
        self.example = dict(
            flow="验算",
            initial="已有 3 件",
            action="每件收 4 元",
            expected="总额 12 元",
            failure="负数不能入账",
        )
        self.spec = dict(
            data="件数与金额",
            topic="核算软件",
            features=["核算", "导出"],
            benchmarks=[self.example],
        )
        self.notes = rr.template(self.brief, self.spec, self.decision)
        for source, purpose in zip(
            self.notes["sources"].values(), ["rule", "reference", "need", "incident"]
        ):
            source.update(
                access="read", checked_on=date.today().isoformat(), purpose=purpose
            )
        self.repo_info = self.notes["sources"][self.repo]
        self.repo_info.update(use="ideas")
        for item in self.notes["shortlist"].values():
            item.update(
                evidence=[self.need],
                trial="用两份账单交叉试算",
                switch_if="无可用计价表时切换",
            )
        self.notes["flows"]["验算"].update(
            features=["核算", "导出"], failure_ref=self.bug
        )

    def save(self, include_notes=True):
        batch.save(self.plan / "brief.json", self.brief)
        self.decision["brief"] = batch.digest(self.plan / "brief.json")
        batch.save(self.plan / "decision.json", self.decision)
        batch.save(self.plan / "spec.json", self.spec)
        if include_notes:
            batch.save(self.plan / rr.NOTES, self.notes)

    def codes(self):
        self.save()
        return {msg["code"] for msg in rr.review(self.base, "a")["findings"]}

    def test_clean_and_readonly(self):
        self.assertEqual(self.codes(), set())
        before = {p: p.read_bytes() for p in self.plan.iterdir()}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(
                rr.main([str(self.base), "--id", "a", "--init", "--json"]), 0
            )
        self.assertFalse(json.loads(out.getvalue())["notes_created"])
        self.assertEqual(before, {p: p.read_bytes() for p in self.plan.iterdir()})

    def test_empty_index_is_never_evidence(self):
        self.save(False)
        before = {p: p.read_bytes() for p in self.plan.iterdir()}
        data = rr.review(self.base, "a")
        self.assertFalse((self.plan / rr.NOTES).exists())
        self.assertEqual(data["index"]["sources"]["missing"], 4)
        self.assertTrue(rr.review(self.base, "a", True)["notes_created"])
        notes = batch.load(self.plan / rr.NOTES)
        self.assertEqual(notes["sources"][self.rule]["access"], "")
        self.assertEqual(notes["shortlist"]["核算软件"]["evidence"], [])
        self.assertTrue(all(p.read_bytes() == b for p, b in before.items()))

    def test_old_plan(self):
        for item in self.decision["ranking"]:
            del item["exclude"]
        del self.spec["benchmarks"]
        self.assertIn("R16", self.codes())

    def test_unreadable_history_is_counted(self):
        other = self.plan.parent / "other"
        other.mkdir()
        (other / "spec.json").write_text("{", encoding="utf8")
        self.assertEqual(self.codes(), set())
        self.assertEqual(rr.review(self.base, "a")["skipped_history"], 1)

    def test_reject_stale_decision_and_bad_id(self):
        self.save()
        batch.save(self.plan / "brief.json", {})
        with self.assertRaisesRegex(ValueError, "rank"):
            rr.review(self.base, "a", True)
        with self.assertRaises(ValueError):
            rr.review(self.base, "../a", True)

    def test_r01_not_original(self):
        for url in [
            "https://github.com/topics/python",
            "https://example.org:70000/p",
            "https://example.org/search?q=a",
            "https://example.org/",
            "https://127.0.0.1/p",
            "https://user@example.org/p",
        ]:
            self.sources[1]["url"] = url
            self.assertIn("R01", self.codes())

    def test_r02_duplicate_page(self):
        self.sources.append(
            dict(
                url=self.need + "?utm_source=test#title",
                kind="industry",
                finding="另一角度",
            )
        )
        self.assertIn("R02", self.codes())
        self.sources[-1]["url"] = self.need + "?page=2"
        self.assertNotIn("R02", self.codes())

    def test_r03_unread(self):
        self.notes["sources"][self.need]["access"] = "snippet"
        self.assertTrue({"R03", "R09"} <= self.codes())

    def test_r04_checked_date(self):
        for delta in (-8, 1):
            self.notes["sources"][self.need]["checked_on"] = (
                date.today() + timedelta(days=delta)
            ).isoformat()
            self.assertTrue({"R04", "R09"} <= self.codes())

    def test_r05_repeated_finding(self):
        self.sources[2]["finding"] = " 负值误收。"
        self.assertIn("R05", self.codes())

    def test_r06_not_authority(self):
        self.repo_info.update(purpose="rule")
        self.assertIn("R06", self.codes())
        self.repo_info.update(purpose="reference")
        self.notes["sources"][self.rule]["access"] = "login"
        self.assertIn("R06", self.codes())

    def test_r07_moving_branch(self):
        self.repo_info.update(use="reuse", revision="main")
        self.assertIn("R07", self.codes())
        self.repo_info.update(revision="a" * 40)
        self.assertNotIn("R07", self.codes())

    def test_r08_distribution(self):
        self.repo_info.update(
            use="reuse", revision="b" * 40, license="MIT", obligations="待查"
        )
        self.assertEqual(self.codes(), {"R08"})
        self.repo_info.update(obligations="附上原许可与版权说明")
        self.assertEqual(self.codes(), set())

    def test_r09_popularity_only(self):
        self.notes["shortlist"]["分析工具"]["evidence"] = [self.repo]
        self.assertEqual(self.codes(), {"R09"})

    def test_r10_one_dimension(self):
        self.topics[1]["scores"] = [20, 20, 15, 15, 10, 10, 9]
        self.decision["ranking"][1]["points"] = 99
        self.assertIn("R10", self.codes())
        self.decision["ranking"][1]["exclude"] = "无法实测"
        self.assertNotIn("R10", self.codes())

    def test_r11_counting_twice(self):
        self.spec["features"] += ["报表Ａ", "报表 a"]
        self.assertIn("R11", self.codes())

    def test_r12_topic_aliases(self):
        self.topics.append(dict(self.topics[1], name="核算系统"))
        self.assertIn("R12", self.codes())

    def test_r13_rationale(self):
        self.topics[1]["reason"] = self.topics[0]["reason"]
        self.assertEqual(self.codes(), {"R13"})

    def test_r14_no_switch(self):
        self.notes["shortlist"]["核算软件"]["switch_if"] = "待定"
        self.assertEqual(self.codes(), {"R14"})

    def test_r15_business_reuse(self):
        other = dict(
            self.spec, topic="全新标题", features=["全新名称"], data="别的字段"
        )
        batch.save(self.plan.parent / "prior/spec.json", other)
        self.assertEqual(self.codes(), {"R15"})

    def test_r16_no_output(self):
        for expected in ("运行正常", self.example["action"]):
            self.example["expected"] = expected
            self.assertIn("R16", self.codes())

    def test_r17_coverage(self):
        self.notes["flows"]["验算"]["features"] = ["核算", "入库"]
        self.assertEqual(self.codes(), {"R17"})
        msg = rr.review(self.base, "a")["findings"][0]["advice"]
        self.assertIn("导出", msg)
        self.assertIn("入库", msg)

    def test_r18_no_counterexample(self):
        self.example["failure"] = self.example["expected"]
        self.assertEqual(self.codes(), {"R18"})

    def test_r19_duplicate_action(self):
        self.spec["benchmarks"].append(dict(self.example, flow="改名"))
        self.assertIn("R19", self.codes())

    def test_r20_incident_trace(self):
        self.notes["flows"]["验算"]["failure_ref"] = self.need
        self.assertEqual(self.codes(), {"R20"})

    def test_numeric_examples_do_not_collapse(self):
        self.example["initial"] = "1.2 元"
        self.example["expected"] = "12 元"
        self.example["failure"] = "-12 元"
        self.spec["benchmarks"].append(
            dict(self.example, initial="12 元", flow="对照", expected="8 元")
        )
        self.notes["flows"]["对照"] = dict(features=["核算"])
        self.assertEqual(self.codes(), set())

    def test_each_flow_needs_a_feature(self):
        self.spec["benchmarks"].append(dict(self.example, initial="5 件", flow="对照"))
        self.notes["flows"]["对照"] = dict(features=[])
        self.assertEqual(self.codes(), {"R17"})

    def test_distinguish_short_urls_from_search_pages(self):
        self.assertIsNotNone(rr.reference("https://mp.weixin.qq.com/s?id=1"))
        self.assertIsNone(rr.reference("https://www.baidu.com/s?wd=example"))
