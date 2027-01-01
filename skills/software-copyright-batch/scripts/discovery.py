"""Decide from comparable tasks. No network calls, source execution or estimates of approval."""

from datetime import date
from difflib import SequenceMatcher
import re

from batch import checked, load, need
from research_review import concrete, norm, reference, reuse_evidence

AXES = ("object", "rule", "output")
SHORTLIST = 3
COUNT = 15


def template():
    return dict.fromkeys(
        (*AXES, "task", "sample", "peer", "url", "metric", "evidence", "tradeoff"), ""
    ) | dict(before=None, after=None, gain=None)


def useful(value):
    return (
        isinstance(value, str)
        and 0 < len(value.strip()) <= 2000
        and concrete(value)
        and norm(value) not in {"todo", "tbd", "待填", "待确认", "待验证", "略"}
    )


def profile(row):
    need(
        isinstance(row, dict)
        and all(useful(row.get(k)) and len(row[k]) <= 80 for k in AXES),
        "历史与入围对照需简述业务对象、核心规则、输出物，每项不超过 80 字",
    )
    return {k: row[k] for k in AXES}


def anonymous(row):
    item = profile(row)
    for text in item.values():
        need(
            not re.search(
                r"[\r\n\\@]|https?://|(?<!\d)\d{7,}|[a-z]:/|/(?:home|users)/",
                text,
                re.I,
            ),
            "历史特征疑似包含账号、长号码、网址或路径，请先脱敏",
        )
    return item


def library(rows):
    need(isinstance(rows, list), "历史经验应为脱敏数组")
    for row in rows:
        need(
            isinstance(row, dict) and set(row) == set(AXES),
            "历史只接受 object、rule、output",
        )
        anonymous(row)
    return rows


def duplicates(a, b):
    # Designed for short canonical phrases in the same language, not semantic similarity.
    return (
        sum(
            SequenceMatcher(None, norm(a[k]), norm(b[k]), autojunk=False).ratio()
            >= 0.84
            for k in AXES
        )
        >= 2
    )


def prior(base, names):
    """Freeze only peer profiles, so adding a later idea cannot revoke an older choice."""
    profiles = []
    for key, _ in names:
        plan = base / "plans" / key
        other = load(checked(plan, "decision.json"))
        if other.get("edition") == 4:
            profiles.append(profile(other.get("profile")))
    return profiles


def materials(brief):
    sources = {}
    seen = set()
    for row in brief["sources"]:
        url = row["url"]
        tag = reference(url)
        need(tag and tag not in seen, "请使用不同的 HTTPS 原文，排除搜索页和同页别名")
        seen.add(tag)
        need(
            row.get("access") == "read" and useful(row.get("finding")),
            "仅把已读原文及实际发现放入立项依据，摘要和受限页另记缺口",
        )
        try:
            age = (date.today() - date.fromisoformat(row.get("checked_on", ""))).days
        except (TypeError, ValueError):
            age = -1
        need(0 <= age <= 7, "逐条核实来源的实际复查日，应在最近七天内")
        if row["kind"] == "github":
            need(
                row.get("use") == "ideas"
                or (
                    row.get("use") == "reuse"
                    and re.fullmatch(r"[a-fA-F0-9]{40}", row.get("revision") or "")
                    and all(
                        reuse_evidence(row.get(k)) for k in ("license", "obligations")
                    )
                ),
                "开源复用需记录版本、许可和履约方式，只借鉴方法用 ideas",
            )
        sources[url] = row["kind"]
    return sources


def title(s):
    return re.sub(r"(管理系统|软件|工具|平台|系统)$", "", norm(s))


def related(name, old):
    a, b = title(name), title(old)
    return bool(a and b) and SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.82


def edition(plan, brief):
    value = brief.get("edition", 3)
    marker = plan / "edition.json"
    if marker.exists() or marker.is_symlink():
        stored = load(checked(plan, "edition.json"))
        fixed = stored.get("fixed") if isinstance(stored, dict) else None
        number = stored.get("edition") if isinstance(stored, dict) else stored
        need(value == number == 4, "新计划不能更改调研格式版本")
        need(fixed == brief.get("fixed"), "不能更改委托指定的题目或开放选题范围")
        if fixed:
            need(
                [t["name"] for t in brief["topics"]] == [fixed],
                "仅比较委托时指定的题目",
            )
    else:
        need(
            value == 3 and not {"history", "trials", "fixed"}.intersection(brief),
            "缺少或混用了计划格式标识，按原版本恢复",
        )
    return value


def candidates(brief, ranked):
    fixed = brief.get("fixed")
    if fixed:
        need(len(ranked) == 1 and ranked[0]["name"] == fixed, "指定题目范围不一致")
    else:
        need(len(ranked) >= COUNT, "新方向至少比较 15 项候选")
    names = set()
    for item in brief["topics"]:
        key = title(item["name"])
        need(
            key and key not in names and useful(item["reason"]),
            "去掉软件等后缀后题目重复或缺少取舍",
        )
        names.add(key)
    possible = [
        row["name"]
        for row in ranked
        if not row["similar"] and not row["exclude"] and row["points"] > 0
    ]
    if fixed:
        need(possible, "指定题目存在排除条件，请先核实需求、权限与历史差异")
    else:
        need(len(possible) >= SHORTLIST, "需三项可行候选，请补做调研")
    return possible


def measured(trial, after):
    """All measures count losses for one task; smaller is better."""
    before, gain = trial["before"], trial["gain"]
    metric = trial["metric"]
    need(metric in ("steps", "errors", "blocked"), "metric 选 steps、errors 或 blocked")
    need(
        all(type(n) is int and n >= 0 for n in (before, after, gain)) and gain > 0,
        "前后次数用非负整数，目标改善量须为正整数",
    )
    if metric == "blocked":
        need(max(before, after, gain) <= 1, "使用阻碍只记 0 或 1")
    if metric == "steps":
        need(before and after, "步骤数不含零步，自动处理也应包括启动任务")
    return before - after >= gain


def agreement(trial):
    """Keep the comparison fixed while allowing new observations and source dates."""
    return {
        k: trial[k]
        for k in ("task", "sample", "peer", "url", "metric", "before", "gain")
    }


def qualify(brief, ranked, peers):
    possible = candidates(brief, ranked)
    sources = materials(brief)
    history = library(brief.get("history", [])) + library(peers)
    trials = brief.get("trials")
    need(
        isinstance(trials, dict) and not set(trials) - {row["name"] for row in ranked},
        "对照记录需按真实题名索引",
    )
    missing = [n for n in possible[:SHORTLIST] if n not in trials]
    need(not missing, "请补齐前三项同题对照 " + "、".join(missing))
    checked_profiles = []
    experiments = {}
    for row in ranked:
        name = row["name"]
        row["hold"] = ""
        if name not in possible:
            continue
        if name not in trials:
            row["hold"] = "尚未同题对照"
            continue
        trial = trials[name]
        p = profile(trial)
        need(
            not any(duplicates(p, q) for q in checked_profiles),
            f"入围方向雷同，先合并重复选题 {name}",
        )
        checked_profiles.append(p)
        need(
            all(
                useful(trial.get(k))
                for k in ("task", "sample", "peer", "evidence", "tradeoff")
            ),
            f"缺同一任务、样本、对手、实测依据或代价 {name}",
        )
        need(
            sources.get(trial.get("url")) in {"industry", "failure", "github"},
            f"对照需引用已读过的同行原文 {name}",
        )
        better = measured(trial, trial["after"])
        # Keep signs, case-sensitive units and decimals. Sharing a sample is fine.
        key = tuple(agreement(trial).values()) + (trial["after"], trial["evidence"])
        previous = experiments.setdefault(key, name)
        need(
            previous == name,
            f"{previous} 与 {name} 重复使用整份同题试验，请核实各自操作和结果",
        )
        if any(duplicates(p, old) for old in history):
            row["hold"] = "与历史作品的核心业务重复"
        elif not better:
            row["hold"] = "同题优势未达到预设目标"
    winner = next((r for r in ranked if r["name"] in possible and not r["hold"]), None)
    if brief.get("fixed"):
        need(winner, "指定题目缺乏独立优势，改进方案并复测，不能擅自换题")
    else:
        need(winner, "尚无独立且有优势的方案，按顺位补做同题对照或换题")
        skipped = [
            n for n in possible[: possible.index(winner["name"])] if n not in trials
        ]
        need(not skipped, "请先按顺位补做同题对照 " + "、".join(skipped))
    return profile(trials[winner["name"]])


def recheck(brief, decision):
    current = [dict(row) for row in decision["ranking"]]
    historical = decision.get("titles")
    need(isinstance(historical, dict), "缺历史比对，请重新 rank")
    for row in current:
        expected = sorted(k for k, v in historical.items() if related(row["name"], v))
        need(row["similar"] == expected, "历史条目不符，请重新 rank")
    chosen = qualify(brief, current, decision["peers"])
    need(
        current == decision["ranking"] and chosen == decision.get("profile"),
        "入围或历史取舍不一致，请重新 rank",
    )


def result_template():
    return {"observed": None, "scene": "", "result": "", "record": ""}


def verify_result(brief, spec, review, scenes):
    """Re-check the winning comparison against an actual output in the released version."""
    trial = brief["trials"][spec["topic"]]
    row = review.get("advantage")
    need(
        isinstance(row, dict)
        and useful(row.get("record"))
        and useful(row.get("result")),
        "补齐 review.advantage 的同题实测结果与过程",
    )
    need(measured(trial, row.get("observed")), "成品实测未达到立项优势，修正流程后重测")
    matches = [
        check
        for scene in scenes
        if scene["file"] == row.get("scene")
        for check in scene["checks"]
        if check.get("feature") in spec["features"]
        and row["result"] in (check.get("text"), check.get("value"))
    ]
    need(matches, "同题结果必须对应所指截图中的业务断言")
    end = next(i for i, s in enumerate(scenes) if s["file"] == row["scene"])
    scene = scenes[end]
    need(
        not scene.get("visual_only")
        and all(
            q.get("trial") != "rejected" and q.get("workspace") not in ("demo", "reset")
            for q in scene["checks"]
        ),
        "不能把拒绝后的旧值、演示重置或失败现场当作成功结果",
    )
    main = spec["benchmarks"][0]["flow"]
    core = spec["capabilities"]["core"][main]
    selected = [q for q in matches if q["feature"] == core]
    need(scene["flow"] == main and selected, "同题结果应为首条流程的核心能力")
    expected = spec["capabilities"]["outcomes"][main][core]
    need(
        any(
            q["text"].split() == expected.split()
            if "text" in q
            else q["value"] == expected
            for q in selected
        ),
        "同题结果须达到首条流程约定的核心预期，不能提前结束计步",
    )
    if trial["metric"] == "steps":
        # Count the same journey from its fixed starting state. Waiting for UI is not a step.
        count = sum(
            step["action"] != "wait"
            for scene in scenes[: end + 1]
            for step in scene["steps"]
        )
        need(
            row["observed"] == count,
            f"实测步骤应与回放从起点至该场景的 {count} 个操作一致",
        )
