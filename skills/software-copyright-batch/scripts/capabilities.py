"""V4 task-to-outcome mapping. This validates a plan, it never runs the product."""

import unicodedata
from typing import NamedTuple

from batch import need
from replay import visual_only
from scope_review import meaningful


class _Stage(NamedTuple):
    index: int
    query: dict
    scene: dict
    observed: dict


def template():
    return {"scope": "", "adjustment": "", "isolation": "", "outcomes": {}, "core": {}}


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


def _trial(entries, core):
    original, changed, blocked, corrected = _sequence(
        entries, ["baseline", "changed", "rejected", "recovered"], "trial"
    )
    first, update, failure, recovery = entries
    feature = first.query["feature"]
    need(feature == core[first.scene["flow"]], "联动测试须针对当前流程的核心能力")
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
        if corrected == original:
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
    validate(spec)
    plan = spec["capabilities"]
    need(isinstance(scenes, list) and scenes, "缺少功能验收场景")
    traces = {"trial": [], "workspace": []}
    owners, matched, acted = {}, set(), set()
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
        if any(meaningful(s) or s["action"] == "download" for s in scene["steps"]):
            acted.add(scene["flow"])
        results = _observe(scene, owners)
        for (_, field), (name, value) in results.items():
            wanted = expected[name]
            if name == plan["core"][scene["flow"]] and scene["flow"] not in acted:
                continue  # Seeing the starting value cannot prove a later action worked.
            if value == (" ".join(wanted.split()) if field == "text" else wanted):
                matched.add(name)
        for q in scene["checks"]:
            for field, sequence in traces.items():
                if field in q:
                    sequence.append(_Stage(i, q, scene, results))
    _trial(traces["trial"], plan["core"])
    _workspace(traces["workspace"], scenes)
    need(acted == set(plan["outcomes"]), "部分业务流程缺少实际操作")
    missing = sorted(set(spec["features"]) - matched)
    need(not missing, "以下能力尚未绑定预期结果 " + "、".join(missing))
