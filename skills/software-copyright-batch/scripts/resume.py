"""Read-only recovery for mixed batches. Never run projects, lock, or repair receipts."""

from pathlib import Path
import json

import assessment
import delivery
import diagnostics
import flow
import platform_review
from batch import checked, clean, load, need, slug


def pending(row, stage, detail):
    row.update(stage=stage, detail=detail)
    return row


def publication(base, plan, case, row):
    """Never infer that a recipient copy is ready from a successful internal build."""
    platform = row["route"] == "platform"
    folder = case if platform else plan
    receipt = folder / "delivery.json"
    row["stage"] = "deliver"
    if receipt.with_suffix(".pending.json").exists():
        return pending(row, "deliver", "交付回执未收尾，先核对现存副本，再按原选项恢复")
    record = assessment.optional(folder, receipt.name)
    if not record:
        return pending(row, "deliver", "内部包已核对，请制作独立交付包")
    design = record.get("design")
    need(type(design) is bool and not (design and platform), "请检查独立包的设计稿选项")
    row["design"] = design
    need(
        record.get("status") == "verified" and record.get("ids") == [row["id"]],
        "独立包回执未完成或项目不符",
    )
    output = flow.folder(flow.folder(base, "outputs"), "独立交付")
    dest = output / clean(record["file"])

    def token():
        return delivery.input_token(plan, case, platform=platform, design=design)

    need(token() == record["stamp"], "交付依据有变化，复查后再 deliver，保留旧包")
    row["stage"] = "verify-delivery"
    source = (
        delivery.platform_row(base, plan, case)
        if platform
        else delivery.load_row(base, plan, case, design)
    )
    need(dest.name == delivery.layout(source)[:-1] + ".zip", "独立包文件名不符")
    delivery.verify(dest, record, source, design)
    if source.get("copy_spec"):
        row["stage"] = "platform-copy"
        if not (case / "unpacked.json").is_file():
            return pending(
                row,
                "platform-copy",
                "请从本次独立包解压实测，核对实际结果后再 verify-delivery",
            )
        need(
            platform_review.check_unpacked(case, source["copy_spec"], record),
            "缺少本版解压复测记录",
        )
    need(
        token() == record["stamp"] and load(checked(folder, receipt.name)) == record,
        "核对期间交付资料已变化，请稍后再查",
    )
    row.update(
        status="ready",
        stage="ready",
        detail="独立包及核对依据相符，转交前核实授权与声明",
    )
    return row


def inspect(base, plans, cases, key, standalone):
    row = dict(
        id=key,
        route="plan",
        status="pending",
        stage="start",
        detail="",
        upstream="not_started",
    )
    try:
        plan = flow.folder(plans, slug(key))
        case = flow.folder(cases, key)
        need(plan.is_dir() or case.is_dir(), "工作区未找到此项目，请核对目录与 ID")
        up = assessment.optional(plan, "materials-status.json") or {}
        row["upstream"] = up.get("status", "not_started")
        if plan.is_dir() and (
            not case.is_dir()
            or any(
                (plan / n).exists()
                for n in ("edition.json", "brief.json", "decision.json")
            )
        ):
            row["stage"] = "rank"
            if not (plan / "decision.json").is_file():
                brief = load(checked(plan, "brief.json"))
                if brief.get("edition") == 4 and not brief.get("trials"):
                    return pending(
                        row, "shortlist", "先补齐来源与候选，再按同题任务试走入围项"
                    )
                return pending(row, "rank", "核实调研、候选和取舍，完成选题")
            flow.current(plan)
            row["stage"] = "design"
            spec = load(checked(plan, "spec.json"))
            if not spec.get("name") or not spec.get("features"):
                return pending(row, "design", "补齐规格和布局，核对按流程定义的功能")
            flow.validate_spec(base, plan)
        if not (case / "project.json").is_file():
            return pending(row, "prepare", "开发与实测主流程后建立程序清单")
        row["stage"] = "project.json"
        entry = load(checked(case, "project.json")).get("entry")
        if not entry:
            return pending(row, "project.json", "补齐真实入口、程序清单与运行说明")
        if Path(entry).suffix.casefold() in {".html", ".htm"}:
            row["route"] = "web"
            need(
                not standalone and plan.is_dir(),
                "独立网页项目请按已有项目路线核实，勿补造选题记录",
            )
            row["stage"] = "scenes.json"
            if not (case / "scenes.json").is_file():
                return pending(row, "scenes.json", "编写实测场景与结果断言")
            cfg, _, scenes, files, stamp = flow.inputs(base, plan, case)
            row["stage"] = "probe"
            if not (case / "probe.json").is_file():
                return pending(row, "probe", "先核实运行授权，再实测可信离线网页")
            profile = flow.profile_args(plan)
            flow.check_probe(case, scenes, stamp, files, **profile)
            if not (case / "review.json").is_file():
                if profile and diagnostics.read_current(plan, case, stamp) is None:
                    return pending(row, "diagnose", "对照实图，核实运行授权后诊断")
                return pending(
                    row,
                    "checklist" if profile else "review.json",
                    "复核实图、功能与手册",
                )
            row["stage"] = "review.json"
            flow.review(case, cfg, scenes, stamp, files, plan=plan)
            row["stage"] = "run"
            state, detail = flow.inspect_project(base, plan, case, "native")
            if state != "verified":
                row["status"] = state
                return pending(row, "run", detail)
        else:
            row["route"] = "platform"
            row["stage"] = "platform.json"
            if not (case / "platform.json").is_file():
                return pending(
                    row, "platform.json", "按真实平台实测，核对截图与运行记录"
                )
            spec, _ = flow.platform_spec(base, plan)
            platform_review.review(case, spec)
            row["stage"] = "build"
            if not (case / "native.json").is_file():
                return pending(
                    row, "build", "按实际项目使用 batch.py build 核页，解压后另测运行"
                )
            delivery.platform_row(base, plan, case)
        return publication(base, plan, case, row)
    except Exception as exc:
        message = assessment.readable(exc)
        if row["stage"] == "review.json" and (
            "诊断" in message or "diagnose" in message
        ):
            row["stage"] = "diagnose"
        row.update(status="blocked", detail=message)
        return row


def run(base, args):
    plans = flow.folder(base, "plans")
    cases = flow.case_pool(base, args.standalone)
    pools = (cases,) if args.standalone else (plans, cases)
    ids = args.only or sorted(
        {
            p.name
            for pool in pools
            if pool.is_dir()
            for p in pool.iterdir()
            if p.is_dir()
        }
    )
    if not ids or len(ids) != len(set(ids)):
        print("[]" if args.json else "未发现项目或 ID 重复，请核对工作区和选择范围")
        return 1
    rows = [inspect(base, plans, cases, key, args.standalone) for key in ids]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        labels = {"pending": "待续", "blocked": "受阻", "ready": "已核包"}
        for r in rows:
            print(r["id"], labels[r["status"]], r["stage"], r["detail"])
            if r["upstream"] != "not_started":
                print("  原版材料分支", r["upstream"])
    return int(
        any(
            r["status"] == "blocked" or (args.require_ready and r["status"] != "ready")
            for r in rows
        )
    )
