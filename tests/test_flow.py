"""Exercise the same interface used by Codex; test inputs stay in temporary folders."""

import contextlib
from datetime import date
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import batch
import flow
from replay import check_plan, local_request


class Lifecycle(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.base = Path(td.name).resolve()
        self.root = self.base / "新 产品"
        self.root.mkdir()
        (self.root / "启动.html").write_text("<p>hello</p>", encoding="utf8")
        (self.root / "a.css").write_text("p{color:blue}", encoding="utf8")
        self.plan = self.begin("alpha")

    def begin(self, key):
        with contextlib.redirect_stdout(io.StringIO()):
            flow.start(self.base, key, "方向")
        plan = self.base / "plans" / key
        data = batch.load(plan / "brief.json")
        for item, site in zip(
            data["sources"],
            ["www.ncac.gov.cn", "github.com", "github.com", "example.org"],
        ):
            item.update(url=f"https://{site}/a/b", finding="test")
        for i, item in enumerate(data["topics"]):
            item.update(
                name=chr(65 + i), reason="reason", scores=[20 - i, 10, 10, 4, 5, 6, 7]
            )
        batch.save(plan / "brief.json", data)
        return plan

    def setup_project(self):
        selected = flow.rank(self.base, self.plan)
        spec = {
            k: k
            for k in [
                "name",
                "users",
                "data",
                "design",
                "layout",
                "architecture",
                "difference",
                "license_review",
            ]
        }
        features = list("abcdefgh")
        spec.update(topic=selected, features=features, version="V1")
        batch.save(self.plan / "spec.json", spec)
        with contextlib.redirect_stdout(io.StringIO()):
            flow.prepare(self.base, self.plan, self.root)
        c = self.base / "batch/cases/alpha"
        cfg = batch.load(c / "project.json")
        cfg.update(
            entry="启动.html",
            source=["启动.html", "a.css"],
            selection=["启动.html", "a.css"],
            handoff="离线",
        )
        cfg["checks"].update(
            tested_build_sha256=batch.digest(self.root / "启动.html"),
            smoke_test="ok",
            rule_review="abc",
            development_record="test",
        )
        cfg["fields"].update(
            软件分类="测试",
            编程语言="HTML",
            开发目的="test",
            软件的主要功能="功能演示" * 130,
            软件的技术特点="test",
        )
        cfg["fields"]["面向领域 / 行业"] = "test"
        cfg["manual"] = {
            k: k for k in ["intro", "features", "requirements", "faq", "glossary"]
        }
        cfg["manual"]["chapters"] = []
        scenes = []
        for n in range(3):
            image = f"{n}.png"
            scenes.append(
                dict(
                    file=image,
                    flow=str(n),
                    features=features[n::3],
                    steps=[dict(action="reload")],
                    checks=[dict(selector="p", text="hello")],
                )
            )
            cfg["manual"]["chapters"].append(
                dict(title=str(n), body=f"read {n}", image=image, evidence="启动.html")
            )
            p = Image.new("RGB", (650, 320), "white")
            ImageDraw.Draw(p).rectangle((30, 31, n + 530, 201), fill="gray")
            p.save(c / "images" / image)
        batch.save(c / "project.json", cfg)
        batch.save(c / "scenes.json", scenes)
        self.case = c

        def substitute_browser(root, entry, scenes, case=None):
            pics = {}
            runs = []
            for w, h, dpr in flow.SIZES:
                for scene in scenes:
                    key = ("images/" if w == 1440 else f"screens/{w}-") + scene["file"]
                    original = c / "images" / scene["file"]
                    if w != 1440:
                        (c / "screens").mkdir(exist_ok=True)
                        (c / key).write_bytes(original.read_bytes())
                    pics[key] = batch.digest(original)
                    runs.append(
                        dict(
                            scene=scene["file"],
                            viewport=[w, h, dpr],
                            checks=len(scene["checks"]),
                        )
                    )
            return dict(proof=pics, replay=runs)

        mock = patch.object(flow, "replay", side_effect=substitute_browser)
        self.browser = mock.start()
        self.addCleanup(mock.stop)
        flow.probe(self.base, self.plan, c)
        review = {
            k: k
            for k in [
                "first_pass",
                "second_pass",
                "regression",
                "manual_review",
                "privacy",
                "policy_limit",
            ]
        }
        review.update(
            issues=[],
            vision=flow.VISION,
            probe=batch.digest(c / "probe.json"),
            material=batch.digest(c / "project.json"),
        )
        batch.save(c / "review.json", review)

    def release(self):
        return flow.release(self.base, self.plan, self.case, "draft")

    def test_rank_and_history(self):
        self.assertEqual(flow.rank(self.base, self.plan), "A")
        self.assertEqual(flow.rank(self.base, self.begin("beta")), "B")
        with self.assertRaises(ValueError):
            flow.start(self.base, "alpha", "other")

    def test_ranking_veto_and_template(self):
        path = self.plan / "brief.json"
        data = batch.load(path)
        data["topics"][0]["exclude"] = "requires unavailable device"
        data["topics"][1]["scores"] = [20, 20, 0, 15, 10, 10, 10]
        batch.save(path, data)
        self.assertEqual(flow.rank(self.base, self.plan), "C")
        p = self.plan / "spec.json"
        spec = batch.load(p)
        self.assertEqual(len(spec["benchmarks"]), 3)
        batch.save(p, dict(spec, name="local edit"))
        flow.rank(self.base, self.plan)
        self.assertEqual(batch.load(p)["name"], "local edit")

    def test_writer_excludes_competing_publishers(self):
        with batch.writer(self.plan):
            with self.assertRaises(ValueError), batch.writer(self.plan):
                self.fail("parallel entry")
        with batch.writer(self.plan):
            self.assertTrue(self.plan.is_dir())

    def test_dashboard_states_and_escaping(self):
        self.setup_project()
        self.update_material(
            lambda c: c["manual"]["chapters"][1].update(title="<script>bad()</script>")
        )
        self.release()
        self.begin("beta")
        args = [
            "flow",
            "status",
            str(self.base),
            "--mode",
            "draft",
            "--report",
            "--require-ready",
        ]

        def status():
            with (
                patch.object(sys, "argv", args),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                return flow.main()

        self.assertEqual(status(), 1)
        report = self.base / "验收工作台-draft.json"
        self.assertEqual(
            [p["status"] for p in batch.load(report)["projects"]],
            ["verified", "pending"],
        )
        text = report.with_suffix(".html").read_text(encoding="utf8")
        self.assertNotIn("<script>", text)
        self.assertIn("&lt;script&gt;", text)
        self.assertEqual(text.count(" download>"), 1)
        args.extend(["--only", "alpha"])
        self.assertEqual(status(), 0)
        out = self.base / batch.load(report)["projects"][0]["archive"]
        out.write_bytes(b"damaged")
        self.assertEqual(status(), 1)
        self.assertEqual(batch.load(report)["summary"]["blocked"], 1)
        self.assertNotIn(
            " download>", report.with_suffix(".html").read_text(encoding="utf8")
        )

    def test_cannot_report_on_active_release(self):
        self.setup_project()
        self.release()
        args = ["flow", "status", str(self.base), "--mode", "draft", "--report"]
        with (
            batch.writer(self.plan),
            patch.object(sys, "argv", args),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(flow.main(), 1)
        report = self.base / "验收工作台-draft.json"
        self.assertEqual(batch.load(report)["summary"]["blocked"], 1)

    def test_compare_archive_screens_against_probe(self):
        self.setup_project()
        self.release()
        img = self.case / "images/0.png"
        img.write_bytes((self.case / "images/1.png").read_bytes())
        probe = self.case / "probe.json"
        data = batch.load(probe)
        data["proof"]["images/0.png"] = batch.digest(img)
        batch.save(probe, data)
        audit = self.case / "review.json"
        batch.save(audit, dict(batch.load(audit), probe=batch.digest(probe)))
        path = self.plan / "release-draft.json"
        batch.save(
            path,
            dict(
                batch.load(path),
                evidence=flow.snapshot(self.case),
                review=batch.digest(audit),
            ),
        )
        with self.assertRaisesRegex(ValueError, "图文核对失败"):
            flow.inspect_project(self.base, self.plan, self.case, "draft")

    @patch("sys.stdout", new_callable=io.StringIO)
    def test_diagnostics_never_reuse_stale_or_failed_results(self, _stdout):
        self.setup_project()
        d = flow.diagnostics
        args = (self.base, self.plan, self.case, flow.inputs)
        stamp = batch.load(self.case / "probe.json")["stamp"]
        with patch.object(
            d.ui_review,
            "examine",
            return_value=dict(
                complete=True,
                errors=[],
                inspected=["start"],
                findings=[dict(id="U01", title="control", location="<a>", fix="test")],
            ),
        ):
            d.run(*args)
            notes = d.read_current(self.plan, self.case, stamp)
            self.assertIn("<a>", notes["界面"][0])
            batch.save(self.plan / "research-notes.json", {})
            self.assertIsNone(d.read_current(self.plan, self.case, stamp))
            d.run(*args)
        with patch.object(
            d.ui_review, "examine", return_value=dict(complete=False, errors=["failed"])
        ):
            with self.assertRaisesRegex(ValueError, "界面检查未完成"):
                d.run(*args)
        self.assertIsNone(d.read_current(self.plan, self.case, stamp))

    def test_report_gives_recovery_for_damaged_decision(self):
        batch.save(self.plan / "decision.json", {})
        args = ["flow", "status", str(self.base), "--report", "--require-ready"]
        with patch.object(sys, "argv", args), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(flow.main(), 1)
        page = (self.base / "验收工作台-native.html").read_text(encoding="utf8")
        self.assertIn("选题记录不完整", page)
        self.assertNotIn(" download>", page)

    def test_spec_and_scene_alignment(self):
        self.setup_project()
        path = self.plan / "spec.json"
        bad = [
            dict(
                flow=x,
                initial="test",
                expected="check",
                failure="error",
                action="press",
            )
            for x in ("A", "B", "C")
        ]
        batch.save(path, dict(batch.load(path), benchmarks=bad))
        with self.assertRaisesRegex(ValueError, "回放流程"):
            flow.inputs(self.base, self.plan, self.case)

    def test_reject_bad_research(self):
        p = self.plan / "brief.json"
        data = batch.load(p)
        for bad in [
            "https://ncac.gov.cn.example.org/x",
            "file:///abc",
            "https://private.invalid",
        ]:
            data["sources"][0]["url"] = bad
            batch.save(p, data)
            with self.assertRaises(ValueError):
                flow.rank(self.base, self.plan)
        batch.save(p, dict(data, reviewed_on=date.min.isoformat()))
        with self.assertRaisesRegex(ValueError, "调研日期"):
            flow.rank(self.base, self.plan)

    def test_release_and_resume(self):
        self.setup_project()
        self.assertIn("built", self.release())
        self.assertIn("unchanged", self.release())
        self.assertIn("已复测", flow.progress(self.base, self.plan, self.case, "draft"))
        self.assertEqual(self.browser.call_count, 3)
        receipt = batch.load(self.plan / "release-draft.json")
        self.assertEqual(receipt["audit"]["chapters"], 3)
        self.assertEqual(len(receipt["unpacked"]), len(flow.SIZES) * 3)
        out = self.base / "outputs/草稿包" / receipt["file"]
        out.write_bytes(b"modify")
        with self.assertRaisesRegex(ValueError, "覆盖"):
            self.release()
        self.assertEqual(out.read_bytes(), b"modify")

    def test_invalidates_non_entry_file(self):
        self.setup_project()
        (self.root / "a.css").write_text("p{color:red}")
        with self.assertRaisesRegex(ValueError, "重新 probe"):
            self.release()

    def test_failed_unpack_not_delivered(self):
        self.setup_project()
        self.browser.side_effect = ValueError("broken app")
        with self.assertRaisesRegex(ValueError, "broken app"):
            self.release()
        self.assertFalse((self.base / "outputs").exists())

    def test_failed_retry_invalidates_receipt(self):
        self.setup_project()
        self.release()
        original = self.browser.side_effect
        self.browser.side_effect = ValueError("broken app")
        with self.assertRaises(ValueError):
            self.release()
        self.assertNotIn(
            "已复测", flow.progress(self.base, self.plan, self.case, "draft")
        )
        self.browser.side_effect = original
        self.release()
        self.assertIn("已复测", flow.progress(self.base, self.plan, self.case, "draft"))
        self.browser.side_effect = ValueError("broken app")
        with self.assertRaises(ValueError):
            flow.probe(self.base, self.plan, self.case)
        with self.assertRaisesRegex(ValueError, "probe"):
            self.release()

    def test_other_history_cannot_poison_a_release(self):
        self.setup_project()
        other = self.begin("other")
        flow.rank(self.base, other)
        batch.save(other / "spec.json", {})
        self.release()
        (other / "decision.json").write_text("{")
        self.release()

    def test_discovery_skips_v2_workspace(self):
        import shutil

        root = self.base / "another"
        root.mkdir()
        shutil.copytree(self.base / "plans", root / "plans")
        (root / "outputs").mkdir()
        self.assertNotIn("another", [r["目录"] for r in batch.plan(self.base)])
        self.assertEqual(batch.plan(root), [])

    def update_material(self, change):
        path = self.case / "project.json"
        cfg = batch.load(path)
        change(cfg)
        batch.save(path, cfg)
        review = self.case / "review.json"
        batch.save(review, dict(batch.load(review), material=batch.digest(path)))

    def test_reject_reordered_images(self):
        self.setup_project()

        def swap(cfg):
            a, b = cfg["manual"]["chapters"][:2]
            a["image"], b["image"] = b["image"], a["image"]

        self.update_material(swap)
        with self.assertRaisesRegex(ValueError, "顺序"):
            self.release()

    def test_change_during_unpack(self):
        self.setup_project()
        real = self.browser.side_effect

        def race(*args):
            result = real(*args)
            self.update_material(lambda cfg: cfg["manual"].update(intro="changed"))
            return result

        self.browser.side_effect = race
        with self.assertRaisesRegex(ValueError, "变化"):
            self.release()
        self.assertFalse((self.base / "outputs").exists())

    def test_damaged_receipt_rejected(self):
        self.setup_project()
        self.release()
        path = self.plan / "release-draft.json"
        original = batch.load(path)
        for change in [
            dict(mode="word"),
            dict(unpacked=[]),
            dict(audit={}),
            dict(file="wrong.zip"),
        ]:
            batch.save(path, dict(original, **change))
            with self.assertRaises(ValueError):
                flow.progress(self.base, self.plan, self.case, "draft")

    def test_crash_between_publish_and_receipt(self):
        self.setup_project()
        real_save = batch.save

        def interrupt(path, data):
            if path.name == "release-draft.json" and data.get("status") == "verified":
                raise OSError("power loss")
            return real_save(path, data)

        with (
            patch.object(flow, "save", side_effect=interrupt),
            self.assertRaises(OSError),
        ):
            self.release()
        self.assertNotIn(
            "已复测", flow.progress(self.base, self.plan, self.case, "draft")
        )
        self.release()
        self.assertIn("已复测", flow.progress(self.base, self.plan, self.case, "draft"))

    def test_crash_between_staging_and_state(self):
        self.setup_project()
        real_save = batch.save

        def interrupt(path, data):
            if path.name == "draft.json":
                raise OSError("power loss")
            return real_save(path, data)

        with (
            patch.object(batch, "save", side_effect=interrupt),
            self.assertRaises(OSError),
        ):
            self.release()
        self.release()
        self.assertIn("已复测", flow.progress(self.base, self.plan, self.case, "draft"))

    def test_reject_failed_replay_evidence(self):
        self.setup_project()
        self.browser.side_effect = lambda *args: dict(replay=[], proof={})
        with self.assertRaisesRegex(ValueError, "解压"):
            self.release()

    def test_reject_incomplete_replay(self):
        self.setup_project()
        p = self.case / "probe.json"
        batch.save(p, dict(batch.load(p), proof={}, replay=[]))
        a = self.case / "review.json"
        batch.save(a, dict(batch.load(a), probe=batch.digest(p)))
        with self.assertRaisesRegex(ValueError, "证据不全"):
            self.release()

    def test_reject_stale_review(self):
        self.setup_project()
        (self.case / "images/0.png").write_bytes(b"other")
        with self.assertRaisesRegex(ValueError, "验收图"):
            self.release()

    def test_scene_coverage_and_offline_routes(self):
        self.setup_project()
        with self.assertRaises(ValueError):
            check_plan(batch.load(self.case / "scenes.json")[:2], list("abcdefgh"))
        self.assertTrue(local_request((self.root / "启动.html").as_uri(), self.root))
        self.assertFalse(local_request((self.base / "other").as_uri(), self.root))
        self.assertFalse(local_request("https://example.org", self.root))
        self.assertFalse(local_request("file://example.org/abc", self.root))

    def test_batch_failure_isolation(self):
        self.setup_project()
        self.begin("beta")
        with (
            patch.object(
                sys, "argv", ["flow", "run", str(self.base), "--mode", "draft"]
            ),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(flow.main(), 1)
        self.assertEqual(
            [r["status"] for r in batch.load(self.base / "last-run.json")],
            ["ok", "blocked"],
        )


if __name__ == "__main__":
    unittest.main()
