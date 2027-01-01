"""Offline, project-local editorial and UX advice, independent from release authority."""

from datetime import date

import manual_review
import research_review
import ui_review
from batch import checked, digest, load, need, save, script_digest, link

FILE = "diagnostics.json"
GROUPS = ("选题", "界面", "手册")


def peers(plan):
    """R15 compares other specifications. Their edits must expire that advice."""
    seen = {}
    for other in sorted(plan.parent.iterdir()):
        if other == plan or link(other) or not other.is_dir():
            continue
        try:
            seen[other.name] = digest(checked(other, "spec.json"))
        except (ValueError, OSError):
            seen[other.name] = None
    return seen


def fingerprint(plan, case, stamp):
    evidence = {
        n: digest(checked(case, n))
        for n in ("project.json", "probe.json", "scenes.json")
    }
    if (plan / "research-notes.json").exists():
        evidence["notes"] = digest(checked(plan, "research-notes.json"))
    return dict(
        project=stamp,
        history=peers(plan),
        evidence=evidence,
        tools={
            k: script_digest(k + ".py")
            for k in (
                "diagnostics",
                "research_review",
                "ui_review",
                "manual_review",
                "scope_review",
                "visual_plan",
            )
        },
        reviewed_on=date.today().isoformat(),
    )


def run(base, plan, case, get_inputs):
    path = plan / FILE
    save(path, dict(complete=False))
    cfg, root, _, _, stamp = get_inputs(base, plan, case)
    need(
        load(checked(case, "probe.json")).get("stamp") == stamp,
        "请在正式回放成功后做辅助复核",
    )
    before = fingerprint(plan, case, stamp)
    research = research_review.review(base, plan.name)
    manual = manual_review.review_case(case)
    ui = ui_review.examine(root, cfg["entry"], case / "scenes.json")
    need(ui["complete"], "界面检查未完成，" + "、".join(ui["errors"]))
    after = fingerprint(plan, case, get_inputs(base, plan, case)[-1])
    need(before == after, "检查期间资料或程序已变化，请重跑")
    notes = {k: [] for k in GROUPS}
    for item in research["findings"]:
        notes["选题"].append(f"{item['code']}　{item['where']}　{item['advice']}")
    if research["skipped_history"]:
        notes["选题"].append("部分历史规格不可读，需另行对比")
    for k, n in research["index"].items():
        if n["missing"] or n["obsolete"]:
            notes["选题"].append(k + " 研究索引不全或过时")
    for item in ui["findings"]:
        notes["界面"].append(
            f"{item['id']}　{item['title']}　{item['location']}　{item['fix']}"
        )
    for item in manual["findings"]:
        notes["手册"].append(f"{item['code']}　{item['location']}　{item['advice']}")
    if manual["unmatched"]:
        notes["手册"].append("有章节未能对照场景检查")
    save(
        path,
        dict(
            complete=True,
            stamp=before,
            notes=notes,
            states=ui["inspected"],
            chapters=manual["matched"],
        ),
    )
    for group, lines in notes.items():
        for line in lines:
            print(plan.name, group, line)
    return "辅助复核已运行，" + "、".join(
        f"{k} {len(v)} 条建议" for k, v in notes.items()
    )


def read_current(plan, case, stamp, *, frozen=False):
    """Fresh when displayed. Signed-off local findings survive later peer additions."""
    try:
        row = load(checked(plan, FILE))
        expected = fingerprint(plan, case, stamp)
        if frozen:
            # The caller first checks the exact digest of the original diagnostic report.
            # Recheck local software and evidence, not the calendar or unrelated peers.
            for key in ("history", "reviewed_on"):
                expected[key] = row["stamp"][key]
        if row.get("complete") is True and row["stamp"] == expected:
            groups = {k: row["notes"][k] for k in GROUPS}
            if all(
                isinstance(v, list) and all(isinstance(x, str) for x in v)
                for v in groups.values()
            ):
                return groups
    except (KeyError, ValueError, OSError, TypeError, AttributeError):
        pass
    return None
