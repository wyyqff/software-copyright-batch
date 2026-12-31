"""Separate engineering readiness, document coverage and registration constraints.

This report only reads evidence. It never runs the product, contacts an online
account, opens Word, acquires a write lock or asks for an upstream confirmation.
"""

from datetime import date
from pathlib import Path
import json
import sys

import batch
from batch import checked, digest, load, need, slug, link
import diagnostics
import fieldbook
import registration
import scope_review


def screen(record, planned=False):
    data = load(record) if record else {}
    need(isinstance(data, dict), "分流记录应为对象")
    if planned:
        data = dict(data, planned=True)
    output = registration.evaluate(data)
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


def optional(root, name):
    path = root / name
    if not path.exists() and not path.is_symlink():
        return None
    return load(checked(root, name))


def research(path, minimum):
    need(type(minimum) is int and minimum >= 0, "最低研读量应为非负整数")
    if path is None:
        need(not minimum, "指定最低篇数时需要提供本批研读记录 --readings")
        return None
    path = Path(path)
    need(path.is_file() and not link(path), "原文研读记录不存在或是链接")
    return fieldbook.review(load(path), minimum)


def guidance(plan, case, detail):
    """Names of current CLI operations, not a shell command to run automatically."""
    for word in (
        "probe",
        "rank",
        "spec.json",
        "scenes.json",
        "project.json",
        "prepare",
        "review.json",
        "diagnose",
        "assurance.json",
        "design.json",
    ):
        if word in detail:
            return word
    if not (plan / "decision.json").is_file():
        return "rank"
    if not (case / "project.json").is_file():
        return "prepare"
    if not (case / "probe.json").is_file():
        return "probe"
    if not (case / "review.json").is_file():
        return "review.json"
    if "签章" in detail or "授权" in detail:
        return "人工核对"
    return (
        "核实异常"
        if any(x in detail for x in ("成品", "ZIP", "损坏", "锁", "记录不符"))
        else "run"
    )


def readable(exc):
    if isinstance(exc, json.JSONDecodeError):
        return f"请检查 JSON 第 {exc.lineno} 行第 {exc.colno} 列"
    if isinstance(exc, KeyError):
        return f"必要字段缺失 {exc}"
    return str(exc)[:350] or type(exc).__name__


def key_material(plan, case):
    """Only hash business inputs, not the state of separate human approval."""
    stamps = {}
    for root, names in [
        (
            plan,
            (
                "brief.json",
                "decision.json",
                "spec.json",
                "release-native.json",
                "diagnostics.json",
                "research-notes.json",
                "registration.json",
            ),
        ),
        (
            case,
            (
                "business.json",
                "assurance.json",
                "design.json",
                "project.json",
                "review.json",
                "probe.json",
                "scenes.json",
            ),
        ),
    ]:
        for name in names:
            if (root / name).exists() or (root / name).is_symlink():
                stamps[name] = digest(checked(root, name))
    config = optional(case, "project.json")
    if config:
        root = Path(config["root"]).resolve(strict=True)
        stamps["app"] = {
            n: digest(checked(root, n))
            for n in [config["entry"], *config["source"], *config["runtime"]]
        }
    state = optional(case, "bridge-state.json")
    if state is not None:
        stamps["collection"] = {
            k: state.get(k) for k in ("analysis", "source", "evidence", "evidence_md")
        }
    return stamps


def advice(plan, case):
    facts = optional(case, "assurance.json") or {}
    record = optional(plan, "registration.json")
    if (plan / "registration.json").exists():
        need(isinstance(record, dict), "registration.json 必须是脱敏对象")
    need(isinstance(facts, dict), "请核对 assurance.json 对象")
    return registration.evaluate(
        record, origin=facts.get("origin"), edition=facts.get("edition")
    )


def enhanced(plan, case, cfg, stamp):
    for name in ("assurance.json", "design.json"):
        need((case / name).is_file(), "请按合订指南准备 " + name)
    need(
        diagnostics.read_current(plan, case, stamp) is not None,
        "诊断未完成或依据已变化，请重新 diagnose",
    )
    row = scope_review.evaluate(case, plan, cfg, stamp)
    row.update(
        registration=advice(plan, case),
        receipt=load(checked(plan, "release-native.json")),
        proof=load(checked(case, "probe.json")),
        spec=load(checked(plan, "spec.json")),
    )
    return row


def inspect(base, key, mode):
    import flow

    plan = flow.folder(flow.folder(base, "plans"), slug(key))
    case = flow.folder(flow.folder(flow.folder(base, "batch"), "cases"), key)
    need(plan.is_dir(), "缺少工作计划，核对工作区和 ID。独立 batch 不应以 flow 续跑")
    row = dict(
        id=key,
        technical="pending",
        supplement="pending",
        stage="rank",
        detail="",
        upstream="not_started",
        registration=registration.evaluate(),
    )
    try:
        up = optional(plan, "materials-status.json")
        if up is not None:
            row["upstream"] = up.get("status", "unknown")
        row["registration"] = advice(plan, case)
    except Exception as exc:
        row["fact_error"] = readable(exc)
        # A malformed side record must not erase a known generation conflict.
        try:
            facts = optional(case, "assurance.json") or {}
            row["registration"] = registration.evaluate(
                origin=facts.get("origin"), edition=facts.get("edition")
            )
        except (ValueError, TypeError, AttributeError, OSError):
            pass
    try:
        status, detail = flow.inspect_project(base, plan, case, mode)
        row.update(technical=status, detail=detail, stage=guidance(plan, case, detail))
        if status != "verified":
            return row, None
        stamp = load(checked(plan, "release-" + mode + ".json"))["stamp"]
        cfg = load(checked(case, "project.json"))
        scenes = load(checked(case, "scenes.json"))
        proof = load(checked(case, "probe.json"))
        diag = diagnostics.read_current(plan, case, stamp)
        row.update(
            title=cfg["name"] + " " + cfg["version"],
            evidence=dict(
                files=len(proof["files"]),
                flows=len(set(s["flow"] for s in scenes)),
                scenes=len(scenes),
                checks=sum(r["checks"] for r in proof["replay"]),
                runs=len(proof["replay"]),
                features=len(set(x for s in scenes for x in s["features"])),
                findings=None if diag is None else sum(map(len, diag.values())),
            ),
        )
    except Exception as exc:
        detail = readable(exc)
        row.update(
            technical="blocked", detail=detail, stage=guidance(plan, case, detail)
        )
        return row, None
    if mode != "native":
        row.update(
            supplement="pending", detail="该模式未实测分页，合订前需核页", stage="run"
        )
        return row, None
    try:
        need("fact_error" not in row, "先核实登记事实记录 " + row.get("fact_error", ""))
        item = enhanced(plan, case, cfg, stamp)
        row["evidence"].update(
            arithmetic=item["summary"]["arithmetic"],
            recovery=len(item["summary"]["transitions"]),
            design_sections=len(item["refs"]),
            actions=sum(row["actions"] for row in item["summary"]["matrix"].values()),
            negative_examples=sum(c["kind"] == "异常" for c in item["facts"]["cases"]),
            quantitative=sum(bool(c.get("math")) for c in item["facts"]["cases"]),
            qualitative=sum(c["kind"] == "规则" for c in item["facts"]["cases"]),
        )
        row.update(
            supplement="checked",
            stage="bundle",
            detail="技术资料齐备，可制作内部合订包",
        )
        return row, item
    except Exception as exc:
        reason = readable(exc)
        row.update(
            detail=reason,
            supplement="blocked",
            stage=next(
                (
                    x
                    for x in ("diagnose", "design.json", "assurance.json")
                    if x in reason
                ),
                "核对合订依据",
            ),
        )
        return row, None


def collect(base, keys, mode="native", readings=None, minimum=0):
    need(keys and len(keys) == len(set(keys)), "请选择不重复的项目 ID")
    rows = []
    items = []
    issues = []
    data = None
    try:
        data = research(readings, minimum)
    except Exception as exc:
        issues.append("研读记录待核对。" + readable(exc))
    for key in keys:
        try:
            row, item = inspect(base, key, mode)
        except Exception as exc:
            row = dict(
                id=key,
                technical="blocked",
                supplement="pending",
                stage="核实范围",
                detail=readable(exc),
                registration=registration.evaluate(),
                upstream="unknown",
            )
            item = None
        rows.append(row)
        if item is not None:
            items.append(item)
    try:
        scope_review.distinct([item["identity"] for item in items])
    except Exception as exc:
        issues.append(readable(exc))
    summary = dict(
        total=len(rows),
        verified=sum(row["technical"] == "verified" for row in rows),
        enhanced=len(items),
        conflicts=sum(row["registration"]["status"] == "conflict" for row in rows),
        unknown=sum(row["registration"]["status"] == "unknown" for row in rows),
        manual_review=sum(row["registration"]["status"] == "review" for row in rows),
        entries=len(data["entries"]) if data else 0,
        can_bundle=not issues and len(items) == len(rows),
        never_submit=True,
    )
    report = dict(
        on=date.today().isoformat(),
        mode=mode,
        summary=summary,
        issues=issues,
        projects=rows,
    )
    return report, items, data


def show(report):
    stats = report["summary"]
    print(
        f"软件解压复测 {stats['verified']}/{stats['total']}　合订依据 {stats['enhanced']}/{stats['total']}　登记前冲突 {stats['conflicts']}　原文记录 {stats['entries']}"
    )
    for item in report["projects"]:
        reg = item["registration"]
        print(
            item["id"],
            "软件",
            item["technical"],
            "合订",
            item["supplement"],
            "原版",
            item["upstream"],
            "下一步",
            item["stage"],
            item["detail"],
        )
        print("  登记", reg["status"], reg["route"], reg["next"])
        if "fact_error" in item:
            print("  登记记录无法核实", item["fact_error"])
    for err in report["issues"]:
        print(err, file=sys.stderr)
    print("仅核对本地材料。技术验收、原版人工确认及真实登记互相独立，未签章或提交。")


def counts(report):
    """Allow-list only fixed categories and aggregate counts; never relay project strings."""

    def group(key, allowed):
        out = {a: 0 for a in allowed}
        for row in report["projects"]:
            actual = (
                row["registration"]["status"] if key == "registration" else row.get(key)
            )
            label = actual if isinstance(actual, str) and actual in allowed else "other"
            out[label] = out.get(label, 0) + 1
        return out

    totals = {
        key: 0
        for key in (
            "files",
            "flows",
            "checks",
            "runs",
            "scenes",
            "features",
            "findings",
            "arithmetic",
            "recovery",
            "design_sections",
            "actions",
            "negative_examples",
            "quantitative",
            "qualitative",
        )
    }
    for row in report["projects"]:
        for key in totals:
            measure = row.get("evidence", {}).get(key)
            if type(measure) is int:
                totals[key] += measure
    return dict(
        mode=report["mode"],
        summary=report["summary"],
        technical=group("technical", ("pending", "blocked", "verified")),
        supplement=group("supplement", ("pending", "blocked", "checked")),
        registration=group("registration", ("conflict", "unknown", "review")),
        upstream=group(
            "upstream",
            ("not_started", "collected", "waiting", "generated", "blocked", "unknown"),
        ),
        next_step=group(
            "stage",
            (
                "rank",
                "spec.json",
                "prepare",
                "project.json",
                "scenes.json",
                "probe",
                "review.json",
                "diagnose",
                "run",
                "design.json",
                "assurance.json",
                "bundle",
                "人工核对",
                "核实异常",
                "核实范围",
                "核对合订依据",
            ),
        ),
        totals=totals,
        unavailable_diagnostics=sum(
            row.get("evidence", {}).get("findings") is None
            for row in report["projects"]
        ),
        batch_issues=len(report["issues"]),
        fact_errors=sum("fact_error" in row for row in report["projects"]),
    )


def run(base, keys, args):
    summary_only = getattr(args, "counts_only", False)
    if summary_only:
        from contextlib import redirect_stdout, redirect_stderr
        from io import StringIO

        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            report, _, _ = collect(base, keys, args.mode, args.readings, args.minimum)
        result = counts(report)
    else:
        report, _, _ = collect(base, keys, args.mode, args.readings, args.minimum)
        result = report
    if args.report:
        import hashlib

        subset = hashlib.sha256(json.dumps(keys).encode()).hexdigest()[:12]
        prefix = "复盘统计" if summary_only else "批次评估"
        batch.save(base / f"{prefix}-{args.mode}-{subset}.json", result)
    if summary_only or args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        show(report)
    return int(
        bool(report["issues"])
        or any(
            row["technical"] == "blocked"
            or row["supplement"] == "blocked"
            or row.get("fact_error")
            for row in report["projects"]
        )
        or (args.require_ready and not report["summary"]["can_bundle"])
    )
