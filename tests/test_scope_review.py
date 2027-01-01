"""A passing smoke test is insufficient for an offline portfolio."""

import sys
import unittest
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import scope_review as sr


def example():
    inputs = [
        ("计量", "输入", [{"action": "fill", "value": "14"}], "还需 9 件"),
        ("校验", "越界", [{"action": "fill", "value": "-4"}], "不能为负数"),
        (
            "备份",
            "导出",
            [
                {
                    "action": "download",
                    "suffix": ".json",
                    "save_as": "batch",
                    "verify": {
                        "format": "json",
                        "expect": [{"path": ["qty"], "value": 9}],
                    },
                }
            ],
            "已保存",
        ),
        ("备份", "修改", [{"action": "fill", "value": "200"}], "余 177 件"),
        (
            "备份",
            "读取",
            [{"action": "upload", "from_download": "batch"}, {"action": "reload"}],
            "复原 9 件",
        ),
    ]
    scenes = [
        dict(
            file=f"{topic}.png",
            flow=flow,
            features=[topic],
            steps=steps,
            checks=[{"selector": "b", "text": val}],
        )
        for flow, topic, steps, val in inputs
    ]
    evidence = dict(
        summary="按货位点数并复核差额。",
        cover="导出.png",
        limits=["一次只处理一处库房。"],
        edition={"kind": "new"},
        origin={"code": "generated", "docs": "generated", "form": "generated"},
        cases=[
            dict(
                scene="输入.png",
                kind="复算",
                observe="还需 9 件",
                why="应发 23 件，已领 14 件。",
            ),
            dict(
                scene="越界.png",
                kind="异常",
                observe="不能为负数",
                why="负数不能写入实物单。",
            ),
            dict(
                scene="读取.png",
                kind="恢复",
                observe="复原 9 件",
                why="变更后加载先前导出，恢复差额。",
            ),
        ],
        resolutions=[],
    )
    return scenes, evidence


class Evidence(unittest.TestCase):
    def test_ui_evidence_cannot_stand_in_for_business_results(self):
        scenes, facts = example()
        target = facts["cases"][0]["scene"]
        next(s for s in scenes if s["file"] == target)["visual_only"] = True
        with self.assertRaisesRegex(ValueError, "纯界面"):
            sr.workflows(scenes, facts)

    def test_balanced_workflows(self):
        scenes, facts = example()
        result = sr.workflows(scenes, facts)
        self.assertEqual(result["restore"], ["读取.png"])
        self.assertEqual(result["downloads"], ["JSON"])
        self.assertEqual(result["assertions"], 5)

    def test_non_numeric_rule_requires_observed_change_on_same_control(self):
        scenes, facts = example()
        scenes.insert(
            0,
            dict(
                file="启用.png",
                features=["复核状态"],
                flow="计量",
                checks=[{"selector": "b", "text": "复核中"}],
                steps=[],
            ),
        )
        current = scenes[1]
        current["checks"][0]["text"] = "已封存"
        facts["cases"][0] = dict(
            scene="输入.png",
            kind="规则",
            observe="已封存",
            why="复核后不再允许变更原始数量",
            from_scene="启用.png",
        )
        self.assertEqual(sr.workflows(scenes, facts)["arithmetic"], 0)
        for check in (
            {"selector": "other", "text": "复核中"},
            {"selector": "b", "text": "已封存"},
            {"selector": "b", "contains": "复核"},
        ):
            scenes[0]["checks"] = [check]
            with self.assertRaisesRegex(ValueError, "规则变化"):
                sr.workflows(scenes, facts)
        facts["cases"][0]["from_scene"] = "越界.png"
        with self.assertRaisesRegex(ValueError, "from_scene"):
            sr.workflows(scenes, facts)

    def test_invalid_kind_extensions_and_misplaced_observation(self):
        for item in ({"target": 2}, {"from_scene": "启用.png"}, {"kind": "规则"}):
            scenes, facts = example()
            facts["cases"][0].update(item)
            with self.assertRaises(ValueError):
                sr.workflows(scenes, facts)

    def test_missing_probe_result_invalidates_claim(self):
        for field, val in (
            ("observe", "没有触发"),
            ("kind", "通用"),
            ("scene", "别项.png"),
        ):
            scenes, facts = example()
            facts["cases"][0][field] = val
            with self.assertRaises(ValueError):
                sr.workflows(scenes, facts)

    def test_only_upload_can_be_an_action_but_focus_is_not_proof_of_change(self):
        scenes, facts = example()
        scenes[2]["flow"] = "计量"
        scenes[3]["flow"] = "校验"
        sr.workflows(scenes, facts)
        for step in (
            {"action": "key", "value": "Tab"},
            {"action": "press", "value": "Shift+Tab"},
            {"action": "hover"},
        ):
            scenes[3]["steps"] = [step]
            with self.assertRaisesRegex(ValueError, "改动"):
                sr.workflows(scenes, facts)

    def test_change_must_affect_observed_recovery_result(self):
        scenes, facts = example()
        scenes[3]["checks"][0]["text"] = "复原 9 件"
        with self.assertRaisesRegex(ValueError, "前后"):
            sr.workflows(scenes, facts)
        scenes[3]["checks"][0].update(selector="other", text="改动")
        with self.assertRaisesRegex(ValueError, "前后"):
            sr.workflows(scenes, facts)

    def test_no_typed_restore_before_or_after_upload(self):
        for pos in (0, 1):
            scenes, facts = example()
            scenes[-1]["steps"].insert(
                pos, {"action": "fill", "selector": "#q", "value": "9"}
            )
            with self.assertRaisesRegex(ValueError, "独立回读"):
                sr.workflows(scenes, facts)

    def test_no_fictitious_round_trip(self):
        for field in ("save_as", "verify"):
            scenes, facts = example()
            del scenes[2]["steps"][0][field]
            with self.assertRaisesRegex(ValueError, "导[出入]|备份"):
                sr.workflows(scenes, facts)
        scenes, facts = example()
        scenes[3]["steps"] = [{"action": "wait"}]
        with self.assertRaisesRegex(ValueError, "改变|改动"):
            sr.workflows(scenes, facts)

    def test_download_format_alone_is_not_a_content_test(self):
        scenes, facts = example()
        scenes[2]["steps"][0]["verify"] = {"format": "json"}
        with self.assertRaisesRegex(ValueError, "导出"):
            sr.workflows(scenes, facts)

    def test_omitted_negative_or_incomplete_flows(self):
        scenes, facts = example()
        facts["cases"] = facts["cases"][:-1]
        with self.assertRaises(ValueError):
            sr.workflows(scenes, facts)
        scenes, facts = example()
        scenes.append(dict(scenes[3], file="福利.png", flow="第四条流程"))
        with self.assertRaisesRegex(ValueError, "流程"):
            sr.workflows(scenes, facts)

    def test_previous_edition_requires_trace(self):
        scenes, facts = example()
        upgrade = dict(
            kind="upgrade",
            previous="V1.0",
            changes=["补充差额复算", "新增跨期读取"],
            compatibility="既有批号导入后以箱标核对。",
            scene="读取.png",
        )
        sr.edition(upgrade, "V2.0", scenes)
        for field, val in (
            ("previous", "V2.0"),
            ("previous", "V3.0"),
            ("changes", []),
            ("compatibility", ""),
            ("scene", "无图.png"),
        ):
            with self.assertRaises(ValueError):
                sr.edition(dict(upgrade, **{field: val}), "V2.0", scenes)

    def test_template_can_never_confer_registration_status(self):
        for status in ("generated", "unknown", "human"):
            actual = sr.origin(dict.fromkeys(("code", "docs", "form"), status))
            self.assertIn("不可直接", actual)
        with self.assertRaises(ValueError):
            sr.origin({"code": "approved"})

    def test_unresolved_or_stale_diagnostics(self):
        notes = {"手册": ["样例数字未覆盖"]}
        done = [
            dict(
                group="手册",
                finding="样例数字未覆盖",
                resolution="另用原始计量单位重新核对。",
            )
        ]
        sr.disposition(notes, done)
        for audit in (None, {"手册": []}, {"手册": ["不同内容"]}):
            with self.assertRaises(ValueError):
                sr.disposition(audit, done)
        with self.assertRaises(ValueError):
            sr.disposition(notes, [])

    def test_language_registration(self):
        sr.languages(["启动.html", "foo.js", "view.css"], "HTML、CSS、JavaScript")
        with self.assertRaisesRegex(ValueError, "CSS"):
            sr.languages(["启动.html", "foo.js", "view.css"], "HTML、JavaScript")

    def test_cross_case_copy(self):
        first = dict(
            title="计量软件 V1",
            screens={"sha1"},
            modules={"sha2"},
            body={"抽检数、大货数"},
            edition={"kind": "new"},
        )
        for field in ("title", "screens", "modules", "body"):
            other = dict(
                title="工单软件 V1",
                screens={"sha3"},
                modules={"sha4"},
                body={"分拣基数"},
                edition={"kind": "new"},
            )
            sr.distinct([first, other])
            other[field] = first[field]
            with self.assertRaises(ValueError):
                sr.distinct([first, other])

    def test_source_locates_true_pages_not_estimates(self):
        src = {"a.js": ["line " + str(i) for i in range(4000)]}
        src["a.js"][5] = ""
        src["a.js"][6] = "x" * 181
        source_map = sr.source_locations(src, ["a.js"])
        mapping = source_map["a.js"]
        self.assertEqual(mapping[6], None)
        self.assertEqual(mapping[7], 1)
        self.assertEqual(mapping[55], 2)
        self.assertIsNone(mapping[1800])
        self.assertEqual(mapping[4000], 60)
        short = sr.source_locations({"b": ["line"] * 1015}, ["b"])["b"]
        self.assertEqual(short[55], 2)
        self.assertEqual(short[1015], 19)
