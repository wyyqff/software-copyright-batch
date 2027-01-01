"""Independent V4 samples must restore an observed result in the same browser."""

import copy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_recovery import PAGE, scenario
import replay
import scope_review


def sample_scenes():
    scenes, _ = scenario()
    for scene in scenes:
        scene["features"] = ["计算件数"]
        q = scene["checks"][0]
        q["feature"] = "计算件数"
        if "contains" in q:
            q["text"] = q.pop("contains")
    return scenes


def candidates(scenes):
    return scope_review.sample_candidates(scenes, replay.samples(scenes))


class SampleClaim(unittest.TestCase):
    def test_derive_from_existing_checks_without_mutating_the_plan(self):
        scenes = sample_scenes()
        before = copy.deepcopy(scenes)
        (item,) = candidates(scenes)["boxes"]
        self.assertEqual(item["selector"], "#result")
        self.assertEqual(item["field"], "text")
        self.assertEqual(item["value"], "12 件")
        self.assertEqual(item["before"], "change.png")
        self.assertEqual(item["after"], "restore.png")
        self.assertEqual(scenes, before)
        self.assertEqual(scope_review.sample_candidates(scenes, {}), {})

    def test_same_value_unchanged_alert_and_visual_only_do_not_count(self):
        for kind in (
            "equal",
            "contains",
            "aux",
            "rejected",
            "visual",
            "duplicate",
            "retype",
            "missing",
            "undo_key",
            "paste",
            "type",
        ):
            scenes = sample_scenes()
            last = scenes[-1]
            q = last["checks"][0]
            if kind == "equal":
                scenes[1]["checks"][0]["text"] = "12 件"
            elif kind == "contains":
                q["contains"] = q.pop("text")
            elif kind == "aux":
                q.pop("feature")
            elif kind == "rejected":
                q["trial"] = "rejected"
            elif kind == "visual":
                last["visual_only"] = True
            elif kind == "duplicate":
                last["steps"] *= 2
            elif kind == "retype":
                last["steps"].append(dict(action="fill", selector="#qty", value="6"))
            elif kind in ("undo_key", "paste", "type"):
                last["steps"].append(
                    dict(
                        action="press",
                        selector="#qty",
                        value={
                            "undo_key": "Control+z",
                            "paste": "Control+v",
                            "type": "6",
                        }[kind],
                    )
                )
            elif kind == "missing":
                scenes.pop(1)
            with (
                self.subTest(kind=kind),
                self.assertRaisesRegex(ValueError, "样例|恢复"),
            ):
                candidates(scenes)

    def test_each_slot_needs_its_own_recovery(self):
        scenes = sample_scenes()
        extra = copy.deepcopy(scenes[0]["steps"][-1])
        extra["save_as"] = "other"
        extra["sample"]["name"] = "另一个.json"
        scenes[0]["steps"].append(extra)
        scenes.append(
            dict(
                file="other.png",
                flow="备份",
                features=["另一个结果"],
                steps=[dict(action="upload", selector="#file", from_download="other")],
                checks=[
                    dict(selector="#other", text="另一个状态", feature="另一个结果")
                ],
            )
        )
        with self.assertRaisesRegex(ValueError, "other"):
            candidates(scenes)

    def test_export_and_mutation_can_share_a_scene(self):
        scenes = sample_scenes()
        merged = scenes.pop(0)
        scenes[0]["steps"][:0] = merged["steps"]
        for scene, value in zip(scenes, ("-1", "6")):
            scene["checks"][0] = dict(selector="#qty", value=value, feature="数量")
            scene["features"] = ["数量"]
        self.assertEqual(candidates(scenes)["boxes"][0]["field"], "value")

    def test_confirming_a_picker_with_enter_is_allowed(self):
        scenes = sample_scenes()
        scenes[-1]["steps"].append(dict(action="key", value="Enter"))
        self.assertEqual(len(candidates(scenes)["boxes"]), 1)


@unittest.skipUnless(os.getenv("SCB_TEST_CHROME") == "1", "需要 Chrome 和 Playwright")
class RealSample(unittest.TestCase):
    def test_restore_on_unpack_and_no_false_success(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            entry = root / "样例回读.html"
            for mode, reason in (
                ("message", "导出前|恢复"),
                ("undo", "上传前已复原"),
                ("wrong", "导出前|恢复"),
                ("ok", None),
            ):
                with self.subTest(mode=mode):
                    entry.write_text(PAGE.replace("__MODE__", mode), encoding="utf8")
                    scenes = sample_scenes()
                    last = scenes[-1]
                    if mode == "message":
                        last["features"] = ["读文件"]
                        last["checks"] = [
                            dict(selector="#status", text="导入完成", feature="读文件")
                        ]
                    elif mode == "undo":
                        last["steps"].insert(0, dict(action="click", selector="#undo"))
                    elif mode == "wrong":
                        last["checks"][0]["text"] = "112 件"
                    else:
                        # Another independently verified change is not a restore target.
                        last["features"].append("文件状态")
                        last["checks"][1]["feature"] = "文件状态"
                        last["checks"].reverse()
                    if reason:
                        with self.assertRaisesRegex(ValueError, reason):
                            replay.replay(root, entry.name, scenes, edition=4)
                    else:
                        result = replay.replay(root, entry.name, scenes, edition=4)
                        self.assertEqual(len(result["replay"]), 6)
                        # Enhanced deliveries provide their own claims too.
                        _, facts = scenario()
                        extra = scope_review.workflows(scenes, facts)["transitions"]
                        replay.replay(
                            root,
                            entry.name,
                            scenes,
                            edition=4,
                            transitions=extra,
                            supplied={"boxes": b'{"qty":6}'},
                        )

    def test_v3_without_claim_is_unchanged(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            entry = root / "旧回放.html"
            entry.write_text(PAGE.replace("__MODE__", "message"), encoding="utf8")
            scenes, _ = scenario()
            scenes[-1]["checks"] = [dict(selector="#status", text="导入完成")]
            with patch.object(replay, "SIZES", [(1440, 900, 1)]):
                report = replay.replay(root, entry.name, scenes)
                self.assertEqual(len(report["replay"]), 3)
