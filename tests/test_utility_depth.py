"""Small plan/observation fixtures only. No browser, product, or real artifact."""

import sys
import unittest
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)

import capabilities
import utility_depth
from test_capabilities import valid_case


def example():
    spec, scenes = valid_case(6)
    spec.update(edition=4, method="4.1", policy="utility-1")
    first, second, third = spec["benchmarks"]
    first["preserve"] = "B32 北侧"
    second["initial"] = "按 A17 早班 2 辆 核对交接人"
    third["initial"] = "读入 A17-3.csv 后核对交班缺口"
    plan = spec["capabilities"]
    plan["adjustment"] = "仅演示规则验证的短夹具，省去非关键环节"
    plan["coverage"] = {
        "input": "解析班次清单",
        "decision": "安排班次",
        "exception": "定位重叠时段",
        "correct": "移开冲突班次",
        "protect": "隔离未选行",
        "undo": "撤下试排",
        "handoff": "生成交接单",
        "reuse": "汇总缺班",
    }
    for scene in scenes[:4]:
        scene["checks"].append({"selector": "#protected", "text": first["preserve"]})
    for i, name, value in [
        (0, "解析班次清单", "A17 早班 2 辆"),
        (0, "隔离未选行", "已排除 1 辆"),
        (2, "定位重叠时段", "A17 冲突 07:20"),
        (3, "移开冲突班次", "A17 改到 07:40"),
        (3, "撤下试排", "A17 原站位已释放"),
        (4, "生成交接单", "A17-3.csv"),
    ]:
        scene = scenes[i]
        plan["outcomes"][scene["flow"]][name] = value
        spec["features"].append(name)
        scene["features"].append(name)
        scene["checks"].append({"selector": "#" + name, "feature": name, "text": value})
    scenes[-1]["checks"].append({"selector": "#received", "text": "已读 A17-3.csv"})
    return spec, scenes


class UtilityDepth(unittest.TestCase):
    def setUp(self):
        self.spec, self.scenes = example()
        self.plan = self.spec["capabilities"]
        self.cover = self.plan["coverage"]
        self.groups = self.plan["outcomes"]

    def test_templates_and_legacy(self):
        self.assertNotIn("coverage", capabilities.template())
        self.assertEqual(
            set(capabilities.template("utility-1")["coverage"]), set(self.cover)
        )
        spec, scenes = valid_case()
        capabilities.check(spec, scenes)
        capabilities.check(self.spec, self.scenes)
        self.plan["adjustment"] = ""
        with self.assertRaisesRegex(ValueError, "40 项"):
            capabilities.validate(self.spec)

    def test_required_distinct_results(self):
        self.cover["undo"] = self.cover["protect"]
        with self.assertRaisesRegex(ValueError, "八个环节"):
            capabilities.validate(self.spec)
        del self.plan["coverage"]
        with self.assertRaisesRegex(ValueError, "八个环节"):
            capabilities.validate(self.spec)

    def test_cannot_turn_safety_observation_into_capability(self):
        self.spec["benchmarks"][0]["preserve"] = "已排除 1 辆"
        with self.assertRaisesRegex(ValueError, "未变化"):
            capabilities.validate(self.spec)

    def test_decision_is_the_first_core_and_not_its_downstream_display(self):
        self.cover["decision"] = "更新检票口"
        with self.assertRaisesRegex(ValueError, "核心判断"):
            capabilities.validate(self.spec)

    def test_each_follow_up_uses_real_output(self):
        self.spec["benchmarks"][1]["initial"] = "合并天气预报与截图"
        with self.assertRaisesRegex(ValueError, "前序"):
            capabilities.validate(self.spec)
        self.spec["benchmarks"][1]["initial"] = "核实 A17 早班 2 辆"
        self.spec["benchmarks"][-1]["initial"] = "按 A17 早班 2 辆 打开 A17-3.csv.bak"
        with self.assertRaisesRegex(ValueError, "reuse"):
            capabilities.validate(self.spec)

    def test_padding_outside_eight_roles_is_also_blocked(self):
        for name, result in [
            ("按钮：解析班次清单", "额外入口"),
            ("汇总缺班！", "重复计数"),
            ("处理选定车次", "已处理完成"),
            ("打开菜单", "已打开"),
            ("指标1", "数据1"),
        ]:
            with self.subTest(name=name):
                spec, _ = example()
                spec["features"].append(name)
                spec["capabilities"]["outcomes"]["调整发车"][name] = result
                with self.assertRaises(ValueError):
                    capabilities.validate(spec)

    def test_file_handoff_must_read_actual_export(self):
        send, receive = self.scenes[4], self.scenes[-1]
        send["steps"].append(
            {"action": "download", "save_as": "a", "suffix": "csv", "contains": "A17"}
        )
        receive["steps"].append({"action": "upload", "from_download": "a"})
        capabilities.check(self.spec, self.scenes)
        receive["steps"][-1]["from_download"] = "other"
        with self.assertRaisesRegex(ValueError, "from_download"):
            capabilities.check(self.spec, self.scenes)

    def test_non_file_handoff_checks_whole_identifier(self):
        self.scenes[-1]["checks"][-1]["text"] = "已读 A17-3.csv.zip"
        with self.assertRaisesRegex(ValueError, "非下载"):
            capabilities.check(self.spec, self.scenes)

    def test_native_requires_separate_receiving_and_recovery_observations(self):
        proof = capabilities.witnesses(self.spec, self.scenes)
        images = [scene["file"] for scene in self.scenes]
        data = {
            "results": {
                name: {"control": name, "image": images[proof[name]], "observed": value}
                for group in self.groups.values()
                for name, value in group.items()
            },
            "visual": {"states": {"error": images[2]}},
            "workspace": {},
        }
        receiver = data["results"][self.cover["reuse"]]
        with self.assertRaisesRegex(ValueError, "接收端"):
            utility_depth.native(self.cover, data, images)
        receiver["control"] = "A17-3.csv 的待补明细"
        utility_depth.native(self.cover, data, images)
        protected = data["results"][self.cover["protect"]]
        for field in ("demo_image", "reset_image"):
            demo = field + ".png"
            results = data["results"] | {self.cover["protect"]: protected | {"image": demo}}
            mixed = data | {"results": results, "workspace": {field: demo}}
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "演示或重置"):
                utility_depth.native(self.cover, mixed, [demo, *images])
        for key, same_as in [
            ("reuse", "handoff"),
            ("correct", "exception"),
            ("undo", "protect"),
        ]:
            row = data["results"][self.cover[key]]
            old = row["image"]
            row["image"] = data["results"][self.cover[same_as]]["image"]
            with self.subTest(key=key), self.assertRaises(ValueError):
                utility_depth.native(self.cover, data, images)
            row["image"] = old
