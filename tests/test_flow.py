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
