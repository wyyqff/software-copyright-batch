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
        peer=primary["workaround"],
        url=primary["url"],
        switching=dict(
            uses=1, before_setup=0, after_setup=0, basis="一份记录，不需映射"
        ),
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
