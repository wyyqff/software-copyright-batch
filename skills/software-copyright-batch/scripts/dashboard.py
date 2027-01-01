"""Render a read-only local review snapshot. Never includes account or answer data."""

from datetime import datetime
from html import escape
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote

import diagnostics
from batch import checked, load, save, link, need

LABELS = {"verified": "已复测", "pending": "待完成", "blocked": "需修复"}
UPSTREAM = {
    "collected": "已采集依据",
    "waiting": "待真实确认",
    "generated": "已生成待复核",
    "blocked": "原版受阻",
}
MODES = {"native": "已核页", "word": "待核页", "draft": "底稿"}

STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f4f6f7;color:#1b313b;font:15px/1.6 "Segoe UI","Microsoft YaHei",sans-serif}
header{background:#102f39;color:#fff;padding:22px 0 32px;border-bottom:4px solid #40b4a1}
main,.inner{width:min(1110px,92%);margin:auto}
.top, .row,.details, .tags{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.top{justify-content:space-between;color:#c8dfdf;font-size:13px}
h1{font-size:30px;letter-spacing:1px;margin:20px 0 12px}
.counts{display:flex;gap:32px;color:#d7e2e5;font-size:14px;flex-wrap:wrap}
.counts b{font-size:22px;color:white;padding-right:7px;font-variant-numeric:tabular-nums}
header small{background:#244651;border:1px solid #47666c;padding:3px 8px;border-radius:4px;font-size:13px}
aside,footer{margin:20px 0;color:#475f69;font-size:14px}
article{margin:16px 0;background:#fff;border:1px solid #d8e2e5;border-radius:10px;padding:22px 26px;overflow-wrap:anywhere}
h2{margin:4px 0;font-size:20px;line-height:1.45}
.meta{font-size:13px;color:#546c75}
.project{flex:1;min-width:min(255px,100%)}
.tag{border-radius:5px;padding:4px 10px;font-weight:600;font-size:14px;align-self:flex-start}
.verified{background:#dbf3ec;color:#125846}.pending{background:#fff0d5;color:#805812}.blocked{background:#fce7e4;color:#992c21}
a{color:#00685e;text-decoration-thickness:1px;text-underline-offset:4px}
a.open{background:#00685e;color:white;padding:9px 16px;border-radius:5px;text-decoration:none;white-space:nowrap}
a:focus-visible,summary:focus-visible{outline:3px solid #cf7300;outline-offset:4px}
.details{border-top:1px solid #e3eaeb;border-bottom:1px solid #e3eaeb;margin:18px 0;gap:0}
.details span{padding:12px 15px 12px 0;flex:1;min-width:136px;color:#415a65;font-size:14px}
.details b{color:#102f39;font-size:18px;padding-right:6px}
details{margin-top:14px}summary{cursor:pointer;color:#00685e;font-weight:600}
.grid{margin-top:14px;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(270px,100%),1fr));gap:18px}
figure{margin:0}img{width:100%;display:block;border:1px solid #ceddde;border-radius:5px}
figcaption{font-size:14px;padding-top:8px}figcaption small{display:block;color:#546c75;font-size:13px}
code{font-size:12px;word-break:break-all}p{margin:12px 0}
.evidence{padding:12px 16px;margin-top:14px;background:#eaf5f1;border-left:4px solid #127263}
.evidence strong{font-variant-numeric:tabular-nums}.evidence a,.trace a{color:#005b53;text-underline-offset:3px}
.trace{padding-left:0;list-style:none}.trace li{display:grid;grid-template-columns:minmax(0,4fr) minmax(0,3fr) minmax(0,3fr);align-items:center;gap:10px;padding:9px 4px;border-bottom:1px solid #d8e2e5}
.trace small{display:block;color:#46636a}.trace code{white-space:normal}
@media(max-width:620px){.trace li{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.trace code{grid-column:1/-1}}
@media(max-width:620px){article{padding:16px}.row{align-items:flex-start}.counts{gap:15px}h1{font-size:25px}.tag{order:-1}}
"""


def evidence(plan, case, scenes, chapters):
    """A verified chapter may support several tasks. Never display raw field values."""
    spec = load(checked(plan, "spec.json"))
    if spec.get("edition") != 4:
        return {}
    trial = load(checked(plan, "brief.json"))["trials"][spec["topic"]]
    measured = load(checked(case, "review.json"))["advantage"]
    folder = f"batch/cases/{plan.name}/"
    matched = {}
    for index, (scene, ch) in enumerate(zip(scenes, chapters), 1):
        if scene.get("visual_only"):
            continue
        expected = spec["capabilities"]["outcomes"][scene["flow"]]
        for q in scene["checks"]:
            name = q.get("feature")
            if not name or name in matched:
                continue
            if "text" in q:
                same = q["text"].split() == expected[name].split()
            else:
                same = q["value"] == expected[name]
            if same:
                matched[name] = dict(
                    name=name,
                    flow=scene["flow"],
                    chapter=index,
                    source=ch["evidence"],
                    image=folder + "images/" + ch["image"],
                    compact=folder + "screens/1024-" + ch["image"],
                )
    need(set(matched) == set(spec["features"]), "功能与章节索引不一致")
    return dict(
        coverage=[matched[key] for key in spec["features"]],
        comparison=dict(
            metric=trial["metric"],
            before=trial["before"],
            gain=trial["gain"],
            observed=measured["observed"],
            image=folder + "images/" + measured["scene"],
        ),
    )


def trace_view(row):
    if "coverage" not in row:
        return ""
    item = row["comparison"]
    label = {"steps": "步骤", "errors": "错误次数", "blocked": "受阻标记"}[
        item["metric"]
    ]
    out = (
        f'<div class="evidence">同题对照　<strong>{label} {item["before"]} → {item["observed"]}</strong>'
        f'　预定至少减少 {item["gain"]}　<a href="{quote(item["image"])}">查看实测图</a></div>'
        f'<details><summary>逐项验收依据　{len(row["coverage"])} 项</summary><ul class="trace">'
    )
    for entry in row["coverage"]:
        out += (
            f"<li><span>{escape(entry['name'])}<small>{escape(entry['flow'])}</small></span>"
            f'<span><a href="{quote(entry["image"])}">图文 {entry["chapter"]:02}</a>　'
            f'<a href="{quote(entry["compact"])}">窄窗</a></span>'
            f"<code>{escape(entry['source'])}</code></li>"
        )
    return out + "</ul></details>"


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


def article(row, mode):
    state = row["status"]
    title = escape(row.get("title", "项目 " + row["id"]))
    meta = (
        (escape(row["id"]) + "　·　" if state == "verified" else "")
        + "材料流程上次记录　"
        + escape(row.get("materials", "未运行"))
    )
    out = f'<article><div class="row"><div class="project"><div class="meta">{meta}</div><h2>{title}</h2></div><span class="tag {state}">{LABELS[state]}</span>'
    if state != "verified":
        return out + "</div><p>" + escape(row["detail"]) + "</p></article>"
    out += f'<a class="open" href="{quote(row["archive"])}" download>保存核对包 ↓</a></div>'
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
    out += (
        '<div class="details">'
        + "".join(f"<span><b>{n}</b>{text}</span>" for n, text in stats)
        + "</div>"
    )
    out += trace_view(row)
    if row["notes"] is None:
        out += '<p class="meta">暂无当天匹配的辅助复核记录，可运行 diagnose 更新。</p>'
    else:
        tags = "　·　".join(f"{escape(k)} {len(v)}" for k, v in row["notes"].items())
        findings = "".join(
            f"<li>{escape(t)}</li>" for v in row["notes"].values() for t in v
        )
        if findings:
            out += f"<details><summary>辅助复核建议　{tags}</summary><ul>{findings}</ul></details>"
        else:
            out += f'<p class="meta">辅助复核建议　{tags}　仍需目检与业务核对</p>'
    out += '<details open><summary>查看场景与截图</summary><div class="grid">'
    for num, scene in enumerate(row["scenes"], 1):
        image = quote(scene["image"])
        title = escape(scene["title"])
        out += f'<figure><a href="{image}"><img src="{image}" alt="{title}截图"></a><figcaption>{num:02d}　{title}<small>{escape(scene["flow"])}　·　{scene["checks"]} 条断言</small></figcaption></figure>'
    return (
        out
        + "</div></details><details><summary>核对压缩包摘要</summary><code>SHA-256　"
        + escape(row["sha256"])
        + "</code></details></article>"
    )


def write_report(base, mode, rows):
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    summary = {s: sum(x["status"] == s for x in rows) for s in LABELS}
    counts = "".join(f"<span><b>{summary[k]}</b>{v}</span>" for k, v in LABELS.items())
    cards = "".join(article(row, mode) for row in rows)
    content = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'self' file:; base-uri 'none'">
    <title>软件验收工作台</title><style>{STYLE}</style></head>
    <body><header><div class="inner"><div class="top"><small>内部核对　/　{MODES[mode]}</small><time datetime="{now}">{now[:16].replace("T", " ")}</time></div>
    <h1>软件验收工作台</h1><div class="counts">{counts}</div></div></header>
    <main><aside>本次检查 {len(rows)} 个项目。只有完成解压复测的项目才显示压缩包。原版确认进度单独记录，不能据此判断登记资格。</aside>
    {cards}<footer>本页为离线快照，变更后请重新生成。请勿对外发送工作区或报告。</footer></main></body></html>"""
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
