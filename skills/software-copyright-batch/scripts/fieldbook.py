"""Validate a researcher's original reading notes and render an offline index."""

from datetime import date
from html import escape as e
import ipaddress
import re
import unicodedata
from urllib.parse import urlsplit, unquote, parse_qsl

from batch import need, check_handoff
from scope_review import words
from review_ui import render, external, link, section


def key(raw):
    """Conservative duplicate key. Never follow a link or treat it as instructions."""
    need(
        words(raw)
        and not re.search(r"\s", raw)
        and not re.search(r"[\x00-\x1f\x7f\\]", unquote(raw)),
        "资料网址含空格、反斜线或控制符",
    )
    parsed = urlsplit(raw)
    host = (parsed.hostname or "").casefold().rstrip(".")
    need(
        parsed.scheme in ("http", "https")
        and host
        and "." in host
        and parsed.username is None
        and parsed.password is None
        and parsed.port in (None, 443, 80)
        and not host.endswith((".local", ".localhost", ".internal", ".lan")),
        "请使用可公开访问的网页原文链接",
    )
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        need(
            re.fullmatch(r"[\w.\-]+", host) and not re.search(r"(?:^|\.)\d+$", host),
            "链接域名格式异常",
        )
    else:
        need(address.is_global, "不要交付内部链接")
    path = unquote(parsed.path).rstrip("/")
    need(path or parsed.query, "请定位到具体原文，不能只交网站首页")
    need(
        path.casefold() not in ("/search", "/login", "/signin")
        and not (host in ("baidu.com", "www.baidu.com") and path == "/s"),
        "请使用原文，不能以检索或登录页作为资料",
    )
    need(
        not re.search(
            r"(?:^|[?&;])(?:access_token|id_token|api_key|sessionid|token|password|jwt|signature)=",
            unquote(parsed.fragment),
            re.I,
        ),
        "链接片段带有授权或会话参数",
    )
    query = []
    for name, value in parse_qsl(parsed.query, keep_blank_values=True):
        k = name.casefold()
        need(
            k
            not in (
                "token",
                "access_token",
                "password",
                "apikey",
                "api_key",
                "keyid",
                "signature",
                "auth",
                "sessionid",
                "sid",
                "sign",
                "jwt",
                "id_token",
                "passwd",
                "api-token",
                "session",
                "credential",
            )
            and not k.startswith(("x-amz-", "x-oss-")),
            "链接带有授权或会话参数",
        )
        if k.startswith("utm_") or k in (
            "usercode",
            "gclid",
            "fbclid",
            "spm",
            "ref_src",
        ):
            continue
        query.append((name, value))
    return (
        host.removeprefix("www."),
        path,
        tuple(sorted(query)),
    )


def review(data, minimum):
    need(
        isinstance(data, dict) and set(data) == {"reviewed_on", "entries", "decisions"},
        "研读索引格式不符",
    )
    need(
        0 <= (date.today() - date.fromisoformat(data["reviewed_on"])).days <= 7,
        "本批核对日需在最近七日内",
    )
    rows = data["entries"]
    need(
        type(minimum) is int
        and minimum >= 0
        and isinstance(rows, list)
        and len(rows) >= max(1, minimum),
        "有效原文数量未达到指定要求",
    )
    check_handoff({"manual": data["decisions"]})
    seen = {}
    for i, row in enumerate(rows, 1):
        need(
            isinstance(row, dict)
            and set(row) == {"title", "kind", "area", "url", "observation", "use"}
            and all(map(words, row.values())),
            f"第 {i} 条需逐篇说明来源、发现和处置",
        )
        # Public routing paths such as /index.php/Home/Article/ are not user folders.
        # URLs have their own scheme, host and credential checks below.
        check_handoff({"manual": {k: v for k, v in row.items() if k != "url"}})
        for field in ("url", "title", "observation", "use"):
            val = row[field]
            tag = (
                key(val)
                if field == "url"
                else re.sub(r"\s+", "", unicodedata.normalize("NFKC", val)).casefold()
            )
            prev = seen.get((field, tag))
            need(not prev, f"条目 {prev} 与 {i} 的 {field} 重复，请复核转载和同稿异址")
            seen[field, tag] = i
    decisions = data["decisions"]
    need(isinstance(decisions, list) and decisions, "请说明资料分歧如何影响实际处理")
    seen_questions = set()
    for row in decisions:
        need(
            isinstance(row, dict)
            and set(row) == {"question", "answer", "sources"}
            and words(row["question"])
            and words(row["answer"]),
            "核对意见需有问题和依据",
        )
        question = re.sub(
            r"\s+", "", unicodedata.normalize("NFKC", row["question"])
        ).casefold()
        need(question not in seen_questions, "核对意见的问题重复，请合并处置")
        seen_questions.add(question)
        ids = row["sources"]
        need(
            isinstance(ids, list)
            and ids
            and all(type(i) is int and 1 <= i <= len(rows) for i in ids)
            and len(ids) == len(set(ids)),
            "核对意见的出处需指向不同的有效条目",
        )
    return data


STYLE = """
.topics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.topics article{display:flex;flex-direction:column;gap:10px}
.topics p{flex:1;margin:0;font-size:15px}
.topics nav{display:flex;gap:6px;flex-wrap:wrap;align-items:center;font-size:14px}
.topics nav a{text-decoration:none;font-size:14px;background:var(--tint);padding:3px 9px;border-radius:6px}
.query{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:16px}
.query input,.query select{border:1px solid #a2b6b0;border-radius:7px;padding:8px;background:white;min-height:46px;max-width:100%}
.query input{flex:1 1 210px;padding-left:14px}
.query button{min-height:46px}
.count{margin-left:auto;color:var(--mid);font-size:14px}
.paper{display:grid;grid-template-columns:2.8em 1fr;gap:15px;padding:23px 0;align-items:start;border-top:1px solid var(--line)}
.paper h3{font-size:17px}
.paper .row{align-items:baseline;gap:5px 15px}
.paper p{font-size:15px;margin-top:8px}
.paper p b{font-size:14px;color:var(--green);padding-right:.9em}
.paper a{font-size:13px;color:#476468}
.paper .chip{font-size:13px;color:var(--mid);margin-bottom:4px}
#entries{padding:0 24px}
#entries article:first-child{border:0}
#entries{border-top:1px solid var(--line)}
#no-match{padding:40px 0}
@media(max-width:800px){.topics{grid-template-columns:1fr}.count{margin-left:0}}
@media(max-width:610px){.query{gap:7px}.query input{flex:1 0 100%}.query select{flex:1;width:1em}.paper{display:block}
 .paper .num{display:block;width:auto}.query button{padding:5px 12px}#entries{padding:0 14px}}
"""
SEARCH = """
const items = [...document.querySelectorAll('.paper')];
const byId = id => document.getElementById(id);
const terms = byId('keywords'), kind=byId('kind'), area=byId('area');
const index = items.map(item=>item.textContent.normalize('NFKC').toLowerCase());
function filter(){
 const words=terms.value.trim().normalize('NFKC').toLowerCase().split(/\\s+/);
 let count=0;
 items.forEach((item,i)=>{
  const ok=(!kind.value||item.dataset.kind===kind.value) && (!area.value||item.dataset.area===area.value)
   && words.every(word=>index[i].includes(word));
  item.hidden=!ok;
  if(ok) count++;
 });
 byId('count').textContent='显示 '+count+' / '+items.length+' 篇';
 byId('no-match').hidden=count>0;
}
function reset(){ terms.value=''; kind.value=''; area.value=''; filter(); }
terms.addEventListener('input',filter);
[kind,area].forEach(node=>node.addEventListener('change',filter));
byId('clear').addEventListener('click',()=>{reset();terms.focus();});
function reveal(hash){
 const anchor=byId(hash.slice(1));
 if(anchor && anchor.classList.contains('paper')){
  if(anchor.hidden)reset();
  anchor.focus({preventScroll:true});
  anchor.scrollIntoView({block:'start'});
 }
}
window.addEventListener('hashchange',()=>reveal(location.hash));
document.querySelectorAll('.topics a').forEach(a=>a.addEventListener('click',()=>reveal(a.hash)));
filter();reveal(location.hash);
"""


def page(data, back):
    rows = data["entries"]
    cases = []
    for row in data["decisions"]:
        links = "".join(f'<a href="#ref-{i}">#{i:03}</a>' for i in row["sources"])
        cases.append(
            f'<article class="panel"><h3>{e(row["question"])}</h3><p>{e(row["answer"])}</p><nav>查阅依据 {links}</nav></article>'
        )
    notes = []
    for i, item in enumerate(rows, 1):
        area = e(item["area"])
        kind = e(item["kind"])
        href = external(item["url"], urlsplit(item["url"]).hostname)
        notes.append(f"""<article id="ref-{i}" class="paper" tabindex="-1" data-kind="{kind}" data-area="{area}">
<span class="num">#{i:03}</span><div><div class="row"><div class="chip">{kind}　/　{area}</div>{href}</div>
<h3>{e(item["title"])}</h3><p><b>发现</b>{e(item["observation"])}</p><p><b>处理</b>{e(item["use"])}</p></div></article>""")

    def options(k, label):
        choices = "".join(
            f"<option>{e(v)}</option>" for v in sorted(set(r[k] for r in rows))
        )
        return f'<select id="{k}" aria-label="{label}"><option value="">全部{label}</option>{choices}</select>'

    content = f"""<div class="mast"><span class="tag">截至 {e(data["reviewed_on"])}　/　{len(rows)} 篇研读记录</span>
<h1>软件登记资料研读</h1>
<p>先看本批处理，再按主题检索原文摘要。每篇均附可追溯链接。浏览笔记无需联网，打开外部原文需要联网。</p></div>
<div class="notice">条文需结合有效版本和当次登记系统。高校流程只适用于相关单位，服务商、社区和个人的经验只用来发现问题。资料数量不代表通过概率。</div>
{section(1, "影响本批交接的判断")}<div class="topics">{"".join(cases)}</div>
<div class="sub"><span class="num" aria-hidden="true">02</span><h2>原文与笔记</h2><span class="count" id="count" role="status">共 {len(rows)} 篇</span></div>
<div class="query no-print"><input id="keywords" type="search" aria-label="检索研读记录" placeholder="搜索标题、主题、域名或处置方法">
{options("kind", "来源")}{options("area", "主题")}<button type="button" class="btn" id="clear">清空筛选</button></div>
<div id="entries" class="panel">{"".join(notes)}<p id="no-match" role="status" hidden>没有匹配记录。请简化关键词或清空筛选。</p></div>"""
    return render(
        "登记研读", content, aside=link(back, "返回交接台"), css=STYLE, js=SEARCH
    )
