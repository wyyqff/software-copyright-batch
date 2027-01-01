"""Render a read-only local review snapshot. Never includes account or answer data."""

import os
from datetime import datetime
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote

import diagnostics
from batch import checked, link, load, need, save, slug
from studio_ui import asset, document, icon, topbar

LABELS = {"verified": "已复测", "pending": "待完成", "blocked": "需修复"}
UPSTREAM = {
    "collected": "已采集依据",
    "waiting": "待真实确认",
    "generated": "已生成待复核",
    "blocked": "原版受阻",
}
MODES = {"native": "已核页", "word": "待核页", "draft": "底稿"}

PRIORITY = ("blocked", "pending", "verified")
SYMBOLS = {
    "all": "layers",
    "verified": "circle-check",
    "pending": "circle-dashed",
    "blocked": "circle-alert",
}


def evidence(plan, case, scenes, chapters):
    """A verified chapter may support several tasks. Never display raw field values."""
    spec = load(checked(plan, "spec.json"))
    if spec.get("edition") != 4:
        return {}
    trial = load(checked(plan, "brief.json"))["trials"][spec["topic"]]
    measured = load(checked(case, "review.json"))["advantage"]
    folder = f"batch/cases/{plan.name}/"
    from capabilities import witnesses

    from discovery import switching_estimate
    from journey import outside

    estimate = switching_estimate(trial, measured["observed"])
    proof = witnesses(spec, scenes)
    need(len(chapters) == len(scenes), "功能与章节索引不一致")
    matched = {}
    for name, i in proof.items():
        ch = chapters[i]
        matched[name] = dict(
            name=name,
            flow=scenes[i]["flow"],
            chapter=i + 1,
            source=ch["evidence"],
            image=folder + "images/" + ch["image"],
            compact=folder + "screens/1024-" + ch["image"],
        )
    return dict(
        coverage=[matched[key] for key in spec["features"]],
        comparison=dict(
            metric=trial["metric"],
            before=trial["before"],
            gain=trial["gain"],
            observed=measured["observed"] + outside(trial),
            **({"internal": measured["observed"], "external": outside(trial)} if outside(trial) else {}),
            image=folder + "images/" + measured["scene"],
            **({"switching": estimate} if estimate else {}),
        ),
    )


def disclosure(row, title, symbol, body, *, count=None, opened=False):
    """Keep the project controls together, opening one evidence panel at a time."""
    amount = f"<small>{count}</small>" if count is not None else ""
    return (
        f'<details name="proof-{escape(row["id"])}"{" open" if opened else ""}>'
        f"<summary>{icon(symbol, 16)}{title}{amount}{icon('chevron-down', 14)}</summary>"
        f'<div class="proof-panel">{body}</div></details>'
    )


def trace_view(row):
    if "coverage" not in row:
        return ""
    entries = []
    for entry in row["coverage"]:
        entries.append(
            f"<li><span>{escape(entry['name'])}<small>{escape(entry['flow'])}</small></span>"
            f'<span class="links"><a href="{quote(entry["image"])}">图文 {entry["chapter"]:02}</a>'
            f'<a href="{quote(entry["compact"])}">窄窗</a></span>'
            f"<code>{escape(entry['source'])}</code></li>"
        )
    return disclosure(
        row,
        "逐项验收依据",
        "list-checks",
        '<ul class="trace">' + "".join(entries) + "</ul>",
        count=len(entries),
    )


def comparison(row):
    if "coverage" not in row:
        return ""
    item = row["comparison"]
    label = {"steps": "步骤", "errors": "错误次数", "blocked": "受阻标记"}[
        item["metric"]
    ]
    before, observed = item["before"], item["observed"]
    # The same linear scale starts at zero, including a measured zero for errors.
    limit = max(1, before, observed)
    bars = "".join(
        f'<dt>{name}</dt><dd><span aria-hidden="true" style="width:{value / limit:.3%}"></span>'
        f"<b>{value}</b></dd>"
        for name, value in (("基线", before), ("全程" if item.get("external") else "实测", observed))
    )
    threshold = ""
    if estimate := item.get("switching"):
        first, limit = estimate["first_saving_use"], estimate["max_after_setup"]
        last = estimate.get("last_saving_use")
        if estimate.get("saving_window_incomplete"):
            threshold = "部分备选办法的准备量待核，节省区间未定。"
        elif first and last:
            threshold = f"在第 {first} 至 {last} 笔之间才有净节省。"
        elif observed < before and first:
            threshold = f"照此估算，第 {first} 笔起净省步骤。"
        if estimate.get("unresolved"):
            threshold += "以下按已核实路径估算。"
        if limit is not None:
            threshold += (
                f"本批 {estimate['uses']} 笔，首次准备最多 {limit} 步才有节省。"
            )
        else:
            threshold += "本批即使免去首次准备，也省不下步骤。"
        if item.get("external"):
            threshold = (
                f"每笔含软件内实测 {item['internal']} 步和软件外预计 {item['external']} 步。"
                + threshold
            )
        threshold = f'<p class="break-even">{threshold}</p>'
    return (
        f'<div class="comparison"><span>{icon("arrow-left-right", 16)}同题对照</span>'
        f"<strong>{label}</strong><dl>{bars}</dl>"
        f"<span>目标至少减少 {item['gain']}</span></div>{threshold}"
    )


def outcome(row):
    if "coverage" not in row:
        return f'<div class="outcome">解压复测 {row["unpacked"]} 次</div>'
    item = row["comparison"]
    before, observed = item["before"], item["observed"]
    result = {
        "steps": f"{before} 步 → {observed} 步",
        "errors": f"错误 {before} 次 → {observed} 次",
        "blocked": "受阻 → 未受阻"
        if (before, observed) == (1, 0)
        else f"受阻标记 {before} → {observed}",
    }[item["metric"]]
    met = before - observed >= item["gain"]
    if extra := item.get("switching"):
        met = met and extra.get("best_net_saved", extra["net_saved"]) > 0
        result = (
            f"单笔 {result}　含准备，预计 {extra['uses']} 笔 "
            f"{extra.get('best_total', extra['before_total'])} → {extra['after_total']} 步"
        )
    verdict = "达到目标" if met else "未达标"
    if met and (item.get("switching") or {}).get("unresolved"):
        verdict = "已核实路径达标，备选待查"
    return (
        f'<div class="outcome"><strong>{result}</strong><span>{verdict}</span>'
        f'<a href="{quote(item["image"])}" target="_blank" rel="noopener noreferrer">'
        f"查看实测图{icon('arrow-up-right', 15)}</a></div>"
    )


def describe(plan, case, mode, status, detail, folder):
    item = dict(id=plan.name, status=status, detail=detail)
    marker = plan / "materials-status.json"
    if marker.is_file() and not link(marker):
        try:
            item["materials"] = UPSTREAM.get(load(marker).get("status"), "未核实")
        except (ValueError, AttributeError, OSError):
            item["materials"] = "记录不可读"
    if status != "verified":
        return item
    config = load(checked(case, "project.json"))
    receipt = load(checked(plan, f"release-{mode}.json"))
    proof = load(checked(case, "probe.json"))
    scenes = load(checked(case, "scenes.json"))
    item.update(
        title=config["name"] + " " + config["version"],
        archive=(Path("outputs") / folder / receipt["file"]).as_posix(),
        sha256=receipt["zip_sha256"],
        audit=receipt["audit"],
        features=len(set(f for scene in scenes for f in scene["features"])),
        notes=diagnostics.read_current(plan, case, receipt["stamp"]),
        unpacked=len(receipt["unpacked"]),
        runs=len(proof["replay"]),
        checks=sum(r["checks"] for r in proof["replay"]),
        scenes=[
            dict(
                flow=scene["flow"],
                title=ch["title"],
                image=f"batch/cases/{plan.name}/images/" + ch["image"],
                checks=len(scene["checks"]),
            )
            for ch, scene in zip(config["manual"]["chapters"], scenes)
        ],
    )
    if (plan / "spec.json").is_file():
        item.update(evidence(plan, case, scenes, config["manual"]["chapters"]))
    return item


def gallery(row, opened):
    figures = []
    for num, scene in enumerate(row["scenes"], 1):
        image = quote(scene["image"])
        title = escape(scene["title"])
        figures.append(
            f'<figure><a href="{image}"><img src="{image}" alt="{title}截图">'
            f"{icon('expand', 17)}</a><figcaption><span>{num:02d}</span>"
            f"<div>{title}<small>{escape(scene['flow'])} · {scene['checks']} 条断言</small>"
            "</div></figcaption></figure>"
        )
    return disclosure(
        row,
        "场景截图",
        "panels-top-left",
        '<div class="gallery">' + "".join(figures) + "</div>",
        count=len(figures),
        opened=opened,
    )


def suggestions(row):
    notes = row["notes"]
    count = None
    if notes is None:
        body = "<p>暂无当天匹配的辅助复核记录，可运行 <code>diagnose</code> 更新。</p>"
    else:
        count = sum(len(v) for v in notes.values())
        groups = []
        for label, lines in notes.items():
            items = "".join(f"<li>{escape(line)}</li>" for line in lines)
            groups.append(
                f"<h3>{escape(label)}（{len(lines)}）</h3>"
                + (f"<ul>{items}</ul>" if lines else "")
            )
        body = "".join(groups) + "<p>仍需目检与业务核对。</p>"
    return disclosure(
        row,
        "辅助复核建议",
        "message-square-text",
        f'<div class="advice">{body}</div>',
        count=count,
    )


def metrics(row, mode):
    stats = [
        (row["features"], "项能力"),
        (row["runs"], "次打包前回放"),
        (row["unpacked"], "次解压复测"),
        (row["checks"], "条断言 / 轮"),
        (row["audit"]["chapters"], "个图文场景"),
    ]
    if mode == "native":
        stats.extend(
            [
                (sum(row["audit"]["pages"]), "页源码"),
                (row["audit"]["manual_pages"], "页手册"),
            ]
        )
    return (
        '<ul class="metrics">'
        + "".join(f"<li><b>{n}</b> {text}</li>" for n, text in stats)
        + "</ul>"
    )


# Match only diagnostics emitted by flow.check_probe and flow.inspect_project.
# An old release snapshot alone does not invalidate the current probe.
RECAPTURE = {
    "回放未完成或输入已变化，请重新 probe",
    "实测文件范围已变，请重新 probe",
    "回放证据不全，请重新 probe",
    "验收图已变更，请重新 probe",
    "样例不完整，请重新 probe",
    "样例变化，请重新 probe",
}


def recovery(row, mode):
    original = row["detail"]
    reason = original
    action = "处理上述问题后，按当前模式复查这个项目。"
    command = "status"
    if original in RECAPTURE:
        reason = original.split("，")[0]
        action = "保留原图，重新采集后复核截图、样例和手册。"
        command = "probe"
    elif original in {
        "证据已更新或旧版缺少快照，请重新 run",
        "缺少完整的解压回放记录",
    }:
        reason = original.split("，")[0]
        action = "核对当前截图与复核记录后，重新打包并解压复测。"
        command = "run"
    elif original in {
        "成品缺失或已改变，先核对原件",
        "成品与审计记录不一致",
        "回执文件名或模式不符",
    }:
        action = "比对原件、文件名和回执，保留手工改动。核清前不要覆盖原件。"
    elif original.startswith("上次未完成，修复后重新 run "):
        reason = (
            original.removeprefix("上次未完成，修复后重新 run ").strip()
            or "上次构建未完成"
        )
        action = "先排查上次构建失败的原因，核对原件后再决定是否重建。"
    detail = (
        f'<p class="original">原始信息　{escape(original)}</p>'
        if reason != original
        else ""
    )
    try:
        key = slug(row["id"])
    except ValueError:
        key = None
    if key and mode in MODES:
        args = f"--id {key}" if command == "probe" else f"--only {key} --mode {mode}"
        note = "仅在项目可信且获准运行时使用。" if command != "status" else ""
        detail += (
            f"<p>{note}在技能目录打开 PowerShell，将 <code>$W</code> 设为原工作区路径。</p>"
            f'<code class="command">python -B scripts/flow.py {command} $W {args}</code>'
        )
    title = {"status": "复查命令", "probe": "采集命令", "run": "复测命令"}[command]
    if reason != original:
        title = "原始信息与" + title if key else "原始信息"
    more = (
        f'<details class="recovery"><summary>{title}{icon("chevron-down", 14)}</summary>'
        f"<div>{detail}</div></details>"
        if detail
        else ""
    )
    return f'<div class="action"><b>{escape(reason)}</b><p>{action}</p>{more}</div>'


def article(row, mode, *, show_images=False):
    state = row["status"]
    verified = state == "verified"
    key = escape(row["id"])
    title = escape(row["title"]) if verified else "项目 " + key
    status = f'<span class="state">{icon(SYMBOLS[state], 16)}{LABELS[state]}</span>'
    meta = (
        (f"<code>{key}</code>" if verified else "")
        + "<span>上次材料记录　"
        + escape(row.get("materials", "未记录"))
        + "</span>"
    )
    head = (
        f'<article class="{state}"><div class="project">{status}'
        f'<div class="identity"><h2>{title}</h2><div class="metadata">{meta}</div></div>'
    )
    if state == "blocked":
        return head + "</div>" + recovery(row, mode) + "</article>"
    if state == "pending":
        return (
            head + '</div><p class="action"><b>下一步</b>'
            f"<span>{escape(row['detail'])}</span></p></article>"
        )
    details = disclosure(
        row,
        "复测明细",
        "chart-bar",
        comparison(row)
        + metrics(row, mode)
        + f'<div class="digest">压缩包摘要　<code>SHA-256　{escape(row["sha256"])}</code></div>',
    )
    return (
        head
        + outcome(row)
        + f'<a class="btn" href="{quote(row["archive"])}" download>'
        + icon("download", 16)
        + "保存核对包</a></div>"
        + '<div class="proof">'
        + details
        + gallery(row, show_images)
        + trace_view(row)
        + suggestions(row)
        + "</div></article>"
    )


def overview(summary, mode):
    total = sum(summary.values())
    segments = "".join(
        f'<span class="{s}" style="flex:{n}" title="{LABELS[s]} {n}"></span>'
        for s in PRIORITY
        if (n := summary[s])
    )
    choices = []
    for state in ("all", *PRIORITY):
        n = total if state == "all" else summary[state]
        label = "全部项目" if state == "all" else LABELS[state]
        attr = " checked" if state == "all" else "" if n else " disabled"
        choices.append(
            f'<label class="filter {state}"><input type="radio" name="status" '
            f'id="view-{state}"{attr}>{icon(SYMBOLS[state], 17)}'
            f"{label}<span>{n}</span></label>"
        )
    return (
        '<aside><div class="overview"><div class="scope">核对模式'
        f"<span>{MODES[mode]}</span></div>"
        f'<div class="progress"><b>{summary["verified"]}</b> / {total} 个项目已复测</div>'
        f'<div class="meter" aria-hidden="true">{segments}</div></div>'
        '<fieldset><legend class="sr">按验收状态筛选</legend>'
        + "".join(choices)
        + '</fieldset><p class="boundary">只有通过解压复测的项目才显示核对包。'
        "原版确认进度单独记录，不能据此判断登记资格。</p></aside>"
    )


def checklist(rows, summary, mode):
    if not rows:
        return "<section><h1>验收清单</h1><p>暂无项目，请检查所选批次后重新生成报告。</p></section>"
    hints = {
        "blocked": f"有 {summary['blocked']} 个项目需修复。先看受阻原因和处理建议。",
        "pending": "按各项目的下一步继续，完成后重新生成报告。",
        "verified": "对照场景截图与手册，核对实际操作结果。",
    }
    first = next(state for state in PRIORITY if summary[state])
    guidance = "".join(
        f'<p class="hint for-{state}">{text}</p>'
        for state, text in {"all": hints[first], **hints}.items()
    )
    toggle = ""
    if summary["verified"]:
        toggle = (
            '<label class="tool compact"><input type="checkbox" id="compact">'
            f"{icon('align-left', 17)}精简列表</label>"
        )
    # Prioritize unresolved projects on screen without reordering the JSON snapshot.
    projects = "".join(
        article(row, mode, show_images=len(rows) == 1)
        for state in PRIORITY
        for row in rows
        if row["status"] == state
    )
    return (
        '<section><div class="tools"><div><h1>验收清单</h1>'
        + guidance
        + "</div>"
        + toggle
        + "</div>"
        + projects
        + f"<footer>{icon('lock-keyhole', 15)}<span>离线快照，变更后请重新生成。请勿对外发送工作区或报告。</span></footer></section>"
    )


def write_report(base, mode, rows):
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    summary = {s: sum(x["status"] == s for x in rows) for s in LABELS}
    title = "软件验收工作台"
    stamp = (
        f'<span class="micro">{icon("clock-3", 15)}'
        f'<time datetime="{now}">{now[:16].replace("T", " ")}</time></span>'
        '<span class="sep"></span>'
    )
    content = document(
        title,
        topbar(title, badge="内部核对", extra=stamp)
        + "<main>"
        + overview(summary, mode)
        + checklist(rows, summary, mode)
        + "</main>",
        css=asset("dashboard.css"),
    )
    stem = "验收工作台-" + mode
    page = base / (stem + ".html")
    data = base / (stem + ".json")
    for p in [page, data]:
        need(not p.is_symlink() and (not p.exists() or not link(p)), "报告不能写入链接")
    with TemporaryDirectory(dir=base) as td:
        out = Path(td) / page.name
        out.write_text(content, encoding="utf8")
        save(data, dict(as_of=now, mode=mode, summary=summary, projects=rows))
        os.replace(out, page)
    return page
