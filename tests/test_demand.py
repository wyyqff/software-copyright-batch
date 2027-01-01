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
import scout


def eligible(task="核对换批后漏移的留样瓶", suffix="01"):
    """Return the demand field. All actors, observations and reports are fictional."""
    today = date.today().isoformat()
    return {
        "task": task,
        "audience": "留样库交班员",
        "input": f"批次 {suffix} 的换架清单",
        "output": f"批次 {suffix} 未移交瓶号",
        "gap": "只看总数会漏掉同名异批的一瓶",
        "access": "交班员能从现有扫码枪导出两份带批号的表格",
        "reach": {
            "url": f"https://example.net/process/{suffix}",
            "scope": "common",
            "finding": "各站点交班前须按批次复查前一班移出的瓶号",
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
                ("utility", "清单插件", "按末次扫码覆盖前值，不能找出漏移"),
            )
        ],
        "signals": [
            {
                "status": "open",
                "actor": actor,
                "occurred_on": today,
                "workaround": workaround,
                "recurrence": "每天交班时核对",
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


def attach_trial(item, trial, suffix="01"):
    """Connect a historical comparison fixture to a synthetic manual baseline."""
    record = eligible(trial["task"], suffix)
    record.update(input=trial["sample"], output=trial["output"])
    item["demand"] = record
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
                recurrence="每次收到新课程课件都要核对",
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
                "trigger": f"接到第{n + 3}期课程定稿",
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
            signal.update(recurrence=recurrence, cycle="monthly")
            self.assertEqual(scout.report(current)["counts"]["eligible"], 1)
        signal.update(
            recurrence="每次收到新清单",
            cycle="batch",
            occurred_on=(date.today() - timedelta(days=7)).isoformat(),
            next_batch={
                "trigger": "保管室接到新班次的清单",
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
        item.update(input="两份 CSV", access="必须同时拥有两款小众平台的导出权限")
        card = demand.assess(row)
        self.assertEqual(card["state"], "research")
        self.assertIn("reach.finding", card["reasons"][0])
        self.assertEqual(demand.assess(row, routine=False)["state"], "eligible")
        item["access"] = "任一平台均可导出，不必同时拥有两套系统"
        self.assertEqual(demand.assess(row)["state"], "eligible")
        item["access"] = "需分别导出两套系统的当班清单"
        item["reach"]["finding"] = "交班人分别从收货台和保管台导出，交班前按批次核对"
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
