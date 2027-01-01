"""Validate a researcher's original reading notes and render an offline index."""

import ipaddress
import re
import unicodedata
from datetime import date
from html import escape as e
from urllib.parse import parse_qsl, unquote, urlsplit

import studio_ui as ui
from batch import check_handoff, need
from review_ui import external, link, notice, render, section
from scope_review import words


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
            re.IGNORECASE,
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


SEARCH = """
const byId = id => document.getElementById(id);
byId('filters').hidden = false;
const items = [...document.querySelectorAll('.paper')];
const terms = byId('keywords'), kind=byId('kind'), area=byId('area');
const index = items.map(item=>item.textContent.normalize('NFKC').toLowerCase());
const topics = document.querySelector('.topics'), context = byId('citation');
let visit = null;
function filter(){
 const words=terms.value.trim().normalize('NFKC').toLowerCase().split(/\\s+/);
 let count=0;
 items.forEach((item,i)=>{
  const ok=(!kind.value||item.dataset.kind===kind.value) && (!area.value||item.dataset.area===area.value)
   && words.every(word=>index[i].includes(word));
  const cited=visit && item===visit.target;
  if(cited) byId('outside').hidden=ok;
  item.hidden=!ok && !cited;
  if(ok) count++;
 });
 const label=visit && !byId('outside').hidden ? '匹配 ' : '显示 ';
 byId('count').textContent=label+count+' / '+items.length+' 篇';
 byId('no-match').hidden=count>0;
}
function reset(){ terms.value=''; kind.value=''; area.value=''; filter(); }
terms.addEventListener('input',filter);
[kind,area].forEach(node=>node.addEventListener('change',filter));
byId('clear').addEventListener('click',()=>{reset();terms.focus();});
// Store the specific citation, not just its number. Two questions can share a source.
// Only the ordinary #ref fragment goes into history. Search terms stay in memory.
function cite(event){
 const link=event.currentTarget, target=byId(link.hash.slice(1));
 if(!target || event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
 const saved={link,target,y:window.scrollY,top:topics.scrollTop,
              words:terms.value,kind:kind.value,area:area.value};
 if(visit){
  history.replaceState(null,'',link.hash);
  visit.link.removeAttribute('aria-current');
 }else{
  history.pushState(null,'',link.hash);
 }
 event.preventDefault();
 visit=saved;
 link.setAttribute('aria-current','location');
 byId('question').textContent=link.closest('article').querySelector('h3').textContent;
 target.prepend(context);
 context.hidden=false;
 filter();
 target.focus({preventScroll:true});
 const box=target.getBoundingClientRect();
 if(box.top<byId('filters').getBoundingClientRect().bottom || box.bottom>window.innerHeight){
  target.scrollIntoView({block:'start'});
 }
}
function restore(){
 if(!visit) return;
 const saved=visit;
 visit=null;
 context.hidden=true;
 saved.link.removeAttribute('aria-current');
 terms.value=saved.words;
 kind.value=saved.kind;
 area.value=saved.area;
 filter();
 saved.link.focus({preventScroll:true});
 // Browser history restores the first jump's scroll after popstate. If the
 // reader switched questions, restore the latest citation on the next frame.
 requestAnimationFrame(()=>{
  if(visit) return;
  topics.scrollTop=saved.top;
  window.scrollTo(0,saved.y);
 });
}
topics.querySelectorAll('a').forEach(link=>link.addEventListener('click',cite));
window.addEventListener('popstate',restore);
byId('return-question').addEventListener('click',()=>history.back());
document.addEventListener('keydown',event=>{
 if(visit && event.key==='Escape' && !event.isComposing && visit.target.contains(event.target)) history.back();
});
filter();
"""


def page(data, back):
    rows = data["entries"]
    cases = []
    for row in data["decisions"]:
        links = "".join(
            f'<a href="#ref-{i}">#{i:03}</a>' for i in map(int, row["sources"])
        )
        cases.append(
            f'<article class="panel"><h3>{e(row["question"])}</h3><p>{e(row["answer"])}</p>'
            f'<nav aria-label="查阅依据">查阅依据 {links}</nav></article>'
        )
    notes = []
    for i, item in enumerate(rows, 1):
        area = e(item["area"])
        kind = e(item["kind"])
        # Do not let direct preview calls turn an unreviewed scheme into a link.
        key(item["url"])
        href = external(item["url"], urlsplit(item["url"]).hostname)
        notes.append(f"""<article id="ref-{i}" class="paper" tabindex="-1" data-kind="{kind}" data-area="{area}">
<div class="row"><span class="num">#{i:03}</span><span class="chip">{kind}　/　{area}</span>{href}</div>
<h3>{e(item["title"])}</h3><p><b>发现</b><span>{e(item["observation"])}</span></p>
<p><b>处理</b><span>{e(item["use"])}</span></p></article>""")

    def options(k, label):
        choices = "".join(
            f'<option value="{e(v)}">{e(v)}</option>'
            for v in sorted({r[k] for r in rows})
        )
        return f'<select id="{k}" aria-label="{label}"><option value="">全部{label}</option>{choices}</select>'

    count = f'<span class="count" id="count" role="status">共 {len(rows)} 篇</span><a class="jump" href="#part-1">返回判断</a>'
    scope = "条文需结合有效版本和当次登记系统。高校流程只适用于相关单位，服务商、社区和个人的经验只用来发现问题。"
    content = f"""<div class="mast"><div class="row"><h1>软件登记资料研读</h1>
<span class="micro">{ui.icon("clock-3", 16)}截至 {e(data["reviewed_on"])}</span></div>
<div class="row reading-intro"><p>按问题查看本批处理，点击编号对照研读笔记。笔记可离线检索，点击域名会联网打开原文。</p>
{notice("资料数量不代表通过概率。")}</div></div>
<div class="reading">
<aside class="decisions">{section(1, "影响本批交接的判断", '<a class="jump" href="#part-2">检索笔记</a>')}
<div class="topics" role="region" aria-label="本批判断与依据" tabindex="0">{"".join(cases)}</div></aside>
<section class="library">{section(2, "原文与笔记", count)}
<div class="panel"><div class="query no-print" id="filters" role="search" hidden>
<label>{ui.icon("text-search", 19)}<input id="keywords" type="search" aria-label="检索研读记录" autocomplete="off" spellcheck="false" placeholder="搜索标题、主题、域名或处置方法"></label>
{options("kind", "来源")}{options("area", "主题")}<button type="button" class="btn" id="clear">{ui.icon("list-restart", 16)}清空筛选</button></div>
<div class="source-scope">{ui.icon("circle-help", 16)}<span>{scope}</span></div>
<div id="citation" hidden>
<div><strong id="question"></strong><span id="outside" hidden>此条依据不在当前筛选结果中</span></div>
<button type="button" class="btn" id="return-question">{ui.icon("corner-down-left", 16)}返回原问题</button></div>
<div id="entries" class="panel">{"".join(notes)}<p id="no-match" role="status" hidden>没有匹配记录。请简化关键词或清空筛选。</p></div></div></section></div>"""
    return render(
        "登记研读",
        content,
        aside=link(back, "返回交接台", "tool", icon="folder-open"),
        js=SEARCH,
        layout="reader",
        badge="研读资料",
    )
