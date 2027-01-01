"""Small synthetic V4 traces, including counterexamples a coverage count misses."""

import os
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import capabilities
import replay


def valid_case(count=40):
    """Return fresh input dictionaries. Test data only, no software or real records."""
    first, second, third = "调整发车", "核对交班", "检查报表"
    route, gate, roster, report = "安排班次", "更新检票口", "核对值班表", "汇总缺班"
    recipient, shortage = "确定交接人", "估算补班工时"
    outcomes = {
        first: {route: "早班", gate: "东侧"},
        second: {roster: "小组甲", recipient: "甲组组长"},
        third: {report: "2", shortage: "8 小时"},
    }
    spec = {
        "benchmarks": [
            {
                "flow": first,
                "initial": "早班在东侧",
                "action": "调整为晚班",
                "expected": "检票口改为西侧",
                "failure": "时段冲突时不能覆盖现有安排",
                "rule": "早班使用东侧检票口，晚班使用西侧检票口",
                "effect": gate,
            },
            {
                "flow": second,
                "initial": "正式区存入小组甲",
                "action": "切换演示并重置",
                "expected": "重开正式区仍显示小组甲",
                "failure": "重置不应改写正式排班",
                "rule": "交接人只取正式值班表中当班小组的组长",
                "effect": recipient,
            },
            {
                "flow": third,
                "initial": "计划四班，排了两班",
                "action": "汇总未排班次",
                "expected": "还缺两班",
                "failure": "取消的班次不算在内",
                "rule": "有效计划减已排班次得到缺班数，每缺一班补四小时",
                "effect": shortage,
            },
        ],
        "capabilities": {
            "scope": "同类工具支持班次和检票口联动，交班时还要核对缺班。",
            "isolation": "正式与演示使用独立存储区，重置仅重新载入演示副本。",
            "adjustment": "",
            "outcomes": outcomes,
            "core": {first: route, second: roster, third: report},
        },
    }
    scenes = []

    def add(flow, action, checks, reload=False):
        steps = [{"action": "click", "selector": "#" + action}]
        if reload:
            steps.append({"action": "reload"})
        scenes.append(
            {
                "file": f"{len(scenes) + 1:02}.png",
                "flow": flow,
                "features": [q["feature"] for q in checks if "feature" in q],
                "steps": steps,
                "checks": checks,
            }
        )

    for trial, value, marker in [
        ("baseline", "早班", "东侧"),
        ("changed", "晚班", "西侧"),
        ("rejected", "晚班", "西侧"),
        ("recovered", "早班", "东侧"),
    ]:
        checks = [
            {"selector": "#route", "text": value, "feature": route, "trial": trial},
            {"selector": "#gate", "text": marker, "feature": gate},
        ]
        if trial == "rejected":
            checks[0]["reason"] = "#conflict"
            checks.append({"selector": "#conflict", "text": "同一时段已有班车"})
        add(first, trial, checks)
    for stage, value in [
        ("formal", "小组甲"),
        ("demo", "演示修改"),
        ("reset", "演示初始"),
        ("restored", "小组甲"),
    ]:
        q = {
            "selector": "#roster",
            "value": value,
            "feature": roster,
            "workspace": stage,
        }
        checks = [q]
        if stage == "restored":
            checks.append(
                dict(selector="#recipient", text="甲组组长", feature=recipient)
            )
        add(second, stage, checks, reload=stage == "restored")
    add(
        third,
        "summary",
        [
            {"selector": "#report", "text": "2", "feature": report},
            {"selector": "#shortage", "text": "8 小时", "feature": shortage},
        ],
    )
    # Distinct metrics may legitimately show the same number.
    for i in range(count - 6):
        scene = scenes[i % len(scenes)]
        name = f"合成指标{i + 1}"
        outcomes[scene["flow"]][name] = "2"
        scene["features"].append(name)
        scene["checks"].append(
            {"selector": f"#metric{i + 1}", "text": "2", "feature": name}
        )
    spec["features"] = [name for group in outcomes.values() for name in group]
    return spec, scenes


def dom_page(scenes):
    """Disposable controls for valid_case. Only the fixture size comes from the data."""
    count = len(
        {
            q["selector"]
            for scene in scenes
            for q in scene["checks"]
            if q["selector"].startswith("#metric")
        }
    )
    return """<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<title>自动化断言测试夹具</title>
<style>
body { font: 16px/1.6 sans-serif; margin: 20px; }
button, input { margin: 4px; padding: 7px; font: inherit; }
output { margin-right: 12px; }
#metrics { display: grid; grid-template-columns: repeat(9, 1fr); }
</style>
<h1>本地回放测试</h1>
<p>班次 <output id="route"></output>检票口 <output id="gate"></output></p>
<p><output id="conflict"></output><output id="status">首次加载</output></p>
<label>值班表 <input id="roster" readonly></label>
<p>交接人 <output id="recipient"></output>缺班 <output id="report"></output>补班 <output id="shortage"></output></p>
<nav aria-label="测试操作"></nav>
<div id="metrics"></div>
<script>
const field = id => document.getElementById(id);
const state = name => field('roster').value = name;
const change = night => {
    field('route').textContent = night ? '晚班' : '早班';
    field('gate').textContent = night ? '西侧' : '东侧';
    field('conflict').textContent = '';
};
state(localStorage.group || '空');
if (localStorage.group) {
    field('status').textContent = '重开，已读取正式记录';
    field('recipient').textContent = localStorage.group === '小组甲' ? '甲组组长' : '待排班';
}
const actions = {
    baseline: ['首次提交', () => change(false)],
    changed: ['调整为晚班', () => change(true)],
    rejected: ['冲突测试', () => field('conflict').textContent='同一时段已有班车'],
    recovered: ['冲突已解除', () => change(false)],
    formal: ['写入正式样本', () => state(localStorage.group='小组甲')],
    demo: ['更新演示样本', () => state(localStorage.demo='演示修改')],
    reset: ['恢复演示样本', () => state(localStorage.demo='演示初始')],
    restored: ['读取正式样本', () => state(localStorage.group)],
    summary: ['检查缺班', () => {
        const missing = 4 - 2;
        field('report').textContent = String(missing);
        field('shortage').textContent = String(4 * missing) + ' 小时';
    }]
};
for (const [id, [label, fn]] of Object.entries(actions)) {
    const button = document.createElement('button');
    button.id = id;
    button.textContent = label;
    button.onclick = () => {
        fn();
        field('status').textContent = label;
    };
    document.querySelector('nav').append(button);
}
for (let i=1; i<=METRICS; i++) {
    const out = document.createElement('output');
    out.textContent = '2';
    out.id = 'metric' + i;
    field('metrics').append(out);
}
</script>
</html>""".replace("METRICS", str(count))


class Capabilities(unittest.TestCase):
    def setUp(self):
        self.spec, self.scenes = valid_case()
        self.plan = self.spec["capabilities"]

    def rejected(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            capabilities.check(self.spec, self.scenes)

    def test_template_is_fresh_and_not_passable_as_a_completed_spec(self):
        template = capabilities.template()
        template["outcomes"]["测试"] = {}
        self.assertEqual(capabilities.template()["outcomes"], {})
        self.spec["capabilities"] = capabilities.template()
        self.rejected("取舍|流程|能力")

    def test_delivery_based_on_the_import_alone_is_advisory(self):
        from test_utility_depth import example

        # "早班" appears inside the original input. It is not a reference
        # to the result of the scheduling decision.
        spec, scenes = example()
        before = deepcopy((spec, scenes))
        capabilities.check(spec, scenes)
        for trace in (None, scenes):
            note = " ".join(capabilities.depth_review(spec, trace))
            self.assertIn("第 2 条流程交付", note)
            self.assertNotIn("早班", note)
            self.assertNotIn("A17", note)
        self.assertEqual(before, (spec, scenes))
        spec["benchmarks"][1]["initial"] += "，按实际检票口 东侧 指派人员"
        self.assertFalse(capabilities.depth_review(spec))
        self.assertFalse(capabilities.depth_review(self.spec, self.scenes))

    def test_delivery_can_follow_an_intermediate_decision(self):
        from test_utility_depth import example

        spec, _ = example()
        plan = spec["capabilities"]
        plan["outcomes"]["站位分区"] = {"划定值守区": "东区三号通道"}
        plan["core"]["站位分区"] = "划定值守区"
        spec["features"].append("划定值守区")
        branch = dict(
            flow="站位分区",
            initial="按检票口东侧指派人员",
            action="查找当班负责区域",
            rule="优先选择同侧未封闭的最近通道",
            effect="",
            expected="三号通道可供值守",
            failure="不可指派封闭通道",
        )
        spec["benchmarks"][1]["initial"] = "为东区三号通道核对交接人"
        spec["benchmarks"].insert(1, branch)
        capabilities.validate(spec)
        self.assertFalse(capabilities.depth_review(spec))
        branch["initial"] = "按原件 A17 早班 2 辆 指派人员"
        capabilities.validate(spec)
        self.assertIn("第 3 条流程交付", " ".join(capabilities.depth_review(spec)))

    def test_core_result_seen_only_before_the_first_action_cannot_prove_completion(
        self,
    ):
        last = self.scenes[-1]
        first = last["checks"].pop(0)
        last["features"].remove(first["feature"])
        self.scenes.insert(
            -1,
            dict(
                file="before.png",
                flow=last["flow"],
                features=[first["feature"]],
                checks=[first],
                steps=[dict(action="wait", selector=first["selector"])],
            ),
        )
        with self.assertRaisesRegex(ValueError, "汇总缺班"):
            capabilities.check(self.spec, self.scenes)

    def test_real_replay_contract_non_numeric_transitions_and_shared_numbers(self):
        before = deepcopy((self.spec, self.scenes))
        replay.check_plan(self.scenes, self.spec["features"])
        self.assertEqual(capabilities.features(self.plan), self.spec["features"])
        self.assertEqual(len(self.spec["features"]), 40)
        self.assertIsNone(capabilities.validate(self.spec))
        self.assertIsNone(capabilities.check(self.spec, self.scenes))
        self.assertEqual(before, (self.spec, self.scenes))

    @unittest.skipUnless(
        os.getenv("SCB_TEST_CHROME") == "1", "需要 Playwright 与 Chrome"
    )
    def test_metadata_does_not_mask_live_assertions_or_reload(self):
        # A disposable DOM fixture for the adapter. Labels are synthetic,
        # so this proves transport of assertions, not product quality.
        capabilities.check(self.spec, self.scenes)
        replay.check_plan(self.scenes, self.spec["features"])
        with tempfile.TemporaryDirectory(prefix="能力断言 ") as td:
            root = Path(td).resolve()
            entry = root / "fixture.html"
            entry.write_text(dom_page(self.scenes), encoding="utf8")
            with patch.object(replay, "SIZES", [(1440, 900, 1)]):
                result = replay.replay(root, entry.name, self.scenes)
            self.assertEqual(len(result["replay"]), len(self.scenes))
            self.assertEqual(sum(r["checks"] for r in result["replay"]), 50)

    def test_target_is_a_planning_guide_not_a_fixed_quota(self):
        for n in (31, 32, 38, 41, 48, 49):
            with self.subTest(count=n):
                spec, scenes = valid_case(n)
                if not 32 <= n <= 48:
                    with self.assertRaisesRegex(ValueError, "取舍|偏离|约 40"):
                        capabilities.validate(spec)
                    spec["capabilities"]["adjustment"] = "按专用终端实际需办的事项划分"
                capabilities.check(spec, scenes)

    def test_misassigned_core_observation_is_not_a_sibling_workflow_test(self):
        self.plan["core"]["调整发车"] = "核对值班表"
        self.rejected("核心")

    def test_normalized_duplicate_in_another_workflow(self):
        self.plan["outcomes"]["检查报表"]["安 排 班 次"] = "2"
        self.spec["features"].append("安 排 班 次")
        self.rejected("重复")

    def test_unplanned_name_and_unbound_planning_records(self):
        self.spec["features"].pop()
        self.rejected("功能|能力")
        self.spec["features"] = capabilities.features(self.plan)
        self.spec["benchmarks"].pop()
        self.rejected("流程")

    def test_placeholder_output_and_missing_isolation(self):
        self.plan["outcomes"]["调整发车"]["安排班次"] = "待定"
        self.rejected("结果|预期")
        self.plan["outcomes"]["调整发车"]["安排班次"] = "早班"
        self.plan["isolation"] = ""
        self.rejected("隔离|演示")

    def test_unlisted_check_and_unsupported_claim(self):
        self.scenes[0]["checks"][0]["feature"] = "未规划的功能"
        self.rejected("功能|能力|断言")
        self.scenes[0]["checks"][0].pop("feature")
        self.rejected("功能|能力|断言")

    def test_forty_labels_on_one_assertion_do_not_pass(self):
        self.scenes[-1]["checks"] = self.scenes[-1]["checks"][:1]
        replay.check_plan(self.scenes, self.spec["features"])
        self.rejected("功能|能力|断言")

    def test_business_result_cannot_be_proved_by_a_button_or_substring(self):
        for key, value in (("enabled", True), ("count", 1), ("contains", "2")):
            with self.subTest(key=key):
                self.scenes[-1]["checks"][0] = dict(
                    selector="#report", feature="汇总缺班", **{key: value}
                )
                replay.check_plan(self.scenes, self.spec["features"])
                self.rejected("完整|可见|text|value")

    def test_echoing_a_new_input_is_not_an_independent_result(self):
        scene = self.scenes[-1]
        scene["steps"] = [{"action": "fill", "selector": "#report", "value": "2"}]
        scene["checks"][0].pop("text")
        scene["checks"][0]["value"] = "2"
        self.rejected("回显|输入")

    def test_wrong_result_even_when_scene_count_and_feature_names_match(self):
        self.scenes[-1]["checks"][0]["text"] = "12"
        self.rejected("预期|汇总缺班")

    def test_single_result_claimed_by_multiple_names_in_one_scene(self):
        self.scenes[-1]["checks"][1]["selector"] = "#report"
        self.rejected("重复|同一|复用")

    def test_single_result_copied_to_another_scene(self):
        self.scenes[1]["checks"][2]["selector"] = "#metric1"
        self.rejected("重复|同一|复用")

    def test_cross_flow_claim_when_global_coverage_matches(self):
        self.scenes[-1]["flow"] = "核对交班"
        self.rejected("流程|归属")

    def test_trial_needs_actual_change_and_related_field(self):
        self.scenes[1]["checks"][1]["text"] = "东侧"
        self.rejected("联动|关联")

    def test_rejected_transaction_cannot_silently_mutate_related_data(self):
        self.scenes[2]["checks"][1]["text"] = "违规写入"
        self.rejected("下游|联动|拒绝")

    def test_a_preserved_gate_does_not_hide_a_corrupted_platform(self):
        self.plan["outcomes"]["调整发车"]["分配站台"] = "一号"
        self.spec["features"].append("分配站台")
        for scene, platform in zip(self.scenes, ("一号", "二号", "二号", "一号")):
            scene["features"].append("分配站台")
            scene["checks"].append(
                dict(selector="#platform", feature="分配站台", text=platform)
            )
        capabilities.check(self.spec, self.scenes)
        self.scenes[2]["checks"][-1]["text"] = "三号"
        self.rejected("下游|联动|拒绝")

    def test_return_to_original_shift_cannot_keep_the_later_gate(self):
        self.scenes[3]["checks"][1]["text"] = "西侧"
        self.rejected("下游|联动|恢复")

    def test_v41_rejects_copied_rules_and_unrelated_effects(self):
        self.spec["method"] = "4.1"
        first, second = self.spec["benchmarks"][:2]
        capabilities.check(self.spec, self.scenes)
        for field, value in (
            ("rule", first["action"] + "。"),
            ("rule", second["rule"]),
            ("effect", "安排班次"),
            ("effect", second["effect"]),
            ("effect", ""),
        ):
            original = first[field]
            first[field] = value
            with self.subTest(field=field, value=value):
                self.rejected("规则|操作|下游")
            first[field] = original

    def test_v41_requires_the_planned_dependency_and_one_consistent_result(self):
        self.spec["method"] = "4.1"
        first = self.spec["benchmarks"][0]
        first["effect"] = "合成指标1"
        self.rejected("下游联动")
        first["effect"] = "更新检票口"
        self.plan["outcomes"]["调整发车"]["更新检票口"] = "西侧"
        self.rejected("共同达到预期")
        self.plan["outcomes"]["调整发车"]["安排班次"] = "晚班"
        proof = capabilities.witnesses(self.spec, self.scenes)
        self.assertEqual(set(proof), set(self.spec["features"]))
        self.assertEqual((proof["安排班次"], proof["更新检票口"]), (1, 1))
        self.assertEqual(proof["确定交接人"], 7)
        self.assertEqual(proof["估算补班工时"], 8)

    def test_v41_an_initial_effect_cannot_substitute_for_the_actual_handoff(self):
        self.spec["method"] = "4.1"
        last = self.scenes[-1]
        initial = last["checks"].pop(1)
        last["features"].remove(initial["feature"])
        self.scenes.insert(
            -1,
            dict(
                file="initial.png",
                flow=last["flow"],
                features=[initial["feature"]],
                steps=[dict(action="wait", selector=initial["selector"])],
                checks=[initial],
            ),
        )
        self.rejected("估算补班工时")

    def test_v41_a_revised_main_value_invalidates_a_partial_handoff(self):
        self.spec["method"] = "4.1"
        last = self.scenes[-1]
        self.scenes.insert(
            -1,
            dict(
                file="start.png",
                flow=last["flow"],
                features=["汇总缺班"],
                steps=deepcopy(last["steps"]),
                checks=[deepcopy(last["checks"][0])],
            ),
        )
        last["checks"][0]["text"] = "3"
        self.rejected("汇总缺班")
        # A later unchanged value is a valid continuation across two views.
        last["checks"].pop(0)
        last["features"].remove("汇总缺班")
        self.assertEqual(capabilities.witnesses(self.spec, self.scenes)["汇总缺班"], 8)

    def test_v41_wrong_core_does_not_carry_its_side_value_into_a_later_correction(self):
        self.spec["method"] = "4.1"
        last = self.scenes[-1]
        earlier = deepcopy(last["checks"][:2])
        earlier[0]["text"] = "3"
        self.scenes.insert(
            -1,
            dict(
                file="inconsistent.png",
                flow=last["flow"],
                features=[q["feature"] for q in earlier],
                steps=deepcopy(last["steps"]),
                checks=earlier,
            ),
        )
        last["checks"].pop(1)
        last["features"].remove("估算补班工时")
        self.rejected("估算补班工时")

    def test_v41_independent_factor_requires_a_measured_change_and_planned_values(self):
        self.spec["method"] = "4.1"
        first = self.spec["benchmarks"][0]
        first.update(
            factor="分配站台", rule="早班一号站台走东侧，二号走南侧，晚班走西侧"
        )
        self.plan["outcomes"]["调整发车"].update(分配站台="二号", 更新检票口="南侧")
        self.spec["features"].append("分配站台")
        for scene, value in zip(self.scenes, ("一号", "一号", "一号", "二号")):
            scene["features"].append("分配站台")
            scene["checks"].append(
                dict(selector="#platform", feature="分配站台", text=value)
            )
        self.scenes[3]["checks"][1]["text"] = "南侧"
        proof = capabilities.witnesses(self.spec, self.scenes)
        self.assertEqual(
            [proof[n] for n in ("安排班次", "更新检票口", "分配站台")], [3, 3, 3]
        )
        self.scenes[3]["checks"][-1]["text"] = "一号"
        self.rejected("第二影响因素")
        self.scenes[3]["checks"][-1]["text"] = "二号"
        self.scenes[3]["checks"][1]["text"] = "西侧"
        self.rejected("预期")
        self.scenes[3]["checks"][1]["text"] = "东侧"
        self.rejected("第二影响因素")

    def test_v41_non_counted_input_and_protected_item_share_four_existing_scenes(self):
        self.spec["method"] = "4.1"
        self.spec["benchmarks"][0].update(
            rule="二号站台早班走南侧，一号早班走东侧，晚班走西侧。保留相邻班次。",
            factor=dict(before="一号", recovered="二号"),
            preserve="B32 北侧",
        )
        for scene, value in zip(self.scenes, ("一号", "一号", "一号", "二号")):
            scene["checks"].extend(
                [
                    dict(selector="#platform-label", text=value),
                    dict(selector="#other-trip", text="B32 北侧"),
                    dict(selector="#optional", value=""),
                ]
            )
        self.plan["outcomes"]["调整发车"]["更新检票口"] = "南侧"
        self.scenes[3]["checks"][1]["text"] = "南侧"
        self.assertEqual(len(capabilities.witnesses(self.spec, self.scenes)), 40)
        args = capabilities.replay_args(dict(self.spec, edition=4), self.scenes)
        self.assertEqual(
            args["support"], {"#other-trip": "preserve", "#platform-label": "factor"}
        )
        self.scenes[1]["checks"][-2]["text"] = "B33 北侧"
        self.rejected("preserve")
        self.scenes[1]["checks"][-2]["text"] = "B32 北侧"
        self.scenes[2]["checks"][-3]["selector"] = "#unrelated"
        self.rejected("factor")

    def test_changed_value_requires_a_check_on_the_related_output_after_recovery(self):
        self.scenes[3]["checks"][1]["selector"] = "#other"
        self.rejected("下游|联动|恢复")

    def test_workspace_switch_does_not_count_as_a_rule_change(self):
        self.scenes[0]["checks"][0]["workspace"] = "formal"
        self.rejected("同时|混用")

    def test_trial_cannot_jump_controls_or_rename_primary_task(self):
        self.scenes[1]["checks"][0]["selector"] = "#something-else"
        self.rejected("控件|字段")

    def test_rejection_requires_real_feedback_and_no_overwrite(self):
        failure = self.scenes[2]
        failure["checks"][0]["reason"] = "#missing"
        self.rejected("错误|原因|提示")
        failure["checks"][0]["reason"] = "#conflict"
        failure["checks"][0]["text"] = "被覆盖"
        self.rejected("保留|覆盖|拒绝")

    def test_recovery_must_change_the_result(self):
        self.scenes[3]["checks"][0]["text"] = "晚班"
        self.rejected("恢复|纠正")

    def test_trial_sequence_and_action_are_mandatory(self):
        self.scenes[2], self.scenes[3] = self.scenes[3], self.scenes[2]
        self.rejected("顺序|阶段")
        self.scenes[2], self.scenes[3] = self.scenes[3], self.scenes[2]
        self.scenes[1]["steps"] = [{"action": "wait", "selector": "#route"}]
        self.rejected("操作|变更")

    def test_workspace_uses_only_a_resettable_demo_never_overwrites_formal(self):
        q = self.scenes[6]["checks"][0]
        q["value"] = "演示修改"
        self.rejected("重置|演示")
        q["value"] = "小组甲"
        self.rejected("重置|演示")
        q["value"] = "演示初始"
        self.scenes[7]["checks"][0]["value"] = "被清空"
        self.rejected("正式")

    def test_restore_needs_restart_and_cannot_reenter_the_expected_data(self):
        self.scenes[7]["steps"].pop()
        self.rejected("重开|刷新|重启")
        self.scenes[7]["steps"].append({"action": "reload"})
        self.scenes[7]["steps"].append(
            {"action": "fill", "selector": "#replacement", "value": "小组甲"}
        )
        self.rejected("输入|重填|还原")

    def test_missing_or_malformed_stage_cannot_hide(self):
        self.scenes[5]["checks"][0]["workspace"] = "formal"
        self.rejected("顺序|阶段")
        self.scenes[5]["checks"][0].pop("workspace")
        self.rejected("顺序|阶段")

    def test_empty_view_can_precede_a_business_flow_without_fake_results(self):
        self.scenes.insert(
            0,
            dict(
                file="empty.png",
                flow="调整发车",
                visual_only=True,
                features=[],
                steps=[dict(action="wait", selector="#empty")],
                checks=[dict(selector="#empty", text="请先导入")],
            ),
        )
        capabilities.check(self.spec, self.scenes)
        replay.check_plan(self.scenes, self.spec["features"], edition=4)
        with self.assertRaises(ValueError):
            replay.check_plan(self.scenes, self.spec["features"])
        self.scenes[0].pop("visual_only")
        self.rejected("场景|能力")

    def test_dialog_click_does_not_exercise_an_idle_business_flow(self):
        self.scenes[-1]["steps"] = [dict(action="wait", selector="#report")]
        self.scenes.append(
            dict(
                file="help.png",
                flow="检查报表",
                visual_only=True,
                features=[],
                steps=[dict(action="click", selector="#help")],
                checks=[dict(selector="dialog", text="快捷键")],
            )
        )
        self.rejected("缺少实际操作")

    def test_visual_only_cannot_exempt_a_business_claim(self):
        self.scenes[-1]["visual_only"] = True
        self.rejected("界面|能力")

    def test_relabelled_workflow_and_static_third_screen(self):
        self.scenes[-1]["steps"] = [{"action": "wait", "selector": "#report"}]
        self.rejected("操作")
        a, b = self.spec["benchmarks"][:2]
        b.update({key: a[key] for key in ("initial", "action", "expected")})
        with self.assertRaisesRegex(ValueError, "重复"):
            capabilities.validate(self.spec)

    def test_reason_cannot_reuse_existing_label(self):
        self.scenes[2]["checks"][0]["reason"] = "#gate"
        self.rejected("提示|错误|原因")
        self.scenes[2]["checks"][0]["reason"] = "#conflict"
        self.scenes[1]["checks"].append(self.scenes[2]["checks"][2].copy())
        self.rejected("提示|错误|原因")

    def test_cannot_insert_extra_scene_to_retype_formal_data(self):
        cloned = deepcopy(self.scenes[7])
        cloned["file"] = "reload.png"
        cloned["checks"][0].pop("workspace")
        cloned["steps"] = [
            {"action": "fill", "selector": "#another", "value": "小组甲"}
        ]
        self.scenes.insert(7, cloned)
        self.rejected("输入|重填|还原")

    def test_one_field_cannot_supply_two_results_in_same_scene(self):
        self.scenes[-1]["checks"][1] = {
            "selector": "#report",
            "feature": self.scenes[-1]["features"][1],
            "value": "2",
        }
        self.rejected("重复|同一|复用")

    def test_bad_input_raises_readable_value_errors(self):
        for field, value in (
            ("outcomes", []),
            ("core", []),
            ("isolation", {}),
            ("outcomes", {"调整发车": ["无结果"]}),
        ):
            with self.subTest(field=field):
                broken = deepcopy(self.spec)
                broken["capabilities"][field] = value
                with self.assertRaises(ValueError):
                    capabilities.validate(broken)
        for value in (None, [], [None], [{}], [{"steps": [None]}]):
            with self.subTest(scenes=value), self.assertRaises(ValueError):
                capabilities.check(self.spec, value)
