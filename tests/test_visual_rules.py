"""Input validation and compatibility for deterministic visual review."""

from pathlib import Path
import sys
import unittest

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import replay


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.scenes = [
            dict(
                file=f"{i}.png",
                flow=f"流程{i}",
                features=["功能"],
                steps=[dict(action="reload")],
                checks=[dict(selector="main", text="加载完成")],
            )
            for i in range(3)
        ]

    def test_invalid_assertions_rejected_before_browser(self):
        for bad in [
            [],
            [dict(selector="body")],
            [dict(selector="main", count=True)],
            [dict(selector="main", count=-1)],
            [dict(selector="span", text="  ")],
            [dict(selector="input", value=None)],
            [dict(selector="form", focused=False)],
            [dict(selector="span", unclipped="true")],
            [dict(selector="a", unobstructed=1)],
            [dict(selector="input", accessible_name="")],
            [dict(selector="p", text="ok", unclipped=True)],
            [dict(selector="input", count=0)],
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.scenes[0]["checks"] = bad
                replay.check_plan(self.scenes, ["功能"])

    def test_nonempty_selector_or_download_required(self):
        for bad in [
            [dict(action="key", value="")],
            [dict(action="click", selector=" ")],
            [dict(action="download", selector="a", suffix="")],
            [dict(action="unknown", selector="a")],
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.scenes[0]["steps"] = bad
                replay.check_plan(self.scenes, ["功能"])

    def test_legacy_and_new_checks_can_coexist(self):
        self.scenes[0].update(
            steps=[dict(action="key", value="Tab")],
            checks=[
                dict(selector="#clear", value=""),
                dict(selector=".error", count=0),
                dict(selector="#clear", accessible_name="姓名"),
                dict(selector="#clear", focused=True),
                dict(selector="#clear", unobstructed=True),
                dict(selector="#clear", unclipped=True),
            ],
            fit=["#clear"],
        )
        replay.check_plan(self.scenes, ["功能"])
