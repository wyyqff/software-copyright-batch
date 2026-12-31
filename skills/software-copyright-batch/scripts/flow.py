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
from batch import clean, checked, digest, load, save, need, slug, link
from replay import check_plan, replay, SIZES, samples, sample_bytes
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


def start(base, key, direction):
    plan = folder(folder(base, "plans"), slug(key))
    need(
        direction.strip() and not plan.exists(),
        "已有工作计划或缺少方向，续做请用 status",
    )
    plan.mkdir(parents=True)
    save(
        plan / "brief.json",
        dict(
            direction=direction.strip(),
            reviewed_on=date.today().isoformat(),
            sources=[
                dict(kind=k, url="", finding="")
                for k in ["official", "failure", "github", "industry"]
            ],
            topics=[
                dict(name="", reason="", scores=[0] * 7, exclude="") for _ in range(10)
            ],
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


def history(base, ident):
    for p in sorted((base / "plans").glob("*/decision.json")):
        if p.parent.name == ident or link(p.parent) or link(p):
            continue
        try:
            # An obsolete draft is not a reservation. Keep a built product in
            # history even when its research is due for a refresh.
            built = (
                base / "batch" / "cases" / p.parent.name / "project.json"
            ).is_file()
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


def ranked_inputs(brief, ranking):
    """Recompute intrinsic scores only. Peer matches belong to the earlier day."""
    rows = brief["topics"]
    need(
        isinstance(rows, list) and len(rows) == len(ranking) >= 10,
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
    scores.sort(key=lambda row: -row[1])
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


def rank(base, plan):
    import fieldbook

    brief = load(checked(plan, "brief.json"))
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
    need(
        {"official", "failure", "github", "industry"} <= kinds,
        "需官方、失败案例、开源实现和行业调研",
    )
    names = set()
    ranking = []
    records = list(history(base, plan.name))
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
            if difflib.SequenceMatcher(None, old.casefold(), name.casefold()).ratio()
            >= 0.82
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
    need(len(names) >= 10, "至少十个候选")
    ranking.sort(key=lambda x: -x["points"])
    viable = [
        r for r in ranking if not r["similar"] and not r["exclude"] and r["points"] > 0
    ]
    need(viable, "没有合适的独立选题，请补充调研")
    result = dict(
        selected=viable[0]["name"], ranking=ranking, brief=digest(plan / "brief.json")
    )
    if (plan / "decision.json").exists() and (
        base / "batch" / "cases" / plan.name
    ).exists():
        need(
            load(plan / "decision.json")["selected"] == result["selected"],
            "已建项目不能静默更换选题，请使用新 ID",
        )
    save(plan / "decision.json", result)
    spec_path = plan / "spec.json"
    if not spec_path.exists():
        save(
            spec_path,
            dict(
                topic=result["selected"],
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
                    dict(flow="", initial="", action="", expected="", failure="")
                    for _ in range(3)
                ],
            ),
        )
    return result["selected"]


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
    selected = next(
        (
            r["name"]
            for r in ranking
            if not r["similar"] and not r["exclude"] and r["points"] > 0
        ),
        None,
    )
    need(decision["selected"] == selected, "选题与排名记录不一致，请重新 rank")
    checked_date = date.fromisoformat(brief["reviewed_on"])
    need(
        0 <= (date.today() - checked_date).days <= 7,
        "最近调研超过一周，请更新并重新 rank",
    )
    return decision["selected"]


def validate_spec(base, plan):
    spec = load(checked(plan, "spec.json"))
    need(spec["topic"] == current(plan), "规格未对应已选题目")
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
    check_plan(scenes, spec["features"])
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
        ]
    )
    return cfg, root, scenes, files, fingerprint


def probe(base, plan, case):
    need(case.is_dir(), "请先 prepare")
    save(case / "probe.json", dict(stamp=None, status="pending"))
    cfg, root, scenes, files, stamp = inputs(base, plan, case)
    evidence = replay(root, cfg["entry"], scenes, case)
    need(inputs(base, plan, case)[-1] == stamp, "测试期间输入变化")
    evidence.update(stamp=stamp, files=files)
    save(case / "probe.json", evidence)
    return f"通过 {len(evidence['replay'])} 次场景回放，复核图片后在 review.json 填入 {digest(case / 'probe.json')}"


def check_probe(case, scenes, stamp, files=None):
    proof = load(checked(case, "probe.json"))
    need(
        proof.get("status") != "pending" and stamp and stamp == proof.get("stamp"),
        "回放未完成或输入已变化，请重新 probe",
    )
    if files is not None:
        need(proof.get("files") == files, "实测文件范围已变，请重新 probe")
    expected = {
        ("images/" if w == 1440 else f"screens/{w}-") + item["file"]
        for w, _, _ in SIZES
        for item in scenes
    }
    expected_runs = [
        dict(scene=item["file"], viewport=list(size), checks=len(item["checks"]))
        for size in SIZES
        for item in scenes
    ]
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


def review(case, cfg, scenes, stamp, files=None):
    proof = check_probe(case, scenes, stamp, files)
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
    return proof["proof"]


def run_counts(scenes):
    return [
        dict(scene=s["file"], viewport=list(size), checks=len(s["checks"]))
        for size in SIZES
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
    evidence = review(case, cfg, scenes, stamp, files)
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
        final = replay(copy, cfg["entry"], scenes)
    need(final["replay"] == run_counts(scenes), "解压后未完整回放全部场景")
    need(
        inputs(base, plan, case)[-1] == stamp and before == snapshot(case),
        "复测时输入变化",
    )
    review(case, cfg, scenes, stamp)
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
        check_probe(case, scenes, stamp, files)
        return "pending", "复核最新截图和手册（review.json）"
    evidence = review(case, cfg, scenes, stamp, files)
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
        need(row["unpacked"] == run_counts(scenes), "缺少完整的解压回放记录")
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


def main():
    parser = argparse.ArgumentParser(description="选题、验证与分项目交付")
    commands = parser.add_subparsers(dest="cmd", required=True)
    screen = commands.add_parser(
        "screen", help="在立项或写材料前预判登记路径，不建工作区"
    )
    screen.add_argument("--record", type=Path, help="仅含脱敏事实的 JSON")
    screen.add_argument(
        "--planned", action="store_true", help="预判从方向生成软件及材料的风险"
    )
    archive = commands.add_parser(
        "verify-history", help="只读核对已交副本与可信历史回执，永不执行软件"
    )
    archive.add_argument("archive", type=Path)
    archive.add_argument("--receipt", required=True, type=Path)
    bundle_actions = ("bundle", "verify-bundle")
    batch_actions = ("run", "status", "assess", *bundle_actions)
    for cmd in [
        "start",
        "rank",
        "prepare",
        "probe",
        "diagnose",
        *batch_actions,
        "materials",
    ]:
        sub = commands.add_parser(cmd)
        sub.add_argument("work", type=Path)
        if cmd in batch_actions:
            sub.add_argument("--only", nargs="+")
            if cmd not in bundle_actions:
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
    args = parser.parse_args()
    if args.cmd == "verify-history":
        import portfolio

        return portfolio.archive_only(args.archive, args.receipt)
    if args.cmd == "screen":
        import assessment

        return assessment.screen(args.record, args.planned)
    base = args.work.resolve()
    if args.cmd == "start":
        return start(base, args.id, args.direction)
    plans = folder(base, "plans")
    cases = folder(folder(base, "batch"), "cases")
    ids = ([args.id] if hasattr(args, "id") else args.only) or sorted(
        p.name for p in plans.iterdir() if p.is_dir()
    )
    need(ids and len(ids) == len(set(ids)), "项目为空或重复")
    if args.cmd == "assess":
        import assessment

        return assessment.run(base, ids, args)
    if args.cmd in bundle_actions:
        import portfolio

        return portfolio.run(base, ids, args)
    rows = []
    for key in ids:
        try:
            plan = folder(plans, slug(key))
            case = folder(cases, key)
            need(plan.is_dir(), "先运行 start")
            if args.cmd == "materials":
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
            if args.cmd == "rank":
                with batch.writer(plans), batch.writer(plan):
                    message = rank(base, plan)
            elif args.cmd == "prepare":
                with batch.writer(plans), batch.writer(plan):
                    prepare(base, plan, args.root)
                message = "填写 project.json 和 scenes.json"
            elif args.cmd == "probe":
                with batch.writer(plan):
                    message = probe(base, plan, case)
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
