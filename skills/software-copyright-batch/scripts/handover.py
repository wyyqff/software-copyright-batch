"""Chinese offline binder. No remote assets, inline project markup or network calls."""

from html import escape as e
from pathlib import PurePosixPath

from review_ui import render, link, url, section
import volumes as v

STYLE = """
.bar,.buttons,.downloads,.sample{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.bar{gap:24px}.bar a,.downloads a{font-size:14px}
.collection{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(330px,100%),1fr));gap:18px}
.project{display:flex;flex-direction:column;overflow:hidden;padding:0}
.project img{display:block;width:100%;aspect-ratio:8/5;object-fit:contain;border-bottom:1px solid var(--line)}
.project .intro{display:flex;flex-direction:column;padding:20px 22px;flex:1}
.project h2{font-size:21px;margin:10px 0 6px}
.project .intro p{font-size:15px;flex:1;margin:0 0 18px}
.project .buttons .btn{flex:auto}
.downloads{border-top:1px solid var(--line);padding:13px 22px;justify-content:space-between;background:#fcfdfa}
.project .tag{display:inline-flex;gap:.6em;align-items:center;color:var(--mid);font-weight:400}
.project .tag .num{color:var(--accent)}
.mast .buttons{margin-top:20px}
.tip{color:var(--mid);font-size:14px}
.also{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:18px}
.also h3+.tip{margin-top:6px}
.stats{display:flex;gap:20px 35px;flex-wrap:wrap;margin-top:18px}
.stats div{font-size:14px;color:var(--mid)}.stats b{font-size:26px;line-height:1.15;color:var(--ink);display:block;margin-bottom:4px}
.matrix{padding:0 22px}
.line{display:grid;grid-template-columns:repeat(var(--columns,4),minmax(0,1fr));gap:18px;align-items:baseline;
 border-top:1px solid var(--line);padding:15px 0;font-size:15px}
.line:first-child{border:none}
.line.four{grid-template-columns:1.6fr 1.3fr 1fr .8fr}
.line.summary{grid-template-columns:2.6fr 1.1fr 1.1fr 1.1fr 1.1fr}
.head{font-size:14px;font-weight:600;color:var(--mid)}
.check{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2fr);gap:20px;padding:21px 0;border-top:1px solid var(--line);font-size:15px}
.check:first-child{border:none}
.check strong{color:var(--green)}.check .tag{margin-right:9px}
.check h3{margin:4px 0}
.worksheet{display:grid;grid-template-columns:minmax(6em,1.5fr) minmax(0,3fr) minmax(3em,1fr);gap:5px 10px;font-size:14px;
 background:var(--bg);border-radius:7px;padding:12px 15px;margin-top:10px}
.worksheet code{color:#344e50}.worksheet b{text-align:right}
.sample{align-items:baseline;margin-top:12px}.sample a{font-weight:600}
.sample p{flex:1 1 25em}.compact{font-size:15px}
.box{margin-top:18px}
.gallery{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(245px,100%),1fr));gap:16px}
.gallery a{border:1px solid var(--line);border-radius:9px;overflow:hidden;background:white;text-decoration:none}
.gallery a:hover{border-color:var(--green)}.gallery img{display:block;width:100%;aspect-ratio:8/5;object-fit:contain}
.gallery span{display:block;padding:10px 15px;font-size:14px}
.trail{border-top:1px solid var(--line);padding:12px 0}.trail:first-of-type{margin-top:14px}
.trail:last-child{padding-bottom:0}.trail summary{cursor:pointer;color:var(--green);font-weight:600}
.trail summary span{display:inline-block;font-weight:400;font-size:14px;color:var(--mid);margin-left:1.2em}
.trail nav{margin-top:8px}.trail nav a{display:inline-block;padding:3px 0;font-size:14px}
.issue{color:#943d23}.notice ul,.panel ul{margin-top:.55em}
@media(max-width:760px){
 .matrix{padding:0 15px}
 .line,.line.four,.line.summary{display:flex;flex-wrap:wrap;gap:4px 20px}
 .line:not(.head)>:first-child{flex-basis:100%}.head{display:none}
 .check{grid-template-columns:100%;gap:5px}.stats{gap:15px 22px}.bar{gap:8px 15px}
 .project .intro{padding:15px}.downloads{padding:12px 15px}.worksheet{padding:10px;grid-template-columns:1.5fr 2fr 1fr}
}
@media print{.gallery{display:none}.panel,.matrix{break-inside:auto}.line,.check,.project{break-inside:avoid}}
"""


def bullets(lines):
    return (
        "<ul>" + "".join(f"<li>{e(s)}</li>" for s in lines) + "</ul>" if lines else ""
    )


def stats(numbers):
    return (
        '<div class="stats">'
        + "".join(f"<div><b>{n:,}</b>{e(k)}</div>" for k, n in numbers)
        + "</div>"
    )


def page(path, n, label):
    return f'<a href="{url(path)}#page={int(n)}">{e(label)}</a>'


def full(row):
    return e(v.title(row))


def counts(rows):
    return [
        ("款软件", len(rows)),
        ("条业务流程", sum(x["summary"]["flows"] for x in rows)),
        ("个实测场景", sum(len(x["scenes"]) for x in rows)),
        ("次场景回放 / 轮", sum(len(x["proof"]["replay"]) for x in rows)),
        (
            "项断言 / 轮",
            sum(sum(t["checks"] for t in x["proof"]["replay"]) for x in rows),
        ),
        ("项分步复算", sum(x["summary"]["arithmetic"] for x in rows)),
    ]


def guide(row):
    cfg = row["cfg"]
    proof = row["print"]
    notice = row["statement"]
    msg = [
        v.title(row),
        "",
        notice,
        "",
        cfg["handoff"],
        "",
        "请先完整解压，保留目录结构。打开外层的「00_打开交接台.html」可切换软件。",
        "01　填表参考、源程序及软件设计说明书供内部核对。不要把整个压缩包上传至登记系统。",
        f"02　软件本体包含源文件和运行资源。启动入口是「{cfg['entry']}」。",
        "03　图解操作手册、可编辑文档、截图、空白权属变量与验收记录仅供授权交接。修改后须重新验收和核页。",
        "",
        f"已核对源程序 {len(proof['source']['rows'])} 页、设计说明书 {len(proof['design']['rows'])} 页、图解手册 {proof['manual']['pages']} 页。",
        "填表参考末项的页数对应源程序交存稿。请按实际业务页面逐项检查所需口径。",
        "",
        "使用范围",
        *row["facts"]["limits"],
        "",
        "开发经过",
        cfg["checks"]["development_record"],
        "",
        "交接前待核事项",
        *row["registration"]["warnings"],
        *row["registration"]["missing"],
    ]
    if proof["source"]["short"]:
        msg.append("注意，源程序存在不足 50 行的页面，请按实际项目及适用要求另行核对。")
    return "\r\n".join(msg) + "\r\n"


def overview(summary, pages):
    groups = summary.get("matrix")
    if not groups:
        return ""
    articles = []
    for topic, group in groups.items():
        cases = "　".join(
            page(
                "图解操作手册.pdf",
                pages[ordinal - 1],
                f"{kind} · {pages[ordinal - 1]} 页",
            )
            for ordinal, kind in group["cases"]
        )
        names = "、".join(group["features"])
        start = pages[group["first"] - 1]
        articles.append(
            f'<details class="trail"><summary>{e(topic)}'
            f"<span>{group['scenes']} 个场景　{group['checks']} 项断言</span></summary>"
            f"<p>{e(names)}</p><nav>{page('图解操作手册.pdf', start, '从本流程开始')}　{cases}</nav></details>"
        )
    return (
        '<section class="panel compact box"><h3>逐条核对业务流程</h3>'
        '<p class="tip">展开查看覆盖的能力和样例页。每个场景按单组窗口计一次，数量不代表所有输入都已验证。</p>'
        + "".join(articles)
        + "</section>"
    )


def filing_hint(rows):
    generated = sum(
        "generated" in r["registration"].get("origin", {}).values()
        and r["registration"]["route"].startswith("R11")
        for r in rows
    )
    conflicts = sum(r["registration"]["status"] == "conflict" for r in rows)
    if generated:
        return f"有 {generated} 件含 AI 生成内容，与公开的未使用 AI 声明样式不符。不能签署相反声明，须另核当次签章页。"
    if conflicts:
        return f"{conflicts} 件登记前核对发现冲突，请逐项查看验收记录和实际声明。"
    return "实际制作经过和适用声明仍须由当事人核实。"


def home(rows, on, entries):
    cards = []
    for i, r in enumerate(rows, 1):
        cfg = r["cfg"]
        base = v.label(r, i) + "/"
        facts = r["facts"]
        pic = url(base + v.SUPPORT + "images/" + facts["cover"])
        app = link(base + v.APP + cfg["entry"], "打开软件", "btn solid")
        desc = link(base + v.MANUAL, "图解手册", "btn")
        edition = "升级版" if facts["edition"]["kind"] == "upgrade" else "新项目"
        downloads = "".join(
            link(base + path, txt)
            for path, txt in (
                (v.REFERENCE, "填表参考"),
                (v.SOURCE, "源程序"),
                (v.DESIGN, "设计说明"),
                (v.DETAIL, "验收记录"),
            )
        )
        cards.append(f"""<article class="project panel">
<a href="{url(base + v.DETAIL)}"><img src="{pic}" alt="查看{e(cfg["name"])}实测记录"></a>
<div class="intro"><span class="tag"><span class="num">{i:02}</span> {e(cfg["version"])}　{edition}　·　{len(r["scenes"])} 个场景</span>
<h2>{e(cfg["name"])}</h2><p class="muted">{e(facts["summary"])}</p>
<div class="buttons">{app}{desc}</div></div>
<nav aria-label="{e(cfg["name"])}材料" class="downloads">{downloads}</nav></article>""")
    nav = link(v.LESSONS, "流程复盘") + (
        link(v.LIBRARY, f"研读资料 · {entries}") if entries else ""
    )
    warning = filing_hint(rows)
    content = f"""<div class="mast"><span class="tag">本地交接　/　{e(on)}</span>
<h1>软件与登记核对材料</h1>
<p>请先完整解压。用桌面版 Chrome 打开软件，按图解手册试用。验收记录可查业务样例、源码位置和实测截图。</p></div>
<aside class="notice"><b>仅供内部核对。</b> {warning} 权属及签章事项未代填，未提交申请。</aside>
{section(1, "软件目录")}<div class="collection">{"".join(cards)}</div>
{section(2, "交接前核对")}<div class="also">
<section class="panel"><h3>先备份，再换电脑或目录</h3><p class="compact">浏览器本地数据可能随路径、账号或清理操作而变化。移动前请导出备份，在新位置读回并核对。试用样例仅供演练。</p></section>
<section class="panel"><h3>内部分发前确认接收范围</h3><p class="compact">本包含运行文件、源码、截图和材料底稿。只向获授权的人提供所需文件。材料有修改时请同时复核页眉、版号和实测记录。</p></section></div>"""
    return render(
        "软件与登记核对材料", content, aside=f'<nav class="bar">{nav}</nav>', css=STYLE
    )


def worksheet(item):
    rows = item.get("math", [])
    if not rows:
        return ""
    cells = "".join(
        f"<span>r{i}　{e(s['label'])}</span><code>{e(s['expr'])}</code><b>{e(s['result'])}</b>"
        for i, s in enumerate(rows, 1)
    )
    return f'<div class="worksheet">{cells}</div>'


def detail(row):
    shots = []
    examples = []
    references = []
    cfg = row["cfg"]
    f = row["facts"]
    summary = row["summary"]
    print_info = row["print"]
    by_name = {}
    for i, (ch, p) in enumerate(
        zip(cfg["manual"]["chapters"], print_info["manual"]["images"]), 1
    ):
        path = "images/" + ch["image"]
        by_name[ch["image"]] = (ch["title"], p)
        shots.append(
            f'<a href="{url(path)}"><img src="{url(path)}" loading="lazy" alt=""><span>{i:02}　{e(ch["title"])}</span></a>'
        )
    for item in f["cases"]:
        title, p = by_name[item["scene"]]
        prior = ""
        if "from_scene" in item:
            before = by_name[item["from_scene"]][1]
            prior = "　" + page(
                "图解操作手册.pdf", before, "变化前 · " + str(before) + " 页"
            )
        pos = (
            f'<p class="tip">复算结果对应第 {item["target"]} 个数字。</p>'
            if item.get("target")
            else ""
        )
        examples.append(f"""<div class="check"><div><span class="tag">{e(item["kind"])}</span>
{page("图解操作手册.pdf", p, "图解第 " + str(p) + " 页")}<h3>{e(title)}</h3>
{link("images/" + item["scene"], "实测截图")}{prior}</div><div>
<strong>{e(item["observe"])}</strong><p>{e(item["why"])}</p>{pos}{worksheet(item)}</div></div>""")
    for entry in row["refs"]:
        no = entry["page"]
        position = (
            page("../" + v.SOURCE, no, "第 " + str(no) + " 页") if no else "本次未摘录"
        )
        source = entry["source"]
        references.append(f"""<div class="line four"><b>{e(entry["title"])}</b><span>
{link("../" + v.APP + source, source)}　行 {entry["line"]}</span>
<span>{page("../" + v.DESIGN, entry["design_page"], "设计第 " + str(entry["design_page"]) + " 页")}</span><span>{position}</span></div>""")
    sample_rows = "".join(
        f'<div class="sample">{link(PurePosixPath(path).relative_to(v.SUPPORT).as_posix(), step["sample"]["name"])}<p>{e(step["sample"]["instruction"])}</p></div>'
        for path, step in v.specimen(row).values()
    )
    sample = (
        f'<section class="panel compact box"><h3>试用样例</h3>{sample_rows}</section>'
        if sample_rows
        else ""
    )
    version = f["edition"]
    upgrade = ""
    if version["kind"] == "upgrade":
        upgrade = f"""<div class="panel compact box"><h3>相对 {e(version["previous"])} 的变化</h3>{bullets(version["changes"])}
<p>{e(version["compatibility"])} {link("images/" + version["scene"], "查看对应场景")}</p></div>"""
    issues = print_info["source"]["short"]
    density = (
        "需核实不足 50 行的源码页 " + "、".join(map(str, issues))
        if issues
        else "源码各页均有至少 50 行"
    )
    other = row["registration"]
    revisions = [x["finding"] + "　" + x["resolution"] for x in f["resolutions"]]
    fixed = (
        '<div class="panel compact box"><h3>复核处置</h3>'
        + bullets(revisions)
        + "</div>"
        if revisions
        else ""
    )
    content = f"""<div class="mast"><span class="tag">软件验收与材料溯源</span><h1>{full(row)}</h1>
<p>{e(f["summary"])}</p><div class="buttons">
{link("../" + v.APP + cfg["entry"], "打开软件", "btn solid")}{link("图解操作手册.pdf", "打开图解手册", "btn")}{link("../" + v.REFERENCE, "查看填表参考", "btn")}
</div></div><div class="notice">{e(row["statement"])}</div>
{section(1, "运行与适用范围")}<section class="panel compact"><p>{e(cfg["handoff"])}</p>{bullets(f["limits"])}
{stats(counts([row])[1:])}<p class="tip">本轮检查了 {e("、".join(summary["downloads"]))} 导出。场景数按操作章节统计，同一断言在不同尺寸下分别执行。</p></section>
{sample}{upgrade}{overview(summary, print_info["manual"]["images"])}{section(2, "业务结果与异常处理")}
<p class="tip">点击页码对照手册。算式中的 r 代表上方同组行，ceil 向上取整，floor 向下取整，cent 四舍五入至分。</p>
<div class="panel matrix box">{"".join(examples)}</div>{fixed}
{section(3, "设计与源码对应关系")}
<p class="tip">行号按完整源文件从 1 起计，页号按实际 PDF 定位。中段未收录时请核对软件本体。{e(density)}，设计说明正文各页均有至少 30 行。</p>
<div class="panel matrix box"><div class="head line four"><span>业务模块</span><span>文件与行号</span><span>设计说明</span><span>源程序页</span></div>
{"".join(references)}</div>
{section(4, "登记前待核事项")}
<div class="panel compact"><h3>{e(other["route"])}</h3>
<p>{e(cfg["checks"]["development_record"])}</p><p>{e(cfg["checks"]["rule_review"])}</p>
{bullets(other["warnings"] + other["missing"])}
<p>{e(row["notice"])}</p><p>{link("权属与经办变量.json", "查看空白权属与经办变量")}</p></div>
{section(5, "实测图集")}<div class="gallery">{"".join(shots)}</div>"""
    return render(
        "验收与溯源", content, aside=link("../../" + v.COVER, "返回交接台"), css=STYLE
    )


def recap(rows, on, entries):
    overview = []
    findings = []
    for i, row in enumerate(rows, 1):
        path = "../" + v.label(row, i) + "/" + v.DETAIL
        rep = row["print"]
        lines = sum(len(lines) for lines in row["code"].values())
        measures = [
            f"{lines:,} 行",
            f"{len(rep['source']['rows'])} 页源码",
            f"{len(rep['design']['rows'])} 页设计",
            f"{rep['manual']['pages']} 页图解",
        ]
        overview.append(
            '<div class="line summary">'
            + link(path, v.title(row))
            + "".join(f"<span>{s}</span>" for s in measures)
            + "</div>"
        )
        examples = [item for item in row["facts"]["cases"] if "math" in item]
        observed = (
            max(examples, key=lambda item: len(item["math"]))
            if examples
            else next(
                item
                for item in row["facts"]["cases"]
                if item["kind"] in ("复算", "规则")
            )
        )
        transfer = next(
            item for item in row["facts"]["cases"] if item["kind"] == "恢复"
        )
        warnings = row["registration"]["warnings"]
        detail = " ".join(warnings) if warnings else row["registration"]["next"]
        findings.append(f"""<article class="panel compact"><h3>{e(row["cfg"]["fields"].get("软件简称") or row["cfg"]["name"])}</h3>
<p>{e(observed["why"])}</p><p>{e(transfer["why"])}</p><p class="tip">{e(detail)}</p>
<p>{link(path, "查看样例与原始截图")}</p></article>""")
    n = sum(row["registration"]["status"] == "conflict" for row in rows)
    reading = (
        f"<p>{link('../' + v.LIBRARY, f'检索 {entries} 篇资料及判断依据', 'btn')}</p>"
        if entries
        else ""
    )
    points = [
        (
            "接单时先看能否如实声明",
            "核对制作经过和当次签章页，逐项查明程序、文档、登记材料的来源。若只需要正式申报且现有事实冲突，应先明确限制，避免投入无法达成目的的制作工作。",
        ),
        (
            "用结果区分不同产品",
            "先列用户、输入、关键业务规则和能独立验证的结果。候选评分只决定试做顺序。相同实现、截图或大段说明需要查清复用范围。",
        ),
        (
            "检查错误时是否保留原数据",
            "导出后故意换一组数据，再读回，并核对同一个结果字段。仅检查下载成功或导入提示，可能在导入逻辑失效时仍判通过。",
        ),
        (
            "按实际打印结果校对",
            "从最终排版检查页眉、连续页码、全篇内容和行数。长程序按范围选取前后卷，完整运行源文件单独保留。设计说明与便于操作的图解手册分别核查。",
        ),
        (
            "每个项目独立保留证据",
            "同一批次可有不同版本和核对进度。变更源文件、场景或测试工具后先更新实测，再处理材料。已交付的版本另行保存，补正按通知逐项定位。",
        ),
        (
            "只交接本次授权的文件",
            "整包校验后在新路径重跑软件，并实际读回包内样例。不把本机路径、身份信息、原版确认记录或其他项目文件混入交接包。",
        ),
    ]
    takeaways = "".join(
        f'<article class="panel compact"><h3>{e(head)}</h3><p>{e(text)}</p></article>'
        for head, text in points
    )
    intro = "本批均完成技术交接验证。" + (
        f"其中 {n} 件存在登记前冲突，具体原因见各项目。"
        if n
        else "当事人仍需核对实际签章条件。"
    )
    content = f"""<div class="mast"><span class="tag">Skill 实测复盘　/　{e(on)}</span><h1>这套流程能走到哪一步？</h1>
<p>{intro} 开发、回归测试与内部材料编制可以按批次执行。单凭一个方向，无法证明权利归属、开发事实或获得真实签章。</p>{stats(counts(rows))}</div>
<div class="notice"><b>不能用验收数字预测登记结果。</b> 本地检查不登录权利人账号，不涉及签章、正式递交或获证。实际签章页和办理进度请另行核实。</div>
{section(1, "交接证据")}<div class="matrix panel"><div class="line head summary"><span>项目与记录</span><span>列入核对的源文件</span><span>交存页</span><span>说明文档</span><span>操作参考</span></div>
{"".join(overview)}</div><p class="tip box">行数按源文件统计，含空行。交存页按打印结果统计，另受折行、排版与取页范围影响。每轮按对应版本设置执行，窗口与回放次数按实测结果统计。</p>
{section(2, "哪些结果能重现")}<div class="also">{"".join(findings)}</div>
{section(3, "下一批如何减少返工")}<div class="also">{takeaways}</div>
{section(4, "适用范围")}<div class="panel compact"><p>本批只验证了可信的本地静态应用、桌面 Chrome 和当前 Word 环境。模拟缩放无法覆盖所有操作系统设置。原生客户端、服务端、外部硬件和多人协作需要独立的运行证据。</p>
<p>主题调研、业务规则、界面目检和文档内容仍需逐案判断。算式可以检查明细是否相符，但无法替人决定规则和样例是否合理。原版材料工具的确认步骤单独保留，核对包不代替正式手续。</p>{reading}</div>"""
    return render(
        "批量制作可行性", content, aside=link("../" + v.COVER, "返回交接台"), css=STYLE
    )
