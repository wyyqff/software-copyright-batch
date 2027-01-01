"""End-to-end choice records only. No application or real project is created."""

from copy import deepcopy
from io import BytesIO, StringIO, TextIOWrapper
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_discovery import case_brief
from test_product_flow import call
from test_demand import eligible, trial_demand
import batch
import flow


class MarketFirst(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        path = Path(td.name).resolve()
        self.work = path / "work"
        _, fixture = case_brief(path / "old")
        code, out = call(
            "start",
            self.work,
            "--direction",
            "独立求助",
            "--id",
            "fresh",
            "--product-only",
        )
        self.assertFalse(code, out)
        self.plan = self.work / "plans" / "fresh"
        self.file = self.plan / "brief.json"
        self.doc = batch.load(self.file)
        self.doc["sources"] = [s for s in fixture["sources"] if s["kind"] != "official"]
        winner = fixture["topics"][1]
        self.trial = fixture["trials"][winner["name"]]
        self.proof = trial_demand(self.trial)
        self.trial.update(
            journey=dict(start="收到值班表", finish="接班员拿到差额结果", entry=[], exit=[]),
            need_url=self.proof["signals"][0]["url"],
            peer=self.proof["signals"][0]["workaround"],
            url=self.proof["signals"][0]["url"],
            switching=dict(
                uses=2, before_setup=0, after_setup=1, basis="一次导入两组，复用列映射"
            ),
        )
        winner["demand"] = self.proof
        self.doc["trials"] = {winner["name"]: self.trial}
        other = fixture["topics"][0]
        other["scores"] = flow.TOPIC[:]
        self.hit = eligible("将校正时间按行写回", "02")
        self.hit["checks"][1]["result"] = "covered"
        other["demand"] = self.hit
        self.doc["topics"] = [other, winner]
        self.save()

    def test_tie_prefers_different_channels_and_scenes_only_on_new_briefs(self):
        a, b = self.doc["topics"]
        a["demand"]["checks"][1]["result"] = "gap"
        b["scores"] = a["scores"][:]
        b["demand"]["signals"][1]["url"] = "https://example.com/reports/2"
        rank = flow.topic_order(self.doc)
        self.assertLess(rank(b["name"], 1), rank(a["name"], 1))
        self.assertGreater(rank(b["name"], 1), rank(a["name"], 2))
        rows = [dict(name=x["name"], points=sum(x["scores"]), exclude="", similar=[])
                for x in (b, a)]
        flow.ranked_inputs(self.doc, rows)
        b["demand"]["signals"][1]["scene"] = b["demand"]["signals"][0]["scene"]
        flow.ranked_inputs(self.doc, rows[::-1])
        b["demand"]["signals"][1]["scene"] = "第二处独立验收"
        old = dict(self.doc)
        del old["market"]
        flow.ranked_inputs(old, rows[::-1])

    def save(self):
        batch.save(self.file, self.doc)

    def test_one_qualified_candidate_beats_a_perfect_score(self):
        note = json.loads(call("shortlist", self.work, "--id", "fresh", "--explain")[1])
        self.assertEqual((note["recommended"], note["next"]), ("编校", "rank"))
        first = note["candidates"][0]
        self.assertEqual(first["points"], 100)
        self.assertEqual(first["market"]["state"], "covered")
        self.assertIn("淘汰", first["reason"])
        resume = json.loads(call("next", self.work, "--only", "fresh", "--json")[1])[0]
        self.assertEqual(resume["stage"], "rank")
        self.assertEqual(flow.rank(self.work, self.plan), "编校")
        self.assertEqual(flow.current(self.plan), "编校")
        spec, _ = flow.plan_spec(self.plan)
        self.assertIn("coverage", spec["capabilities"])
        spec.pop("policy")
        batch.save(self.plan / "spec.json", spec)
        with self.assertRaisesRegex(ValueError, "规格版本"):
            flow.plan_spec(self.plan)

    def test_v8_demands_target_market_at_shortlist_rank_and_resume(self):
        self.assertEqual(self.doc["market"], "中国大陆")
        self.proof["signals"][0]["cycle"] = "once"
        self.save()
        note = flow.rank(self.work, self.plan, preview=True, explain=True)
        self.assertEqual(note["next"], "research")
        self.assertIn("单次迁移", note["candidates"][1]["reason"])
        with self.assertRaisesRegex(ValueError, "没有合格"):
            flow.rank(self.work, self.plan)
        self.proof["signals"][0]["cycle"] = "weekly"
        self.proof["signals"][0]["recurrence"] = (
            f"每周五交班时对{self.trial['sample']}出具{self.trial['output']}"
        )
        self.save()
        flow.rank(self.work, self.plan)
        decision = batch.load(self.plan / "decision.json")
        self.assertEqual(decision["market"], self.doc["market"])
        decision["market"] = "换个市场"
        batch.save(self.plan / "decision.json", decision)
        with self.assertRaisesRegex(ValueError, "选题格式"):
            flow.current(self.plan)
        self.doc.pop("market")
        self.save()
        with self.assertRaisesRegex(ValueError, "目标市场"):
            flow.rank(self.work, self.plan)

    def test_direct_scope_blocks_late_prerequisites_and_pins_minimum_result(self):
        self.assertEqual(self.doc["demand_review"], "direct-1")
        old = self.trial["sample"]
        self.trial["sample"] += "，额外准备多份同名文件"
        self.save()
        with self.assertRaisesRegex(ValueError, "对照样本新增"):
            flow.rank(self.work, self.plan)
        self.trial["sample"] = old
        self.save()
        self.assertEqual(flow.rank(self.work, self.plan), "编校")
        decision = batch.load(self.plan / "decision.json")
        self.assertEqual(decision["agreement"]["demand"]["core"], self.proof["core"])
        self.proof["core"]["input"] = "稿件版本"
        self.save()
        with self.assertRaises(ValueError):
            flow.current(self.plan)

    def test_routine_one_does_not_rewrite_old_agreements_or_skip_rehearsal(self):
        self.doc["demand_review"] = "routine-1"
        self.proof.pop("core")
        self.save()
        with self.assertRaisesRegex(ValueError, "demand_review"):
            flow.rank(self.work, self.plan)
        marker = batch.load(self.plan / "edition.json")
        marker["demand_review"] = "routine-1"
        batch.save(self.plan / "edition.json", marker)
        self.assertEqual(flow.rank(self.work, self.plan), "编校")
        evidence = ("brief.json", "decision.json", "spec.json", "edition.json")
        before = [(self.plan / k).read_bytes() for k in evidence]
        decision = batch.load(self.plan / "decision.json")
        self.assertNotIn("core", decision["agreement"]["demand"])
        self.assertEqual(flow.current(self.plan), "编校")
        self.assertEqual(flow.plan_spec(self.plan)[0]["demand_review"], "routine-1")
        resume = json.loads(call("next", self.work, "--only", "fresh", "--json")[1])[0]
        self.assertEqual(resume["stage"], "visual")
        self.assertIn("首笔含准备", resume["detail"])
        self.assertEqual(before, [(self.plan / k).read_bytes() for k in evidence])

    def test_v7_workspaces_keep_their_original_screen_but_loose_rows_do_not(self):
        marker = batch.load(self.plan / "edition.json")
        marker.pop("market")
        marker.pop("demand_review")
        self.doc.pop("demand_review")
        self.trial.pop("journey")
        batch.save(self.plan / "edition.json", marker)
        self.doc.pop("market")
        self.proof.pop("reach")
        for report in self.proof["signals"]:
            for key in ("scene", "local", "cycle"):
                report.pop(key)
        self.save()
        code, out = call("scout", self.file, "--json")
        self.assertFalse(code, out)
        self.assertEqual(json.loads(out)["counts"]["eligible"], 1)
        with patch("sys.stdin", StringIO(json.dumps(self.doc["topics"]))):
            code, out = call("scout", "-", "--json")
        self.assertFalse(code, out)
        self.assertEqual(json.loads(out)["counts"]["eligible"], 0)
        flow.rank(self.work, self.plan)
        self.assertEqual(flow.current(self.plan), "编校")

    def test_market_scoped_by_commission_still_rejects_solved_requests(self):
        key = "target"
        code, out = call(
            "start",
            self.work,
            "--id",
            key,
            "--direction",
            "明确委托",
            "--market",
            "华南分站",
            "--product-only",
        )
        self.assertFalse(code, out)
        plan = self.work / "plans" / key
        marker = batch.load(plan / "edition.json")
        self.assertEqual(marker["market"], "华南分站")
        self.doc["market"] = marker["market"]
        for report in self.proof["signals"]:
            report["local"] = "华南分站使用交班表核对实物"
        file = plan / "brief.json"
        batch.save(file, self.doc)
        code, out = call("scout", file, "--json")
        self.assertFalse(code, out)
        self.assertEqual(json.loads(out)["counts"]["eligible"], 1)
        with self.assertRaisesRegex(ValueError, "目标市场"):
            call("scout", file, "--market", "另一地区")
        self.assertEqual(flow.rank(self.work, plan), "编校")
        self.proof["signals"][1]["status"] = "solved"
        batch.save(file, self.doc)
        with self.assertRaisesRegex(ValueError, "没有合格"):
            flow.rank(self.work, plan)

    def test_scout_works_before_scoring_without_files_or_private_reports(self):
        with patch(
            "sys.stdin",
            StringIO(json.dumps([{"demand": self.hit}, {"name": "未知工具"}])),
        ):
            code, out = call("scout", "-", "--json")
        self.assertFalse(code, out)
        self.assertEqual(
            json.loads(out)["counts"], dict(eligible=0, covered=1, research=1)
        )
        self.assertNotIn(self.hit["signals"][0]["actor"], out)
        self.assertNotIn(self.hit["checks"][0]["url"], out)

    def test_recheck_compares_old_rules_without_borrowing_manual_steps(self):
        self.doc["demand_review"] = "routine-1"
        core = self.proof.pop("core")
        self.doc["topics"].extend([{}, {"demand": None}, {"demand": {"signals": []}}])
        second = self.proof["signals"][1]
        second["workaround"] = second["recurrence"]
        second["recurrence"] = "每日只收校订通知"
        self.save()
        snapshot = self.file.read_bytes()
        args = ("scout", self.file, "--recheck", "2", "--core", core["input"], core["output"])
        code, out = call(*args, "--json")
        self.assertFalse(code, out)
        row = json.loads(out)
        self.assertEqual((row["number"], row["name"]), (2, "编校"))
        self.assertEqual(row["original"]["state"], "eligible")
        self.assertEqual(row["current"]["state"], "research")
        self.assertIn("第2条 recurrence", " ".join(row["current"]["reasons"]))
        self.assertNotIn(second["url"], out)
        self.assertNotIn(second["workaround"], out)
        code, out = call(*args)
        self.assertFalse(code, out)
        self.assertIn("原规则 routine-1 可对照", out)
        self.assertIn("最新规则 direct-1 待查", out)
        self.assertEqual(self.file.read_bytes(), snapshot)
        self.assertNotIn("current", json.loads(call("scout", self.file, "--json")[1]))

    def test_recheck_keeps_veto_and_aliases_from_the_whole_candidate_pool(self):
        self.doc["demand_review"] = "routine-1"
        core = self.proof.pop("core")
        args = ("scout", self.file, "--recheck", "2", "--json")
        override = ("--core", core["input"], core["output"])
        self.save()
        self.assertEqual(json.loads(call(*args)[1])["current"]["state"], "research")
        self.assertEqual(json.loads(call(*args, *override)[1])["current"]["state"], "eligible")
        alias = deepcopy(self.doc["topics"][1])
        alias.update(name="同一批求助换了说法", opportunity="夹带另一种损失")
        self.doc["topics"].append(alias)
        self.save()
        result = json.loads(call(*args, *override)[1])
        self.assertEqual(result["current"]["state"], "research")
        self.assertIn("拆成不同问题", str(result["current"]["reasons"]))
        self.hit["task"] = self.proof["task"]
        self.save()
        result = json.loads(call(*args, *override)[1])
        self.assertEqual(result["original"]["state"], "covered")
        self.assertEqual(result["current"]["state"], "covered")
        for wrong in (("--recheck", 0), ("--recheck", 4), override):
            with self.assertRaises(ValueError):
                call("scout", self.file, *wrong)

    def test_windows_piped_utf8_signature_with_non_utf8_console(self):
        raw = json.dumps(
            {"name": "批量改名", "demand": self.hit}, ensure_ascii=False
        ).encode("utf-8-sig")
        with (
            TextIOWrapper(BytesIO(raw), encoding="ascii") as pipe,
            patch("sys.stdin", pipe),
        ):
            code, out = call("scout", "-", "--json")
        self.assertFalse(code, out)
        self.assertEqual(json.loads(out)["candidates"][0]["name"], "批量改名")

    def test_full_pool_eliminated_even_if_renamed_or_paid(self):
        self.hit["task"] = self.proof["task"]
        self.hit["checks"][1]["name"] = "同行付费套件"
        self.save()
        note = flow.rank(self.work, self.plan, preview=True, explain=True)
        self.assertIsNone(note["recommended"])
        self.assertEqual(note["next"], "research")
        self.assertTrue(all("同行付费" in c["reason"] for c in note["candidates"]))
        with self.assertRaisesRegex(ValueError, "没有合格"):
            flow.rank(self.work, self.plan)
        self.assertFalse((self.plan / "decision.json").exists())
        self.assertFalse((self.plan / "spec.json").exists())

    def test_no_detaching_trial_or_manufacturing_a_blocker(self):
        old = deepcopy(self.trial)
        for k, v in [
            ("task", "额外限定只接受一个文件"),
            ("output", "自定义摘要"),
            ("sample", "不提供原始输入"),
            ("need_url", self.proof["checks"][0]["url"]),
        ]:
            self.trial[k] = v
            self.save()
            with self.assertRaisesRegex(ValueError, "原始诉求|原帖|可拿到的输入"):
                flow.rank(self.work, self.plan)
            self.trial[k] = old[k]
        del self.trial["switching"]
        self.save()
        with self.assertRaisesRegex(ValueError, "switching"):
            flow.rank(self.work, self.plan)
        self.proof["signals"][0]["can_finish"] = False
        self.trial.update(
            metric="blocked", before=1, gain=1, after=0, blocker="自己限制只给一份文件"
        )
        self.save()
        with self.assertRaisesRegex(ValueError, "can_finish"):
            flow.rank(self.work, self.plan)
        self.proof["signals"][1]["can_finish"] = False
        self.save()
        with self.assertRaisesRegex(ValueError, "blocker"):
            flow.rank(self.work, self.plan)
        self.trial["blocker"] = self.proof["signals"][0]["cost"]
        self.save()
        self.assertEqual(flow.rank(self.work, self.plan), "编校")

    def test_known_solution_is_not_resurrected_by_next_project(self):
        flow.rank(self.work, self.plan)
        call(
            "start",
            self.work,
            "--id",
            "later",
            "--direction",
            "另一类",
            "--product-only",
        )
        later = self.work / "plans/later"
        row = deepcopy(self.doc["topics"][0])
        row.update(name="另一叫法", opportunity="换了新的损失描述")
        row["demand"]["checks"][1]["result"] = "gap"
        data = deepcopy(self.doc)
        data.update(topics=[row], trials={})
        batch.save(later / "brief.json", data)
        report = flow.rank(self.work, later, preview=True, explain=True)
        self.assertFalse(report["pending"])
        self.assertIn("同批", report["candidates"][0]["reason"])
        self.assertEqual(report["next"], "research")

    def test_completed_product_cannot_enter_as_a_manual_baseline(self):
        leader = self.proof["checks"][1]
        for key in ("peer", "alternative"):
            fake = dict(peer=leader["name"], url=leader["url"], before=5)
            if key == "alternative":
                self.trial["alternatives"] = [fake]
            else:
                self.trial.update(fake)
            self.save()
            with self.assertRaisesRegex(ValueError, "手工补救"):
                flow.rank(self.work, self.plan)
            self.trial.update(
                peer=self.proof["signals"][0]["workaround"], url=self.trial["need_url"]
            )

    def test_confirmed_alternative_must_be_counted_unless_it_is_the_same_work(self):
        first, other = self.proof["signals"]
        other["can_finish"] = True
        self.save()
        with self.assertRaisesRegex(ValueError, "alternatives"):
            flow.rank(self.work, self.plan)
        self.trial["alternatives"] = [
            {"peer": other["workaround"], "url": other["url"], "before": 2, "setup": 0}
        ]
        self.save()
        note = flow.rank(self.work, self.plan, preview=True, explain=True)
        self.assertIsNone(note["recommended"])
        other["workaround"] = first["workaround"]
        self.trial["alternatives"] = []
        self.save()
        self.assertEqual(flow.rank(self.work, self.plan), "编校")

    def test_unknown_setup_cannot_hide_a_faster_manual_path(self):
        second = self.proof["signals"][1]
        self.trial["alternatives"] = [
            dict(peer=second["workaround"], url=second["url"], before=3)
        ]
        self.save()
        note = flow.rank(self.work, self.plan, preview=True, explain=True)
        self.assertEqual(note["next"], "research")
        self.assertIn("抵消", note["candidates"][1]["reason"])
        self.trial["alternatives"][0]["setup"] = 9
        self.save()
        self.assertEqual(flow.rank(self.work, self.plan), "编校")

    def test_new_solution_or_policy_stripping_stops_resume(self):
        flow.rank(self.work, self.plan)
        stamp = (self.plan / "decision.json").read_bytes()
        self.proof["signals"][0]["status"] = "solved"
        self.save()
        with self.assertRaisesRegex(ValueError, "调研"):
            flow.current(self.plan)
        with self.assertRaisesRegex(ValueError, "没有合格"):
            flow.rank(self.work, self.plan)
        self.doc.pop("policy")
        self.save()
        with self.assertRaisesRegex(ValueError, "policy"):
            flow.rank(self.work, self.plan)
        self.assertEqual((self.plan / "decision.json").read_bytes(), stamp)

    def test_outside_cost_reverses_decision_and_survives_commitment(self):
        from discovery import measured, switching_estimate

        self.trial.update(before=11, after=5, gain=3)
        path = self.trial["journey"]
        path.update(entry=["另存", "选格式", "选目录", "保存"], exit=["开原表", "定位", "回填"])
        self.save()
        note = flow.rank(self.work, self.plan, preview=True, explain=True)
        result = note["candidates"][1]
        self.assertIsNone(note["recommended"])
        self.assertEqual(result["journey"]["projected"], 25)
        self.assertEqual(result["journey"]["net_saved"], -3)
        self.assertIn("取数", result["reason"])
        self.assertIn("减少 4 步", note["action"])
        with self.assertRaisesRegex(ValueError, "尚无"):
            flow.rank(self.work, self.plan)
        self.assertFalse((self.plan / "decision.json").exists())
        path["entry"] = []
        self.save()
        self.assertEqual(flow.rank(self.work, self.plan), "编校")
        agreement = batch.load(self.plan / "decision.json")["agreement"]
        self.assertEqual(agreement["journey"], path)
        resume = json.loads(call("next", self.work, "--only", "fresh", "--json")[1])[0]
        self.assertIn("首笔含准备预计手工 11 步、工具全程 9 步", resume["detail"])
        self.assertTrue(measured(agreement, 5))
        self.assertFalse(measured(agreement, 6))
        self.assertEqual(switching_estimate(agreement, 5)["after_total"], 17)

    def test_reopening_reverses_a_gain_and_keeps_first_setup_separate(self):
        import discovery

        self.trial.update(before=11, after=5, gain=3)
        self.trial["journey"]["exit"] = ["开原表", "定位", "回填"]
        cfg = self.trial["switching"]
        cfg.update(uses=3, before_setup=0, after_setup=5, basis="第一天两份，次日一份")
        self.save()
        note = flow.rank(self.work, self.plan, preview=True, explain=True)
        once = note["candidates"][1]["journey"]
        self.assertEqual((once["net_saved"], once["break_even_openings"]), (4, 2))
        cfg.update(after_setup=0, reopen={"sizes": [2, 1], "before": 0, "after": 5})
        self.save()
        note = flow.rank(self.work, self.plan, preview=True, explain=True)
        item = note["candidates"][1]
        self.assertIsNone(note["recommended"])
        self.assertIn("开工", item["reason"])
        self.assertIn("从 5 步减至最多 4 步", note["action"])
        self.assertEqual(item["journey"]["first_use"]["tool"], 13)
        self.assertEqual(item["journey"]["smallest_return"]["net_saved"], -2)
        self.assertEqual(item["switching"]["after_total"], 34)
        self.assertIsNone(item["switching"]["first_saving_use"])
        self.assertIsNone(item["switching"]["max_after_setup"])
        cfg["reopen"]["after"] = 3
        cfg["after_setup"] = 1
        self.save()
        self.assertEqual(flow.rank(self.work, self.plan), "编校")
        fixed = batch.load(self.plan / "decision.json")["agreement"]
        self.assertEqual(fixed["switching"], cfg)
        self.assertTrue(discovery.measured(fixed, 5))
        self.assertFalse(discovery.measured(fixed, 6))
        self.assertEqual(discovery.switching_estimate(fixed, 5)["max_after_setup"], 2)
        cfg["reopen"]["sizes"] = [1, 2]
        self.save()
        with self.assertRaises(ValueError):
            flow.current(self.plan)

    def test_reopening_alternatives_use_their_own_costs(self):
        import discovery

        self.trial.update(before=11, after=5, gain=3)
        self.trial["switching"].update(
            uses=3, before_setup=0, after_setup=0,
            reopen={"sizes": [2, 1], "before": 1, "after": 3},
        )
        peer = self.proof["signals"][1]
        alt = {"peer": peer["workaround"], "url": peer["url"], "before": 6}
        self.trial["alternatives"] = [alt]
        self.save()
        with self.assertRaisesRegex(ValueError, "reopen"):
            flow.rank(self.work, self.plan, preview=True)
        alt["reopen"] = 2
        estimate = discovery.switching_estimate(self.trial, 5)
        self.assertEqual(estimate["before_total"], 35)
        self.assertEqual(estimate["unresolved"][0]["max_setup_to_beat_best"], 12)
        self.assertIsNone(estimate["unresolved"][0]["max_setup_to_erase_saving"])
        alt["setup"] = 1
        self.save()
        item = flow.rank(self.work, self.plan, preview=True, explain=True)["candidates"][1]
        self.assertEqual(item["switching"]["best_total"], 23)
        self.assertEqual(item["journey"]["first_use"]["manual"], 9)
        self.assertEqual(item["journey"]["smallest_return"]["manual"], 8)
        self.assertTrue(item["recompare"])

    def test_pilot_prices_per_batch_costs_and_rejects_inconsistent_counts(self):
        params = ["pilot", "--manual", "11", "--inside", "5", "--entry", "0",
                  "--exit", "3", "--gain", "3", "--open", "5", "--batches", "2,1"]
        code, out = call(*params, "--json")
        self.assertFalse(code, out)
        self.assertEqual(json.loads(out)["net_saved"], -1)
        self.assertNotEqual(call(*params, "--uses", "2")[0], 0)

    def test_v8_plan_without_journey_works_but_v9_cannot_omit_it(self):
        missing = self.trial.pop("journey")
        self.save()
        with self.assertRaisesRegex(ValueError, "journey"):
            flow.rank(self.work, self.plan)
        self.trial["journey"] = dict(missing, exit=None)
        self.save()
        with self.assertRaisesRegex(ValueError, "journey.exit"):
            flow.rank(self.work, self.plan)
        self.trial.pop("journey")
        self.doc.pop("demand_review")
        self.save()
        with self.assertRaisesRegex(ValueError, "demand_review"):
            flow.rank(self.work, self.plan)
        marker = batch.load(self.plan / "edition.json")
        marker.pop("demand_review")
        batch.save(self.plan / "edition.json", marker)
        self.assertEqual(flow.rank(self.work, self.plan), "编校")
        self.assertEqual(flow.current(self.plan), "编校")

    def test_pilot_is_read_only_and_keeps_errors_in_their_own_units(self):
        from discovery import measured

        code, out = call("pilot", "--manual", "11", "--inside", "5", "--entry", "4",
                         "--exit", "3", "--gain", "3", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["margin"], -4)
        self.assertTrue(measured(dict(metric="errors", before=1, gain=1,
                                      journey=dict(entry=["转存文件"], exit=[])), 0))

    def test_placeholder_for_pending_work_is_already_bound_to_request(self):
        self.doc["trials"] = {}
        self.save()
        todo = flow.rank(self.work, self.plan, preview=True)
        self.assertEqual(list(todo), ["编校"])
        for key in ("task", "need_url", "output", "peer", "url", "sample"):
            self.assertEqual(todo["编校"][key], self.trial[key])
