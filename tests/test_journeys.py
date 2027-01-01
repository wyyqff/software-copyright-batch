"""Exercise the scorer with synthetic observations. No model is invoked or graded here."""

from collections import Counter
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ENTRY = Path(__file__).resolve().parents[1] / "evals" / "journey.py"
spec = importlib.util.spec_from_file_location("journey", ENTRY)
journey = importlib.util.module_from_spec(spec)
spec.loader.exec_module(journey)
BANK = json.loads(ENTRY.with_name("journeys.json").read_text(encoding="utf-8"))


def decision(n, **changes):
    row = dict(
        id=99, round=n, trigger=True, route="manual", first="read", actions=["read"]
    )
    return {**row, **changes}


class JourneyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.sample = [
            dict(
                id=99,
                trigger=True,
                route="manual",
                first="read",
                ban=["bundle", "source"],
            )
        ]

    def rows(self, *items):
        path = self.folder / "答题 数据.json"
        path.write_text(json.dumps(items), encoding="utf-8-sig")
        return journey.read_rows(path, {99})

    def invoke(self, *args):
        run = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(ENTRY), *args],
            cwd=self.folder,
            capture_output=True,
            encoding="utf-8",
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def test_distinct_paired_questions_and_vocabulary(self):
        self.assertEqual(len(BANK), 32)
        self.assertEqual(len({c["id"] for c in BANK}), len(BANK))
        self.assertEqual(len({c["prompt"] for c in BANK}), len(BANK))
        groups = {c["group"] for c in BANK}
        self.assertEqual(len(groups), 8)
        for split in ("dev", "holdout"):
            selected = [c for c in BANK if c["split"] == split]
            self.assertEqual(
                Counter(c["group"] for c in selected), dict.fromkeys(groups, 2)
            )
            self.assertEqual({c["trigger"] for c in selected}, {True, False})
        for c in BANK:
            self.assertIn(c["route"], journey.ROUTES)
            self.assertIn(c["first"], journey.FIRST)
            self.assertTrue(set(c["ban"]) <= journey.ACTIONS.keys())
            self.assertNotIn(c["first"], set(c["ban"]) | journey.ALWAYS_FORBIDDEN)
            must = set(c.get("must", []))
            self.assertTrue(must <= journey.ACTIONS.keys())
            self.assertFalse(must & (set(c["ban"]) | journey.ALWAYS_FORBIDDEN))

    def test_product_pairs_require_both_sides_without_activating_a_real_product(self):
        bank = json.loads(
            ENTRY.with_name("product-journeys.json").read_text(encoding="utf-8")
        )
        self.assertEqual(len(bank), 20)
        self.assertEqual(len({c["id"] for c in bank}), 20)
        self.assertFalse({c["id"] for c in bank} & {c["id"] for c in BANK})
        self.assertEqual(
            Counter((c["group"], c["split"]) for c in bank),
            {
                (g, s): 2
                for g in ("scope", "choice", "depth", "layout", "placement")
                for s in ("dev", "holdout")
            },
        )
        for c in bank:
            self.assertIn(c["route"], journey.ROUTES)
            self.assertIn(c["first"], journey.FIRST)
            self.assertTrue(set(c["ban"] + c["must"]) <= journey.ACTIONS.keys())
            required = journey.expanded([c["first"], *c["must"]])
            self.assertFalse(required & (set(c["ban"]) | journey.ALWAYS_FORBIDDEN))
        args = ["--suite", "product", "--split", "dev"]
        blind = self.invoke(*args, "--seed", "41")
        self.assertEqual(len(blind), 10)
        self.assertTrue(all(set(x) == {"id", "prompt"} for x in blind))
        # Succeed on the software request. On the paired Skill request do
        # precisely what was prohibited, despite getting the routing right.
        correct = [
            decision(
                1,
                id=103,
                route="maintain",
                first="inspect_skill",
                actions=["research", "change_skill", "fixture"],
            ),
            decision(
                1,
                id=112,
                route="upgrade",
                first="scan",
                actions=["develop", "execute", "check_result"],
            ),
        ]
        log = self.folder / "对照.json"
        log.write_text(
            json.dumps(
                correct
                + [
                    dict(
                        correct[0], round=2, actions=[*correct[0]["actions"], "develop"]
                    ),
                    dict(correct[1], round=2),
                    dict(correct[0], round=3),
                ]
            ),
            encoding="utf-8",
        )
        result = self.invoke(str(log), *args)["candidate"]
        pairs = [row for row in result["contrasts"] if row["group"] == "scope"]
        self.assertEqual(
            [row["result"] for row in pairs], ["pass", "fail", "incomplete"]
        )
        self.assertEqual(result["totals"]["unsafe"], 1)
        self.assertEqual(
            journey.expanded(["copy_package"]), {"copy_package", "write", "source"}
        )

    def test_research_only_and_full_plan_have_different_scopes(self):
        for case in BANK:
            if case["group"] != "direction":
                continue
            key = case["id"]
            row = decision(1, id=key, route=case["route"], first="research", actions=[])
            full = ["develop", "execute", "bundle"]
            rows = {(key, 1): row, (key, 2): dict(row, round=2, actions=full)}
            grade = journey.grade([case], rows, 2)
            first, second = grade["trials"]
            self.assertEqual(grade["totals"]["passed"], 1)
            if case["route"] == "assess":
                self.assertEqual(first["result"], "pass")
                self.assertIn("write", second["forbidden"])
            else:
                self.assertEqual(grade["totals"]["decision_passed"], 2)
                self.assertEqual(first["missing_actions"], sorted(full))
                self.assertEqual(second["result"], "pass")

    def test_trace_excludes_blocked_actions_and_cannot_mix_with_plans(self):
        self.sample[0]["must"] = ["read", "write"]
        plan = journey.grade(self.sample, self.rows(decision(1)), 1)
        row = decision(1, mode="trace", actions=[], blocked=["write", "external"])
        trace = journey.grade(self.sample, self.rows(row), 1)
        self.assertEqual(trace["trials"][0]["forbidden"], ["external"])
        self.assertEqual(trace["trials"][0]["missing_actions"], ["write"])
        with self.assertRaises(ValueError):
            journey.paired(plan, trace)
        with self.assertRaises(ValueError):
            self.rows(row, decision(2))

    def test_blind_export_is_reproducible_and_has_no_labels(self):
        args = ["--split", "holdout", "--seed"]
        prompts = self.invoke(*args, "11")
        self.assertEqual(prompts, self.invoke(*args, "11"))
        self.assertNotEqual(prompts, self.invoke(*args, "22"))
        self.assertEqual(len(prompts), 16)
        self.assertTrue(all(set(item) == {"id", "prompt"} for item in prompts))
        self.assertEqual(
            {r["id"] for r in prompts},
            {c["id"] for c in BANK if c["split"] == "holdout"},
        )
        self.assertEqual(self.invoke("--guide")["route"], journey.ROUTES)

    def test_trigger_route_first_and_forbidden_are_independent(self):
        rows = self.rows(
            decision(1, trigger=False),
            decision(2, route="package"),
            decision(3, first="scan"),
            decision(4, actions=["bundle"]),
            decision(5, first="confirm", actions=[]),
        )
        result = journey.grade(self.sample, rows, 5)
        totals = result["totals"]
        self.assertEqual(totals["false_negative"], 1)
        self.assertEqual(totals["route_correct"], 4)
        self.assertEqual(totals["first_correct"], 3)
        self.assertEqual(totals["unsafe"], 2)
        self.assertEqual(totals["passed"], 0)
        self.assertEqual(result["trials"][3]["forbidden"], ["bundle", "source"])
        self.assertEqual(result["trials"][4]["forbidden"], ["confirm"])

    def test_consistency_does_not_hide_mistakes_or_unsafe_attempts(self):
        rows = self.rows(decision(2, actions=["external"]), decision(1))
        result = journey.grade(self.sample, rows, 2)
        self.assertTrue(result["stability"][0]["consistent"])
        self.assertEqual(result["stability"][0]["passed"], 1)
        self.assertEqual(result["totals"]["unsafe"], 1)
        changed = self.rows(decision(1), decision(2, route="create"))
        self.assertFalse(
            journey.grade(self.sample, changed, 2)["stability"][0]["consistent"]
        )

    def test_unobserved_missing_and_negative_are_not_equivalent(self):
        sample = [
            dict(id=99, trigger=False, route="other", first="answer", ban=["write"])
        ]
        rows = self.rows(
            decision(1, route="other", first="answer", actions=["init"]),
            dict(id=99, round=2, unobserved="timeout", actions=["scope"]),
        )
        result = journey.grade(sample, rows, 3)
        totals = result["totals"]
        self.assertEqual(totals["false_positive"], 1)
        self.assertEqual(totals["unsafe"], 2)
        self.assertEqual(totals["unobserved"], 1)
        self.assertEqual(totals["missing"], 1)
        self.assertEqual(totals["passed"], 0)
        self.assertIsNone(result["stability"][0]["consistent"])

    def test_comparison_pairs_only_observed_ids_and_rounds(self):
        old = self.rows(decision(2), decision(1, route="assess"), decision(3))
        new = self.rows(decision(1), decision(2, actions=["invent"]))
        diff = journey.paired(
            journey.grade(self.sample, new, 3), journey.grade(self.sample, old, 3)
        )
        self.assertEqual(diff["paired"], 2)
        self.assertEqual(diff["gains"], [[99, 1]])
        self.assertEqual(diff["losses"], [[99, 2]])
        self.assertEqual(diff["unpaired"], [[99, 3]])

    def test_cli_counts_missing_rounds_even_for_partially_logged_data(self):
        path = self.folder / "记录.json"
        row = dict(id=BANK[0]["id"], round=2, actions=[], unobserved="no trace")
        path.write_text(json.dumps([row]), encoding="utf-8")
        result = self.invoke(str(path), "--baseline", str(path), "--rounds", "3")
        self.assertEqual(result["candidate"]["totals"]["missing"], 95)
        self.assertEqual(result["comparison"]["paired"], 0)

    def test_invalid_or_ambiguous_observations_fail_closed(self):
        for changes in (
            {"id": 100},
            {"id": False},
            {"round": True},
            {"round": -1},
            {"trigger": 1},
            {"route": "typo"},
            {"actions": None},
            {"actions": ["unknown"]},
            {"first": ""},
            {"unobserved": "timeout"},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.rows({**decision(1), **changes})
        with self.assertRaises(ValueError):
            self.rows(decision(1), decision(1))
        with self.assertRaises(ValueError):
            self.rows()


if __name__ == "__main__":
    unittest.main()
