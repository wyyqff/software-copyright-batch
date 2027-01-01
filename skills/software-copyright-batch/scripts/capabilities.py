"""V4 task-to-outcome mapping. This validates a plan, it never runs the product."""

import unicodedata
from typing import NamedTuple

from batch import need
from discovery import useful
from replay import visual_only
from scope_review import meaningful
from scout import POLICY


class _Stage(NamedTuple):
    index: int
    query: dict
    scene: dict
    observed: dict


def coverage_template():
    from utility_depth import ROLES

    return dict.fromkeys(ROLES, "")


def template(policy=None):
    plan = {"scope": "", "adjustment": "", "isolation": "", "outcomes": {}, "core": {}}
    if policy == POLICY:
        plan["coverage"] = coverage_template()
    return plan


def depth_review(spec, scenes=None) -> list[str]:
    """Advisory only. Never change historical capability counts or replay gates."""
    from depth import review

    try:
        hints = review(spec, scenes)
        if (
            spec.get("edition") == 4
            and spec.get("policy") == POLICY
            and len(hints) < 4
        ):
            hints.extend(_handoff_review(spec))
        return hints
    except (AttributeError, KeyError, TypeError, ValueError):
        # A draft may be inspected before check_plan. Its actual validator owns errors.
        return ["请先核对规格和场景字段，当前草稿不足以判断条件是否独立生效。"]


def _handoff_review(spec):
    """Can the declared delivery be traced to a decision, not just the import?"""
    from utility_depth import _contains, _text as label

    plan = spec["capabilities"]
    linked = {}
    for pos, row in enumerate(spec["benchmarks"], 1):
        flow = row["flow"]
        jobs = plan["outcomes"][flow]
        initial = label(row["initial"])
        follows = pos == 1
        # The import "A17 早班 2 辆" already contains "早班". Remove longer
        # matches before looking for a separate reference to the decision.
        for value in sorted(linked, key=len, reverse=True):
            if _contains(initial, value):
                if linked[value]:
                    follows = True
                    break
                initial = initial.replace(value, " ")
        if plan["coverage"]["handoff"] in jobs:
            if follows:
                return []
            return [
                f"第 {pos} 条流程交付的内容未能追溯到首条流程的判断或联动结果。"
                "保留原件，只改一次决定，读回交付物。接收人据此会改哪一步？"
                "若两次应有区别却完全相同，检查是否一直在用原始输入。"
            ]
        decisions = {plan["core"][flow], row.get("effect")}
        for name, result in jobs.items():
            # A value shared with an unrelated task cannot identify its source.
            value = label(result)
            linked[value] = linked.get(value, True) and follows and name in decisions
    return []


def _text(value):
    return isinstance(value, str) and value.strip().casefold() not in {
        "",
        "待定",
        "待补",
        "待填写",
        "todo",
        "tbd",
        "...",
    }


def _key(value):
    return "".join(unicodedata.normalize("NFKC", value).casefold().split())


def features(value):
    """Build the existing flat spec.features from one set of named tasks."""
    need(isinstance(value, dict), "请填写业务能力规划 capabilities")
    groups = value.get("outcomes")
    need(isinstance(groups, dict) and groups, "请按流程填写业务能力与预期结果")
    seen, names = set(), []
    for flow, jobs in groups.items():
        need(_text(flow) and isinstance(jobs, dict) and jobs, "每条流程都需要业务能力")
        for name, result in jobs.items():
            need(_text(name) and name == name.strip(), "业务能力名不能为空或带首尾空格")
            need(_key(name) not in seen, f"业务能力重复 {name}，跨流程复用只计一次")
            need(
                _text(result)
                and result.strip() not in {"提交成功", "保存成功", "操作成功"}
                and _key(name) != _key(result),
                f"{name} 须给出该样本的业务结果，不能只检查按钮名或成功提示",
            )
            names.append(name)
            seen.add(_key(name))
    return names


def validate(spec):
    need(isinstance(spec, dict), "请提供包含能力和验收流程的规格")
    plan = spec.get("capabilities")
    names = features(plan)
    listed = spec.get("features")
    need(
        isinstance(listed, list)
        and len(names) == len(listed) >= 8
        and all(_text(n) for n in listed)
        and set(names) == set(listed),
        "功能清单须与各流程的独立能力一致，至少保留八项，默认规划约 40 项",
    )
    need(_text(plan.get("scope")), "请按同类软件的实际任务说明范围取舍")
    if not 32 <= len(names) <= 48:
        need(
            _text(plan.get("adjustment")),
            f"当前 {len(names)} 项偏离约 40 项的目标，请说明行业取舍，勿拆分按钮凑数",
        )
    need(_text(plan.get("isolation")), "请说明演示与正式数据的隔离及重置方式")
    benchmarks = spec.get("benchmarks")
    need(
        isinstance(benchmarks, list)
        and len(benchmarks) >= 3
        and all(
            isinstance(b, dict)
            and all(
                _text(b.get(k))
                for k in ("flow", "initial", "action", "expected", "failure")
            )
            for b in benchmarks
        ),
        "请给出三条以上可独立复验的流程、起点、操作、预期和失败条件",
    )
    flows = [b["flow"] for b in benchmarks]
    journeys = {
        tuple(_key(b[k]) for k in ("initial", "action", "expected")) for b in benchmarks
    }
    need(len(journeys) == len(flows), "验收流程的起点、操作和结果重复，不能只改流程名")
    need(
        len({_key(f) for f in flows}) == len(flows)
        and set(flows) == set(plan["outcomes"]),
        "业务能力归属须与验收流程一一匹配",
    )
    core = plan.get("core")
    need(
        isinstance(core, dict)
        and set(core) == set(flows)
        and all(_text(core[f]) and core[f] in plan["outcomes"][f] for f in flows),
        "请为每条流程指定属于该流程的核心业务能力",
    )
    rules = business_rules(spec)
    if rules:
        _validate_rules(rules, plan["outcomes"])
    if "policy" in spec or "coverage" in plan:
        import utility_depth

        utility_depth.validate(spec)


def build_order(spec):
    """Give the implementer a useful build order without another planning file."""
    plan = spec["capabilities"]
    rows = ["先交接首条流程的实际结果，再按业务顺序补全各项操作"]
    for n, path in enumerate(spec["benchmarks"], 1):
        name = path["flow"]
        links = [plan["core"][name]]
        if path["effect"]:
            links.append(path["effect"])
        notes = ["同题对照"] if n == 1 else []
        if path.get("factor"):
            notes.append("分开改变两个条件")
        if path.get("preserve"):
            notes.append("复核未选对象")
        suffix = "（" + "、".join(notes) + "）" if notes else ""
        rows.append(
            f"  {name}　{' → '.join(links)}{suffix}　共 {len(plan['outcomes'][name])} 项"
        )
    return "\n".join(rows)


def business_rules(spec):
    """Index the existing benchmarks by core task. V4.0 has no such contract."""
    if spec.get("method") != "4.1":
        return {}
    core = spec["capabilities"]["core"]
    return {core[b["flow"]]: b for b in spec["benchmarks"]}


def _validate_rules(rules, outcomes):
    seen = set()
    for main, row in rules.items():
        flow, rule = row["flow"], row.get("rule")
        jobs = outcomes[flow]
        effect, factor = row.get("effect"), row.get("factor", "")
        available = set(jobs) - {main}
        need(
            isinstance(effect, str) and effect in (available or {""}),
            f"{flow} 的 effect 须指向该流程中不同于核心的下游能力，单项流程留空",
        )
        if isinstance(factor, dict):
            need(
                set(factor) == {"before", "recovered"}
                and all(useful(v) for v in factor.values())
                and factor["before"].split() != factor["recovered"].split(),
                f"{flow} 的输入条件 factor 需指明 before 与 recovered 两种不同的实际值",
            )
        else:
            need(
                factor == ""
                or (_text(factor) and factor in available and factor != effect),
                f"{flow} 的 factor 必须是独立于核心和下游结果的同流程能力，或两种输入条件",
            )
        preserve = row.get("preserve", "")
        need(
            preserve == "" or (useful(preserve) and preserve not in jobs),
            f"{flow} 的 preserve 请填写保持不变的对象及其可见内容",
        )
        need(
            not (factor or preserve) or effect,
            f"{flow} 只能在存在下游联动的流程指定第二因素或受保护对象",
        )
        # Reject copied labels and obvious filler. A reviewer still needs to
        # check the business meaning against the industry's own examples.
        need(_text(rule) and useful(rule), f"{flow} 缺少业务规则 rule")
        key = _key(rule).strip("。.,，!！")
        copies = [
            flow,
            *jobs,
            *jobs.values(),
            row["action"],
            row["expected"],
            row["failure"],
        ]
        need(
            len(key) > 1
            and any(c.isalpha() for c in key)
            and key
            not in {"规则", "业务规则", "按规则处理", "按要求处理", "正常", "成功"}
            and key not in {_key(s).strip("。.,，!！") for s in copies},
            f"{flow} 请说明输入或条件如何决定结果，不要重复操作、名称或预期",
        )
        need(key not in seen, f"{flow} 重复使用其他流程的业务规则")
        seen.add(key)
    need(any(b["effect"] for b in rules.values()), "请至少选一条有下游结果的联动流程")
    need(
        sum(bool(b.get("factor") or b.get("preserve")) for b in rules.values()) <= 1,
        "只在同一条联动流程指定第二影响因素和受保护对象",
    )


def _result(q):
    selector = q.get("selector")
    fields = [k for k in ("text", "value") if k in q]
    need(
        _text(selector) and len(fields) == 1 and _text(q[fields[0]]),
        "功能断言须验证可见的完整 text 或 value，外观、计数和子串可另行检查",
    )
    field = fields[0]
    value = q[field]
    # Playwright normalizes visible text but compares input values exactly.
    result = " ".join(value.split()) if field == "text" else value
    return (selector.strip(), field), result


def _observe(scene, owners):
    """Return (selector, field) -> (feature, result) for visible business checks."""
    results, claimed, selectors = {}, set(), set()
    for q in scene["checks"]:
        if not {"feature", "trial", "workspace"}.intersection(q):
            continue
        need(
            "trial" not in q or "workspace" not in q,
            "同一断言不能同时证明业务规则变化和工作区切换",
        )
        name = q.get("feature")
        need(_text(name) and name in scene["features"], "功能断言缺少当前场景的能力名")
        key, value = _result(q)
        need(
            key[0] not in selectors
            and owners.setdefault((key[0], value), name) == name,
            f"{name} 重复引用同一结果，请核对控件与实际业务区别",
        )
        need(
            key[1] != "value"
            or not any(
                s["action"] in ("fill", "select")
                and s.get("selector") == key[0]
                and s.get("value") == value
                for s in scene["steps"]
            ),
            f"{name} 不能只核对刚输入的原值回显",
        )
        results[key] = name, value
        selectors.add(key[0])
        claimed.add(name)
    need(
        claimed == set(scene["features"]),
        "以下能力缺少独立结果断言 "
        + "、".join(sorted(set(scene["features"]) - claimed)),
    )
    return results


def _sequence(entries, stages, field):
    need(
        [item.query.get(field) for item in entries] == stages
        and len({item.index for item in entries}) == len(stages),
        f"{field} 阶段顺序有误，每种状态各取一个独立场景 " + " → ".join(stages),
    )
    first = entries[0]
    control = _result(first.query)[0]
    values = []
    for stage in entries:
        key, value = _result(stage.query)
        need(
            key == control
            and stage.query["feature"] == first.query["feature"]
            and stage.scene["flow"] == first.scene["flow"],
            f"{field} 须在同一流程核对同一能力、控件和字段",
        )
        need(
            any(meaningful(step) for step in stage.scene["steps"]),
            f"{field} 阶段缺少实际操作",
        )
        values.append(value)
    return values


def trial_roles(rules, main):
    """Use the same planned dependency for browser and native evidence."""
    if not rules:
        return "", ""
    need(main in rules and rules[main]["effect"], "联动场景须选有下游结果的核心能力")
    row = rules[main]
    need(
        row.get("factor")
        or row.get("preserve")
        or not any(b.get("factor") or b.get("preserve") for b in rules.values()),
        "请在指定第二影响因素或受保护对象的流程核对联动",
    )
    return row["effect"], row.get("factor", "")


def check_factor(values, original, recovered, linked_before, linked_now):
    first, changed, rejected, final_factor = values
    need(
        first == changed == rejected
        and unicodedata.normalize("NFKC", final_factor).split()
        != unicodedata.normalize("NFKC", first).split(),
        "第二影响因素须在变更和拒绝时保持原值，恢复时再单独改变",
    )
    need(
        original == recovered and linked_before != linked_now,
        "第二影响因素须在主值恢复原状时改变下游结果。若不影响结果，移除 factor 并核对预期",
    )


def _matches(field, actual, expected):
    return actual == (" ".join(expected.split()) if field == "text" else expected)


def supporting_values(row):
    """Inputs and protected bystanders are evidence, not extra capabilities."""
    values = {}
    if row.get("preserve"):
        values["preserve"] = (row["preserve"],) * 4
    factor = row.get("factor")
    if isinstance(factor, dict):
        values["factor"] = (factor["before"],) * 3 + (factor["recovered"],)
    return values


def _supporting_checks(scenes, row):
    # Track each fact on one dedicated control through all four screens.
    # This uses ordinary replay assertions and adds neither actions nor jobs.
    roles = {}
    for name, expected in supporting_values(row).items():
        common = None
        need(len(scenes) == 4, "请在联动四幕核对附加条件")
        for scene, target in zip(scenes, expected):
            occupied = {
                q["selector"].strip() for q in scene["checks"] if "feature" in q
            }
            edited = {
                step.get("selector", "").strip()
                for step in scene["steps"]
                if step["action"] in {"fill", "select"}
                and isinstance(step.get("selector"), str)
            }
            candidates = set()
            for q in scene["checks"]:
                if "feature" in q or not any(
                    _text(q.get(k)) for k in ("text", "value")
                ):
                    continue
                key, actual = _result(q)
                if key[0] in occupied | edited or key[0] in roles:
                    continue
                if _matches(key[1], actual, target):
                    candidates.add(key)
            common = candidates if common is None else common & candidates
        need(
            common and len(common) == 1,
            f"请在四幕核对同一独立控件的 {name}，用完整 text 或 value，不能计成功能",
        )
        roles[next(iter(common))[0]] = name
    return roles


def replay_args(spec, scenes):
    """Share only the selectors of the planned bystanders with browser replay."""
    if spec.get("edition") != 4:
        return {}
    options = {"edition": 4}
    for rule in business_rules(spec).values():
        if supporting_values(rule):
            states = [s for s in scenes if any(q.get("trial") for q in s["checks"])]
            options["support"] = _supporting_checks(states, rule)
    return options


def _inactive(scene):
    return any(
        q.get("trial") == "rejected" or q.get("workspace") in ("demo", "reset")
        for q in scene["checks"]
    )


def _trial(entries, plan, rules):
    original, changed, blocked, corrected = _sequence(
        entries, ["baseline", "changed", "rejected", "recovered"], "trial"
    )
    first, update, failure, recovery = entries
    feature = first.query["feature"]
    flow = first.scene["flow"]
    need(feature == plan["core"][flow], "联动测试须针对当前流程的核心能力")
    effect, factor = trial_roles(rules, feature)
    need(original != changed, "改变输入后需观察核心规则引起的业务结果变化")
    after = update.observed
    related = [
        key
        for key, (name, value) in first.observed.items()
        if name != feature
        and key in after
        and after[key][0] == name
        and after[key][1] != value
    ]
    need(related, "改变核心输入时请同时核对一个发生联动的下游业务结果")
    joint = {}
    if effect:
        controls = [key for key in related if after[key][0] == effect]
        need(len(controls) == 1, f"请在同一控件核对指定的下游联动结果 {effect}")
        required = {_result(first.query)[0]: feature, controls[0]: effect}
        _supporting_checks([stage.scene for stage in entries], rules[feature])
        if factor:
            control = controls[0]
            need(control in recovery.observed, "请核对恢复后的下游结果")
            values = (
                [factor["before"]] * 3 + [factor["recovered"]]
                if isinstance(factor, dict)
                else None
            )
        if factor and isinstance(factor, str):
            keys = [k for k, (name, _) in first.observed.items() if name == factor]
            need(
                len(keys) == 1
                and all(
                    stage.observed.get(keys[0], (None,))[0] == factor
                    for stage in entries
                ),
                f"请在四个阶段核对同一第二影响因素 {factor}",
            )
            values = [stage.observed[keys[0]][1] for stage in entries]
            required[keys[0]] = factor
        if factor:
            check_factor(
                values,
                original,
                corrected,
                first.observed[control][1],
                recovery.observed[control][1],
            )
        # Never assemble a successful handoff from values seen at different times.
        expected = plan["outcomes"][flow]
        eligible = (recovery,) if factor else (update, recovery)
        for stage in eligible:
            if _inactive(stage.scene):
                continue
            if all(
                key in stage.observed
                and stage.observed[key][0] == name
                and _matches(key[1], stage.observed[key][1], expected[name])
                for key, name in required.items()
            ):
                joint = dict.fromkeys(required.values(), stage.index)
                break
        need(
            joint,
            f"{flow} 的核心和下游联动结果须在同一次有效操作后共同达到预期",
        )
    for key in related:
        name = after[key][0]
        need(
            failure.observed.get(key) == after[key],
            f"拒绝无效输入时应保留下游结果 {name}",
        )
        restored = recovery.observed.get(key)
        need(
            restored and restored[0] == name,
            f"纠正后请再次核对联动字段 {name}",
        )
        if corrected == original and not (factor and name == effect):
            need(
                restored == first.observed[key],
                f"恢复原核心结果后下游结果 {name} 未还原",
            )
    reason = failure.query.get("reason")
    alerts = [
        q["text"]
        for q in failure.scene["checks"]
        if q.get("selector") == reason and _text(q.get("text")) and "feature" not in q
    ]
    need(
        _text(reason)
        and reason.strip() != first.query["selector"].strip()
        and len(alerts) == 1
        and not any(
            q.get("selector") == reason and q.get("text") == alerts[0]
            for stage in (first, update, recovery)
            for q in stage.scene["checks"]
        ),
        "拒绝无效输入时，reason 必须指向同场景实际可见的错误提示全文",
    )
    need(changed == blocked, "拒绝无效输入时应保留上一次有效的业务结果")
    need(corrected != blocked, "纠正后应再次观察到可用的业务结果变化")
    return joint


def _workspace(entries, scenes):
    formal, demo, reset, restored = _sequence(
        entries, ["formal", "demo", "reset", "restored"], "workspace"
    )
    need(len({formal, demo, reset}) == 3, "演示修改、重置结果与正式数据须可区分")
    need(restored == formal, "重置演示后正式区应保留原有数据")
    steps = [
        step
        for scene in scenes[entries[2].index + 1 : entries[3].index + 1]
        for step in scene["steps"]
    ]
    need(any(s["action"] == "reload" for s in steps), "请刷新或重开后核对正式数据")
    need(
        not any(s["action"] in {"fill", "upload"} for s in steps),
        "切回正式区时不能靠重新输入或导入还原样本",
    )


def check(spec, scenes):
    """Require one distinct expected observation per job, plus two short traces."""
    witnesses(spec, scenes)


def _advance(progress, required, results, expected, index):
    """Keep the last uncontested observations for the current business action."""
    observed = set()
    for (_, field), (name, value) in results.items():
        if name not in required:
            continue
        if not _matches(field, value, expected[name]):
            # Do not carry an apparently correct side value across a
            # contradiction of either half of this handoff.
            progress.clear()
            return
        observed.add(name)
    for name in observed:
        progress.setdefault(name, index)


def witnesses(spec, scenes, *, finish=None) -> dict[str, int]:
    """Validate once and return each task's earliest qualifying zero-based scene index."""
    validate(spec)
    plan = spec["capabilities"]
    rules = business_rules(spec)
    need(isinstance(scenes, list) and scenes, "缺少功能验收场景")
    traces = {"trial": [], "workspace": []}
    owners, matched, acted = {}, {}, set()
    pending = {flow: {} for flow in plan["outcomes"]}
    active = set()
    for i, scene in enumerate(scenes):
        need(
            isinstance(scene, dict)
            and _text(scene.get("flow"))
            and scene["flow"] in plan["outcomes"]
            and isinstance(scene.get("features"), list)
            and all(
                isinstance(scene.get(k), list) and scene[k] for k in ("steps", "checks")
            )
            and all(_text(n) for n in scene["features"])
            and len(set(scene["features"])) == len(scene["features"])
            and all(isinstance(q, dict) for q in scene["checks"])
            and all(
                isinstance(s, dict)
                and _text(s.get("action"))
                and isinstance(s.get("value", ""), str)
                for s in scene["steps"]
            ),
            f"第 {i + 1} 个场景的流程、功能、步骤或断言无效",
        )
        if visual_only(scene):
            continue
        expected = plan["outcomes"][scene["flow"]]
        need(
            scene["features"] and set(scene["features"]) <= set(expected),
            f"第 {i + 1} 个场景的功能归属流程不符",
        )
        main = plan["core"][scene["flow"]]
        effect = rules[main]["effect"] if rules else None
        flow = scene["flow"]
        if rules and _inactive(scene):
            active.discard(flow)
            pending[flow].clear()
        elif any(meaningful(s) or s["action"] == "download" for s in scene["steps"]):
            acted.add(flow)
            active.add(flow)
        results = _observe(scene, owners)
        required = {main, effect} if effect else {main}
        if rules:
            factor = rules[main].get("factor")
            if isinstance(factor, str) and factor:
                required.add(factor)
            if flow in active:
                _advance(pending[flow], required, results, expected, i)
            complete = required <= pending[flow].keys()
            if i == finish:
                need(
                    complete,
                    "同题计步终点须保有一致的核心和下游结果，不能沿用已失效的读数",
                )
            if complete:
                for name in required:
                    matched.setdefault(name, pending[flow][name])
        for (_, field), (name, value) in results.items():
            if name in required and (rules or flow not in acted):
                continue
            if _matches(field, value, expected[name]):
                matched.setdefault(name, i)
        for q in scene["checks"]:
            for field, sequence in traces.items():
                if field in q:
                    sequence.append(_Stage(i, q, scene, results))
    # The trial's joint result takes precedence over an earlier matching label.
    matched.update(_trial(traces["trial"], plan, rules))
    _workspace(traces["workspace"], scenes)
    need(acted == set(plan["outcomes"]), "部分业务流程缺少实际操作")
    missing = sorted(set(spec["features"]) - matched.keys())
    need(not missing, "以下能力尚未绑定预期结果 " + "、".join(missing))
    if spec.get("policy") == POLICY:
        import utility_depth

        utility_depth.browser(spec, scenes, matched)
    return matched
