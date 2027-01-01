"""Verify comparison accounting and child-process isolation without an installed skill."""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ENTRY = Path(__file__).resolve().parents[1] / "evals" / "recheck.py"
spec = importlib.util.spec_from_file_location("recheck", ENTRY)
recheck = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recheck)


class Comparison(unittest.TestCase):
    def test_method_count_is_independent_of_subtests_and_error_wins(self):
        class Example(unittest.TestCase):
            def many(self):
                for i in range(4):
                    with self.subTest(index=i):
                        self.fail("one method")

            def mixed(self):
                self.many()
                with self.subTest(index=4):
                    raise TypeError("sensitive context")

            def omitted(self):
                self.skipTest("not available")

            def ok(self):
                self.assertTrue(True)

        for method, expected in (
            ("many", ("failure", None)),
            ("mixed", ("error", "TypeError")),
            ("omitted", ("skipped", None)),
            ("ok", ("passed", None)),
        ):
            with self.subTest(method=method):
                self.assertEqual(recheck.measure(Example(method)), expected)

    def test_only_assertions_pair_and_baseline_findings_do_not_fail_candidate(self):
        def report(old, new):
            return {
                "baseline": {"counts": recheck.counts(old)},
                "candidate": {"counts": recheck.counts(new)},
                "comparison": recheck.paired(
                    [
                        {"baseline": x, "candidate": y}
                        for x, y in zip(old, new, strict=True)
                    ]
                ),
            }

        old = ["failure", "passed", "error"]
        new = ["passed"] * 3
        result = report(old, new)
        self.assertEqual(
            result["comparison"],
            {
                "paired": 2,
                "improved": 1,
                "regressed": 0,
                "both_passed": 1,
                "both_failed": 0,
                "unpaired": 1,
            },
        )
        self.assertEqual(recheck.exit_code(result), 0)
        worse = report(old, ["failure", "failure", "passed"])
        self.assertEqual(worse["comparison"]["regressed"], 1)
        self.assertEqual(worse["comparison"]["both_failed"], 1)
        self.assertEqual(recheck.exit_code(worse), 1)
        for outcome in ("skipped", "missing", "error"):
            self.assertEqual(recheck.exit_code(report(old, [*new[:2], outcome])), 2)

    def test_product_suite_is_separate_and_reproducible(self):
        current = Path(__file__).resolve().parents[1] / recheck.SKILL
        result = recheck.compare(current, current, "product")
        self.assertEqual(result["selected"], 14)
        self.assertEqual(result["comparison"]["both_passed"], 14, result["cases"])
        self.assertEqual(result["candidate"]["controls"]["passed"], 4)
        self.assertEqual(result["candidate"]["regressions"]["passed"], 10)
        self.assertTrue(
            all(c["id"].startswith("test_discovery.") for c in result["cases"])
        )
        with self.assertRaises(ValueError):
            recheck.compare(current, current, "../not-a-suite")

    def test_missing_version_is_never_a_failed_assertion(self):
        with (
            tempfile.TemporaryDirectory() as td,
            patch.object(recheck, "execute") as run,
        ):
            report = recheck.compare(Path(td), Path(td) / "missing")
        run.assert_not_called()
        self.assertEqual(report["comparison"]["paired"], 0)
        self.assertEqual(report["baseline"]["counts"]["missing"], report["selected"])
        self.assertEqual(report["candidate"]["counts"]["failure"], 0)
        self.assertEqual(recheck.exit_code(report), 2)

    def test_self_comparison_runs_twice_using_one_snapshot_and_whitelist(self):
        with tempfile.TemporaryDirectory() as td:
            skill = Path(td)
            outcome = dict.fromkeys(recheck.METHODS, ("passed", None))
            with (
                patch.object(
                    recheck, "snapshot", return_value=("1.0", {"batch.py": b""})
                ) as capture,
                patch.object(recheck, "execute", return_value=outcome) as run,
            ):
                report = recheck.compare(skill, skill)
        capture.assert_called_once()
        self.assertEqual(run.call_count, 2)
        first, second = run.call_args_list
        self.assertEqual(first, second)
        self.assertEqual(
            set(first.args[1]), {"test_flow.py", "test_research_alignment.py"}
        )
        self.assertEqual(report["comparison"]["both_passed"], report["selected"])
        self.assertEqual(report["comparison"]["improved"], 0)

    def test_cli_does_not_mix_modules_or_expose_exception_messages_and_paths(self):
        with tempfile.TemporaryDirectory() as td:
            baseline = Path(td).resolve() / "旧版 仅测试"
            scripts = baseline / "scripts"
            scripts.mkdir(parents=True)
            (baseline / "SKILL.md").write_text(
                '---\nname: software-copyright-batch\nmetadata:\n  version: "0.1"\n---\n',
                encoding="utf8",
            )
            (scripts / "batch.py").write_text(
                'print(__file__)\nraise RuntimeError("private-sentinel")\n',
                encoding="utf8",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    "-X",
                    "utf8",
                    "-B",
                    str(ENTRY),
                    "--baseline",
                    str(baseline),
                    "--json",
                ],
                cwd=td,
                check=False,
                capture_output=True,
                encoding="utf8",
                timeout=120,
            )
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual(result.stderr, "")
            self.assertNotIn("private-sentinel", result.stdout)
            self.assertNotIn("scb-check-", result.stdout)
            self.assertNotIn(baseline.name, result.stdout)
            self.assertEqual([p.name for p in scripts.iterdir()], ["batch.py"])
        report = json.loads(result.stdout)
        self.assertEqual(report["baseline"]["version"], "0.1")
        self.assertEqual(report["baseline"]["counts"]["error"], 16)
        self.assertTrue(
            all(c["baseline_exception"] == "RuntimeError" for c in report["cases"])
        )
        self.assertEqual(report["candidate"]["regressions"]["passed"], 11)
        self.assertEqual(report["candidate"]["controls"]["passed"], 5)
        self.assertEqual(len({row["id"] for row in report["cases"]}), 16)
        self.assertEqual(report["comparison"]["improved"], 0)
