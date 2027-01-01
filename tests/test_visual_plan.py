"""Compare wireframes and reuse approved scene names without rendering a UI."""

from pathlib import Path
import sys
import unittest

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import visual_plan


def plan():
    visual = visual_plan.template()
    visual.update(
        peers=[
            dict(url="https://example.org/wave", note="同时标注选段和整轨位置"),
            dict(url="https://example.net/list", note="逐句回听不离开文本"),
        ],
        options=[
            dict(
                grid="目录 主区 批注",
                compact="主区 / 批注",
                tradeoff="上下文完整但压缩长句空间",
            ),
            dict(
                grid="主区 / 轨道",
                compact="主区 / 轨道",
                tradeoff="长句舒展但切换文件要打开目录",
            ),
            dict(
                grid="主区 批注 / 时间 时间",
                compact="主区 / 时间",
                tradeoff="时间轴连续但批注区窄",
            ),
        ],
        specimen=dict(
            redacted=True,
            task="确认哪一句需要复听，保留当前播放位置",
            locator="00:12",
            panels={
                "主区": [
                    ["时间码", "文字"],
                    ["00:12", "第二次试音"],
                    ["00:17", "第七次试音"],
                ],
                "目录": [["片段甲"]],
                "批注": [["时码", "批注"], ["00:12", "待核字音"]],
                "轨道": [["人声"], ["00:12"]],
                "时间": [["起点", "终点"], ["00:12", "00:19"]],
            },
        ),
        choice=2,
        reason="连续校对时保留完整句子和当前播放位置",
        type="正文 16/24，时间码使用等宽数字",
        color="蓝色加描边定位选段，红色加文字提示冲突",
        spacing="段间 16，行内 8，时间码与文本按基线对齐",
        feedback="回车试听当前句，结束保持光标",
        pages={"校对": "当前句与整轨联动", "导出": "错行列表和写入位置"},
        dialogs=["冲突详情"],
    )
    return visual


def evidence(value):
    scenes = [dict(file=f"{i}.png") for i in range(4)]
    record = visual_plan.review_template(value)
    record.update(
        pages={"校对": "1.png", "导出": "3.png"},
        dialogs={"冲突详情": dict(file="2.png", return_focus="关闭后回到错行链接")},
        states=dict(
            empty="0.png",
            before="0.png",
            after="1.png",
            error="2.png",
            recovered="3.png",
        ),
        compact="最窄窗口批注按需展开，当前句仍可见",
        keyboard="按 Tab 到错行，回车定位并保留选段",
        critique=dict(
            mode="independent",
            observation="首次打开误将试听按钮当作导出",
            action="将试听移至当前句旁",
            recheck="再次从空白进入，先看见导入文件",
        ),
    )
    return {"visual": record}, scenes


class VisualPlanTests(unittest.TestCase):
    def setUp(self):
        self.visual = plan()
        self.review, self.scenes = evidence(self.visual)
        self.record = self.review["visual"]

    def check(self):
        visual_plan.check(self.visual, self.review, self.scenes)

    def test_templates_do_not_share_or_invent_evidence(self):
        self.assertFalse(visual_plan.template()["choice"])
        self.assertFalse(visual_plan.template()["peers"][0]["note"])
        draft = visual_plan.review_template(self.visual)
        self.assertEqual(set(draft["dialogs"]), {"冲突详情"})
        self.assertEqual(draft["pages"]["校对"], "")
        with self.assertRaises(ValueError):
            visual_plan.check(self.visual, {"visual": draft}, self.scenes)
        self.check()

    def test_equivalent_or_broken_wireframes(self):
        for grid in (
            "甲 主区 乙",  # labels alone
            "甲 主区 主区 乙 / 甲 主区 主区 乙",  # different proportions
            "时间 / 主区",  # mirrored
            "主体 目录 / 详情 目录",  # no primary area
            "主区 工具 / 主区 主区",  # L-shaped named area
            "主区 工具 / 页脚",  # ragged row
        ):
            self.visual["options"][2]["grid"] = grid
            with self.subTest(grid=grid), self.assertRaisesRegex(ValueError, "线框"):
                visual_plan.validate(self.visual)

    def test_rejects_unsafe_and_repeated_references(self):
        for url in (
            "https://example.org/wave?utm_source=repeat#hero",
            "https://user:pass@example.net/timeline",
            "https://example.org/list?access_token=secret",
            "https://127.0.0.1/app",
            "https://example.net/",
        ):
            self.visual["peers"][1]["url"] = url
            with self.subTest(url=url), self.assertRaises(ValueError):
                visual_plan.validate(self.visual)
        self.visual["peers"][0]["url"] = "https://github.com/Example/Player"
        self.visual["peers"][1]["url"] = "https://github.com/example/player#workspace"
        with self.assertRaisesRegex(ValueError, "重复"):
            visual_plan.validate(self.visual)

    def test_no_default_direction_or_repeated_page_descriptions(self):
        for key, change in (
            ("choice", True),
            ("choice", 4),
            ("options", self.visual["options"][:2]),
            ("reason", "TODO"),
            ("pages", {"甲": "同一用途", "乙": "同一 用途。"}),
            ("dialogs", ["新建", "新 建"]),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                visual_plan.validate(dict(self.visual, **{key: change}))

    def test_named_pages_must_have_distinct_current_views(self):
        for pages in (
            {"校对": "1.png"},
            {"校对": "1.png", "已移除": "3.png"},
            {"校对": "1.png", "导出": "1.png"},
            {"校对": "1.png", "导出": "旧版本.png"},
        ):
            self.record["pages"] = pages
            with self.subTest(pages=pages), self.assertRaises(ValueError):
                self.check()

    def test_visual_only_evidence_cannot_include_task_claims(self):
        self.scenes[0].update(
            visual_only=True,
            features=[],
            checks=[dict(selector="#empty", text="请先导入")],
        )
        self.check()
        for tag in ("feature", "workspace", "trial"):
            with self.subTest(tag=tag), self.assertRaisesRegex(ValueError, "界面"):
                self.scenes[0]["checks"] = [
                    dict(selector="#empty", text="请先导入", **{tag: "x"})
                ]
                self.check()

    def test_visual_only_needs_a_visible_control_not_just_a_count(self):
        self.scenes[0].update(
            visual_only=True, features=[], checks=[dict(selector="dialog", count=1)]
        )
        with self.assertRaisesRegex(ValueError, "界面|可见"):
            self.check()

    def test_dialog_open_and_return_both_need_evidence(self):
        for dialogs in (
            {},
            {"冲突详情": dict(file="2.png", return_focus="")},
            {"冲突详情": dict(file="旧版本.png", return_focus="恢复输入")},
        ):
            self.record["dialogs"] = dialogs
            with self.subTest(dialogs=dialogs), self.assertRaises(ValueError):
                self.check()

    def test_actions_and_recovery_need_ordered_pairs(self):
        states = self.record["states"]
        for key, change in (
            ("before", "3.png"),
            ("after", "0.png"),
            ("recovered", "2.png"),
            ("error", "3.png"),
            ("empty", "不存在.png"),
            ("empty", dict(file="0.png", why="")),
        ):
            self.record["states"] = dict(states, **{key: change})
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.check()

    def test_existing_business_trials_supply_ordered_evidence(self):
        phases = ("baseline", "changed", "rejected", "recovered")
        for scene, phase in zip(self.scenes, phases):
            scene["checks"] = [dict(trial=phase)]
        draft = visual_plan.review_template(self.visual, self.scenes)
        self.assertEqual(draft["states"]["empty"], "")
        self.assertEqual(draft["states"]["error"], "2.png")
        self.check()
        self.record["states"] = {"empty": "0.png"}
        self.check()
        self.record["states"]["after"] = "3.png"
        with self.assertRaisesRegex(ValueError, "trial"):
            self.check()

    def test_malformed_trial_does_not_fall_back_to_manual_review(self):
        self.scenes[0]["checks"] = [dict(trial="baseline")]
        with self.assertRaisesRegex(ValueError, "trial"):
            self.check()
        self.scenes[1]["checks"] = [dict(trial="baseline")]
        with self.assertRaisesRegex(ValueError, "trial"):
            self.check()
        self.scenes[1]["checks"] = [dict(trial=["changed"])]
        with self.assertRaises(ValueError):
            visual_plan.review_template(self.visual, self.scenes)
        phases = ("rejected", "recovered", "baseline", "changed")
        for scene, phase in zip(self.scenes, phases):
            scene["checks"] = [dict(trial=phase)]
        self.record["states"] = {"empty": "0.png"}
        with self.assertRaisesRegex(ValueError, "trial"):
            self.check()

    def test_native_single_view_without_dialogs_can_document_initial_state(self):
        self.visual.update(pages={"校对": "当前句"}, dialogs=[])
        self.record.update(pages={"校对": "1.png"}, dialogs={})
        self.record["states"]["empty"] = dict(file="0.png", why="始终打开当前轨道")
        self.record["critique"]["mode"] = "self"
        with self.assertRaisesRegex(ValueError, "自查"):
            self.check()
        self.record["critique"]["reason"] = "本环境无独立评审"
        self.check()

    def test_malformed_inputs_are_actionable(self):
        for bad in (
            None,
            {},
            [None],
            [{"file": []}],
            [*self.scenes, {"file": "0.PNG"}],
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                visual_plan.check(self.visual, self.review, bad)
        with self.assertRaises(ValueError):
            visual_plan.validate({"peers": [{}]})
        with self.assertRaises(ValueError):
            visual_plan.review_template({"dialogs": [None]})
        self.record["critique"]["recheck"] = self.record["critique"]["action"]
        with self.assertRaises(ValueError):
            self.check()
