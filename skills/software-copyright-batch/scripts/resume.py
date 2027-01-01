"""Read-only recovery for mixed batches. Never run projects, lock, or repair receipts."""

from pathlib import Path
import json

import assessment
import delivery
import diagnostics
import flow
import platform_review
import route
import scout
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
    intent = receipt.with_suffix(".pending.json")
    if intent.exists() or intent.is_symlink():
        job = assessment.optional(folder, intent.name)
        record = job.get("state") if isinstance(job, dict) else None
        need(
            isinstance(record, dict)
            and record.get("ids") == [row["id"]]
            and type(record.get("design")) is bool
            and not (platform and record["design"]),
            "独立包发布中断，待发布记录与本项目不符，请核实",
        )
        row["design"] = record["design"]
        option = " --design" if record["design"] else "（不带 --design）"
        return pending(
            row, "deliver", "上次发布中断，勿转交旧包。按原选项恢复 deliver" + option
        )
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
                "请从本次独立包解压实测，核对实际结果后再 handoff 或 verify-delivery",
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
        detail="工作区独立包已核对。转交前核实授权与声明，用 handoff 放到指定目录",
    )
    return row


def inspect(base, plans, cases, key, standalone, *, local_only=False):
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
                if brief.get("edition") == 4:
                    trial_count = len(brief.get("trials") or {})
                    if brief.get("policy") == scout.POLICY:
                        row["stage"] = "shortlist"
                        check = scout.report(brief)
                        if not check["counts"]["eligible"]:
                            return pending(
                                row,
                                "shortlist",
                                check["action"] + " 用 scout 查看各条原因。",
                            )
                    elif trial_count < (1 if brief.get("fixed") else 3):
                        return pending(
                            row,
                            "shortlist",
                            "核对来源与候选。shortlist --explain 只补 pending 列出的同题对照",
                        )
                    if brief.get("method") == "4.1":
                        # Three notes might be three failures or even include
                        # excluded alternatives. Reuse the real shortlist logic.
                        row["stage"] = "shortlist"
                        report = flow.rank(
                            base,
                            plan,
                            preview=True,
                            explain=True,
                            local_preview=local_only,
                        )
                        boundary = "只查本项，立项前另核同批。" if local_only else ""
                        if report["pending"]:
                            names = "、".join(report["pending"])
                            return pending(
                                row, "shortlist", boundary + "待补同题对照　" + names
                            )
                        if report["next"] == "revise":
                            return pending(
                                row,
                                "shortlist",
                                boundary
                                + report.get(
                                    "action", "指定方向未达标，保留原目标，改进题内解法"
                                ),
                            )
                        if report["next"] == "research":
                            return pending(
                                row,
                                "shortlist",
                                boundary
                                + report.get(
                                    "action", "暂无独立且达标的候选，重新调研"
                                ),
                            )
                        return pending(
                            row, "rank", boundary + "已有可行对照，核实后运行 rank"
                        )
                return pending(row, "rank", "核实调研、候选和取舍，完成选题")
            selected = flow.current(plan)
            row["stage"] = "design"
            spec = load(checked(plan, "spec.json"))
            if spec.get("method") == "4.1" and not spec.get("visual", {}).get("choice"):
                note = "定题后先用反例核实判断，再用同一份脱敏样片比较三种结构。"
                if spec.get("demand_review") in scout.REVIEWS:
                    import journey

                    trial = load(checked(plan, "brief.json"))["trials"][selected]
                    note = journey.rehearsal(trial) + "用同一原件试出交接结果，按风险选两种操作。"
                return pending(row, "visual", note + "先用 visual --layout --blind 盲比再选方案。")
            if not spec.get("name") or not spec.get("features"):
                return pending(row, "design", "补齐规格和布局，核对按流程定义的功能")
            if local_only:
                flow.local_spec(plan)
            else:
                flow.validate_spec(base, plan)
            if spec.get("product_only") is True:
                return pending(
                    row,
                    "product",
                    "只做软件。按委托实测并交接软件即止，不建立登记档案。此处不推断成品已通过。",
                )
        if not (case / "project.json").is_file():
            prefix = "仅查本项，先核同批差异。" if local_only else ""
            return pending(row, "prepare", prefix + "开发与实测主流程后建立程序清单")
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
                if (
                    profile
                    and diagnostics.read_current(plan, case, stamp, preview=local_only)
                    is None
                ):
                    return pending(row, "diagnose", "对照实图，核实运行授权后诊断")
                return pending(
                    row,
                    "checklist" if profile else "review.json",
                    "仅查本项，正式 checklist 仍须核对同批。复核实图、功能与手册"
                    if profile and local_only
                    else "复核实图、功能与手册",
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
    with diagnostics.selected_projects(args.only):
        rows = [
            inspect(
                base, plans, cases, key, args.standalone, local_only=bool(args.only)
            )
            for key in ids
        ]
    for row in rows:
        row.update(route.advice(row, args.standalone))
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        labels = {"pending": "待续", "blocked": "受阻", "ready": "已核包"}
        for r in rows:
            print(
                r["id"], labels[r["status"]], r["stage"], r["detail"], "·", r["guide"]
            )
            print("  下一步", r["action"])
            if r["command"]:
                print("   ", r["command"])
            print("  完成信号", r["done_when"])
            if r["upstream"] != "not_started":
                print("  原版材料分支", r["upstream"])
    return int(
        any(
            r["status"] == "blocked" or (args.require_ready and r["status"] != "ready")
            for r in rows
        )
    )
