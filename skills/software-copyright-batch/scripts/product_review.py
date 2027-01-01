"""Bind the product review to the declared scope. No source text in generated notes."""

import json

import batch
from batch import checked, digest, load, need, slug
import diagnostics
import discovery
import reuse_review
import visual_plan


def comparisons(case, ids):
    need(
        isinstance(ids, list)
        and all(isinstance(k, str) for k in ids)
        and len(ids) == len(set(ids))
        and case.name not in ids
        and "self" not in ids,
        "只对照获准的其他项目，标识不能重复或为 self",
    )
    diagnostics.require_selected(ids)
    others = {k: case.parent / slug(k) for k in ids}
    for peer in others.values():
        need(peer.is_dir() and not batch.link(peer), "缺少相应对照项目或目录无效")
    return reuse_review.analyze(case, others)


def prepare_reuse(case, peers):
    report = comparisons(case, peers)
    return {
        "peers": peers,
        "stamp": report["stamp"],
        "decisions": {item["id"]: "" for item in report["findings"]},
        "supplement": "" if report["complete"] else None,
    }, report


def make(case, spec, scenes, peers):
    reuse, report = prepare_reuse(case, peers)
    return dict(
        visual=visual_plan.review_template(spec["visual"], scenes),
        advantage=discovery.result_template(),
        reuse=reuse,
    ), report


def resolve(case, record):
    need(isinstance(record, dict), "缺少重复复核范围")
    current = comparisons(case, record.get("peers"))
    need(
        current["bound"],
        "重复复核存在无法核对内容的未核输入，请修复缺失的路径或按授权范围分批检查",
    )
    need(record.get("stamp") == current["stamp"], "重复复核输入已变，请重新 checklist")
    decisions = record.get("decisions")
    need(
        isinstance(decisions, dict)
        and set(decisions) == {r["id"] for r in current["findings"]}
        and all(
            discovery.useful(note) and note.strip() not in ("通过", "无问题", "已处理")
            for note in decisions.values()
        ),
        "逐项复核重复候选，说明处理、保留依据或许可范围",
    )
    if not current["complete"]:
        need(
            discovery.useful(record.get("supplement")),
            "存在未核范围，请补查遗漏并说明实际方法和限制",
        )


def check(plan, case, audit, scenes):
    spec = load(checked(plan, "spec.json"))
    visual_plan.check(spec["visual"], audit, scenes)
    # flow.review has bound every real audit to a current probe. Structural
    # planning checks may run before the browser has captured any evidence.
    if "probe" in audit:
        visual_plan.check_captures(case, audit["visual"])
    discovery.verify_result(load(checked(plan, "brief.json")), spec, audit, scenes)
    resolve(case, audit.get("reuse"))


def actions(plan, case, stamp):
    notes = diagnostics.read_current(plan, case, stamp)
    need(notes is not None, "请先用 diagnose --trusted 复核当前软件与材料")
    rows = []
    for group, items in notes.items():
        for finding in dict.fromkeys(items):
            item = dict(group=group, finding=finding, resolution="")
            if group == "选题" and finding.startswith("R08"):
                item["reuse"] = ""
            rows.append(item)
    return dict(diagnostics=digest(checked(plan, diagnostics.FILE)), resolutions=rows)


def check_actions(plan, case, stamp, audit):
    import scope_review

    need(
        audit.get("diagnostics") == digest(checked(plan, diagnostics.FILE)),
        "诊断结果已更新，请复核处置记录",
    )
    notes = diagnostics.read_current(plan, case, stamp, frozen=True)
    scope_review.disposition(notes, audit.get("resolutions"))
    need(
        all(discovery.useful(r["resolution"]) for r in audit["resolutions"]),
        "请说明每条建议如何处理、复验或判定不适用",
    )


def checklist(plan, case, spec, scenes, peers, init, stamp):
    """Do not synthesize opinions, user confirmation or any acceptance score."""
    entries, report = make(case, spec, scenes, peers)
    kit = dict(
        probe=digest(checked(case, "probe.json")),
        material=digest(checked(case, "project.json")),
        vision=[],
        issues=[],
        first_pass="",
        second_pass="",
        regression="",
        manual_review="",
        privacy="",
        policy_limit="",
        **actions(plan, case, stamp),
        **entries,
    )
    return preview(case, "review", kit, report, init)


def platform_checklist(case, spec_file, peers, init):
    import platform_review

    record = platform_review.template(case, spec_file, include_reuse=False)
    record["reuse"], report = prepare_reuse(case, peers)
    return preview(case, "platform", record, report, init)


def preview(case, name, kit, report, init):
    if init:
        target = case / (name + ".json")
        need(
            not target.is_symlink() and not target.exists(),
            f"已有 {name}.json，去掉 --init 仅输出差异参考",
        )
        with target.open("x", encoding="utf8") as out:
            json.dump(kit, out, ensure_ascii=False, indent=2)
            out.write("\n")
    return {
        name: kit,
        "findings": report["findings"],
        "skipped": report["skipped"],
        "complete": report["complete"],
        "bound": report["bound"],
        "counts": report["counts"],
    }
