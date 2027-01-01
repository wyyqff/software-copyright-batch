"""Local, script-free review sheets. No remote assets, raw samples or automatic grades."""

from hashlib import sha256
from html import escape as e
import unicodedata
from urllib.parse import quote

from batch import checked, digest, link, load, need

STYLE = """
*{box-sizing:border-box}
html{color:#20312f;background:#f4f4ef;font:16px/1.65 'Segoe UI','Microsoft YaHei',sans-serif}
body{margin:0;overflow-wrap:anywhere}
main{max-width:1320px;margin:auto;padding:32px clamp(14px,4vw,56px) 48px}
header{border-top:4px solid #164c46;padding-top:16px}
.top,.label{display:flex;align-items:baseline;justify-content:space-between;gap:8px;flex-wrap:wrap}
.top{color:#466460;font-size:14px;font-weight:600;letter-spacing:.03em}
h1,h2,p{margin:0}
h1{font-size:clamp(26px,3.4vw,44px);letter-spacing:.01em;line-height:1.25;margin:22px 0 10px}
h2{font-size:20px;font-weight:600}
header p{max-width:60em;color:#445d59}
b{color:#18554d;font-variant-numeric:tabular-nums}
.plans,.pair,.one{display:grid;gap:20px;margin:26px 0;align-items:start}
.plans{grid-template-columns:repeat(3,minmax(0,1fr))}
.pair{grid-template-columns:minmax(0,1.4fr) minmax(0,1fr)}
.one{grid-template-columns:1fr}
.card,details{background:white;border:1px solid #d3ddd7;border-radius:9px}
.card{padding:16px}
.card small,figcaption,footer{color:#536961}
.wire{margin-top:16px;display:grid;grid-template-columns:repeat(var(--cols),minmax(0,1fr));grid-template-rows:repeat(var(--rows),minmax(46px,1fr));gap:5px;min-height:218px}
.wire span{display:grid;place-items:center;background:#ebefec;color:#415955;border-radius:3px;font-size:14px;padding:5px 2px;text-align:center}
.wire span.primary{background:#195d54;color:#fff;font-weight:700}
details{margin:18px 0;padding:14px 18px} summary{cursor:pointer;color:#164c46;font-weight:600}
details p{margin:10px 0 0}
section{margin:30px 0 18px;padding-top:22px;border-top:1px solid #bfcfc7}
section b{margin-right:12px}
figure{margin:0;min-width:0}
figure a{display:block;background:white;border:1px solid #c3cdc7;border-radius:4px;overflow:hidden}
figure img{display:block;width:100%;height:auto}
figcaption{font-size:14px;margin:0 0 7px}
a:focus-visible,summary:focus-visible{outline:3px solid #985213;outline-offset:3px}
footer{border-top:1px solid #bccfc6;margin-top:34px;padding-top:16px;font-size:14px}
fieldset{display:none}
@supports selector(fieldset:has(input:checked)){
  fieldset{display:flex;flex-wrap:wrap;gap:8px;border:0;margin:22px 0 0;padding:0;min-inline-size:0}
  legend{padding:0 0 8px;font-size:14px;font-weight:600;color:#466460}
  label{display:flex;gap:8px;align-items:center;padding:7px 12px;border:1px solid #afc6bc;border-radius:5px;cursor:pointer;background:white}
  input{width:16px;height:16px;accent-color:#155849;margin:0}
  label:has(:checked){background:#e2eee8;border-color:#155849;font-weight:600;color:#143d36}
  label:has(:focus-visible){outline:3px solid #985213;outline-offset:3px}
  fieldset:has(.overview:checked) + .views{
    display:grid;gap:24px 20px;margin-top:24px;grid-template-columns:repeat(auto-fill,minmax(min(300px,100%),1fr))}
  fieldset:has(.overview:checked) + .views section{margin:0;padding-top:10px;min-width:0}
  fieldset:has(.overview:checked) + .views h2{font-size:17px}
  fieldset:has(.overview:checked) + .views :is(.pair,.one){grid-template-columns:minmax(0,1fr);margin:4px 0}
  fieldset:has(#wide:checked) + .views .pair figure:last-child,
  fieldset:has(#compact:checked) + .views .pair figure:first-child{display:none}
}
@media(max-width:900px){.plans,.pair{grid-template-columns:minmax(0,1fr)}.wire{min-height:160px}}
@media print{section,.card{break-inside:avoid}body{background:white}details:not([open]){display:none}}
"""


def wire(option, number):
    rows = [r.split() for r in unicodedata.normalize("NFKC", option["grid"]).split("/")]
    regions = {}
    for i, row in enumerate(rows, 1):
        for j, label in enumerate(row, 1):
            regions.setdefault(label, []).append((i, j))
    out = f'<div class="card"><h2>方案 {number:02}</h2><div class="wire" style="--cols:{len(rows[0])};--rows:{len(rows)}">'
    for label, points in regions.items():
        ys, xs = zip(*points)
        area = f"{min(ys)}/{min(xs)}/{max(ys) + 1}/{max(xs) + 1}"
        kind = ' class="primary"' if label == "主区" else ""
        out += f'<span{kind} style="grid-area:{area}">{e(label)}</span>'
    return out + "</div></div>"


def compare(spec):
    plan = spec["visual"]
    grids = "".join(wire(opt, n) for n, opt in enumerate(plan["options"], 1))
    comments = "".join(
        f"<p><b>方案 {n:02}</b>　{e(opt['tradeoff'])}</p>"
        for n, opt in enumerate(plan["options"], 1)
    )
    comments += f"<p><b>初选 {plan['choice']:02}</b>　{e(plan['reason'])}</p>"
    return (
        f'<div class="plans">{grids}</div>'
        f"<details><summary>查看原有取舍</summary>{comments}</details>"
    )


def pictures(base, case, rows):
    prefix = case.relative_to(base).as_posix()
    out = []
    for i, (title, paths) in enumerate(rows, 1):
        layout = "pair" if len(paths) == 2 else "one"
        figures = []
        for caption, path in paths:
            checked(case, path)
            ref = quote(prefix + "/" + path)
            dimensions = ""
            if layout == "pair":
                dimensions = (
                    'width="1440" height="900" '
                    if path.startswith("images/")
                    else 'width="1024" height="576" '
                )
            figures.append(
                f"<figure><figcaption>{e(caption)}</figcaption>"
                f'<a href="{ref}"><img {dimensions}alt="第 {i} 项 {e(caption)}原图" loading="lazy" src="{ref}"></a></figure>'
            )
        out.append(
            f'<section><h2><b>{i:02}</b>{e(title)}</h2><div class="{layout}">{"".join(figures)}</div></section>'
        )
    return "".join(out)


def gallery(base, case, rows, platform):
    """Switch between full evidence and a compact overview of the same local files."""
    modes = (
        [("single", "逐场查看"), ("wide", "全部总览")]
        if platform
        else [("single", "逐场对照"), ("wide", "标准总览"), ("compact", "窄窗总览")]
    )
    items = []
    for key, title in modes:
        flag = "checked" if key == "single" else 'class="overview"'
        items.append(
            f'<label><input type="radio" name="view" id="{key}" {flag}>{title}</label>'
        )
    return (
        "<fieldset><legend>查看方式</legend>" + "".join(items) + "</fieldset>"
        '<div class="views">' + pictures(base, case, rows) + "</div>"
    )


def sheet(base, plan, case, layout, platform):
    import flow

    need(not (layout and platform), "比较规划线框用 --layout，不同时指定平台实图")
    if layout:
        spec = flow.validate_spec(base, plan)
        need(spec.get("edition") == 4, "只有 V4 计划有三种线框")
        label = "布局比选"
        name = spec["name"]
        hint = "试走同一任务，找出能同时看清工作对象、下一步和结果的布局。先独立选择，再展开原有取舍。"
        body = compare(spec)
        evidence = spec["visual"]
    else:
        label = "界面核对"
        hint = "切到总览，比较各页的视觉重心和版面密度。逐场核对操作与纠错，点开原图检查文字和焦点。"
        if platform:
            import platform_review

            spec_file, _ = flow.platform_spec(base, plan)
            scope = platform_review._inspect(case, spec_file)
            cfg = load(checked(case, "project.json"))
            rows = [
                (ch["title"], [("原生实测", "images/" + ch["image"])])
                for ch in cfg["manual"]["chapters"]
            ]
            evidence = scope.images
        else:
            cfg, _, scenes, files, stamp = flow.inputs(base, plan, case)
            proof = flow.check_probe(
                case, scenes, stamp, files, **flow.profile_args(plan)
            )
            rows = [
                (
                    s["flow"],
                    [
                        ("标准窗口  ·  1440 × 900", "images/" + s["file"]),
                        ("窄窗口  ·  1024 × 576", "screens/1024-" + s["file"]),
                    ],
                )
                for s in scenes
            ]
            evidence = proof["proof"]
        name = cfg["name"]
        body = gallery(base, case, rows, platform)
    tag = flow.hash_data(evidence)[:12]
    raw = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'self' file:; base-uri 'none'">
    <title>{label} · {e(name)}</title><style>{STYLE}</style></head>
    <body><main><header><div class="top"><span>{label}　/　内部评审</span><span>{tag}</span></div>
    <h1>{e(name)}</h1><p>{hint}</p></header>{body}
    <footer>仅供当前工作区复核。页面引用本地文件，变更后请重新生成。请勿对外发送。</footer>
    </main></body></html>""".encode()
    # An immutable report name cannot accidentally replace a user's annotations.
    sha = sha256(raw).hexdigest()
    target = base / f"{label}-{plan.name}-{sha[:12]}.html"
    if target.exists() or target.is_symlink():
        need(
            not link(target) and target.is_file() and digest(target) == sha,
            "本地评审页已有修改，保留原件",
        )
    else:
        with target.open("xb") as handle:
            handle.write(raw)
    return target
