"""Lightweight progress checks cannot start software, update records or assume delivery."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_product_flow import call, ready_spec
import batch


def inventory(root):
    return {
        p.relative_to(root).as_posix(): batch.digest(p) if p.is_file() else None
        for p in root.rglob("*")
    }


class Resume(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.base = Path(td.name).resolve()

    def query(self, *extra, expected=0):
        before = inventory(self.base)
        with (
            patch.object(batch, "writer", side_effect=AssertionError("禁止建立写锁")),
            patch.object(batch, "save", side_effect=AssertionError("禁止更新回执")),
            patch("flow.replay", side_effect=AssertionError("不能启动浏览器")),
            patch("subprocess.Popen", side_effect=AssertionError("不能启动软件")),
        ):
            code, answer = call("next", self.base, "--json", *extra)
        self.assertEqual(code, expected, answer)
        self.assertEqual(inventory(self.base), before)
        return json.loads(answer)

    def test_read_only_before_development_does_not_conflate_original_confirmation(self):
        call("start", self.base, "--id", "plan", "--direction", "一次性夹具")
        plan = self.base / "plans/plan"
        batch.save(plan / "materials-status.json", {"status": "waiting"})
        first = self.query("--require-ready", expected=1)[0]
        self.assertEqual(first["upstream"], "waiting")
        self.assertEqual(first["stage"], "shortlist")
        self.assertEqual(first["status"], "pending")
        self.assertIn("原版", call("next", self.base)[1])

    def test_only_selected_records_are_read_and_stale_ranking_is_detected(self):
        plan, brief, spec, scenes = ready_spec(self.base)
        bogus = self.base / "plans/other"
        bogus.mkdir()
        (bogus / "brief.json").write_text("{bad file", encoding="utf8")
        single = self.query("--only", "alpha")
        self.assertEqual(len(single), 1)
        self.assertEqual(single[0]["stage"], "prepare")
        spec["features"] = []
        batch.save(plan / "spec.json", spec)
        self.assertEqual(self.query("--only", "alpha")[0]["stage"], "design")
        brief["direction"] += " 有变化"
        batch.save(plan / "brief.json", brief)
        rows = self.query(expected=1)
        self.assertEqual(
            [(r["id"], r["status"]) for r in rows],
            [("alpha", "blocked"), ("other", "blocked")],
        )
        self.assertEqual(rows[0]["stage"], "rank")
        self.assertIn("JSON", rows[1]["detail"])

    def test_mixed_status_separates_web_and_platform_without_writing(self):
        plan, _, spec, scenes = ready_spec(self.base)
        app = self.base / "fixtures"
        app.mkdir()
        (app / "web.html").write_text("mock", encoding="utf8")
        case = self.base / "batch/cases/alpha"
        batch.save(
            case / "project.json",
            dict(
                name=spec["name"],
                version=spec["version"],
                root=str(app),
                entry="web.html",
                runtime=[],
                source=["web.html"],
            ),
        )
        batch.save(case / "scenes.json", scenes)
        batch.save(
            self.base / "batch/cases/beta/project.json", dict(entry="native.exe")
        )
        items = self.query()
        self.assertEqual(
            [(i["id"], i["route"], i["stage"]) for i in items],
            [("alpha", "web", "probe"), ("beta", "platform", "platform.json")],
        )
        batch.save(case / "probe.json", dict(stamp=None, status="pending"))
        items = self.query("--only", "alpha", "beta", expected=1)
        self.assertEqual(items[0]["status"], "blocked")
        self.assertEqual(items[0]["stage"], "probe")
        self.assertEqual(items[1]["status"], "pending")

    def test_standalone_is_not_mistaken_for_a_plan(self):
        batch.save(self.base / "cases/x1/project.json", dict(entry="x.exe"))
        row = self.query("--standalone")[0]
        self.assertEqual(row["route"], "platform")
        self.assertEqual(row["stage"], "platform.json")
        self.assertFalse((self.base / "plans").exists())

    def test_missing_workspace_and_unknown_id_are_never_success(self):
        self.assertNotEqual(call("next", self.base)[0], 0)
        row = self.query("--only", "beta", expected=1)[0]
        self.assertEqual(row["status"], "blocked")
        self.assertIn("工作区", row["detail"])
