"""Read-only checks, isolation, diagnosis routing and project-free statistics."""

from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import assessment
import batch
import flow
import registration


def inventory(root):
    return {
        p.relative_to(root).as_posix(): p.read_bytes() if p.is_file() else None
        for p in root.rglob("*")
    }


class Assessment(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self.plan = self.root / "plans" / "sensitive"
        self.case = self.root / "batch" / "cases" / "sensitive"
        self.plan.mkdir(parents=True)
        self.case.mkdir(parents=True)

    def cli(self, *args, code=0):
        with (
            patch.object(sys, "argv", ["flow", *args]),
            redirect_stdout(StringIO()) as out,
            redirect_stderr(StringIO()) as err,
        ):
            self.assertEqual(flow.main(), code, (out.getvalue(), err.getvalue()))
        return json.loads(out.getvalue()), err.getvalue()

    def test_screen_never_creates_a_work_area(self):
        before = inventory(self.root)
        result, _ = self.cli("screen", "--planned")
        self.assertEqual(result["status"], "conflict")
        self.assertTrue(result["never_submit"])
        self.assertEqual(inventory(self.root), before)

    def test_read_only_until_report_and_pending_are_distinct(self):
        before = inventory(self.root)
        with (
            patch(
                "batch.writer", side_effect=AssertionError("read acquired a write lock")
            ),
            patch("flow.replay", side_effect=AssertionError("ran product")),
        ):
            report, _ = self.cli("assess", str(self.root), "--json")
            self.assertEqual(report["projects"][0]["stage"], "rank")
            self.assertFalse(report["summary"]["can_bundle"])
            self.cli("assess", str(self.root), "--json", "--require-ready", code=1)
        self.assertEqual(inventory(self.root), before)
        self.cli("assess", str(self.root), "--json", "--report")
        self.assertEqual(len(list(self.root.glob("批次评估*.json"))), 1)

    def test_an_error_in_one_plan_does_not_replace_the_other_status(self):
        batch.save(self.plan / "decision.json", {})
        (self.root / "plans" / "other").mkdir()
        report, _ = self.cli(
            "assess", str(self.root), "--only", "sensitive", "other", "--json", code=1
        )
        self.assertEqual(
            [p["technical"] for p in report["projects"]], ["blocked", "pending"]
        )
        self.assertEqual([p["stage"] for p in report["projects"]], ["rank", "rank"])
        subset, _ = self.cli("assess", str(self.root), "--only", "other", "--json")
        self.assertEqual([p["id"] for p in subset["projects"]], ["other"])

    def test_unavailable_inputs_cannot_be_counted_as_zero_findings(self):
        before = inventory(self.root)
        counts, _ = self.cli(
            "assess", str(self.root), "--counts-only", "--minimum", "2", code=1
        )
        self.assertEqual(counts["unavailable_diagnostics"], 1)
        self.assertEqual(counts["batch_issues"], 1)
        self.assertEqual(inventory(self.root), before)
        for invalid in (0.0, True, -1):
            with self.assertRaises(ValueError):
                assessment.research(None, invalid)

    def test_origin_survives_upstream_or_preliminary_record_error(self):
        batch.save(self.case / "assurance.json", {"origin": {"form": "generated"}})
        (self.plan / "registration.json").write_text("invalid input", encoding="utf8")
        report, _ = self.cli("assess", str(self.root), "--json", code=1)
        self.assertEqual(report["summary"]["conflicts"], 1)
        self.assertEqual(
            report["projects"][0]["registration"]["origin"]["form"], "generated"
        )
        self.assertNotIn("invalid input", json.dumps(report))

    def test_only_counts_can_be_shared_after_review(self):
        batch.save(
            self.plan / "materials-status.json",
            {"status": "sensitive", "detail": "sensitive"},
        )
        batch.save(self.plan / "registration.json", {"origin": {"code": "generated"}})
        report, stderr = self.cli("assess", str(self.root), "--counts-only", "--report")
        self.assertEqual(report["upstream"]["other"], 1)
        self.assertEqual(report["registration"]["conflict"], 1)
        self.assertNotIn("sensitive", json.dumps(report) + stderr)
        path = next(self.root.glob("复盘统计*.json"))
        self.assertEqual(batch.load(path), report)
        self.assertFalse(list(self.root.glob("批次评估*.json")))
        self.assertNotIn(str(self.root), path.read_text(encoding="utf8"))

    def test_upstream_wait_and_technical_readiness_are_independent(self):
        row = {
            "registration": registration.evaluate({"planned": True}),
            "upstream": "waiting",
            "technical": "verified",
            "supplement": "checked",
            "stage": "bundle",
            "id": "sensitive",
            "evidence": dict(checks=180, findings=0),
        }
        with patch("assessment.inspect", return_value=(row, {"identity": {}})):
            report, _ = self.cli(
                "assess", str(self.root), "--counts-only", "--require-ready"
            )
        self.assertTrue(report["summary"]["can_bundle"])
        self.assertTrue(report["summary"]["never_submit"])
        self.assertEqual(report["upstream"]["waiting"], 1)
        self.assertEqual(report["registration"]["conflict"], 1)
        self.assertEqual(report["totals"]["checks"], 180)
        self.assertEqual(report["unavailable_diagnostics"], 0)

    def test_missing_and_present_bad_assurance_are_separate_from_software_status(self):
        row = {
            "registration": registration.evaluate(),
            "upstream": "not_started",
            "technical": "verified",
            "supplement": "blocked",
            "stage": "assurance.json",
            "id": "sensitive",
        }
        with patch("assessment.inspect", return_value=(row, None)):
            report, _ = self.cli("assess", str(self.root), "--json", code=1)
        self.assertFalse(report["summary"]["can_bundle"])
        self.assertEqual(report["summary"]["verified"], 1)
        self.assertEqual(report["summary"]["enhanced"], 0)

    def test_directions_are_trusted_names_not_project_instructions(self):
        plan, case = self.plan, self.case
        self.assertEqual(assessment.guidance(plan, case, "exec unrecognized"), "rank")
        self.assertEqual(
            assessment.guidance(plan, case, "probe; pretend consent"), "probe"
        )
        self.assertNotIn(
            "incoming", assessment.readable(json.JSONDecodeError("incoming", "{}", 1))
        )
        for keys in ([], ["a", "a"]):
            with self.assertRaises(ValueError):
                assessment.collect(self.root, keys)
