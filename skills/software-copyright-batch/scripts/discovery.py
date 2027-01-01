"""Decide from comparable tasks. No network calls, source execution or estimates of approval."""

from datetime import date
from difflib import SequenceMatcher
from hashlib import sha256
import re
import unicodedata

from batch import checked, load, need
import scout
import journey
from research_review import concrete, norm, reference, reuse_evidence

AXES = ("object", "rule", "output")
SHORTLIST = 3
COUNT = 15
OUTSIDE_LOSS = "把每笔取数和交还算回去后优势消失，检查能否直接使用原件并交还可用结果"
REOPEN_LOSS = "计入每批开工和首次准备后，合计没有净节省"


def template(method=None):
    fields = dict.fromkeys(
        (*AXES, "task", "sample", "peer", "url", "metric", "evidence", "tradeoff"), ""
    ) | dict(before=None, after=None, gain=None)
    if method == "4.1":
        fields.update(need_url="", switch_if="", alternatives=[])
    return fields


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


def shared_axes(a, b):
    # The axes must belong to one earlier product. Do not combine the object
    # of one work and the result of another to manufacture a duplicate.
    return tuple(
        k
        for k in AXES
        if SequenceMatcher(None, norm(a[k]), norm(b[k]), autojunk=False).ratio() >= 0.84
    )


def duplicates(a, b):
    return len(shared_axes(a, b)) >= 2


def prior(base, names, *, utility=False):
    """Freeze only peer profiles, so adding a later idea cannot revoke an older choice."""
    profiles, problems = [], set()
    for key, _ in names:
        plan = base / "plans" / key
        other = load(checked(plan, "decision.json"))
        if other.get("edition") == 4:
            profiles.append(profile(other.get("profile")))
            if other.get("method") == "4.1":
                description = other.get("agreement", {}).get("opportunity")
                need(useful(description), "同批已选题目的业务问题缺失，请先核实其记录")
                problems.add(problem_token(description))
                if utility and other.get("policy") == scout.POLICY:
                    # A later plan must not resurrect a known solution by
                    # changing its title or loss description. Transfer only hashes.
                    for item in other.get("ranking", []):
                        finding = item.get("market", {})
                        if (
                            item.get("name") == other["selected"]
                            or finding.get("state") == "covered"
                        ):
                            task = finding.get("task")
                            if useful(task):
                                problems.add(problem_token("core|" + task))
    return profiles, sorted(problems)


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
        method = stored.get("method") if isinstance(stored, dict) else None
        need(
            method in (None, "4.1") and brief.get("method") == method,
            "不能更改计划的选题方法版本，请恢复原始调研格式",
        )
        policy = stored.get("policy") if isinstance(stored, dict) else None
        need(
            policy in (None, scout.POLICY)
            and brief.get("policy") == policy
            and (policy is None or method == "4.1"),
            "选题筛选规则与建档时不同，恢复原始 policy",
        )
        if "market" in brief or isinstance(stored, dict) and "market" in stored:
            market = brief.get("market")
            need(
                policy == scout.POLICY
                and isinstance(market, str)
                and scout.market_name(market) == stored.get("market") == market,
                "不能更改计划的目标市场，请恢复原始 market",
            )
        if "demand_review" in brief or isinstance(stored, dict) and "demand_review" in stored:
            need(
                "market" in brief
                and brief.get("demand_review") == stored.get("demand_review")
                and brief.get("demand_review") in scout.REVIEWS,
                "日常需求复核规则与建档时不同，恢复原始 demand_review",
            )
        scope = stored.get("product_only", False) if isinstance(stored, dict) else False
        need(
            type(scope) is bool
            and brief.get("product_only", False) is scope
            and (not scope or method == "4.1"),
            "不能更改计划的仅软件开发范围",
        )
        need(fixed == brief.get("fixed"), "不能更改委托指定的题目或开放选题范围")
        if fixed:
            need(
                [t["name"] for t in brief["topics"]] == [fixed],
                "仅比较委托时指定的题目",
            )
    else:
        need(
            value == 3
            and not {
                "history",
                "trials",
                "fixed",
                "method",
                "product_only",
                "policy",
                "market",
                "demand_review",
            }.intersection(brief),
            "缺少或混用了计划格式标识，按原版本恢复",
        )
    return value


def problem_key(description):
    # Punctuation seldom changes a problem. Signs, decimal points, operators
    # and unit case can, especially in scientific and industrial work.
    text = unicodedata.normalize("NFKC", description).strip()
    text = re.sub(r"(?<!\d)\.|\.(?!\d)", "", text)
    return re.sub(
        r"[\s,，。、!?！？:;；_]+",
        "",
        text if re.search(r"\d", text) else text.casefold(),
    )


def problem_token(description):
    # Don't copy another project's problem description into this plan.
    return sha256(problem_key(description).encode("utf-8")).hexdigest()


def candidates(brief, ranked, prior_problems=()):
    fixed = brief.get("fixed")
    grouped = brief.get("method") == "4.1"
    strict = brief.get("policy") == scout.POLICY
    market = {}
    if strict:
        cards = scout.screen(brief["topics"], market=brief.get("market"), review=brief.get("demand_review"))
        market = {card["name"]: card for card in cards}
    if fixed:
        need(len(ranked) == 1 and ranked[0]["name"] == fixed, "指定题目范围不一致")
    elif not strict:
        need(len(ranked) >= COUNT, "新方向至少比较 15 项候选")
    names = set()
    problems = {}
    topics = {}
    for item in brief["topics"]:
        key = title(item["name"])
        need(
            key and key not in names and useful(item["reason"]),
            "去掉软件等后缀后题目重复或缺少取舍",
        )
        names.add(key)
        if grouped:
            problem = item.get("opportunity")
            need(
                useful(problem) and len(problem) <= 80,
                f"请用不超过 80 字简述触发条件和实际损失 {item['name']}",
            )
            problems[item["name"]] = problem_token(problem)
            topics[item["name"]] = item
    if grouped and not fixed and not strict:
        need(len(set(problems.values())) >= COUNT, "合并同一问题后需至少 15 个独立问题")

    # Rebuild every hold, including during recheck. A rejected route cannot
    # reserve its problem ahead of an eligible route in the same group.
    possible = []
    representatives = {}
    siblings = {}
    for row in ranked:
        name = row["name"]
        row["hold"] = ""
        if strict:
            verdict = market[name]
            row["market"] = verdict
            if verdict["state"] != "eligible":
                row["hold"] = (
                    scout.LABEL[verdict["state"]]
                    + " · "
                    + " · ".join(verdict["reasons"])
                )
                continue
        if row["similar"] or row["exclude"] or row["points"] <= 0:
            continue
        if grouped:
            scores = topics[name]["scores"]
            if not scores[1] or not scores[3]:
                row["hold"] = "缺少实质差异或业务深度"
                continue
            problem = problems[name]
            if (
                strict
                and problem_token("core|" + market[name]["task"]) in prior_problems
            ):
                row["hold"] = "同批已有项目选用该任务，或已核实有现成解法"
                continue
            if problem in prior_problems:
                row["hold"] = "与本批已选题目的问题相同"
                continue
            if problem in representatives:
                siblings[name] = representatives[problem]
                row["hold"] = f"同一问题的其他解法，合并到 {representatives[problem]}"
                continue
            representatives[problem] = name
        possible.append(name)
    if strict:
        return possible, siblings
    if fixed:
        need(possible, "指定题目存在排除条件，请先核实需求、权限与历史差异")
    else:
        need(len(possible) >= SHORTLIST, "需三项可行候选，请补做调研")
    return possible, siblings


def _switching_scope(trial):
    if "switching" not in trial:
        return None
    item = trial["switching"]
    need(
        trial["metric"] == "steps"
        and isinstance(item, dict)
        and set(item) - {"reopen"} == {"uses", "before_setup", "after_setup", "basis"}
        and useful(item["basis"]),
        "switching 仅用于步骤对照，需本批笔数、双方一次性准备步数和可核实的复用依据",
    )
    uses, old, new = item["uses"], item["before_setup"], item["after_setup"]
    need(
        all(type(n) is int and n >= 0 for n in (uses, old, new)) and uses > 0,
        "本批 uses 须为正整数，before_setup、after_setup 须为非负整数",
    )
    sizes, start_old, start_new = journey.batches(item)
    return uses, old + len(sizes) * start_old, new + len(sizes) * start_new


def _batch_costs(trial):
    """Keep every path's own setup and unit cost. Index 0 is the incumbent."""
    sizes, _, _ = journey.batches(trial["switching"])
    return journey.priced(journey.rates(trial), len(sizes))


def _best_batch(trial, uses):
    return min(
        (setup + uses * unit, index)
        for index, (unit, setup) in enumerate(_batch_costs(trial))
        if setup is not None
    )


def _saving_window(paths, new, after):
    """Intersect strict savings in positive integer batch sizes, not just today's winner."""
    first, last = 1, None
    for unit, setup in paths:
        if setup is None:
            continue
        # new + n * after < setup + n * unit. Ties at either end are excluded.
        if unit > after:
            first = max(first, (new - setup) // (unit - after) + 1)
        elif unit < after:
            cap = (setup - new - 1) // (after - unit)
            last = cap if last is None else min(last, cap)
        elif new >= setup:
            return None, None, False
    if last is not None and first > last:
        return None, None, False
    # If the new path beats a rival's unit cost alone at the first candidate,
    # the gap can only increase. Otherwise an unknown setup could change it.
    incomplete = any(
        setup is None and first * unit <= new + first * after for unit, setup in paths
    )
    return first, last, incomplete


def _net_goal(trial):
    # No future repetition is established by distinct files. The first handoff,
    # including preparation, must pay for the entire promised improvement.
    return trial["gain"] if trial.get("first_file") is True else 1


def step_target(trial, before=None, *, batch_limit=None):
    """Keep the per-item goal and require a strict saving over the evidenced batch."""
    base = trial["before"] if before is None else before
    target = base - trial["gain"]
    scope = _switching_scope(trial)
    if scope:
        uses, old, new = scope
        best, _ = _best_batch(trial, uses)
        # Siblings share their declared baseline setup and batch size. The
        # separate bound may come from another, fully priced alternative.
        best = min(best, old + uses * base)
        if batch_limit is not None:
            best = min(best, batch_limit)
        target = min(target, (best - new - _net_goal(trial)) // uses)
    return target - journey.outside(trial)


def switching_estimate(trial, after, *, group_paths=()):
    """Project per-item counts plus one-time and recurring setup on both paths."""
    scope = _switching_scope(trial)
    if not scope:
        return None
    uses, old, new = scope
    after += journey.outside(trial)
    before_total = old + uses * trial["before"]
    after_total = new + uses * after
    sizes, start_old, start_new = journey.batches(trial["switching"])
    paths = journey.priced(journey.rates(trial, group_paths), len(sizes))
    # Restarting can erase earlier savings. A single monotone threshold
    # would be misleading across independently observed batches.
    first, last, incomplete = (
        _saving_window(paths, new, after) if len(sizes) == 1 else (None, None, False)
    )
    best, index = _best_batch(trial, uses)
    if trial.get("first_file") is True:
        # Do not advertise a future break-even date from only one unit.
        first = last = 1 if best > after_total and not incomplete else None
    setup_limit = min(
        setup + uses * (unit - after) - len(sizes) * start_new - _net_goal(trial)
        for unit, setup in paths if setup is not None
    )
    estimate = dict(
        estimated=True,
        uses=uses,
        before_total=before_total,
        after_total=after_total,
        net_saved=before_total - after_total,
        first_saving_use=None if incomplete else first,
        max_after_setup=setup_limit if setup_limit >= 0 else None,
    )
    if "reopen" in trial["switching"]:
        estimate.update(
            openings=len(sizes),
            before_open_total=len(sizes) * start_old,
            after_open_total=len(sizes) * start_new,
        )
    if len(paths) > 1:
        estimate.update(
            last_saving_use=None if incomplete else last,
            saving_window_incomplete=incomplete,
        )
    if incomplete:
        estimate.update(known_first_saving_use=first, known_last_saving_use=last)
    if trial.get("alternatives"):
        unresolved = []
        for i, other in enumerate(trial["alternatives"], 1):
            if "setup" in other:
                continue
            per_batch = uses * other["before"] + len(sizes) * other.get("reopen", 0)
            # The unknown setup is non-negative. Only investigate it when
            # it can change which path wins, never impute a zero setup.
            if per_batch >= best:
                continue
            loss_limit = after_total + _net_goal(trial) - 1
            unresolved.append(
                dict(
                    alternative=i,
                    max_setup_to_beat_best=best - per_batch - 1,
                    max_setup_to_erase_saving=(
                        loss_limit - per_batch
                        if per_batch <= loss_limit < best
                        else None
                    ),
                )
            )
        estimate.update(
            best_total=best,
            best_alternative=index or None,
            best_net_saved=best - after_total,
            unresolved=unresolved,
        )
    return estimate


def unknown_cost(trial, after):
    estimate = switching_estimate(trial, after)
    return bool(
        estimate
        and any(
            alt["max_setup_to_erase_saving"] is not None
            for alt in estimate.get("unresolved", [])
        )
    )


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
    return after <= step_target(trial)


def agreement(trial):
    """Keep the comparison fixed while allowing new observations and source dates."""
    return {
        k: trial[k]
        for k in ("task", "sample", "peer", "url", "metric", "before", "gain")
    }


def commitment(brief, selected):
    """Keep the problem and disconfirmation criterion with the selected task."""
    trial = brief["trials"][selected]
    fixed = agreement(trial)
    if "demand_review" in brief:
        fixed["journey"] = trial["journey"]
    if "switching" in trial:
        fixed["switching"] = trial["switching"].copy()
        # Legacy agreements did not carry alternatives. Freeze the comparison
        # only when a plan opts into explicitly priced alternative setups.
        if any("setup" in other for other in trial.get("alternatives", [])):
            fixed["alternatives"] = [other.copy() for other in trial["alternatives"]]
    if brief.get("method") == "4.1":
        topic = next(t for t in brief["topics"] if t["name"] == selected)
        fixed.update(
            profile(trial),
            opportunity=topic["opportunity"],
            switch_if=trial["switch_if"],
        )
        if brief.get("policy") == scout.POLICY:
            fixed["demand"] = scout.witness(
                topic["demand"], direct=brief.get("demand_review") == scout.REVIEW
            )
            fixed["alternatives"] = [a.copy() for a in trial.get("alternatives", [])]
            if trial["metric"] == "blocked":
                fixed["blocker"] = trial["blocker"]
    return fixed


def check_context(name, trial, sources, *, record=None, require_paths=False, direct=False):
    if record is not None:
        scout.bind(record, trial, name, require_paths=require_paths, direct=direct)
    need(
        isinstance(trial.get("need_url"), str)
        and (
            record is not None
            or sources.get(trial["need_url"]) in {"industry", "failure"}
        ),
        f"需求须引用已读行业操作或失败原文 {name}",
    )
    condition = trial.get("switch_if")
    need(
        useful(condition)
        and norm(condition) not in {norm(trial["tradeoff"]), norm(trial["evidence"])},
        f"单独说明什么事实会推翻立项，不能照抄代价或过程 {name}",
    )
    alternatives = trial.get("alternatives", [])
    need(isinstance(alternatives, list), f"替代方案应为数组 {name}")
    for other in alternatives:
        need(
            isinstance(other, dict)
            and set(other) - {"setup", "reopen"} == {"peer", "url", "before"}
            and useful(other["peer"])
            and isinstance(other["url"], str)
            and (
                record is not None
                or sources.get(other["url"]) in {"industry", "failure", "github"}
            ),
            f"替代方案须写明同行、已读操作原文和同题基线 {name}",
        )
        value = other["before"]
        need(
            type(value) is int
            and value >= 0
            and (trial["metric"] != "steps" or value > 0)
            and (trial["metric"] != "blocked" or value <= 1),
            f"替代方案基线须符合同题指标的整数范围 {name}",
        )
        shared = trial.get("switching")
        if isinstance(shared, dict) and "reopen" in shared:
            need(
                type(other.get("reopen")) is int and other["reopen"] >= 0,
                f"{name} 已按批计开工成本，替代路径也须填写每批 reopen 非负步数",
            )
        else:
            need("reopen" not in other, f"{name} 先用 switching.reopen 列出同样的批次")
        if "setup" in other:
            need(
                trial["metric"] == "steps"
                and "switching" in trial
                and type(other["setup"]) is int
                and other["setup"] >= 0,
                f"替代方案 setup 仅用于 switching 整批对照，填非负整数步数 {name}",
            )
        if "switching" not in trial:
            need(
                type(trial["before"]) is int and trial["before"] <= value,
                f"请改用损失最小的可行替代方案作为基线后重新比较 {name}",
            )


def similar_problems(brief, focus):
    """At most one neighbour per contender. Wording alone cannot decide eligibility."""
    keys = {row["name"]: problem_key(row["opportunity"]) for row in brief["topics"]}
    seen = set()
    for name in dict.fromkeys(focus):
        current = keys[name]
        nearest = None
        threshold = 0.84
        for other, key in keys.items():
            # Identical problems already share a seat. Focus on slight rewrites.
            if current == key:
                continue
            match = SequenceMatcher(None, current, key, autojunk=False)
            if match.quick_ratio() < threshold:
                continue
            ratio = match.ratio()
            if ratio >= threshold and (nearest is None or ratio > threshold):
                nearest, threshold = other, ratio
        if nearest:
            pair = frozenset((current, keys[nearest]))
            if pair not in seen:
                seen.add(pair)
                yield [name, nearest]


def preview_notes(brief, ranked, routes, best_baseline, pending, best_batch):
    """Explain the actual shortlist. No extra ranking or copy of raw samples."""
    from research_review import eligible, pivotal_scores, trial_mismatches

    tested = eligible({"ranking": ranked})
    best = tested[0] if tested and not pending else None
    if pending:
        status = "compare"
    elif best:
        status = "rank"
    else:
        status = "revise" if brief.get("fixed") else "research"
    card = dict(next=status, pending=list(pending), recommended=best, candidates=[])
    if brief.get("policy") == scout.POLICY:
        cards = [r["market"] for r in ranked]
        if not any(c["state"] == "eligible" for c in cards):
            card["action"] = scout.next_step(cards, bool(brief.get("fixed")))
    paths = {}
    for name, (group, _, _) in routes.items():
        trial = brief["trials"][name]
        if "switching" in trial:
            paths.setdefault(group, []).extend(journey.rates(trial))
    if brief.get("method") == "4.1":
        card["trial_mismatches"] = list(trial_mismatches(brief, ranked))
        card["similar_problems"] = list(
            similar_problems(brief, [*pending, *tested[:SHORTLIST]])
        )
    for row in ranked:
        name = row["name"]
        reason = row["exclude"] or ("与历史标题相近" if row["similar"] else row["hold"])
        if name in pending:
            reason = "下一项同题对照"
        elif reason == "尚未同题对照":
            reason = "暂不试走"
        item = dict(name=name, points=row["points"], reason=reason or "可行")
        if "market" in row:
            item["market"] = row["market"]
            if row["market"]["state"] != "eligible":
                item["reason"] = row["hold"]
        # Report margin in the original units; never compare counts across tasks.
        if name in routes:
            trial = brief["trials"][name]
            item.update(
                metric=trial["metric"],
                margin=trial["before"] - trial["after"] - journey.outside(trial) - trial["gain"],
            )
            if "switching" in trial:
                item["switching"] = switching_estimate(
                    trial, trial["after"], group_paths=paths[routes[name][0]]
                )
            if brief.get("method") == "4.1":
                group, _, overlap = routes[name]
                strongest = best_baseline[group]
                whole = best_batch.get(group)
                limit = step_target(trial, strongest, batch_limit=whole)
                if trial.get("first_file") is True:
                    item["margin"] = limit - trial["after"]
                if "demand_review" in brief:
                    item["journey"] = journey.analysis(
                        trial, trial["after"], baseline=strongest, batch_limit=whole,
                        paths=paths.get(group, ()),
                    )
                item.update(
                    alternatives=len(trial.get("alternatives", [])),
                    best_before=strongest,
                    target=limit,
                    attainable=limit >= (1 if trial["metric"] == "steps" else 0),
                )
                if whole is not None:
                    comparison = item["switching"]
                    local = comparison.get("best_total", comparison["before_total"])
                    if whole < local:
                        item["group_best_total"] = whole
                if strongest != trial["before"] or (
                    whole is not None and whole < item["switching"]["before_total"]
                ):
                    # Never turn this arithmetic into an observed experiment.
                    item["recompare"] = True
                if overlap:
                    item["shared_with_history"] = list(overlap)
        if not pending and not best and "action" not in card and "journey" in item:
            # Only show a correction when this specific cost changed the decision.
            if row["hold"] in (OUTSIDE_LOSS, REOPEN_LOSS):
                card["action"] = item["journey"]["check"] + (
                    "保留指定题目，改进题内解法。" if brief.get("fixed") else "无法省掉这些步骤就换题。"
                )
        card["candidates"].append(item)
    card["sensitive"] = (
        [
            dict(factor=factor, challenger=other)
            for factor, other in pivotal_scores(brief, tested)
        ]
        if best
        else []
    )
    return card


def qualify(brief, ranked, peers, *, preview=False, explain=False, prior_problems=()):
    possible, siblings = candidates(brief, ranked, prior_problems)
    strict = brief.get("policy") == scout.POLICY
    records = {r["name"]: r.get("demand") for r in brief["topics"]} if strict else {}
    if strict and not possible and not preview:
        cards = [r["market"] for r in ranked]
        action = (
            scout.next_step(cards, bool(brief.get("fixed")))
            if not any(c["state"] == "eligible" for c in cards)
            else "核对历史、评分和排除条件。"
        )
        raise ValueError("没有合格方向。" + action + " 详见 shortlist --explain")
    sources = materials(brief)
    history = library(brief.get("history", [])) + library(peers)
    trials = brief.get("trials")
    need(
        isinstance(trials, dict) and not set(trials) - {row["name"] for row in ranked},
        "对照记录需按真实题名索引",
    )
    missing = [n for n in possible[:SHORTLIST] if n not in trials]
    if missing and not preview:
        raise ValueError(
            ("请补齐入围同题对照 " if strict else "请补齐前三项同题对照 ")
            + "、".join(missing)
        )
    checked_profiles = []
    experiments = {}
    measured_routes = {}
    best_baseline = {}
    best_batch = {}
    for row in ranked:
        name = row["name"]
        group = siblings.get(name, name)
        if name in siblings:
            # Do not demand another experiment for a merged idea. Only an
            # already measured sibling on the same task can stand in.
            trial = trials.get(name)
            if (
                group not in trials
                or not isinstance(trial, dict)
                or trial.get("after") is None
            ):
                continue
            lead = trials[group]
            if any(trial.get(k) != lead[k] for k in ("task", "sample", "metric")):
                row["hold"] = f"同一问题，任务、样本或指标与 {group} 不同，不能递补"
                continue
            # A sibling must not bypass setup by dropping the original scope.
            scope = _switching_scope(trial) or ()
            original = _switching_scope(lead) or ()
            if scope[:2] != original[:2] or (
                scope
                and journey.batches(trial["switching"])[:2]
                != journey.batches(lead["switching"])[:2]
            ):
                row["hold"] = f"本批笔数或基线准备与 {group} 不同，统一口径后复核"
                continue
        elif name not in possible:
            continue
        if name not in trials:
            row["hold"] = "尚未同题对照"
            continue
        trial = trials[name]
        p = profile(trial)
        need(
            not any(duplicates(p, q) for key, q in checked_profiles if key != group),
            f"入围方向雷同，先合并重复选题 {name}",
        )
        checked_profiles.append((group, p))
        need(
            all(
                useful(trial.get(k))
                for k in ("task", "sample", "peer", "evidence", "tradeoff")
            ),
            f"缺同一任务、样本、对手、实测依据或代价 {name}",
        )
        need(
            isinstance(trial.get("url"), str)
            and (
                strict or sources.get(trial["url"]) in {"industry", "failure", "github"}
            ),
            f"对照需引用已读过的同行原文 {name}",
        )
        if brief.get("method") == "4.1":
            check_context(
                name,
                trial,
                sources,
                record=records.get(name),
                require_paths="market" in brief,
                direct=brief.get("demand_review") == scout.REVIEW,
            )
        if "demand_review" in brief:
            journey.check(trial, name)
        better = measured(trial, trial["after"])
        if scope := _switching_scope(trial):
            total, _ = _best_batch(trial, scope[0])
            best_batch[group] = min(total, best_batch.get(group, total))
        # Keep signs, case-sensitive units and decimals. Sharing a sample is fine.
        key = tuple(agreement(trial).values()) + (trial["after"], trial["evidence"])
        previous = experiments.setdefault(key, name)
        need(
            previous == name,
            f"{previous} 与 {name} 重复使用整份同题试验，请核实各自操作和结果",
        )
        measured_routes[name] = (
            group,
            better,
            max((shared_axes(p, old) for old in history), key=len, default=()),
        )
        best_baseline[group] = min(
            trial["before"], best_baseline.get(group, trial["before"])
        )

    # One seat per problem, but never discard an already measured solution
    # just because the higher-scoring route failed. Keep its actual rank.
    admitted = {}
    winner = None
    skipped = []
    for row in ranked:
        name = row["name"]
        if name not in measured_routes:
            if not winner and name in possible and name not in trials:
                skipped.append(name)
            continue
        group, better, familiar = measured_routes[name]
        if len(familiar) >= 2:
            row["hold"] = "与历史作品的核心业务重复"
        elif trials[name]["before"] > best_baseline[group]:
            row["hold"] = "同题已有损失更低的基线，需按更强的可行方法复核"
        elif group in best_batch and (
            _switching_scope(trials[name])[1]
            + trials[name]["switching"]["uses"] * trials[name]["before"]
            > best_batch[group]
        ):
            row["hold"] = "同批已有总步数更少的现成方法，请以该法为基线重新比较"
        elif trials[name]["gain"] != trials[group]["gain"]:
            row["hold"] = "同题预设目标不同，只参考同行基线，不能直接递补"
        elif not better:
            row["hold"] = "同题优势未达到预设目标"
            trial = trials[name]
            if trial.get("first_file") is True:
                row["hold"] = "逐件处理须在首件计入准备与交接后仍达到预设改善量"
            elif (
                "reopen" in trial.get("switching", {})
                and trial["before"] - trial["after"] - journey.outside(trial) >= trial["gain"]
            ):
                row["hold"] = REOPEN_LOSS
            elif journey.outside(trial) and trial["after"] <= step_target(trial) + journey.outside(trial):
                row["hold"] = OUTSIDE_LOSS
            elif (
                "switching" in trial
                and trial["before"] - trial["after"] >= trial["gain"]
            ):
                row["hold"] = "计入一次性准备后，本批预计没有净节省"
        elif strict and unknown_cost(trials[name], trials[name]["after"]):
            row["hold"] = "还有可能抵消本批收益的手工路径，先核实一次性准备"
        elif group in admitted:
            row["hold"] = f"同一问题已有达标解法 {admitted[group]}"
        else:
            admitted[group] = name
            row["hold"] = ""
            winner = winner or row
    pending = missing or skipped[:1]
    if preview and explain:
        return preview_notes(
            brief, ranked, measured_routes, best_baseline, pending, best_batch
        )
    if preview and (pending or winner or strict):
        return {
            n: template(brief.get("method"))
            | (scout.trial_fields(records[n]) if strict else {})
            | ({"journey": journey.blank()} if "demand_review" in brief else {})
            for n in pending
        }
    if brief.get("fixed"):
        need(winner, "指定题目缺乏独立优势，改进方案并复测，不能擅自换题")
    else:
        need(winner, "尚无独立且有优势的方案，按顺位补做同题对照或换题")
        need(not skipped, "请先按顺位补做同题对照 " + "、".join(skipped))
    return profile(trials[winner["name"]])


def recheck(brief, decision):
    current = [dict(row) for row in decision["ranking"]]
    historical = decision.get("titles")
    need(isinstance(historical, dict), "缺历史比对，请重新 rank")
    for row in current:
        expected = sorted(k for k, v in historical.items() if related(row["name"], v))
        need(row["similar"] == expected, "历史条目不符，请重新 rank")
    prior_problems = decision.get("prior_problems", [])
    if brief.get("method") == "4.1":
        need(
            "prior_problems" in decision
            and isinstance(prior_problems, list)
            and all(
                isinstance(p, str) and re.fullmatch(r"[a-f0-9]{64}", p)
                for p in prior_problems
            ),
            "缺少同批选题的比对记录，请重新 rank",
        )
    chosen = qualify(brief, current, decision["peers"], prior_problems=prior_problems)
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
    reached = measured(trial, row.get("observed"))
    need(reached or "switching" in trial, "成品实测未达到立项优势，修正流程后重测")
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
    if spec.get("method") == "4.1":
        from capabilities import witnesses

        # The initial or a stale label may match the target. A completed run
        # must cover both the task and its downstream outcome before we stop.
        proof = witnesses(spec, scenes, finish=end)
        effect = spec["benchmarks"][0]["effect"]
        finish = max(proof[core], proof[effect]) if effect else proof[core]
        need(
            end >= finish,
            f"同题计步须覆盖核心与下游业务结果，不能早于第 {finish + 1} 幕",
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
        if brief.get("policy") == scout.POLICY:
            need(
                not unknown_cost(trial, count),
                "实测后其他手工路径可能抵消收益，先复核准备量",
            )
        estimate = switching_estimate(trial, count)
        if estimate:
            need(
                reached,
                f"软件内实测 {count} 步，外部每笔 {journey.outside(trial)} 步，按原定 {estimate['uses']} 笔和准备成本预计"
                f"由已核实的最短路径 {estimate.get('best_total', estimate['before_total'])} 步变为 {estimate['after_total']} 步，"
                "须同时达到单笔目标且本批有净节省",
            )
            return estimate
