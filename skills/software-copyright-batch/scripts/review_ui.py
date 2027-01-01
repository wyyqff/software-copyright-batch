"""Offline handover pages. Only the installed styles and fixed search code run."""

from base64 import b64encode
from hashlib import sha256
from html import escape
from urllib.parse import quote

import studio_ui as ui


def url(path):
    return quote(path, safe="/-._~")


def link(path, label, style="", *, icon="", anchor=""):
    attr = f' class="{escape(style)}"' if style else ""
    mark = ui.icon(icon, 17) if icon else ""
    fragment = "#" + quote(anchor, safe="") if anchor else ""
    return f'<a href="{url(path)}{fragment}"{attr}>{mark}{escape(str(label))}</a>'


def external(url, label):
    return (
        f'<a href="{escape(url)}" rel="noopener noreferrer" target="_blank" '
        f'aria-label="{escape(label)} 联网查看原文（新标签页）" title="联网查看原文（新标签页）">'
        f"{escape(label)}{ui.icon('arrow-up-right', 15)}</a>"
    )


def section(n, label, extra=""):
    return f'<div class="sub" id="part-{n}"><h2>{escape(label)}</h2>{extra}</div>'


def notice(text, title=""):
    heading = f"<b>{escape(title)}</b> " if title else ""
    return f'<aside class="notice">{ui.icon("circle-alert")}<div>{heading}{escape(text)}</div></aside>'


def _allow(code):
    """Hash the exact UTF-8 text that the HTML parser sees."""
    if not code:
        return "'none'"
    body = code.replace("\r\n", "\n").replace("\r", "\n")
    return "'sha256-" + b64encode(sha256(body.encode()).digest()).decode() + "'"


def render(title, content, *, aside="", css="", js="", layout="", badge=""):
    sheet = ui.asset("studio.css") + ui.asset("handbook.css") + css
    script = f"<script>{js}</script>" if js else ""
    bar = ui.topbar("软件交接册", badge=badge, extra=aside)
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="x-dns-prefetch-control" content="off">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; style-src {_allow(sheet)}; script-src {_allow(js)}; base-uri 'none'; form-action 'none'">
<title>{escape(title)} · 软件交接册</title><style>{sheet}</style></head>
<body id="top" class="{escape(layout)}">{bar}<main>
{content}
<footer><span>{ui.icon("lock-keyhole", 15)}内部核对稿　仅供授权交接</span><a href="#top">回到页首 ↑</a></footer>
</main>{script}{ui.credits()}</body></html>
"""
