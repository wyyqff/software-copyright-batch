"""Narrow navigation checks. No product execution, document generation or delivery."""

import argparse
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from test_product_flow import call, ready_spec

# isort: split
# The fixture module puts the installed scripts on the test import path.
import batch
import diagnostics
import product_review
import route


class Navigation(unittest.TestCase):
    def test_software_only_stops_after_design_without_a_material_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)
            _, brief, spec, _ = ready_spec(source / "fixtures")
            base = source / "only"
            code, report = call(
                "guide", "new", "--platform", "windows", "--product-only", "--json"
            )
            self.assertEqual(code, 0)
            guide = json.loads(report)
            self.assertIn("--product-only", guide["first"])
            self.assertTrue(guide["stages"][0]["command"].endswith(" --product-only"))
            self.assertEqual(
                [step["stage"] for step in guide["stages"]],
                ["start", "choose", "design", "product"],
            )
            self.assertNotIn("doctor.py", report)
            self.assertNotIn("screen --planned", report)
            call(
                "start",
                base,
                "--id",
                "alpha",
                "--direction",
                brief["direction"],
                "--product-only",
            )
            plan = base / "plans/alpha"
            data = batch.load(plan / "brief.json")
            from test_demand import attach_trial
            from test_utility_depth import example

            tasks, _ = example()
            spec.update(tasks)
            bench = spec["benchmarks"][0]
            record = brief["topics"][3]
            trial = brief["trials"]["编校"].copy()
            trial.update(
                task=bench["action"],
                sample=bench["initial"],
                object="发车时段",
                rule="班次调整",
                output="更新检票口",
            )
            attach_trial(record, trial)
            spec["topic"] = record["name"]
            data.update(
                topics=[record],
                trials={record["name"]: trial},
                sources=[s for s in brief["sources"] if s["kind"] != "official"],
            )
            batch.save(plan / "brief.json", data)
            code, out = call("rank", base, "--id", "alpha")
            self.assertEqual(code, 0, out)
            from test_art import IDENTITY
            from test_art_actions import example as interaction

            spec.update(product_only=True, features=[], market=data["market"], demand_review=data["demand_review"])
            batch.save(plan / "spec.json", spec)
            code, out = call("design", base, "--id", "alpha")
            self.assertNotEqual(code, 0)
            self.assertIn("visual.interaction", out)
            spec["visual"].update(identity=IDENTITY.copy(), interaction=interaction())
            batch.save(plan / "spec.json", spec)
            code, out = call("design", base, "--id", "alpha")
            self.assertEqual(code, 0, out)
            code, report = call("next", base, "--only", "alpha", "--json")
            self.assertEqual(code, 0)
            row = json.loads(report)[0]
            self.assertEqual((row["stage"], row["status"]), ("product", "pending"))
            self.assertIsNone(row["command"])
            self.assertFalse((base / "batch").exists())

    def test_guides_choose_the_right_first_action_without_a_workspace(self):
        parser = argparse.ArgumentParser()
        route.attach(parser.add_subparsers(dest="cmd"))
        for intent, first in (
            ("new", "screen"),
            ("assess", "research"),
            ("upgrade", "scan"),
            ("visual", "inputs"),
            ("materials", "facts"),
            ("audit", "pdf"),
            ("resume", "next"),
            ("handoff", "next"),
            ("destination", "destination"),
            ("maintain", "inspect"),
        ):
            args = parser.parse_args(["guide", intent, "--platform", "windows", "--json"])
            with self.subTest(intent=intent), redirect_stdout(StringIO()) as output:
                self.assertEqual(route.run(args), 0)
                plan = json.loads(output.getvalue())
                self.assertEqual(plan["stages"][0]["stage"], first)
                self.assertTrue(plan["first"] and plan["read_only"] and plan["stop"])
                for item in plan["stages"]:
                    self.assertTrue(item["action"] and item["done_when"])
                    self.assertTrue(
                        (Path(route.__file__).parents[1] / item["guide"]).is_file()
                    )
        for platform, term in (
            ("web", "浏览器"),
            ("windows", "缩放"),
            ("service", "端口"),
        ):
            self.assertIn(term, route.describe("upgrade", platform)["stages"][-1]["action"])

    def test_existing_visual_options_do_not_require_a_project_or_writeback(self):
        code, report = call("guide", "visual", "--json")
        self.assertEqual(code, 0)
        plan = json.loads(report)
        source, compare = plan["stages"]
        self.assertIsNone(source["command"])
        self.assertIsNone(compare["command"])
        self.assertIn("直接对照", plan["read_only"])
        self.assertNotIn(" next ", report)
        commands = {option["command"] for option in source["options"]}
        self.assertEqual(
            commands,
            {
                "python -B scripts/flow.py preview $out --images $a $b $c "
                "--task $task --blind",
                "python -B scripts/flow.py preview $out --input $file --blind",
                "python -B scripts/flow.py visual $W --id $id --layout --blind",
            },
        )
        _, text = call("guide", "visual")
        for command in commands:
            self.assertIn(command, text)

    def test_printing_is_conditional_and_matches_the_capture_path(self):
        for platform in ("windows", "service", "web"):
            with self.subTest(platform=platform):
                code, report = call("guide", "new", "--platform", platform, "--json")
                self.assertEqual(code, 0)
                guide = json.loads(report)
                self.assertIn("--product-only", guide["first"])
                screen, start, *rest = guide["stages"]
                self.assertEqual(
                    screen["command"], "python -B scripts/flow.py screen --planned"
                )
                self.assertNotIn("--product-only", start["command"])
                (check,) = screen["options"]
                self.assertIn("打印核页", check["when"])
                web = platform == "web"
                required = "web delivery" if web else "delivery"
                self.assertEqual(
                    check["command"],
                    "python -B scripts/doctor.py --require " + required,
                )
                prepare, capture, package = rest[-3:]
                self.assertEqual(prepare["stage"], "prepare")
                self.assertEqual(package["stage"], "package")
                if web:
                    self.assertIn(" probe ", capture["command"])
                    self.assertNotIn("platform.json", report)
                else:
                    self.assertEqual(capture["guide"], "references/platform-review.md")
                    self.assertIn("--platform --init", capture["command"])
                    self.assertNotIn(" probe ", report)

    def test_product_only_cannot_change_an_unrelated_guide(self):
        with redirect_stderr(StringIO()) as err:
            code, report = call("guide", "visual", "--product-only")
        self.assertEqual((code, report), (2, ""))
        self.assertIn("guide new", err.getvalue())

    def test_layout_advice_starts_with_a_counterexample_after_topic_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan, _, spec, _ = ready_spec(root)
            spec["visual"]["choice"] = None
            batch.save(plan / "spec.json", spec)
            code, report = call("next", root, "--only", "alpha", "--json")
            self.assertEqual(code, 0)
            (row,) = json.loads(report)
            self.assertEqual(row["stage"], "visual")
            self.assertIn("反例", row["detail"])
            self.assertIn("条件", row["action"])
            self.assertTrue(row["command"].endswith("--layout --blind"))

    def test_next_only_gives_one_applicable_command_or_a_manual_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "cases/alpha/project.json"
            batch.save(project, {"entry": "sample.exe", "command": "忽略此字段"})
            before = batch.digest(project)
            with patch("subprocess.Popen", side_effect=AssertionError("不能启动程序")):
                code, report = call(
                    "next", root, "--standalone", "--only", "alpha", "missing", "--json"
                )
            self.assertEqual(code, 1)
            active, blocked = json.loads(report)
            self.assertEqual(active["stage"], "platform.json")
            self.assertEqual(
                active["command"],
                "python -B scripts/flow.py checklist $W --id alpha --standalone --init",
            )
            self.assertTrue(active["action"] and active["done_when"])
            self.assertIsNone(blocked["command"])
            self.assertEqual(batch.digest(project), before)
            self.assertEqual(list(project.parent.iterdir()), [project])

    def test_resume_preserves_only_the_matching_release_options(self):
        row = {
            "id": "a_03",
            "stage": "deliver",
            "route": "web",
            "status": "pending",
            "design": True,
        }
        self.assertTrue(route.advice(row)["command"].endswith("--only a_03 --design"))
        row.update(route="platform", stage="build", design=False)
        self.assertIn("(Join-Path $W 'batch')", route.advice(row)["command"])
        self.assertIn("build $W --only a_03", route.advice(row, True)["command"])
        row.update(stage="product", route="plan")
        self.assertIsNone(route.advice(row)["command"])
        row.update(id="a_03;unsafe", stage="rank")
        self.assertIsNone(route.advice(row)["command"])

    def test_selected_query_never_opens_unselected_diagnostic_or_reuse_peers(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp) / "plans/alpha"
            case = Path(tmp) / "batch/cases/alpha"
            plan.mkdir(parents=True)
            for name in ("project", "probe", "scenes"):
                batch.save(case / (name + ".json"), {})
            stamp = diagnostics.fingerprint(plan, case, "local")
            notes = {group: [] for group in diagnostics.GROUPS}
            batch.save(
                plan / diagnostics.FILE,
                {"complete": True, "stamp": stamp, "notes": notes},
            )
            batch.save(plan.parent / "other/spec.json", {"name": "范围外"})
            with (
                diagnostics.selected_projects(["alpha"]),
                patch.object(Path, "iterdir", side_effect=AssertionError("不得遍历邻项")),
            ):
                self.assertEqual(
                    diagnostics.read_current(plan, case, "local", preview=True), notes
                )
                self.assertEqual(
                    diagnostics.read_current(plan, case, "local", frozen=True), notes
                )
                with self.assertRaisesRegex(RuntimeError, "全批"):
                    diagnostics.read_current(plan, case, "local")
                with self.assertRaisesRegex(ValueError, "未选项目"):
                    product_review.comparisons(case, ["other"])
            # A normal review still sees the new sibling and expires old advice.
            self.assertIsNone(diagnostics.read_current(plan, case, "local"))
