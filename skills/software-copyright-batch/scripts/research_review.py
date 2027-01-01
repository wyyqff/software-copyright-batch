"""Offline advice on source quality, topic choice and testable product plans."""

import argparse
from collections import Counter
import ipaddress
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from batch import checked, digest, link, load, need, slug

FACTORS = ["需求", "差异", "验证", "业务深度", "可行", "体验", "可追溯"]
NOTES = "research-notes.json"


def norm(s):
    return re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", s).casefold())


def example_text(text):
    """Preserve signs, units and decimals in business examples."""
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split()).rstrip("。")


def repeated(pairs):
    first = {}
    for where, key in pairs:
        if key and key in first:
            yield first[key], where
        first.setdefault(key, where)


def reference(url):
    """Produce a comparison key, not an assurance that a URL works."""
    try:
        parsed = urlsplit(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        if (
            parsed.scheme != "https"
            or "." not in host
            or parsed.username is not None
            or parsed.port not in (None, 443)
            or re.search(r"[\s\\\x00-\x1f]", url)
            or host.endswith((".local", ".internal", ".invalid", ".localhost"))
            or any(not re.fullmatch(r"[\w-]+", part) for part in host.split("."))
        ):
            return None
        try:
            if not ipaddress.ip_address(host).is_global:
                return None
        except ValueError:
            pass
        path = parsed.path.rstrip("/")
        query = tuple(
            sorted(
                (k, v)
                for k, v in parse_qsl(parsed.query, keep_blank_values=True)
                if not k.lower().startswith("utm_")
                and k.lower() not in {"fbclid", "gclid"}
            )
        )
        if (
            (not path and not query)
            or (host in {"www.baidu.com", "baidu.com"} and path == "/s")
            or path.lower()
            in {
                "/search",
                "/login",
                "/signin",
            }
        ):
            return None
        if host == "github.com":
            parts = path.strip("/").split("/")
            if len(parts) < 2 or parts[0].lower() in {
                "orgs",
                "users",
                "topics",
                "features",
                "marketplace",
                "search",
                "collections",
                "settings",
                "sponsors",
            }:
                return None
            parts[:2] = [p.casefold() for p in parts[:2]]
            path = "/" + "/".join(parts)
        return host, path, query
    except ValueError:
        return None


def eligible(decision):
    return [
        r["name"]
        for r in decision["ranking"]
        if not r.get("exclude")
        and not r.get("hold")
        and not r["similar"]
        and r["points"] > 0
    ]


def template(brief, spec, decision):
    if brief.get("edition") == 4:
        purposes = {
            "official": "rule",
            "industry": "need",
            "failure": "incident",
            "github": "reference",
        }
        sources = {
            r["url"]: dict(r, purpose=purposes.get(r["kind"], "reference"))
            for r in brief["sources"]
        }
        chosen = set(eligible(decision))
        return {
            "sources": sources,
            "shortlist": {
                n: dict(
                    evidence=list(
                        dict.fromkeys([t.get("need_url", t["url"]), t["url"]])
                    ),
                    trial=t["evidence"],
                    switch_if=t.get(
                        "switch_if", t["tradeoff"] if not brief.get("method") else ""
                    ),
                )
                for n, t in brief["trials"].items()
                if n in chosen
            },
            "flows": {
                f["flow"]: dict(
                    features=list(spec["capabilities"]["outcomes"][f["flow"]]),
                    failure_ref=f.get("failure_ref", ""),
                )
                for f in spec["benchmarks"]
            },
        }
    sources = {}
    for source in brief["sources"]:
        ref = sources.setdefault(
            source["url"], {"access": "", "checked_on": "", "purpose": ""}
        )
        if source["kind"] == "github":
            ref.update(use="", revision="", license="", obligations="")
    return {
        "sources": sources,
        "shortlist": {
            name: {"evidence": [], "trial": "", "switch_if": ""}
            for name in eligible(decision)[:2]
        },
        "flows": {
            flow["flow"]: {"features": [], "failure_ref": ""}
            for flow in spec.get("benchmarks", [])
            if flow["flow"].strip()
        },
    }


def reuse_evidence(value):
    """Flag an unresolved declaration, not every mention of an excluded asset."""
    if not isinstance(value, str) or not concrete(value):
        return False
    for part in re.split(r"[,，。;；:：()（）【】\n]", value):
        if re.fullmatch(
            r"(?:(?:开源)?(?:许可证?|授权|版权|履约(?:办法|义务)?|义务|license))?"
            r"(?:(?:尚|暂)?未(?:获得?|得到)?(?:授权|许可)|无(?:许可证?|授权)|"
            r"(?:尚未|暂未|待|未)(?:确认|核实|核查|核验|验证|明确|说明|提供)(?:许可|授权|履约办法)?|"
            r"不明(?:确)?|未知|待定|不确定|不清楚|未填写|未定|"
            r"noassertion|unlicensed|unverified|unknown|pending|tbd)",
            norm(part),
        ):
            return False
    return True


def source_review(sources, notes, add, today, *, require_rules=True):
    by_url = {}
    rules = False
    for i, source in enumerate(sources, 1):
        url = source["url"]
        place = f"来源 {i}"
        key = reference(url)
        if not key:
            add("R01", place, "改用可定位的 HTTPS 原文，复核主机、端口及页面类型。")
        record = notes.get(url, {})
        opened = record.get("access") == "read"
        if not opened:
            add(
                "R03",
                place,
                "区分读过的全文与摘要、受限或无法打开的内容。未读原文不能支撑选择。",
            )
        when = record.get("checked_on", "")
        try:
            recent = 0 <= (today - date.fromisoformat(when)).days <= 7
        except (TypeError, ValueError):
            recent = False
        if not recent:
            add("R04", place, "按实际复核日更新 checked_on，核查过期或未来日期。")
        purpose = record.get("purpose")
        if purpose == "rule":
            if (
                key
                and source["kind"] == "official"
                and any(
                    key[0] == d or key[0].endswith("." + d)
                    for d in ("gov.cn", "ccopyright.com.cn")
                )
            ):
                rules = rules or (opened and recent)
            else:
                add(
                    "R06",
                    place,
                    "这条线索不能单独作为登记规定，沿引用找到主管机构原文。",
                )
        if key and opened and recent:
            by_url[url] = (purpose, source["kind"])
        if source["kind"] == "github":
            use = record.get("use")
            if use == "reuse":
                revision = record.get("revision")
                if not isinstance(revision, str) or not re.fullmatch(
                    r"[a-f0-9]{40}", revision, re.IGNORECASE
                ):
                    add(
                        "R07",
                        place,
                        "复用文件时记录核过的 Git 提交，避免分支移动后引用失效。",
                    )
                if not all(
                    reuse_evidence(record.get(k)) for k in ("license", "obligations")
                ):
                    add(
                        "R08",
                        place,
                        "逐项核实复用部分的许可与履约办法，不明确时不引入。",
                    )
            elif use != "ideas":
                add("R08", place, "标明只借鉴思路还是复用文件，再决定许可核对范围。")
    if require_rules and not rules:
        add("R06", "规则依据", "补读主管机构原文，核实适用范围后再标记 rule。")
    for a, b in repeated((i, reference(s["url"])) for i, s in enumerate(sources, 1)):
        add(
            "R02",
            f"来源 {a} 和 {b}",
            "忽略锚点、跟踪参数后指向同一页面，请勿重复当作独立依据。",
        )
    for a, b in repeated(
        (i, example_text(s["finding"])) for i, s in enumerate(sources, 1)
    ):
        add(
            "R05",
            f"来源 {a} 和 {b}",
            "归纳内容高度相似，复核是否转述同一材料，分别注明新增信息。",
        )
    return by_url


def concrete(text):
    return bool(norm(text)) and norm(text) not in {
        "无",
        "未知",
        "待查",
        "待核实",
        "不确定",
        "不详",
        "待定",
        "todo",
        "unknown",
        "none",
        "na",
        "正常",
        "不正常",
        "功能正常",
        "正常运行",
        "运行正常",
        "正确",
        "结果正确",
        "显示正确",
        "通过",
        "成功",
        "失败",
        "报错",
        "错误",
        "异常",
        "失败提示",
        "提示错误",
        "操作失败",
    }


def numbered(names):
    """A review hint for numbered labels. Real industry codes may be legitimate."""
    groups = {}
    for name in names:
        key = norm(name)
        pattern = re.sub(r"\d+", "#", key)
        if pattern != key:
            groups.setdefault(pattern, []).append(name)
    return {key: values for key, values in groups.items() if len(values) >= 3}


def repeated_paths(names):
    """Flag explicit alternate gestures or display units for the very same task."""
    gestures = r"右键菜单|上下文菜单|工具栏按钮|工具栏|菜单栏|快捷键|按钮|右键|菜单"
    units = r"秒|分钟|小时|天|毫米|厘米|米|千米|千克|克|元|万元|百分比|小数|%|ms|min|km|cm|mm|kg"
    suffix = re.compile(rf"\s*[（(【\[]\s*(?:{gestures}|{units})\s*[】\])）]$")
    prefix = re.compile(rf"^(?:使用|通过)?(?:{gestures})(?:方式|入口)?[：:\s·_-]*")
    groups = {}
    for name in names:
        text = unicodedata.normalize("NFKC", name).strip()
        stem = suffix.sub("", prefix.sub("", text)).strip()
        if len(stem) >= 2:
            groups.setdefault(stem, []).append(name)
    return [group for group in groups.values() if len(group) > 1]


def pivotal_scores(brief, top):
    """Find the strongest alternative if each criterion is ignored in turn."""
    if len(top) < 2:
        return
    scores = {row["name"]: row["scores"] for row in brief["topics"]}
    for i, factor in enumerate(FACTORS):
        reduced = {name: sum(scores[name]) - scores[name][i] for name in top}
        challenger = max(top[1:], key=reduced.get)
        if reduced[challenger] >= reduced[top[0]]:
            yield factor, challenger


def subject_terms(values):
    """Lightweight drift hint, not a semantic judge. Never report original values."""
    common = set(
        "任务 记录 处理 操作 数据 结果 当前 系统 软件 需要 用户 生成 管理 工具 功能 信息 文件 自动 完成 目标 内容 方案 显示 进行 选择 导出 导入 规则 流程 已经 对应 修改 保存 新增 更新 查看 选中 分析 设置 the and for from with this".split()
    )
    found = set()
    for value in values:
        if not isinstance(value, str):
            continue
        text = unicodedata.normalize("NFKC", value).casefold()
        for word in re.findall(r"[\u3400-\u9fff]{2,}", text):
            found.update(word[i : i + 2] for i in range(len(word) - 1))
        found.update(re.findall(r"[a-z][a-z0-9]{2,}", text))
    return found - common


def trial_mismatches(brief, ranking):
    """Suggest a reciprocal mix-up, including contenders that lost their trials.

    Compare existing words only. A shared industry, a lone keyword or an
    ambiguous match cannot establish that two trial keys were interchanged.
    """
    topics = {item["name"]: item for item in brief["topics"]}
    trials = brief.get("trials", {})
    fields = ("object", "rule", "output", "task", "sample")
    labels, records = {}, {}
    for row in ranking:
        name = row["name"]
        trial = trials.get(name)
        if (
            row.get("exclude")
            or row.get("similar")
            or row["points"] <= 0
            or not isinstance(trial, dict)
            or not all(
                isinstance(trial.get(k), str) and trial[k].strip() for k in fields
            )
        ):
            continue
        topic = topics[name]
        labels[name] = subject_terms([name, topic["opportunity"], topic["reason"]])
        records[name] = [subject_terms([trial[k]]) for k in fields]

    # Use only terms distinctive to one topic. The two strongest matches must
    # point to one another, with support from more than one trial field.
    frequencies = Counter(term for terms in labels.values() for term in terms)
    terms = {term for term, n in frequencies.items() if n == 1}
    guesses = {}
    for name, parts in records.items():
        body = set.union(*parts) & terms
        if body & labels[name]:
            continue
        scores = {other: len(body & label) for other, label in labels.items()}
        match = max(scores, key=scores.get)
        score = scores[match]
        if score < 2 or list(scores.values()).count(score) != 1:
            continue
        hits = body & labels[match]
        if sum(bool(hits & part) for part in parts) < 2:
            continue
        if norm(topics[name]["opportunity"]) != norm(topics[match]["opportunity"]):
            guesses[name] = match
    emitted = set()
    for name, other in guesses.items():
        if name not in emitted and guesses.get(other) == name:
            emitted.add(other)
            yield [name, other]


def outcome_review(spec, trial, add):
    """Look beyond the task and sample fields copied automatically at rank."""
    outcomes = spec.get("capabilities", {}).get("outcomes", {})
    confirmation = re.compile(
        r"(?:已|已成功)?(?:保存|创建|提交|导出|导入|更新|处理|生成|执行|操作|修改|设置|添加|删除|上传)(?:成功|完成|完毕|好了)?"
        r"|(?:已)?(?:成功|完成|正常|无误|一切正常|处理完毕|操作正常|ok|done|success|saved|updated)"
    )

    def receipt(name, value):
        result = norm(value)
        if confirmation.fullmatch(result):
            return True
        # A toast that merely repeats the action still has no independent result.
        # A real output after the action (e.g. a gate number) must remain intact.
        key = norm(name)
        return (
            bool(key)
            and re.fullmatch(
                rf"(?:已|已成功|成功)?{re.escape(key)}(?:成功|完成|完毕|已完成|成功完成|ok)?",
                result,
            )
            is not None
        )

    for flow, jobs in outcomes.items():
        weak = [name for name, value in jobs.items() if receipt(name, value)]
        if weak:
            add(
                "R25",
                f"{flow} · {'、'.join(weak[:3])} 共 {len(weak)} 项",
                "仅有操作回执，换成可区分对错的业务结果或重开后可复核的状态。确为独立状态时核对对象和变化条件。",
            )
    first = next(iter(spec.get("benchmarks", [])), {})
    flow = first.get("flow", "")
    promise = subject_terms(trial.get(k) for k in ("object", "rule", "output"))
    product = subject_terms(
        [flow, first.get("rule"), first.get("expected"), *outcomes.get(flow, {})]
    )
    specimen = spec.get("visual", {}).get("specimen", {})
    content = subject_terms(
        [
            specimen.get("task"),
            *(
                cell
                for rows in specimen.get("panels", {}).values()
                for row in rows
                for cell in row
            ),
        ]
    )
    # Prefer silence when vocabulary is sparse (numbers, icons, short abbreviations).
    if min(len(promise), len(product)) >= 3 and not promise & product:
        add(
            "R26",
            "选题与首条流程",
            "业务对象、规则和交付物与首条流程没有明显共同用语。检查是否沿用了别题规格。行业别名与翻译可保留，核实含义即可。",
        )
    if (
        min(len(promise | product), len(content)) >= 3
        and not (promise | product) & content
    ):
        add(
            "R26",
            "主任务与界面样片",
            "界面样片可能属于另一项任务。用同一份脱敏内容试读实际决定，别靠填入题名消除提示。",
        )


def choice_review(brief, decision, spec, notes, valid, add):
    topics = brief["topics"]
    top = eligible(decision)
    winner = decision["selected"]
    if not top or winner != top[0] or winner != spec["topic"]:
        raise ValueError("题目不一致，请先核实决策与规格")
    reports = {}
    if brief.get("policy") == "utility-1":
        # Signals were verified against their original submissions in discovery.
        # Do not count them again as material or invent secondary source metadata.
        reports = {
            t["name"]: {s["url"] for s in t["demand"]["signals"]}
            for t in topics
            if t["name"] in top[:2]
        }
    for name in top[:2]:
        row = notes.get(name, {})
        if not any(
            url in reports.get(name, ())
            or valid.get(url)
            in {("need", "industry"), ("need", "failure"), ("incident", "failure")}
            for url in row.get("evidence", [])
        ):
            add(
                "R09",
                name,
                "为入围题关联已读的行业操作或实际问题原文，不能仅据仓库热度推测需求。",
            )
        trial, limit = row.get("trial", ""), row.get("switch_if", "")
        if not concrete(trial) or not concrete(limit) or norm(trial) == norm(limit):
            add("R14", name, "说明开发前如何试验关键假设，哪种结果会转向备选。")
    for factor, second in pivotal_scores(brief, top):
        add(
            "R10",
            factor,
            f"不计该项后「{second}」可追平或超过首选，复核该项评分依据。",
        )
    if spec.get("method") == "4.1":
        for left, right in trial_mismatches(brief, decision["ranking"]):
            add(
                "R27",
                f"{left} / {right}",
                "两项试验更像在验证对方的问题。核对原题名、样本和操作依据，"
                "确认 trials 索引是否互换。术语相近时保留原判断。",
            )
        outcome_review(spec, brief["trials"][winner], add)
        for paths in repeated_paths(spec["features"]):
            add(
                "R24",
                " / ".join(paths[:3]),
                "这些名称可能只区别操作入口或显示单位。看是否产生独立的业务决定和交付结果，仅换入口或单位时合并。",
            )
    if brief.get("edition") == 4:
        for names in numbered(spec["features"]).values():
            add(
                "R21",
                f"{names[0]} 等 {len(names)} 项",
                "名称仅编号不同。核实各自解决的任务和差异化行为。仅同表字段时合并，保留时写出独立验收依据。",
            )
    for a, b in repeated((f, norm(f)) for f in spec["features"]):
        add(
            "R11",
            f"{a} / {b}",
            "统一空白、符号、全半角后相同，请按实际业务结果拆分能力。",
        )
    for a, b in repeated(
        (t["name"], re.sub(r"(管理系统|系统|软件|平台|工具)$", "", norm(t["name"])))
        for t in topics
    ):
        add("R12", f"{a} / {b}", "去掉名称后缀后两题雷同，请比较涉及的用户和规则。")
    for a, b in repeated((t["name"], norm(t["reason"])) for t in topics):
        add("R13", f"{a} / {b}", "两题取舍理由相同，请写出各自实际成本或可核验收益。")


def flow_key(bench):
    return tuple(example_text(bench[k]) for k in ("initial", "action"))


def repeated_layout(spec, other):
    """Do not flag a common sidebar or design system on its own."""
    if spec.get("edition") != 4 or other.get("edition") != 4:
        return ""
    from visual_plan import _wireframe

    def signature(data):
        visual = data["visual"]
        index = visual["choice"]
        need(type(index) is int and 1 <= index <= 3, "尚未选择布局")
        shape = _wireframe(visual["options"][index - 1]["grid"])
        focus = {norm(task) for task in visual["pages"].values() if norm(task)}
        return (
            shape,
            focus,
            tuple(norm(visual[k]) for k in ("feedback", "type", "spacing")),
        )

    try:
        layout, focus, controls = signature(spec)
        previous, tasks, old_controls = signature(other)
    except (AttributeError, TypeError, ValueError, KeyError, IndexError):
        return ""  # A neighboring brief can still be under design.
    if layout == previous:
        if focus and focus == tasks:
            return "页面任务与视觉重心"
        if all(controls) and controls == old_controls:
            return "交互反馈、字体与间距"
    return ""


def compare_history(plan, spec, add):
    def features(data):
        items = data.get("features", [])
        need(isinstance(items, list), "规格 features 应为数组")
        return {example_text(s) for s in items if s.strip()}

    def outcomes(data):
        return {
            (*flow_key(t), example_text(t["expected"]))
            for t in data.get("benchmarks", [])
            if all(example_text(t[k]) for k in ("initial", "action", "expected"))
        }

    current = outcomes(spec)
    intended = features(spec)
    skipped = 0
    for folder in sorted(plan.parent.iterdir()):
        if folder == plan or not folder.is_dir() or link(folder):
            continue
        try:
            old = load(checked(folder, "spec.json"))
            same_data = bool(example_text(spec["data"])) and example_text(
                old["data"]
            ) == example_text(spec["data"])
            repeated_ui = repeated_layout(spec, old)
            if repeated_ui:
                add(
                    "R23",
                    folder.name,
                    f"主工作区结构及{repeated_ui}与同批项目一致。并排核对工作对象、操作顺序和出错后的修正路径。保留行业惯例，重排没有业务依据的共用模板。",
                )
            same_flows = len(current & outcomes(old))
            previous = features(old)
            shared, total = len(intended & previous), len(intended | previous)
            # Recheck prepare's overlap threshold even after both projects exist.
            overlap = total > 0 and shared / total >= 0.8
            if same_data or same_flows or overlap:
                add(
                    "R15",
                    folder.name,
                    ("数据定义相同。" if same_data else "")
                    + (f"业务能力重合 {shared}/{total}。" if overlap else "")
                    + f"相同验收示例 {same_flows} 个。复核业务差异。",
                )
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            skipped += 1
    return skipped


def outcome_density(scenes, add):
    """Suggest a tiny counterexample where a cluster of columns could mask one job."""
    from scope_review import meaningful

    screens, observed = [], {}
    for scene in scenes:
        if scene.get("visual_only"):
            continue
        flow = scene["flow"]
        declared = set(scene["features"])
        results = {}
        for q in scene.get("checks", []):
            if not isinstance(q, dict) or q.get("feature") not in declared:
                continue
            name = q["feature"]
            value = q.get("text", q.get("value"))
            if not isinstance(value, str) or not value.strip():
                continue
            # Use the replay comparison semantics, preserving signs, case and units.
            value = " ".join(value.split()) if "text" in q else value
            results[name] = value
            observed.setdefault((flow, name), set()).add(value)
        screens.append((flow, scene, results))

    findings = {}
    for flow, scene, results in screens:
        groups = {}
        for name, value in results.items():
            if len(observed[flow, name]) == 1:
                groups.setdefault(value, set()).add(name)
        largest = max(groups.values(), key=len, default=set())
        # Core + linked value is a normal pair. Only flag a strict majority that
        # also outnumbers the actual actions, not an ordinary equal measurement.
        if len(largest) <= 2 or len(largest) * 2 <= len(results):
            continue
        actions = sum(
            step["action"] == "download" or meaningful(step)
            for step in scene.get("steps", [])
            if isinstance(step, dict) and step.get("action")
        )
        if len(largest) > actions:
            example, names = findings.setdefault(flow, (scene.get("file", ""), set()))
            names.update(largest)
    for flow, (example, names) in findings.items():
        add(
            "R22",
            f"{flow} 共 {len(names)} 项，示例 {example}",
            "同屏多项仅核到相同值。用原样本只改一个条件，区分应变和应保持的下游结果。同一判断的字段合并，独立规则按实测保留。",
        )


def scene_features(root, ident, *, advise=None):
    """A scene plan is optional before development. Never follow a linked case."""
    case = root
    for name in ("batch", "cases", ident):
        case = case / name
        if not case.exists() and not case.is_symlink():
            return None
        need(not link(case) and case.is_dir(), "场景目录无效或有链接")
    path = case / "scenes.json"
    if not path.exists() and not path.is_symlink():
        return None
    scenes = load(checked(case, "scenes.json"))
    need(isinstance(scenes, list), "回放场景应为数组")
    by_flow = {}
    for scene in scenes:
        need(
            isinstance(scene, dict)
            and isinstance(scene.get("flow"), str)
            and scene["flow"].strip()
            and isinstance(scene.get("features"), list)
            and all(isinstance(f, str) and f.strip() for f in scene["features"]),
            "场景需给出流程名和业务能力数组",
        )
        by_flow.setdefault(scene["flow"], set()).update(scene["features"])
    if advise is not None:
        outcome_density(scenes, advise)
    return by_flow


def benchmark_review(spec, flows, valid, add, scenes=None):
    tests = spec.get("benchmarks", [])
    if not tests:
        add("R16", "规格", "暂无业务验收示例，先补可观察的结果和失败条件。")
        return
    covered = set()
    for test in tests:
        flow = test["flow"]
        if not concrete(test["expected"]) or example_text(test["expected"]) in flow_key(
            test
        ):
            add("R16", flow, "用具体输出、单位、状态或文件内容代替笼统成功或重复操作。")
        if not concrete(test["failure"]) or example_text(
            test["failure"]
        ) == example_text(test["expected"]):
            add("R18", flow, "给出可触发的反例和不应发生的结果。")
        features = flows.get(flow, {}).get("features", [])
        need(
            isinstance(features, list) and all(isinstance(f, str) for f in features),
            "流程 features 应为字符串数组",
        )
        if flow in flows and not features:
            add("R17", flow, "这条流程未分配任何业务能力，请按实际计划补齐。")
        if scenes is not None:
            missing = set(features) - scenes.get(flow, set())
            if missing:
                add(
                    "R17",
                    flow,
                    "同名流程的回放场景未覆盖计划能力 "
                    + "、".join(sorted(missing))
                    + "。核对实际操作、结果断言和流程归属。",
                )
        covered.update(features)
    unexpected = covered - set(spec["features"])
    missing = set(spec["features"]) - covered
    if missing or unexpected:
        add(
            "R17",
            "能力映射",
            "未设计验收的能力 "
            + ("、".join(sorted(missing)) or "无")
            + "。未列入规格的能力 "
            + ("、".join(sorted(unexpected)) or "无")
            + "。",
        )
    for a, b in repeated((t["flow"], flow_key(t)) for t in tests):
        add("R19", f"{a} / {b}", "起点与动作相同，核实是否真的覆盖不同流程。")
    linked = False
    for t in tests:
        url = flows.get(t["flow"], {}).get("failure_ref")
        if not url:
            continue
        if valid.get(url) == ("incident", "failure"):
            linked = True
        else:
            add(
                "R20",
                t["flow"],
                "失败案例未关联已读的实际故障，请复核原文及对应的反例。",
            )
    if not linked:
        add(
            "R20",
            "历史故障",
            "至少把一条相关的已知故障转化为可复现反例。找不到时如实注明。",
        )


def review(work, ident, init=False):
    root = work.resolve(strict=True)
    plans = root / "plans"
    plan = plans / slug(ident)
    need(not link(plans) and not link(plan), "计划目录不能是链接")
    brief_path = checked(plan, "brief.json")
    brief = load(brief_path)
    decision = load(checked(plan, "decision.json"))
    need(decision["brief"] == digest(brief_path), "调研已变化，请先重新 rank")
    spec = load(checked(plan, "spec.json"))
    target = plan / NOTES
    created = False
    outline = template(brief, spec, decision)
    modern = brief.get("edition") == 4
    if init and not modern and not target.exists():
        with target.open("x", encoding="utf8") as out:
            json.dump(outline, out, ensure_ascii=False, indent=2)
            out.write("\n")
        created = True
    notes = outline if modern else load(checked(plan, NOTES)) if target.exists() else {}
    changes = {}
    for section in outline:
        need(
            isinstance(notes.get(section, {}), dict),
            "证据索引需按来源、入围题和流程分组",
        )
        changes[section] = {
            "missing": len(outline[section].keys() - notes.get(section, {}).keys()),
            "obsolete": len(notes.get(section, {}).keys() - outline[section].keys()),
        }
    issues = []

    def add(code, where, advice):
        issues.append({"code": code, "where": where, "advice": advice})

    sources = source_review(
        brief["sources"],
        notes.get("sources", {}),
        add,
        date.today(),
        require_rules=not brief.get("product_only"),
    )
    choice_review(brief, decision, spec, notes.get("shortlist", {}), sources, add)
    skipped = compare_history(plan, spec, add)
    observed = scene_features(root, ident, advise=add if modern else None)
    benchmark_review(spec, notes.get("flows", {}), sources, add, observed)
    return {
        "project": ident,
        "selected": decision["selected"],
        "notes_created": created,
        "index": changes,
        "skipped_history": skipped,
        "findings": sorted(issues, key=lambda r: r["code"]),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="离线复核调研与产品计划。提示项不更改选题或阻断制作。"
    )
    parser.add_argument("work", type=Path)
    parser.add_argument("--id", required=True)
    parser.add_argument(
        "--init", action="store_true", help="仅在不存在时创建空白调研证据索引"
    )
    parser.add_argument("--json", action="store_true", help="输出结构化建议")
    args = parser.parse_args(argv)
    try:
        data = review(args.work, args.id, args.init)
    except (
        OSError,
        ValueError,
        TypeError,
        AttributeError,
        KeyError,
        IndexError,
    ) as err:
        if isinstance(err, ValueError) and not isinstance(
            err, (UnicodeError, json.JSONDecodeError)
        ):
            msg = str(err)
        else:
            msg = f"核对计划目录、JSON 结构及读取权限（{type(err).__name__}）"
        print(
            json.dumps({"error": msg}, ensure_ascii=False) if args.json else msg,
            file=sys.stderr,
        )
        return 1
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print("选题复核　" + data["selected"] + "　仅提供建议，未联网核实")
        if data["notes_created"]:
            print("已新建空白 " + NOTES + "，请按已读原文填写。")
        for section, counts in data["index"].items():
            if any(counts.values()):
                print(
                    f"{section}　缺 {counts['missing']} 项，过时 {counts['obsolete']} 项，请核对 "
                    + NOTES
                )
        if data["skipped_history"]:
            print(f"有 {data['skipped_history']} 项历史规格不可读，需人工比对。")
        groups = {}
        for item in data["findings"]:
            groups.setdefault((item["code"], item["advice"]), []).append(item["where"])
        for (code, advice), locations in groups.items():
            print(code, "、".join(locations), advice)
        print(f"共 {len(data['findings'])} 条建议。请逐项复核，不能据此判断登记资格。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
