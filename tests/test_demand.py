"""Synthetic counterexamples for the pre-comparison utility screen."""

import sys
import unittest
from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)

import demand
import discovery
import scout


def eligible(task="核对换批后漏移的留样瓶", suffix="01"):
    """Return the demand field. All actors, observations and reports are fictional."""
    today = date.today().isoformat()
    return {
        "task": task,
        "audience": "留样库交班员",
        "input": f"批次 {suffix} 的换架清单",
        "output": f"批次 {suffix} 未移交瓶号",
        "core": {"input": "换架清单", "output": "未移交瓶号"},
        "gap": "只看总数会漏掉换架时遗落的一瓶",
        "access": "交班员能从现有扫码枪导出两份带批号的表格",
        "reach": {
            "url": f"https://example.net/process/{suffix}",
            "scope": "common",
            "finding": "各站点每天交班前按换架清单核实未移交瓶号",
            "route": "交班员从值班表入口提交差额清单给当班复核人",
        },
        "checks": [
            {
                "kind": kind,
                "name": name,
                "result": "gap",
                "finding": finding,
                "checked_on": today,
                "url": f"https://example.org/{kind}/{suffix}",
            }
            for kind, name, finding in (
                ("builtin", "系统比对", "按行显示，换位的瓶号全部算新增"),
                ("leader", "库位主程序", "核同名合计，漏掉换批的瓶号"),
                ("utility", "清单插件", "按末次扫码覆盖前值，不能找出未移交瓶号"),
            )
        ],
        "signals": [
            {
                "status": "open",
                "actor": actor,
                "occurred_on": today,
                "workaround": workaround,
                "recurrence": (
                    "每天据换架清单追查未移交瓶号",
                    "每日签收时核对换架清单，退回未移交瓶号",
                )[i],
                "cycle": "daily",
                "local": "中国大陆｜分站按省级抽样交接表记录交班",
                "scene": ("采样点移交实物", "保管室按班验收")[i],
                "cost": cost,
                "url": f"https://example.org/reports/{suffix}/{i}",
            }
            for i, (actor, workaround, cost) in enumerate(
                (
                    ("甲库值班员", "在空架逐瓶核批号", "每班再花十分钟回库检查"),
                    ("乙库保管员", "用两张纸勾选交班瓶号", "每周约两批要重新盘点"),
                )
            )
        ],
    }


def trial_demand(trial, suffix="01"):
    """Keep the synthetic question about the same inputs as the historical trial."""
    record = eligible(trial["task"], suffix)
    sample, result = trial["sample"], trial["output"]
    record.update(input=sample, output=result, core=dict(input=sample, output=result))
    record["signals"][0]["recurrence"] = f"每天收到{sample}，要交付{result}"
    record["signals"][1]["recurrence"] = f"每天签收{sample}后核实{result}"
    record["reach"]["finding"] = f"各站点交班前依据{sample}生成{result}"
    record["checks"][2]["finding"] = f"只能逐行比对，无法交付{result}"
    return record


def attach_trial(item, trial, suffix="01"):
    """Connect a historical comparison fixture to a synthetic manual baseline."""
    record = item["demand"] = trial_demand(trial, suffix)
    primary = record["signals"][0]
    trial.update(
        need_url=primary["url"],
        journey={
            "start": "收到当班交接清单",
            "finish": "下一班接到更正后的明细",
            "entry": [],
            "exit": [],
        },
        peer=primary["workaround"],
        url=primary["url"],
        switching={
            "uses": 1,
            "before_setup": 0,
            "after_setup": 0,
            "basis": "一份记录，不需映射",
        },
    )


def independent_files():
    """Two fictional operators, each accountable for a separate result per original."""
    record = eligible()
    intake, review = record["signals"]
    for signal, trigger, repeat, outcome in (
        (
            intake,
            "分站单独送来待交接的换架清单",
            "每一个不同文件都要查未移交瓶号",
            "退回该份清单的差异明细给送件分站",
        ),
        (
            review,
            "保管室收到新签收的换架清单",
            "每次收到新报表都要按表内瓶号查复",
            "给对应的接收人单独出具这份报表的未移交瓶号",
        ),
    ):
        signal.update(
            cycle="per_file",
            recurrence=repeat,
            cost="本件异常会使其余核对工作停下等待追查",
            per_file=dict(trigger=trigger, repeat=repeat, outcome=outcome),
        )
    return record


class PerFileDemand(unittest.TestCase):
    def test_each_original_has_a_new_trigger_a_repeated_task_and_an_outcome(self):
        record = independent_files()
        row = {"name": "留样核对", "demand": record}
        brief = {
            "market": demand.DEFAULT_MARKET,
            "edition": 4,
            "policy": scout.POLICY,
            "demand_review": scout.REVIEW,
            "topics": [row],
        }
        for source in (row, [row], brief):
            self.assertEqual(scout.report(source)["counts"]["eligible"], 1)
        signal = record["signals"][1]
        evidence = signal["per_file"]
        for field in ("trigger", "repeat", "outcome"):
            with self.subTest(missing=field):
                signal["per_file"] = {k: v for k, v in evidence.items() if k != field}
                self.assertEqual(demand.assess(row)["state"], "research")
        signal["per_file"] = dict(evidence, outcome=evidence["trigger"])
        self.assertEqual(demand.assess(row)["state"], "research")
        signal["per_file"] = evidence
        signal["recurrence"] = "每月汇总各站清单"
        self.assertEqual(demand.assess(row)["state"], "research")

    def test_volume_and_retries_cannot_borrow_another_persons_evidence(self):
        for repeat in (
            "同一批里的每一个不同文件都打开，最终只合并一个结果",
            "一次性收到的不同文件，各自打开后一起合并",
            "每次打开同一文件重试，原件未变化",
            "每一行重复核对三遍",
        ):
            with self.subTest(repeat=repeat):
                record = independent_files()
                signal = record["signals"][1]
                signal["recurrence"] = repeat
                signal["per_file"]["repeat"] = repeat
                self.assertEqual(demand.assess({"demand": record})["state"], "research")

    def test_distinct_triggers_do_not_cancel_source_and_competitor_checks(self):
        record = independent_files()
        first, second = record["signals"]
        second["url"] = first["url"] + "#reply"
        self.assertEqual(demand.assess({"demand": record})["state"], "research")
        record["checks"][0]["result"] = "covered"
        self.assertEqual(demand.assess({"demand": record})["state"], "covered")

    def test_repeating_the_same_delivery_is_not_a_trigger(self):
        record = independent_files()
        for signal in record["signals"]:
            signal["per_file"]["repeat"] = "逐份打开零散的交班清单"
            signal["recurrence"] = "解压原始交班材料后逐份查看"
        self.assertEqual(demand.assess({"demand": record})["state"], "research")
        record["signals"][0] = eligible()["signals"][0]
        self.assertEqual(demand.assess({"demand": record})["state"], "research")

    def test_first_handoff_pays_full_goal_in_plan_and_measurement(self):
        record = independent_files()
        trial = scout.trial_fields(record)
        trial.update(
            metric="steps",
            before=10,
            after=4,
            gain=3,
            switching=dict(
                uses=1, before_setup=0, after_setup=2, basis="指定签收目录和文件模板"
            ),
            journey=dict(start="新清单到账", finish="接收人核对", entry=[], exit=["打开清单"]),
        )
        scout.bind(record, trial, "留样核对")
        self.assertTrue(trial["first_file"])
        self.assertEqual(discovery.step_target(trial), 4)
        self.assertTrue(discovery.measured(trial, 4))  # 4 + 2 + 1 = 7
        self.assertFalse(discovery.measured(trial, 5))  # still positive but under goal
        self.assertEqual(discovery.switching_estimate(trial, 4)["max_after_setup"], 2)
        trial["switching"]["reopen"] = {"sizes": [1], "before": 0, "after": 1}
        self.assertFalse(discovery.measured(trial, 4))
        # The old, scheduled single-use comparison still asks for a positive
        # batch saving in addition to the unchanged per-item goal.
        legacy = {k: v for k, v in trial.items() if k != "first_file"}
        self.assertTrue(discovery.measured(legacy, 4))
        with self.assertRaisesRegex(ValueError, "first_file"):
            scout.bind(record, legacy, "留样核对")

    def test_other_paths_can_undercut_first_file_even_if_net_saving_is_positive(self):
        record = independent_files()
        trial = scout.trial_fields(record)
        trial.update(
            metric="steps",
            before=10,
            after=5,
            gain=3,
            switching=dict(uses=1, before_setup=2, after_setup=3, basis="首次归档需建目录"),
        )
        second = record["signals"][1]
        path = {"peer": second["workaround"], "url": second["url"], "before": 10}
        trial["alternatives"] = [path]
        scout.bind(record, trial, "留样核对")
        self.assertTrue(discovery.unknown_cost(trial, 5))
        path["setup"] = 0
        self.assertFalse(discovery.measured(trial, 5))
        self.assertTrue(discovery.measured(trial, 4))

    def test_no_reuse_discount_even_if_another_operator_has_a_schedule(self):
        for kind in ("per_file", "daily"):
            with self.subTest(other_cycle=kind):
                record = independent_files()
                if kind == "daily":
                    record["signals"][0] = eligible()["signals"][0]
                trial = scout.trial_fields(record)
                trial.update(
                    metric="steps",
                    before=10,
                    after=6,
                    gain=3,
                    switching=dict(
                        uses=1, before_setup=0, after_setup=1, basis="首件指定本地签收目录"
                    ),
                    journey=dict(
                        start="分站交回原始文件",
                        finish="保管室收到对应差异清单",
                        entry=[],
                        exit=[],
                    ),
                )
                scout.bind(record, trial, "留样核对")
                for patch in (
                    {"metric": "errors"},
                    {"first_file": False},
                    {"switching": None},
                    {"switching": dict(trial["switching"], uses=True)},
                    {"switching": dict(trial["switching"], uses=2)},
                ):
                    with self.assertRaisesRegex(ValueError, "逐件"):
                        scout.bind(record, trial | patch, "留样核对")


class SameJob(unittest.TestCase):
    def test_link_cleanup_and_a_search_for_a_cell_do_not_prove_source_attribution(self):
        record = eligible()
        record.update(
            task="多份同名底表反查来源",
            input="回传表和多份同名底表",
            output="逐格给出来源判断",
            core=dict(input="同名底表", output="来源判断"),
        )
        record["reach"]["finding"] = "结算部门常要在多份同名底表间反查来源，给出来源判断"
        record["checks"][0]["finding"] = "仅断开链接，不能给出来源判断"
        one, two = record["signals"]
        one["recurrence"] = "每天清理收到的工作簿，只要求断开外部链接"
        two["recurrence"] = "每天按同名底表查找引用位置"
        one["scene"] = "曾有多份同名底表，设想能反查来源并给出来源判断"
        two["cost"] = "手动做来源判断"
        row = {"demand": record}
        self.assertEqual(demand.assess(row, direct=False)["state"], "eligible")
        for data in (row, [row], {"topics": [row], "demand_review": "routine-1",
                                  "market": "中国大陆"}):
            card = scout.report(data)["candidates"][0]
            self.assertEqual(card["state"], "research")
            self.assertTrue(all(any(f"第{i}条" in note for note in card["reasons"]) for i in (1, 2)))
        one["recurrence"] = "每天收到多份同名底表，反查来源并提交来源判断"
        two["recurrence"] = "每天根据同名底表提交来源判断"
        self.assertIn("多版本", " ".join(demand.assess(row)["reasons"]))
        two["recurrence"] = "每天下班前从多份同名底表反查来源，提交来源判断"
        self.assertEqual(demand.assess(row)["state"], "eligible")
        record["checks"][0]["result"] = "covered"
        del record["core"]
        self.assertEqual(demand.assess(row)["state"], "covered")

    def test_only_direct_work_is_relevant_not_assumed_or_negated_phrases(self):
        for event in (
            "每天拿不到换架清单，只能登记未移交瓶号",
            "每天看换架清单，但不需要未移交瓶号",
            "每天看换架清单，原帖未说明要未移交瓶号",
            "每天只核对未移交瓶号",
            "每天送换架清单",
        ):
            with self.subTest(event=event):
                item = eligible()
                item["signals"][0]["recurrence"] = event
                self.assertEqual(demand.assess({"demand": item})["state"], "research")
        for patch in (
            {"core": None},
            {"core": dict(input="清单", output="瓶号")},
            {"core": dict(input="换架清单", output="过期瓶号")},
            {"output": "改为追踪过期瓶号"},
            {"gap": "只有同时持有多份同名清单时才有问题"},
        ):
            self.assertEqual(demand.assess({"demand": eligible() | patch})["state"], "research")

    def test_minimum_result_in_workflow_and_closest_tool_and_per_file(self):
        for section, key in (("reach", "reach.finding"), ("checks", "core.output"),
                             ("per_file", "第2条")):
            with self.subTest(section=section):
                item = independent_files()
                if section == "reach":
                    item["reach"]["finding"] = "每班副手只点算换架清单总数"
                elif section == "checks":
                    item["checks"][2]["finding"] = "能核对数量，缺附加动画"
                else:
                    item["signals"][1]["per_file"]["outcome"] = "仅归档签收的原表"
                card = demand.assess({"demand": item})
                self.assertEqual(card["state"], "research")
                self.assertIn(key, " ".join(card["reasons"]))


class Demand(unittest.TestCase):
    def test_one_verified_hit_ends_research_even_in_a_high_scoring_row(self):
        proof = eligible()["checks"][0]
        proof.update(result="covered", finding="现成的按批号比对会列出所有漏移瓶号")
        row = {
            "scores": [20] * 7,
            "demand": {"task": "交班找漏移瓶号", "checks": [proof]},
        }
        self.assertEqual(demand.assess(row)["state"], "covered")
        proof.pop("url")
        self.assertEqual(demand.assess(row)["state"], "research")
        proof.update(kind="history", name="授权旧工具甲")
        self.assertEqual(demand.assess(row)["incumbent"], "授权旧工具甲")

    def test_veto_follows_aliases_even_when_a_source_is_excluded(self):
        rows = [
            {"opportunity": "换批遗失", "demand": eligible()},
            {
                "opportunity": "重排后漏交",
                "demand": eligible("核对换批后，漏移的留样瓶"),
            },
            {
                "opportunity": "重排后漏交",
                "exclude": "有插件",
                "demand": eligible("查交接遗漏"),
            },
            {"opportunity": "胶样过期", "demand": eligible("核实过期胶样", "02")},
        ]
        rows[2]["demand"]["checks"][-1].update(
            kind="plugin", result="covered", finding="按原批号导出漏交名单"
        )
        original = deepcopy(rows)
        cards = demand.pool(rows)
        self.assertEqual([c["state"] for c in cards], ["covered"] * 3 + ["eligible"])
        self.assertEqual(cards[0]["incumbent"], "清单插件")
        self.assertEqual(rows, original)

    def test_hit_does_not_age_into_an_opportunity(self):
        proof = eligible()["checks"][0]
        proof.update(
            checked_on=(date.today() - timedelta(days=8)).isoformat(),
            result="covered",
            finding="比对批号就能定位漏移",
        )
        rows = [
            {"demand": eligible()},
            {"demand": {"task": eligible()["task"], "checks": [proof]}},
        ]
        self.assertEqual([d["state"] for d in demand.pool(rows)], ["covered"] * 2)
        proof["url"] = "https://www.example.org/search?q=empty"
        self.assertEqual([d["state"] for d in demand.pool(rows)], ["research"] * 2)

    def test_recycling_reports_does_not_create_a_second_candidate(self):
        row = {"opportunity": "交班时漏瓶", "demand": eligible()}
        alias = {"opportunity": "无人核对批次", "demand": eligible("登记漏项")}
        alias["demand"]["signals"].reverse()
        self.assertEqual(
            [c["state"] for c in demand.pool([row, alias])], ["research"] * 2
        )
        self.assertEqual(
            [c["state"] for c in demand.pool([row, row])], ["eligible"] * 2
        )

    def test_distinct_repeated_reports_must_be_current_and_unresolved(self):
        item = eligible()
        self.assertEqual(demand.assess({"demand": item})["state"], "eligible")
        first = item["signals"][0]
        for update in (
            {"actor": first["actor"]},
            {"url": first["url"] + "?utm_source=example#comment"},
            {"url": item["checks"][0]["url"]},
            {"url": "https://www.example.org/search?q=illustration"},
            {"url": "https://example.org/a?token=a"},
            {"workaround": first["workaround"], "cost": first["cost"]},
            {"recurrence": "仅一次"},
            {"status": "unknown"},
            {"occurred_on": (date.today() - timedelta(days=366)).isoformat()},
        ):
            with self.subTest(update=update):
                d = deepcopy(item)
                d["signals"][1].update(update)
                self.assertEqual(demand.assess({"demand": d})["state"], "research")
        first.update(status="solved")
        self.assertEqual(demand.assess({"demand": item})["state"], "covered")

    def test_user_base_is_not_the_task_and_one_import_is_not_a_habit(self):
        item = eligible()
        for patch in (
            {"scope": "pair"},
            {"url": item["signals"][0]["url"]},
            {"url": item["checks"][0]["url"]},
            {"finding": item["gap"]},
            {"finding": "宿主有几亿月活设备，肯定都需要"},
            {"route": item["access"]},
        ):
            d = deepcopy(item)
            d["reach"].update(patch)
            self.assertEqual(demand.assess({"demand": d})["state"], "research")
        for update in (
            {"cycle": "once", "recurrence": "一次迁移中对照数千条"},
            {"local": "其他地区的单位交接记录"},
            {"local": "中国大陆｜中文翻译"},
            {"scene": item["signals"][0]["scene"]},
        ):
            d = deepcopy(item)
            d["signals"][1].update(update)
            self.assertEqual(demand.assess({"demand": d})["state"], "research")

    def test_same_scene_needs_another_channel_and_thread_aliases_never_count(self):
        item = eligible()
        a, b = item["signals"]
        a["url"] = "https://www.v2ex.com/t/123456"
        b["url"] = "https://cn.v2ex.com/amp/t/123456?p=2"
        self.assertEqual(demand.assess({"demand": item})["state"], "research")
        b.update(scene=a["scene"], url="https://cn.v2ex.com/t/123457")
        self.assertEqual(demand.assess({"demand": item})["state"], "research")
        b["url"] = "https://example.org/issues/17"
        card = demand.assess({"demand": item})
        self.assertEqual(card["state"], "eligible")
        self.assertEqual(card["breadth"], {"reports": 2, "channels": 2, "scenes": 1})
        item["reach"]["url"] = "https://cn.v2ex.com/t/123456"
        self.assertEqual(demand.assess({"demand": item})["state"], "research")

    def test_batch_needs_later_delivery_and_translation_work_is_not_reposting(self):
        item = eligible()
        today = date.today()
        for s in item["signals"]:
            s.update(
                local="中国大陆｜翻译项目组按学校公示要求交付文稿",
                cycle="batch",
                recurrence="每次收到换架清单都要核实未移交瓶号",
                occurred_on=(today - timedelta(days=8)).isoformat(),
            )

        def state():
            return demand.assess({"demand": item})["state"]

        self.assertEqual(state(), "research")
        a, b = item["signals"]
        for n, s in enumerate((a, b)):
            s["next_batch"] = {
                "url": s["url"],
                "occurred_on": today.isoformat(),
                "trigger": f"接到第{n + 3}期换架清单，另核未移交瓶号",
            }
        self.assertEqual(state(), "eligible")
        a["local"] = "中国大陆｜中文翻译转载"
        self.assertEqual(state(), "research")
        a["local"] = b["local"]
        a["recurrence"] = "仅本次迁移需逐条核对上千条记录"
        self.assertEqual(state(), "research")
        a["recurrence"] = b["recurrence"]
        good = a["next_batch"]
        for invalid in (
            {"trigger": "重试"},
            {"trigger": "另接一份课程定稿"},
            {"occurred_on": a["occurred_on"]},
            {"url": b["url"]},
            {"url": item["reach"]["url"]},
        ):
            a["next_batch"] = good | invalid
            self.assertEqual(state(), "research")

    def test_routine_screen_distinguishes_events_from_rows_and_resumes_v8(self):
        row = {"demand": eligible()}
        signal = row["demand"]["signals"][0]
        old = {
            "edition": 4,
            "policy": scout.POLICY,
            "market": "中国大陆",
            "topics": [row],
        }
        current = dict(old, demand_review=scout.REVIEW)
        with self.assertRaisesRegex(ValueError, "目标市场"):
            scout.report({k: v for k, v in current.items() if k != "market"})
        for recurrence in (
            "一次迁移中对照数千条",
            "每逢收到新文件",
            "每月月末向各分站报送",
        ):
            with self.subTest(recurrence=recurrence):
                signal.update(recurrence=recurrence, cycle="daily")
                for data in (row, [row], current):
                    self.assertEqual(scout.report(data)["counts"]["research"], 1)
                self.assertEqual(scout.report(old)["counts"]["eligible"], 1)
        for recurrence in (
            "每月第一个星期三收集报表",
            "每天汇总，每月月底一次性导出",
            "月末汇总",
        ):
            signal.update(recurrence=recurrence + "，按换架清单追查未移交瓶号", cycle="monthly")
            self.assertEqual(scout.report(current)["counts"]["eligible"], 1)
        signal.update(
            recurrence="每次收到换架清单核实未移交瓶号",
            cycle="batch",
            occurred_on=(date.today() - timedelta(days=7)).isoformat(),
            next_batch={
                "trigger": "保管室接到新班次的换架清单，再核未移交瓶号",
                "url": signal["url"],
                "occurred_on": date.today().isoformat(),
            },
        )
        self.assertEqual(scout.report(current)["counts"]["eligible"], 1)

    def test_a_repository_index_is_not_an_individual_report(self):
        row = {"demand": eligible()}
        signal = row["demand"]["signals"][0]
        for path in ("", "/issues", "/discussions", "/issues/new"):
            signal["url"] = f"https://github.com/example/project{path}"
            self.assertEqual(demand.assess(row)["state"], "research")
        signal["url"] = "https://github.com/example/project/issues/1234"
        self.assertEqual(demand.assess(row)["state"], "eligible")

    def test_common_extension_cannot_hide_mandatory_joint_access(self):
        item = eligible()
        row = {"demand": item}
        item.update(input="两份 CSV 换架清单", access="必须同时拥有两款小众平台的导出权限")
        card = demand.assess(row)
        self.assertEqual(card["state"], "research")
        self.assertIn("reach.finding", card["reasons"][0])
        self.assertEqual(demand.assess(row, routine=False)["state"], "eligible")
        item["access"] = "任一平台均可导出，不必同时拥有两套系统"
        self.assertEqual(demand.assess(row)["state"], "eligible")
        item["access"] = "需分别导出两套系统的当班清单"
        item["reach"]["finding"] = "交班人分别从收货台和保管台导出换架清单，交班前核对未移交瓶号"
        self.assertEqual(demand.assess(row)["state"], "research")
        for report in item["signals"]:
            report["recurrence"] += "，分别从两套系统取表"
        self.assertEqual(demand.assess(row)["state"], "eligible")
        item["signals"][0].update(status="solved")
        self.assertEqual(demand.assess(row)["state"], "covered")

    def test_unknown_is_never_a_market_gap(self):
        self.assertEqual(
            demand.assess({"demand": demand.template()})["state"], "research"
        )
        for update in (
            {"result": "unknown"},
            {"kind": "plugin"},
            {"finding": "未找到"},
            {"url": "https://example.org/leader/01"},
            {"checked_on": (date.today() - timedelta(days=8)).isoformat()},
        ):
            with self.subTest(update=update):
                d = eligible()
                d["checks"][0].update(update)
                self.assertEqual(demand.assess({"demand": d})["state"], "research")
        for update in ({"access": "待查"}, {"gap": "提高效率"}, {"signals": [None]}):
            self.assertEqual(
                demand.assess({"demand": eligible() | update})["state"], "research"
            )
