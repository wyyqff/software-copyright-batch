"""Evidence-driven project lifecycle. No external commands from project data."""

import argparse
from datetime import date
import difflib
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from urllib.parse import urlsplit
import zipfile

import batch
import dashboard
import diagnostics
import discovery
import scout
import demand
from batch import clean, checked, digest, load, save, need, slug, link
from replay import check_plan, replay, SIZES as SIZES, samples, sample_bytes, windows
from preflight import audit_bundle

TOPIC = [20, 20, 15, 15, 10, 10, 10]
VISION = [
    25,
    20,
    15,
    15,
    10,
    5,
    10,
]  # composition, typography, identity, interaction, fit, detail, hierarchy
KIND = {"native": "交付", "word": "待核页", "draft": "草稿包"}


def hash_data(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def folder(base, name):
    path = base / name
    need(
        not path.is_symlink()
        and (not path.exists() or (path.is_dir() and not link(path))),
        f"目录无效或有链接 {name}",
    )
    return path


def start(
    base,
    key,
    direction,
    *,
    edition=4,
    catalog=None,
    fixed=None,
    product_only=False,
    market=None,
):
    plan = folder(folder(base, "plans"), slug(key))
    need(
        direction.strip() and not plan.exists(),
        "已有工作计划或缺少方向，续做请用 next",
    )
    need(edition in (3, 4), "未知的选题格式")
    modern = edition == 4
    if fixed is not None:
        need(modern and discovery.useful(clean(fixed)), "指定题目需要明确的短名称")
    need(not product_only or modern, "仅软件开发模式需要新计划")
    scope = {"product_only": True} if product_only else {}
    need(modern or market is None, "旧格式不能更改目标市场")
    if modern:
        scope["policy"] = scout.POLICY
        scope["market"] = scout.market_name(market)
        scope["demand_review"] = scout.REVIEW
    past = discovery.library(load(catalog)) if catalog is not None else []
    plan.mkdir(parents=True)
    if modern:
        save(plan / "edition.json", dict(edition=4, fixed=fixed, method="4.1", **scope))
    save(
        plan / "brief.json",
        dict(
            direction=direction.strip(),
            reviewed_on=date.today().isoformat(),
            sources=[
                dict(kind=k, url="", finding="")
                | (
                    dict(
                        access="",
                        checked_on="",
                        **({"use": ""} if k == "github" else {}),
                    )
                    if modern
                    else {}
                )
                for k in ["official", "failure", "github", "industry"]
                if not (product_only and k == "official")
            ],
            topics=[
                dict(name=fixed or "", reason="", scores=[0] * 7, exclude="")
                | (dict(opportunity="", demand=demand.template()) if modern else {})
                for _ in range(1 if modern else 10)
            ],
            **(
                dict(edition=4, method="4.1", history=past, trials={}) if modern else {}
            ),
            **(dict(fixed=fixed) if fixed else {}),
            **scope,
        ),
    )
    print(plan / "brief.json")


def score(values, limits):
    need(
        len(values) == len(limits)
        and all(type(v) is int and 0 <= v <= cap for v, cap in zip(values, limits)),
        f"分值应为整数且各项不超过 {limits}",
    )
    return sum(values)


def has_product(base, plan):
    """Use the same reservation from the first designed capability to delivery."""
    if (base / "batch" / "cases" / plan.name).exists():
        return True
    spec = plan / "spec.json"
    if (plan / "edition.json").is_file() and (spec.exists() or spec.is_symlink()):
        draft = load(checked(plan, spec.name))
        need(isinstance(draft, dict), "项目规格不可读")
        return bool(draft.get("features"))
    return False


def history(base, ident):
    for p in sorted((base / "plans").glob("*/decision.json")):
        if p.parent.name == ident or link(p.parent) or link(p):
            continue
        try:
            # An obsolete draft is not a reservation. Keep a built product in
            # history even when its research is due for a refresh.
            built = has_product(base, p.parent)
            name = clean(load(p)["selected"] if built else current(p.parent))
        except (ValueError, KeyError, OSError, TypeError) as e:
            print(f"已跳过损坏的其他项目历史 {p} {e}", file=sys.stderr)
            continue
        yield p.parent.name, name


def points_and_exclusion(item):
    scores = item["scores"]
    need(isinstance(scores, list), "请逐项填写评分")
    points = score(scores, TOPIC)
    exclude = item.get("exclude", "").strip()
    if not all(scores[i] for i in (0, 2, 4)):
        exclude = exclude or "缺少实际需求、可复算结果或可行技术"
    return points, exclude


def topic_order(brief):
    """Prefer cross-channel, cross-setting evidence only on equal points."""
    corroborated = set()
    if "market" in brief:
        corroborated = {
            clean(row["name"])
            for row in brief["topics"]
            if demand.cross_context(row.get("demand"))
        }

    def order(name, points):
        return -points, name not in corroborated

    return order


def ranked_inputs(brief, ranking):
    """Recompute intrinsic scores only. Peer matches belong to the earlier day."""
    rows = brief["topics"]
    need(
        isinstance(rows, list)
        and len(rows)
        == len(ranking)
        >= (1 if brief.get("fixed") or brief.get("policy") == scout.POLICY else 10),
        "候选条目缺失，请重新 rank",
    )
    names = set()
    scores = []
    for row in rows:
        name = clean(row["name"])
        need(name.casefold() not in names, "候选重名，请重新 rank")
        names.add(name.casefold())
        points, exclude = points_and_exclusion(row)
        scores.append((name, points, exclude))
    order = topic_order(brief)
    scores.sort(key=lambda row: order(row[0], row[1]))
    for (name, points, exclude), entry in zip(scores, ranking):
        need(
            isinstance(entry, dict)
            and entry.get("name") == name
            and type(entry.get("points")) is int
            and entry["points"] == points
            and entry.get("exclude") == exclude
            and isinstance(entry.get("similar"), list)
            and all(isinstance(k, str) and k for k in entry["similar"]),
            "选题得分、排除理由或顺序与调研不一致，请重新 rank",
        )


def rank(base, plan, *, preview=False, explain=False, local_preview=False):
    import fieldbook

    need(not local_preview or preview, "仅查本项只用于预览，定案必须比对同批历史")

    brief_digest = digest(checked(plan, "brief.json"))
    brief = load(checked(plan, "brief.json"))
    modern = discovery.edition(plan, brief) == 4
    checked_date = date.fromisoformat(brief["reviewed_on"])
    need(0 <= (date.today() - checked_date).days <= 7, "请重新联网核查并更新调研日期")
    need(brief["direction"].strip(), "研究方向不能为空")
    kinds = set()
    for ref in brief["sources"]:
        url = urlsplit(ref["url"])
        need(
            url.scheme == "https"
            and url.hostname
            and url.username is None
            and url.port in (None, 443)
            and "\\" not in ref["url"]
            and ref["finding"].strip(),
            "每条参考应记录 HTTPS 原文和实际发现",
        )
        fieldbook.key(ref["url"])
        if ref["kind"] == "official":
            host = url.hostname
            need(
                any(
                    host == d or host.endswith("." + d)
                    for d in ["gov.cn", "ccopyright.com.cn"]
                ),
                "需政府或登记机构公开原文",
            )
        if ref["kind"] == "github":
            need(
                url.hostname == "github.com"
                and len(url.path.strip("/").split("/")) >= 2,
                "请链接到具体 GitHub 项目",
            )
        kinds.add(ref["kind"])
    if brief.get("product_only"):
        need(
            {"failure", "github", "industry"} <= kinds,
            "仅软件开发需失败案例、开源实现和行业调研",
        )
    else:
        need(
            {"official", "failure", "github", "industry"} <= kinds,
            "需官方、失败案例、开源实现和行业调研",
        )
    names = set()
    ranking = []
    built = has_product(base, plan)
    locked = None
    if built and brief.get("method") == "4.1":
        # New neighbours cannot retrospectively disqualify a committed project.
        # Use the peer set frozen on its selection day, still checking its own
        # sources, scores, alternatives, observations and original commitment.
        locked = load(checked(plan, "decision.json"))
        need(
            isinstance(locked.get("titles"), dict) and "prior_problems" in locked,
            "缺少立项时的同批比对，请核实原始选题记录",
        )
        records = list(locked["titles"].items())
    else:
        # next --only must not open another project, even to resolve a tie.
        records = [] if local_preview else list(history(base, plan.name))
    for item in brief["topics"]:
        name = clean(item["name"])
        need(
            name.casefold() not in names and item["reason"].strip(),
            "候选重名或缺少取舍依据",
        )
        names.add(name.casefold())
        matches = [
            key
            for key, old in records
            if (
                discovery.related(name, old)
                if modern
                else difflib.SequenceMatcher(
                    None, old.casefold(), name.casefold()
                ).ratio()
                >= 0.82
            )
        ]
        points, exclude = points_and_exclusion(item)
        ranking.append(
            dict(
                name=name,
                points=points,
                similar=matches,
                exclude=exclude,
            )
        )
    order = topic_order(brief)
    ranking.sort(key=lambda x: order(x["name"], x["points"]))
    extra = {}
    if modern:
        if locked is not None:
            peers, known = locked["peers"], locked["prior_problems"]
        else:
            peers, known = discovery.prior(
                base, records, utility=brief.get("policy") == scout.POLICY
            )
        if preview:
            return discovery.qualify(
                brief,
                ranking,
                peers,
                preview=True,
                explain=explain,
                prior_problems=known,
            )
        profile = discovery.qualify(brief, ranking, peers, prior_problems=known)
        extra = dict(edition=4, peers=peers, profile=profile, titles=dict(records))
        if "policy" in brief:
            extra["policy"] = brief["policy"]
        if "market" in brief:
            extra["market"] = brief["market"]
        if "demand_review" in brief:
            extra["demand_review"] = brief["demand_review"]
        if brief.get("product_only"):
            extra["product_only"] = True
        if "method" in brief:
            extra["method"] = brief["method"]
            extra["prior_problems"] = known
    else:
        need(not preview, "旧计划沿用原 rank，不能补造历史对照")
        need(len(names) >= 10, "至少十个候选")
    viable = [
        r
        for r in ranking
        if not r["similar"]
        and not r["exclude"]
        and not r.get("hold")
        and r["points"] > 0
    ]
    need(viable, "没有合适的独立选题，请补充调研")
    result = dict(
        selected=viable[0]["name"],
        ranking=ranking,
        brief=brief_digest,
        **extra,
    )
    spec_path = plan / "spec.json"
    if modern:
        result["agreement"] = discovery.commitment(brief, result["selected"])
    if built and (modern or (plan / "decision.json").exists()):
        previous = locked or load(checked(plan, "decision.json"))
        need(
            previous["selected"] == result["selected"],
            "已建项目不能静默更换选题，请使用新 ID",
        )
        if modern:
            # An older V4 decision can only be upgraded from its original brief.
            need(
                previous["agreement"] == result["agreement"]
                if "agreement" in previous
                else previous["brief"] == result["brief"],
                "原同题约定或基线无法核对，请恢复原始调研。确需纠正时保留证据并另建计划",
            )
    # Publish the generated outline first. The decision is the commit point.
    # After an interruption, an exact copy of the new outline needs no rewrite.
    decision = plan / "decision.json"
    need(not decision.is_symlink() and not spec_path.is_symlink(), "计划不能写入链接")
    target_spec = None
    draft = None
    if not spec_path.exists():
        target_spec = outline(result)
    elif modern and not built:
        draft = load(checked(plan, "spec.json"))
        prior = load(checked(plan, decision.name)) if decision.exists() else {}
        if draft != outline(result) and (
            prior.get("selected") != result["selected"]
            or (
                "agreement" in prior
                and (
                    prior["agreement"] != result["agreement"]
                    if result.get("method") == "4.1"
                    else any(
                        prior["agreement"][key] != result["agreement"][key]
                        for key in ("sample", "task")
                    )
                )
            )
        ):
            need(
                "agreement" in prior and draft == outline(prior),
                "题目或同题任务变化，已有手改规格不能覆盖。保留原计划，另用新 ID 立项",
            )
            target_spec = outline(result)
        else:
            need(
                draft.get("topic") == result["selected"],
                "已有规格与选题不符，请保留草稿再核实",
            )
    need(
        digest(checked(plan, "brief.json")) == brief_digest,
        "选题过程中调研已更改，请重新 rank",
    )
    if target_spec is not None:
        publish_outline(plan, draft, target_spec)
    save(decision, result)
    return result["selected"]


def publish_outline(plan, draft, target):
    path = plan / "spec.json"
    with tempfile.TemporaryDirectory(dir=plan) as tmp:
        staged = Path(tmp) / path.name
        save(staged, target)
        if draft is not None:
            need(
                load(checked(plan, path.name)) == draft,
                "规格刚被编辑，已保留，未替换选题",
            )
            os.replace(staged, path)
        elif os.name == "nt":
            staged.rename(path)
        else:
            os.link(staged, path)


def outline(decision):
    """Derive the initial, unfilled specification from one frozen selection."""
    modern = decision.get("method") == "4.1"
    version = decision.get("edition", 3)
    design = {}
    if version == 4:
        import capabilities
        import visual_plan

        design = dict(
            edition=4,
            capabilities=capabilities.template(policy=decision.get("policy")),
            visual=visual_plan.template(modern=modern),
        )
    if modern:
        design["method"] = decision["method"]
        if "policy" in decision:
            design["policy"] = decision["policy"]
        if "market" in decision:
            design["market"] = decision["market"]
        if "demand_review" in decision:
            design["demand_review"] = decision["demand_review"]
        if decision.get("product_only"):
            design["product_only"] = True
    primary = decision.get("agreement", {})
    return dict(
        topic=decision["selected"],
        **design,
        name="",
        version="",
        users="",
        data="",
        design="",
        layout="",
        architecture="",
        difference="",
        license_review="",
        features=[],
        benchmarks=[
            dict(
                flow="",
                initial=primary.get("sample", "") if not i else "",
                action=primary.get("task", "") if not i else "",
                expected="",
                failure="",
                **({"failure_ref": ""} if version == 4 else {}),
                **({"rule": "", "effect": "", "preserve": ""} if modern else {}),
            )
            for i in range(3)
        ],
    )


def current(plan):
    decision = load(checked(plan, "decision.json"))
    need(
        isinstance(decision, dict)
        and decision.get("brief")
        and decision.get("selected"),
        "选题记录不完整，请核对调研并重新运行 rank",
    )
    need(
        decision["brief"] == digest(checked(plan, "brief.json")),
        "调研有变化，请重新 rank",
    )
    ranking = decision.get("ranking")
    need(isinstance(ranking, list) and ranking, "选题记录缺少候选顺序，请重新 rank")
    brief = load(checked(plan, "brief.json"))
    ranked_inputs(brief, ranking)
    need(
        decision.get("edition", 3) == discovery.edition(plan, brief)
        and decision.get("method") == brief.get("method")
        and decision.get("policy") == brief.get("policy")
        and decision.get("market") == brief.get("market")
        and decision.get("demand_review") == brief.get("demand_review")
        and decision.get("product_only", False) is brief.get("product_only", False),
        "选题格式不一致，请重新 rank",
    )
    if brief.get("edition") == 4:
        discovery.recheck(brief, decision)
    selected = next(
        (
            r["name"]
            for r in ranking
            if not r["similar"]
            and not r["exclude"]
            and not r.get("hold")
            and r["points"] > 0
        ),
        None,
    )
    need(decision["selected"] == selected, "选题与排名记录不一致，请重新 rank")
    if brief.get("edition") == 4 and (
        "agreement" in decision or brief.get("method") == "4.1"
    ):
        need(
            decision.get("agreement") == discovery.commitment(brief, selected),
            "选题约定与同题基线不一致，请核对原始调研",
        )
    checked_date = date.fromisoformat(brief["reviewed_on"])
    need(
        0 <= (date.today() - checked_date).days <= 7,
        "最近调研超过一周，请更新并重新 rank",
    )
    return decision["selected"]


def plan_spec(plan):
    """Bind a draft to the locked task before deciding its UI or final feature set."""
    spec = load(checked(plan, "spec.json"))
    need(spec["topic"] == current(plan), "规格未对应已选题目")
    decision = load(checked(plan, "decision.json"))
    edition = decision.get("edition", 3)
    need(
        spec.get("edition", 3) == edition
        and spec.get("method") == decision.get("method")
        and spec.get("policy") == decision.get("policy")
        and spec.get("market") == decision.get("market")
        and spec.get("demand_review") == decision.get("demand_review")
        and spec.get("product_only", False) is decision.get("product_only", False),
        "规格版本须与选题格式一致",
    )
    if edition == 4:
        trial = (
            decision.get("agreement")
            or load(checked(plan, "brief.json"))["trials"][spec["topic"]]
        )
        items = spec.get("benchmarks")
        need(
            isinstance(items, list)
            and items
            and isinstance(items[0], dict)
            and items[0].get("initial") == trial["sample"]
            and items[0].get("action") == trial["task"],
            "第一条流程应沿用同题对照的样本和任务",
        )
    return spec, spec.get("method") == "4.1"


def local_spec(plan, *, derive=False):
    """Validate a single specification without opening adjacent plans."""
    spec, modern = plan_spec(plan)
    if spec.get("edition") == 4:
        import capabilities
        import visual_plan

        if derive:
            spec["features"] = capabilities.features(spec.get("capabilities"))
        capabilities.validate(spec)
        visual_plan.validate(spec.get("visual"), modern=modern, require_actions="market" in spec)
    keys = (
        "users",
        "data",
        "design",
        "layout",
        "architecture",
        "difference",
        "license_review",
    )
    need(
        all(spec[k].strip() for k in keys),
        "规格需写明用户、数据、界面、架构、差异与许可",
    )
    clean(spec["name"])
    clean(spec["version"])
    if "benchmarks" in spec:
        items = spec["benchmarks"]
        need(
            len(items) >= 3 and len(set(clean(t["flow"]) for t in items)) == len(items),
            "请分别定义至少三条业务验收流程",
        )
        need(
            all(
                t[k].strip()
                for t in items
                for k in ("initial", "action", "expected", "failure")
            ),
            "每条流程需列出起点、操作、可复验结果和失败条件",
        )
    features = spec["features"]
    need(
        isinstance(features, list)
        and len(set(features)) == len(features) >= 8
        and all(x.strip() for x in features),
        "需八个以上互不重复的业务能力",
    )
    return spec


def validate_spec(base, plan, *, derive=False):
    spec = local_spec(plan, derive=derive)
    features = spec["features"]
    if not (base / "batch" / "cases" / plan.name / "project.json").exists():
        for key, _ in history(base, plan.name):
            # Existing projects take precedence. For two unbuilt plans, break ties by ID.
            if (
                key > plan.name
                and not (base / "batch" / "cases" / key / "project.json").is_file()
            ):
                continue
            other = base / "plans" / key / "spec.json"
            if not other.is_file() or link(other):
                continue
            try:
                previous = load(other)["features"]
                need(isinstance(previous, list), "features 必须为数组")
                overlap = set(features) & set(previous)
            except (ValueError, KeyError, OSError, TypeError) as e:
                print(f"已跳过损坏的其他项目规格 {other} {e}", file=sys.stderr)
                continue
            need(
                len(overlap) / len(set(features) | set(previous)) < 0.8,
                f"与 {key} 功能清单高度重合，核实差异",
            )
    return spec


def prepare(base, plan, root):
    spec = validate_spec(base, plan)
    need(
        not spec.get("product_only"),
        "本计划只做软件，按平台实测和交接程序，无需创建登记档案",
    )
    batch.init(
        argparse.Namespace(
            root=root,
            work=base / "batch",
            id=plan.name,
            name=spec["name"],
            version=spec["version"],
        )
    )


def inputs(base, plan, case):
    spec = validate_spec(base, plan)
    cfg = load(checked(case, "project.json"))
    need(
        spec["name"] == cfg["name"] and spec["version"] == cfg["version"],
        "名称或版本与规格不一致",
    )
    root = Path(cfg["root"]).resolve(strict=True)
    need(
        not (base / "batch").is_relative_to(root)
        and not root.is_relative_to(base / "batch"),
        "产品和批次工作区须独立",
    )
    need(cfg["entry"] and cfg["source"], "请先指定源码、入口及依赖")
    keys = set([cfg["entry"], *cfg["source"], *cfg["runtime"]])
    files = {k: digest(checked(root, k)) for k in sorted(keys)}
    scenes = load(checked(case, "scenes.json"))
    check_plan(scenes, spec["features"], edition=spec.get("edition", 3))
    if spec.get("edition") == 4:
        import capabilities

        capabilities.check(spec, scenes)
    if "benchmarks" in spec:
        need(
            {t["flow"] for t in spec["benchmarks"]} == {t["flow"] for t in scenes},
            "回放流程需与需求验收计划完全对应",
        )
    fingerprint = hash_data(
        [
            load(plan / "decision.json"),
            spec,
            files,
            cfg["entry"],
            scenes,
            batch.script_digest("replay.py"),
            batch.script_digest("export_checks.py"),
            *(
                [batch.script_digest(k + ".py") for k in ("recovery", "scope_review")]
                if spec.get("edition") == 4
                else []
            ),
        ]
    )
    return cfg, root, scenes, files, fingerprint


def probe_brief(spec, scenes):
    """Summarise a checked plan, without echoing values, selectors or uploaded data."""
    import capabilities

    modern = spec.get("edition") == 4
    notes = capabilities.depth_review(spec, scenes) if modern else []
    return {
        "run": False,
        "scenes": len(scenes),
        "features": len(spec["features"]),
        "checks": sum(len(s["checks"]) for s in scenes),
        "windows": len(windows(edition=spec.get("edition", 3))),
        "advice": notes,
    }


def probe(base, plan, case, *, design=False, plan_only=False):
    need(case.is_dir(), "请先 prepare")
    cfg, root, scenes, files, stamp = inputs(base, plan, case)
    if design:
        # Use the delivery rule before touching existing screenshots or the receipt.
        import scope_review

        entry = checked(root, cfg["entry"])
        scope_review.entry_title(entry.read_text(encoding="utf-8-sig"), cfg)
    brief = probe_brief(load(checked(plan, "spec.json")), scenes)
    if plan_only:
        return brief
    for line in brief["advice"]:
        print("实测建议", line)
    save(case / "probe.json", dict(stamp=None, status="pending"))
    evidence = replay(root, cfg["entry"], scenes, case, **replay_args(plan, scenes))
    need(inputs(base, plan, case)[-1] == stamp, "测试期间输入变化")
    evidence.update(stamp=stamp, files=files)
    save(case / "probe.json", evidence)
    return f"通过 {len(evidence['replay'])} 次场景回放，复核图片后在 review.json 填入 {digest(case / 'probe.json')}"


def replay_args(plan, scenes):
    import capabilities

    return capabilities.replay_args(load(checked(plan, "spec.json")), scenes)


def profile_args(plan):
    if plan and load(checked(plan, "decision.json")).get("edition") == 4:
        return {"edition": 4}
    return {}


def check_probe(case, scenes, stamp, files=None, *, edition=3):
    proof = load(checked(case, "probe.json"))
    need(
        proof.get("status") != "pending" and stamp and stamp == proof.get("stamp"),
        "回放未完成或输入已变化，请重新 probe",
    )
    if files is not None:
        need(proof.get("files") == files, "实测文件范围已变，请重新 probe")
    expected = {
        ("images/" if w == 1440 else f"screens/{w}-") + item["file"]
        for w, _, _ in windows(edition)
        for item in scenes
    }
    expected_runs = run_counts(scenes, edition=edition)
    need(
        set(proof["proof"]) == expected and proof["replay"] == expected_runs,
        "回放证据不全，请重新 probe",
    )
    for key, want in proof["proof"].items():
        need(digest(checked(case, key)) == want, "验收图已变更，请重新 probe")
    examples = samples(scenes)
    captures = proof.get("samples", {})
    need(
        set(captures) == {step["sample"]["name"] for step in examples.values()},
        "样例不完整，请重新 probe",
    )
    for step in examples.values():
        name = step["sample"]["name"]
        path = checked(case, "samples/" + name)
        need(digest(path) == captures[name], "样例变化，请重新 probe")
        sample_bytes(path.read_bytes(), step)
    return proof


def review(case, cfg, scenes, stamp, files=None, *, plan=None):
    profile = profile_args(plan)
    proof = check_probe(case, scenes, stamp, files, **profile)
    need(cfg.get("handoff", "").strip(), "请填写交付阅读提示 handoff")
    audit = load(checked(case, "review.json"))
    need(audit["probe"] == digest(case / "probe.json"), "请复核最新回放图片")
    need(audit["material"] == digest(case / "project.json"), "请重新检查项目配置与手册")
    need(
        audit["issues"] == [] and score(audit["vision"], VISION) >= 90,
        "有未解决问题或视觉评估低于 90",
    )
    for k in [
        "first_pass",
        "second_pass",
        "regression",
        "manual_review",
        "privacy",
        "policy_limit",
    ]:
        need(audit[k].strip(), f"缺少复核证据 {k}")
    chapters = cfg["manual"]["chapters"]
    need(
        [c["image"] for c in chapters] == [s["file"] for s in scenes],
        "手册配图与实测场景顺序不一致",
    )
    for key in ["body", "title"]:
        need(len({c[key].strip() for c in chapters}) == len(chapters), "手册章节重复")
    need(
        cfg["checks"]["tested_build_sha256"] == proof["files"][cfg["entry"]],
        "入口未更新实测摘要",
    )
    if profile:
        import product_review

        product_review.check(plan, case, audit, scenes)
        product_review.check_actions(plan, case, stamp, audit)
    return proof["proof"]


def run_counts(scenes, *, edition=3):
    return [
        dict(scene=s["file"], viewport=list(size), checks=len(s["checks"]))
        for size in windows(edition)
        for s in scenes
    ]


def snapshot(case):
    return {
        key: digest(checked(case, key))
        for key in ["review.json", "probe.json", "project.json", "scenes.json"]
    }


def bundle_name(cfg, plan):
    return clean(f"{cfg['name']}_{cfg['version']}_{plan.name}.zip")


def release(base, plan, case, mode):
    with batch.writer(plan):
        return _release(base, plan, case, mode)


def _release(base, plan, case, mode):
    receipt = plan / f"release-{mode}.json"
    old = load(receipt) if receipt.exists() else {}
    save(receipt, dict(old, status="pending"))
    try:
        return build_checked(base, plan, case, mode, receipt, old)
    except Exception as e:
        save(receipt, dict(old, status="blocked", error=str(e)[:400]))
        raise


def build_checked(base, plan, case, mode, receipt, old):
    before = snapshot(case)
    cfg, root, scenes, files, stamp = inputs(base, plan, case)
    evidence = review(case, cfg, scenes, stamp, files, plan=plan)
    out = folder(folder(base, "outputs"), KIND[mode])
    name = bundle_name(cfg, plan)
    target = out / name
    intent = receipt.with_suffix(".pending.json")
    if intent.exists():
        prior = batch.previous(receipt, target)
    else:
        prior = old
    prior_digest = None
    if target.exists():
        need(
            not link(target)
            and prior.get("file") == name
            and prior.get("zip_sha256") == digest(target),
            "同名成品未经登记或有修改，拒绝覆盖",
        )
        prior_digest = prior["zip_sha256"]
    status, archive = batch.one(case, base / "batch", mode, False)
    bundle = Path(archive)
    state = load(case / (mode + ".json"))
    need(digest(bundle) == state["zip_sha256"], "候选包已变化")
    batch.verify(bundle)
    audited = audit_bundle(bundle, cfg, files, mode, evidence)
    with tempfile.TemporaryDirectory(prefix="交付 复测 ", dir=case) as td:
        copy = Path(td)
        with zipfile.ZipFile(bundle) as z:
            prefix = z.namelist()[0].split("/")[0] + "/02_软件本体/"
            for key, want in files.items():
                path = copy / key
                path.parent.mkdir(exist_ok=True, parents=True)
                with z.open(prefix + key) as src, path.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
                need(digest(path) == want, f"解压后不匹配 {key}")
        replay_options = replay_args(plan, scenes)
        examples = samples(scenes)
        if examples:
            recorded = load(checked(case, "probe.json"))["samples"]
            supplied = {}
            for key, step in examples.items():
                filename = step["sample"]["name"]
                data = checked(case, "samples/" + filename).read_bytes()
                need(
                    hashlib.sha256(data).hexdigest() == recorded[filename],
                    "解压时交接样例已变更",
                )
                supplied[key] = sample_bytes(data, step)
            replay_options["supplied"] = supplied
        final = replay(copy, cfg["entry"], scenes, **replay_options)
    need(
        final["replay"] == run_counts(scenes, **profile_args(plan)),
        "解压后未完整回放全部场景",
    )
    need(
        inputs(base, plan, case)[-1] == stamp and before == snapshot(case),
        "复测时输入变化",
    )
    review(case, cfg, scenes, stamp, plan=plan)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as td:
        staged = Path(td) / name
        shutil.copyfile(bundle, staged)
        need(digest(staged) == state["zip_sha256"], "交付包复制不完整")
        need(before == snapshot(case), "发布时输入变化")
        record = dict(
            file=name,
            status="verified",
            mode=mode,
            stamp=stamp,
            review=before["review.json"],
            evidence=before,
            zip_sha256=state["zip_sha256"],
            unpacked=final["replay"],
            audit=audited,
        )
        batch.publish(staged, target, receipt, record, prior_digest, save)
    return f"{status} {target}"


def inspect_project(base, plan, case, mode):
    for path, action in [
        (plan / "decision.json", "待联网调研并完成候选评分（rank）"),
        (plan / "spec.json", "填写 spec.json"),
        (case / "project.json", "待开发、测试并建立程序清单（prepare）"),
        (case / "scenes.json", "编写 scenes.json"),
    ]:
        if not path.is_file():
            return "pending", action
        if path.name == "decision.json":
            current(plan)
        elif path.name == "spec.json":
            spec = load(checked(plan, "spec.json"))
            if not spec.get("name") or not spec.get("features"):
                return "pending", "补齐产品规格和可复验流程 spec.json"
            validate_spec(base, plan)
    cfg, _, scenes, files, stamp = inputs(base, plan, case)
    if not (case / "probe.json").is_file():
        return "pending", "待执行实机回放（probe）"
    if not (case / "review.json").is_file():
        check_probe(case, scenes, stamp, files, **profile_args(plan))
        return "pending", "复核最新截图和手册（review.json）"
    evidence = review(case, cfg, scenes, stamp, files, plan=plan)
    receipt = plan / f"release-{mode}.json"
    if receipt.exists():
        row = load(checked(plan, receipt.name))
        if row.get("status") != "verified":
            return "blocked", "上次未完成，修复后重新 run " + row.get("error", "")
        need(
            row["file"] == bundle_name(cfg, plan) and row["mode"] == mode,
            "回执文件名或模式不符",
        )
        target = folder(folder(base, "outputs"), KIND[mode]) / clean(row["file"])
        need(
            target.is_file()
            and not link(target)
            and row["zip_sha256"] == digest(target),
            "成品缺失或已改变，先核对原件",
        )
        need(
            row["stamp"] == stamp
            and row["review"] == digest(case / "review.json")
            and row.get("evidence") == snapshot(case),
            "证据已更新或旧版缺少快照，请重新 run",
        )
        need(
            row["unpacked"] == run_counts(scenes, **profile_args(plan)),
            "缺少完整的解压回放记录",
        )
        batch.verify(target)
        need(
            row["audit"] == audit_bundle(target, cfg, files, mode, evidence),
            "成品与审计记录不一致",
        )
        return "verified", f"已复测 {target}"
    return "pending", "待构建并解压复测（run）"


def progress(base, plan, case, mode):
    return inspect_project(base, plan, case, mode)[1]


def materials(case, skill):
    """Run the upstream branch only on deliberate request, preserving its markers."""
    from materials_bridge import Bridge, ReviewRequired

    adapter = Bridge(case, skill)
    try:
        if not adapter.state.is_file():
            adapter.collect()
            return "collected", "阅读证据后填写本项目 business.json，再执行 materials"
        if not adapter.business.is_file():
            adapter.prepare()
        else:
            adapter.resume()
        return "generated", "检查原版输出和生成报告，另核签章要求"
    except ReviewRequired:
        return "waiting", "原版流程等待真实确认，未替签或代报"


def case_pool(base, standalone=False):
    return folder(base if standalone else folder(base, "batch"), "cases")


def platform_spec(base, plan):
    """A raw case may predate this workflow. A ranked plan cannot opt out."""
    if not plan.is_dir():
        return None, {}
    file = checked(plan, "spec.json")
    spec = load(file)
    if spec.get("edition") == 4 or any(
        (plan / k).exists() for k in ("edition.json", "decision.json", "brief.json")
    ):
        spec = validate_spec(base, plan)
    return file, spec


def main():
    import art
    import design_library
    import journey
    import methods
    import native_index
    import challenge
    import studio_ui
    import transition
    import window_fit
    import route

    parser = argparse.ArgumentParser(
        prog="flow.py",
        description=f"软件与软著交付 · {studio_ui.version()}",
        usage="%(prog)s 命令 [参数]",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""从这一行开始
  首次使用       guide [new|upgrade|materials|…]     查看委托范围与每步结果
  继续原工作     next 工作区 --only 项目代号        只读查一项的下一步
  先看界面       preview 输出目录 --tour            中文导览与三份交互示例

按目的查命令
  借鉴成熟方法   methods · library 按钮 · art --study compare
  选题与规划     scout · pilot · start · shortlist · rank · catalog
  设计与实现     challenge · preview · visual · art · design · window-fit · transition
  实测与复核     prepare · probe · diagnose · evidence · checklist
  核对与材料     screen · run · status · materials
  单项交付       deliver · verify-delivery · handoff · destination · verify-history
  受托合订       assess · bundle · verify-bundle

命令后加 -h 查看参数。只做软件用 start --product-only，实测后交软件即止。""",
    )
    commands = parser.add_subparsers(
        dest="cmd", required=True, help=argparse.SUPPRESS, metavar="命令"
    )
    route.attach(commands)
    methods.attach(commands)
    design_library.attach(commands)
    journey.attach(commands)
    native_index.attach(commands)
    scout.attach(commands)
    challenge.attach(commands)
    transition.attach(commands)
    window_fit.attach(commands)
    art.attach(commands)
    preview = commands.add_parser(
        "preview",
        description="打开导览，或比较相同任务的布局与截图。只写本地评审 HTML，不打开工程。",
    )
    preview.add_argument(
        "out", type=Path, help="评审示例的本机输出目录，不使用交付偏好"
    )
    source = preview.add_mutually_exclusive_group()
    source.add_argument(
        "--tour", action="store_true", help="生成使用导览，附三份独立评审示例"
    )
    source.add_argument(
        "--sample",
        choices=("captions", "changes", "path"),
        help="虚构样片。默认字幕与音轨，changes 看改稿费用，path 看分段与范围",
    )
    source.add_argument(
        "--input",
        type=Path,
        help="只读取指定的本地 JSON，内含已脱敏的 visual 对象或它本身",
    )
    source.add_argument(
        "--images",
        type=Path,
        nargs="+",
        metavar="图片",
        help="直接比较 2 至 3 张已脱敏本机 PNG 或 JPEG，画面会内嵌到本页",
    )
    preview.add_argument("--tune", action="store_true", help="在已定稿的布局上试排样式，可另存参数，不写回计划")
    preview.add_argument("--task", help="实图对照的任务说明，不写文件名和标准答案")
    preview.add_argument("--blind", action="store_true", help="隐藏原有结论和关联标记")
    screen = commands.add_parser(
        "screen", help="在立项或写材料前预判登记路径，不建工作区"
    )
    screen.add_argument("--record", type=Path, help="仅含脱敏事实的 JSON")
    screen.add_argument(
        "--planned", action="store_true", help="预判从方向生成软件及材料的风险"
    )
    progress_cmd = commands.add_parser(
        "next", help="只读检查混合批次，按项目指明下一步，不运行程序或更新记录"
    )
    progress_cmd.add_argument("work", type=Path)
    progress_cmd.add_argument("--only", nargs="+", help="只读指定 ID")
    progress_cmd.add_argument(
        "--standalone", action="store_true", help="读取独立 cases 目录"
    )
    progress_cmd.add_argument("--json", action="store_true", help="输出逐项记录")
    progress_cmd.add_argument(
        "--require-ready",
        action="store_true",
        help="任何一款尚无可复核的独立包时返回非零",
    )
    destination = commands.add_parser(
        "destination", help="查看本机交付偏好。只有 --set 时才改今后位置，不搬动原包"
    )
    destination.add_argument(
        "--set",
        type=Path,
        dest="new_directory",
        metavar="绝对目录",
        help="仅保存本机默认目录",
    )
    destination.add_argument(
        "--json", action="store_true", help="只输出解析的 directory，未设置时为 null"
    )
    archive = commands.add_parser(
        "verify-history", help="只读核对已交副本与可信历史回执，永不执行软件"
    )
    archive.add_argument("archive", type=Path)
    archive.add_argument("--receipt", required=True, type=Path)
    catalog = commands.add_parser("catalog", help="从已交付的 V4 回执导出脱敏业务特征")
    catalog.add_argument("work", type=Path)
    catalog.add_argument("--only", nargs="+", required=True)
    catalog.add_argument("--history", type=Path, help="合并已有的授权历史")
    catalog.add_argument("--out", type=Path, help="新 JSON 路径，不指定则只输出")
    bundle_actions = ("bundle", "verify-bundle")
    separate = ("deliver", "verify-delivery", "handoff")
    batch_actions = ("run", "status", "assess", *bundle_actions, *separate)
    operations = {
        "start": "新方向建立选题记录，可带已授权的历史特征",
        "shortlist": "先排除已覆盖与待查任务，只列最多三项需对照候选；无合格项看 --explain",
        "rank": "复核未解决需求、现成替代、历史差异与同题对照后定题",
        "design": "核对三份布局、全量能力与验收流程，生成能力清单",
        "prepare": "对已实现的项目创建独立核验工作区",
        "probe": "运行已审阅的离线 HTML 并采集实测依据",
        "diagnose": "复核选题、界面及手册，须允许实机执行",
        "visual": "离线比选规划线框，或并排核对本次实测截图",
        "checklist": "根据现有证据列出未填复核项和重复线索",
        "run": "生成网页项目的内部包并解压回放",
        "status": "查看网页项目进度，可生成本地验收报告",
        "deliver": "每款生成一个含 PDF 和可编辑稿的独立中文 ZIP",
        "verify-delivery": "核对独立 ZIP 及当前证据，不启动应用",
        "handoff": "核实指定项目并将独立 ZIP 放入本机交付目录，保留同名旧包",
        "materials": "明确要求时对接已审查的原版材料流程",
        "assess": "评估增强交付或指定合订的可行性",
        "bundle": "仅应明确委托为同一接收人合订",
        "verify-bundle": "核对合订副本，可另启用解压实测",
    }
    for cmd, description in operations.items():
        sub = commands.add_parser(cmd, help=description, description=description)
        sub.add_argument("work", type=Path)
        if cmd == "shortlist":
            sub.add_argument(
                "--explain",
                action="store_true",
                help="只读解释每项取舍、同题改善余量和可能改变选择的评分依据",
            )
        if cmd == "visual":
            sub.add_argument("--tune", action="store_true", help="在非盲评的项目布局中调节已有样式")
            sub.add_argument(
                "--layout", action="store_true", help="只比较 V4 规格中的三种布局"
            )
            sub.add_argument(
                "--blind",
                action="store_true",
                help="配合 --layout 只展示匿名任务与候选，不写入偏好或答案",
            )
            sub.add_argument(
                "--platform", action="store_true", help="显示当前桌面或服务实图"
            )
        if cmd in (*separate, "checklist", "visual"):
            sub.add_argument(
                "--standalone",
                action="store_true",
                help="直接使用 batch.py init 的工作区（含 cases/，隐含 --platform）",
            )
        if cmd in batch_actions:
            sub.add_argument("--only", nargs="+", required=cmd == "handoff")
            if cmd in separate:
                sub.add_argument(
                    "--platform",
                    action="store_true",
                    help="按桌面或本地服务实测记录核对",
                )
                sub.add_argument(
                    "--design", action="store_true", help="额外核对并附设计说明"
                )
                if cmd == "verify-delivery":
                    sub.add_argument("--copy", type=Path, help="核对单个实际交付副本")
                if cmd == "handoff":
                    sub.add_argument(
                        "--to", type=Path, help="本次指定的本地绝对目录，优先于个人设置"
                    )
            elif cmd not in bundle_actions:
                sub.add_argument("--mode", choices=KIND, default="native")
        else:
            sub.add_argument("--id", required=True)
        if cmd in ("assess", *bundle_actions):
            sub.add_argument("--readings", type=Path, help="本次逐篇研读与取舍记录")
            sub.add_argument(
                "--minimum", type=int, default=0, help="本次委托指定的最低原文数"
            )
        if cmd == "verify-bundle":
            sub.add_argument("--copy", type=Path, help="另核对实际交付副本")
            sub.add_argument(
                "--replay",
                action="store_true",
                help="再次从汇总 ZIP 取出可信软件及样例，在 Chrome 完整复测",
            )
        if cmd == "assess":
            sub.add_argument(
                "--counts-only",
                action="store_true",
                help="只输出按阶段汇总的复盘数字，不输出 ID、路径、项目原文",
            )
            sub.add_argument(
                "--json", action="store_true", help="向控制台输出完整评估记录"
            )
        if cmd in ("status", "assess"):
            sub.add_argument(
                "--require-ready",
                action="store_true",
                help="要求具备内部合订依据，不判断登记"
                if cmd == "assess"
                else "存在未完成项目时也返回非零",
            )
            sub.add_argument(
                "--report",
                action="store_true",
                help="按项目范围保存评估 JSON"
                if cmd == "assess"
                else "在工作区生成本批次中文离线验收报告与 JSON",
            )
        if cmd == "start":
            sub.add_argument("--direction", required=True)
            sub.add_argument(
                "--product-only",
                action="store_true",
                help="只做软件，按实测交接，不整理登记材料",
            )
            sub.add_argument(
                "--fixed", help="仅在用户已指定唯一题目时填写该短题名，仍做同题验收"
            )
            scout.market_option(sub)
            sub.add_argument(
                "--history", type=Path, help="只读导入已授权的产品特征数组"
            )
        if cmd == "probe":
            sub.add_argument(
                "--plan-only",
                action="store_true",
                help="只读预检场景、结果和对照关系，不启动软件或写入回执",
            )
            sub.add_argument(
                "--design", action="store_true", help="采图前按设计交付规则核对网页标题"
            )
        if cmd == "checklist":
            sub.add_argument(
                "--platform", action="store_true", help="起草桌面或本地服务的空白实录"
            )
            sub.add_argument(
                "--peer",
                action="append",
                default=[],
                help="同一授权范围内的对照项目 ID，可重复",
            )
            sub.add_argument(
                "--init", action="store_true", help="仅首次创建未评审的 review.json"
            )
        if cmd == "diagnose":
            sub.add_argument(
                "--trusted",
                action="store_true",
                required=True,
                help="已审阅并允许执行该离线应用和回放步骤",
            )
        if cmd == "materials":
            sub.add_argument("--skill", default=os.getenv("SCB_MATERIALS_SKILL"))
        if cmd == "prepare":
            sub.add_argument("--root", required=True, type=Path)
    args = parser.parse_args(None if len(sys.argv) > 1 else ["guide"])
    if args.cmd == "scout":
        return scout.run(args)
    if args.cmd == "challenge":
        return challenge.run(args)
    if args.cmd == "transition":
        return transition.run(args)
    if args.cmd == "window-fit":
        return window_fit.run(args)
    if args.cmd == "evidence":
        return native_index.run(args)
    if args.cmd == "pilot":
        return journey.run(args)
    if args.cmd == "library":
        return design_library.run(args)
    if args.cmd in ("guide", "methods", "art"):
        return {"guide": route, "methods": methods, "art": art}[args.cmd].run(args)
    if args.cmd == "preview":
        if args.tour:
            import tour

            need(args.task is None and not args.tune, "导览自带试排，--task 和 --tune 不能与 --tour 同用")
            print(tour.render(args.out, args.blind))
            return 0
        import visual_report

        print(
            visual_report.preview(
                args.out,
                args.sample,
                args.blind,
                source=args.input,
                tune=args.tune,
                images=args.images,
                task=args.task,
            )
        )
        return 0
    if args.cmd == "destination":
        import delivery

        setting = args.new_directory
        selected = (
            delivery.configure(setting)
            if setting is not None
            else delivery.destination()
        )
        if args.json:
            print(
                json.dumps(
                    {"directory": str(selected) if selected else None},
                    ensure_ascii=False,
                )
            )
        elif selected is None:
            print("未设本机目录，沿用各工作区的 outputs/独立交付")
        else:
            print(
                "已保存今后交付目录" if setting is not None else "本机交付目录",
                selected,
            )
        return 0
    if args.cmd == "verify-history":
        import portfolio

        return portfolio.archive_only(args.archive, args.receipt)
    if args.cmd == "screen":
        import assessment

        return assessment.screen(args.record, args.planned)
    base = args.work.resolve()
    if args.cmd == "next":
        import resume

        return resume.run(base, args)
    if args.cmd == "start":
        return start(
            base,
            args.id,
            args.direction,
            catalog=args.history,
            fixed=args.fixed,
            market=args.market,
            product_only=args.product_only,
        )
    plans = folder(base, "plans")
    if getattr(args, "standalone", False):
        args.platform = True
    cases = case_pool(base, getattr(args, "standalone", False))
    pool = cases if getattr(args, "platform", False) else plans
    ids = ([args.id] if hasattr(args, "id") else args.only) or sorted(
        p.name for p in pool.iterdir() if p.is_dir()
    )
    need(ids and len(ids) == len(set(ids)), "项目为空或重复")
    if args.cmd == "catalog":
        import delivery

        return delivery.catalog(base, ids, args.history, args.out)
    if args.cmd == "assess":
        import assessment

        return assessment.run(base, ids, args)
    if args.cmd in separate:
        import delivery

        return delivery.run(base, ids, args)
    if args.cmd in bundle_actions:
        import portfolio

        return portfolio.run(base, ids, args)
    rows = []
    for key in ids:
        try:
            plan = folder(plans, slug(key))
            case = folder(cases, key)
            if args.cmd == "visual":
                import visual_report

                need(not args.blind or args.layout, "盲选需同时指定 --layout")
                print(
                    visual_report.sheet(
                        base, plan, case, args.layout, args.platform, blind=args.blind, tune=args.tune
                    )
                )
                return 0
            if args.cmd == "checklist" and args.platform:
                import product_review

                spec_file, _ = platform_spec(base, plan)
                result = product_review.platform_checklist(
                    case, spec_file, args.peer, args.init
                )
                print(json.dumps(result, ensure_ascii=False, indent=2))
                return 0
            need(plan.is_dir(), "先运行 start")
            if args.cmd == "materials":
                if (plan / "edition.json").exists():
                    mark = load(checked(plan, "edition.json"))
                    need(
                        not (isinstance(mark, dict) and mark.get("product_only")),
                        "本计划只做软件，不运行原版材料流程",
                    )
                with batch.writer(plan):
                    save(
                        plan / "materials-status.json",
                        dict(status="blocked", detail="本次未完成"),
                    )
                    status, message = materials(case, args.skill)
                    save(
                        plan / "materials-status.json",
                        dict(status=status, detail=message),
                    )
                print(key, status, message)
                return 3 if status == "waiting" else 0
            if args.cmd == "shortlist":
                print(
                    json.dumps(
                        rank(base, plan, preview=True, explain=args.explain),
                        ensure_ascii=False,
                        indent=2,
                    )
                )
                return 0
            if args.cmd == "rank":
                with batch.writer(plans), batch.writer(plan):
                    message = rank(base, plan)
                    decision = load(checked(plan, "decision.json"))
                    if decision.get("method") == "4.1":
                        task = decision["agreement"]
                        metric = {
                            "steps": "操作步数",
                            "errors": "错误数",
                            "blocked": "受阻标记",
                        }[task["metric"]]
                        if task.get("journey") and task["metric"] == "steps":
                            print(
                                f"先验证「{task['output']}」能否交给下一人使用。"
                                f"手工全程 {task['before']} 步。扣除每笔软件外的 {journey.outside(task)} 步，"
                                f"软件内最多 {discovery.step_target(task)} 步。"
                            )
                        else:
                            print(
                                f"先验证「{task['output']}」能否交给下一人使用。{metric}须从 {task['before']} 降到 {discovery.step_target(task)} 或更少。"
                            )
                        if "switching" in task:
                            print(
                                f"准备操作只计一次，按原范围 {task['switching']['uses']} 笔复算本批收益。"
                            )
            elif args.cmd == "design":
                with batch.writer(plans), batch.writer(plan):
                    original = digest(checked(plan, "spec.json"))
                    spec = validate_spec(base, plan, derive=True)
                    need(
                        original == digest(checked(plan, "spec.json")),
                        "设计期间规格已变更，请重查",
                    )
                    if spec.get("edition") == 4 and spec != load(plan / "spec.json"):
                        save(plan / "spec.json", spec)
                    warnings = []
                    if spec.get("edition") == 4:
                        import research_review

                        if spec.get("method") == "4.1":
                            import capabilities

                            print(capabilities.build_order(spec))
                            if spec.get("policy") == scout.POLICY:
                                cover = spec["capabilities"]["coverage"]
                                for title, chain in (
                                    (
                                        "主任务",
                                        ("input", "decision", "handoff", "reuse"),
                                    ),
                                    ("纠错", ("exception", "correct")),
                                    ("退路", ("protect", "undo")),
                                ):
                                    print(title, " → ".join(cover[k] for k in chain))
                                if len(spec["features"]) < 32:
                                    warnings.append(
                                        dict(
                                            code="范围",
                                            where="功能",
                                            advice="不足常用规划范围。复查同一任务的变体、失败后的部分重试和接收端续用。确无缺项再保留取舍，勿拆按钮。",
                                        )
                                    )
                        warnings.extend(research_review.review(base, key)["findings"])
                        if spec.get("method") == "4.1":
                            warnings.extend(
                                {"code": "深度", "where": "能力规划", "advice": note}
                                for note in capabilities.depth_review(spec)
                            )
                        for flag in warnings:
                            print(flag["code"], flag["where"], flag["advice"])
                    next_step = (
                        f"先核实以上 {len(warnings)} 条建议，再开发首条流程"
                        if warnings
                        else "本次无结构建议，下一步先开发和实测核心流程"
                    )
                    message = f"结构核对完成，{len(spec['features'])} 项结果。{next_step}。尚未验收软件。"
            elif args.cmd == "prepare":
                with batch.writer(plans), batch.writer(plan):
                    prepare(base, plan, args.root)
                message = "填写 project.json。离线网页另填 scenes.json，原生桌面或服务用 checklist --platform 初始化平台记录。"
            elif args.cmd == "probe":
                if args.plan_only:
                    brief = probe(base, plan, case, design=args.design, plan_only=True)
                    print(json.dumps(brief, ensure_ascii=False, indent=2))
                    return 0
                with batch.writer(plan):
                    message = probe(base, plan, case, design=args.design)
            elif args.cmd == "checklist":
                import product_review

                need(profile_args(plan), "原工作区仍按旧版 review.json 核对")
                _, _, scenes, files, stamp = inputs(base, plan, case)
                check_probe(case, scenes, stamp, files, **profile_args(plan))
                result = product_review.checklist(
                    plan,
                    case,
                    load(checked(plan, "spec.json")),
                    scenes,
                    args.peer,
                    args.init,
                    stamp,
                )
                print(json.dumps(result, ensure_ascii=False, indent=2))
                return 0
            elif args.cmd == "diagnose":
                with batch.writer(plan):
                    message = diagnostics.run(base, plan, case, inputs)
            elif args.cmd == "status":
                with batch.writer(plan):
                    status, message = inspect_project(base, plan, case, args.mode)
                    row = dashboard.describe(
                        plan, case, args.mode, status, message, KIND[args.mode]
                    )
                rows.append(row)
                print(key, status, message, flush=True)
                continue
            else:
                message = release(base, plan, case, args.mode)
            status = "ok"
        except json.JSONDecodeError as exc:
            status, message = (
                "blocked",
                f"资料格式无效，请检查 JSON 第 {exc.lineno} 行第 {exc.colno} 列",
            )
        except KeyError as exc:
            status, message = "blocked", f"项目资料缺少 {exc}，请对照配置与回执复核"
        except Exception as exc:
            status, message = "blocked", str(exc)
        print(key, status, message, flush=True)
        rows.append(dict(id=key, status=status, detail=message))
    if args.cmd == "status":
        if args.report:
            print(dashboard.write_report(base, args.mode, rows))
        return int(
            any(
                r["status"] == "blocked"
                or (args.require_ready and r["status"] != "verified")
                for r in rows
            )
        )
    if args.cmd == "run":
        save(base / "last-run.json", rows)
    return int(any(r["status"] != "ok" for r in rows))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        sys.exit(f"未完成 {e}")
