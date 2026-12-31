"""Offline handover pages. All scripts and CSS are fixed templates; data stays text."""

from html import escape
from urllib.parse import quote

CSS = """
:root{color-scheme:light;--ink:#152f32;--mid:#4e6467;--line:#d7dfdb;--bg:#f4f6f2;--paper:#fff;
 --green:#0d6359;--accent:#b05c33;--tint:#e4f0eb}
*{box-sizing:border-box}
html{scroll-padding-top:18px}
body{margin:0;color:var(--ink);background:var(--bg);font:16px/1.76 "Microsoft YaHei UI","PingFang SC","Noto Sans CJK SC",sans-serif;
 overflow-wrap:anywhere;font-variant-numeric:tabular-nums}
main{width:min(1216px,92%);margin:auto}
header,footer,.row{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header,footer{border-bottom:1px solid var(--line);padding:16px 0;font-size:14px}
footer{border:0;border-top:1px solid var(--line);color:var(--mid);margin-top:42px;padding-bottom:28px}
.logo{display:flex;gap:12px;align-items:center;font-weight:700;letter-spacing:1px}
.logo svg{width:29px;height:31px;display:block}
.crumb{color:var(--mid);font-size:14px}
a{color:var(--green);text-decoration-thickness:1px;text-underline-offset:4px}
a:hover{color:#872f16}
h1,h2,h3,p,ul,ol{margin:0}h1,h2,h3{text-wrap:pretty;line-height:1.46}
h1{font-size:clamp(28px,3.4vw,44px);letter-spacing:.01em}
h2{font-size:clamp(21px,2.2vw,28px)}
h3{font-size:18px}small{font-size:14px}
h1+p,h2+p,h3+p,p+p{margin-top:9px}
ul,ol{padding-left:1.45em}
li+li{margin-top:6px}
.muted{color:var(--mid)}
.mast{padding:35px 0 26px}
.mast p{max-width:53em;color:var(--mid)}
.tag,.num{font-size:13px;letter-spacing:.6px;font-weight:700;color:var(--green)}
.num{font:600 14px/1.6 Consolas,"SF Mono",monospace;letter-spacing:.4px}
.panel{background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:24px}
.notice{background:#fff6e8;border:1px solid #e7ceb3;color:#6d391b;padding:17px 22px;border-radius:10px;font-size:15px}
.sub{display:flex;align-items:baseline;gap:14px;flex-wrap:wrap;margin:34px 0 15px}
.sub .num{color:var(--accent)}
button,input,select{font:inherit;color:inherit}
button,select{cursor:pointer}
.btn{border:1px solid #b8cdc5;display:inline-flex;justify-content:center;align-items:center;min-height:42px;
 background:var(--paper);padding:6px 15px;border-radius:8px;color:var(--green);text-decoration:none;font-weight:600;font-size:15px}
.btn:hover{border-color:var(--green);background:#f3f8f6;color:var(--green)}
.btn.solid{border-color:var(--green);background:var(--green);color:white}
.btn.solid:hover{background:#10483e}
:focus-visible{outline:3px solid #c46532;outline-offset:4px}
[hidden]{display:none!important}
:target{outline:2px solid #cb7449;outline-offset:4px}
@media(max-width:680px){body{font-size:15px}main{width:min(100% - 32px,1216px)}.panel,.notice{padding:16px}
 .mast{padding:24px 0 15px}.sub{gap:8px;margin:24px 0 12px}header{gap:8px}h3{font-size:17px}}
@media(prefers-reduced-motion:no-preference){a,button{transition:background-color .15s,color .15s,border-color .15s}}
@media print{body{background:#fff;font:11pt/1.6 SimSun,serif}main{width:100%}header,footer,.btn,.no-print{display:none}
 section,li,article,tr{break-inside:avoid}h1,h2,h3{break-after:avoid}a{color:black;text-decoration:none}.panel{padding:12pt}:target{outline:0}}
"""
MARK = """<svg aria-hidden="true" viewBox="0 0 32 34" fill="none"><path d="M2 4h11l4 5h13v20H2z" fill="#0d6359"/>
<path d="M7 14h18M7 19h12M7 24h8" stroke="#f1f7f0" stroke-width="2.2"/>
<path d="M19 4h11" stroke="#b05c33" stroke-width="3"/></svg>"""


def url(path):
    return quote(path, safe="/-._~")


def link(path, label, style=""):
    attr = f' class="{escape(style)}"' if style else ""
    return f'<a href="{url(path)}"{attr}>{escape(str(label))}</a>'


def external(url, label):
    return f'<a href="{escape(url)}" rel="noopener noreferrer" target="_blank">{escape(label)} ↗</a>'


def section(n, label):
    return f'<div class="sub"><span aria-hidden="true" class="num">{n:02d}</span><h2>{escape(label)}</h2></div>'


def render(title, content, *, aside="", css="", js=""):
    text = escape(title)
    script = f"<script>{js}</script>" if js else ""
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{text} · 软件交接册</title><style>{CSS}{css}</style></head>
<body id="top"><main>
<header><div class="logo">{MARK} 软件交接册</div>{aside}</header>
{content}
<footer><span>内部核对稿　仅供授权交接</span><a href="#top">回到页首 ↑</a></footer>
</main>{script}</body></html>
"""
