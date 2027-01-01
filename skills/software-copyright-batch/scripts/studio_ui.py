"""Shared offline review controls. No task data is used as HTML, SVG or CSS."""

import json
import re
from base64 import b64encode
from functools import lru_cache
from hashlib import sha256
from html import escape as e
from pathlib import Path

from batch import checked, link, need

ASSETS = Path(__file__).resolve().parents[1] / "assets"


@lru_cache(maxsize=1)
def version():
    meta = (
        checked(ASSETS.parent, "SKILL.md")
        .read_text(encoding="utf-8-sig")
        .partition("---")[2]
        .partition("---")[0]
    )
    found = re.search(r'(?m)^  version: "(\d+\.\d+)"$', meta)
    return "V" + found[1] if found else "本机版"


@lru_cache(maxsize=12)
def asset(name):
    need(ASSETS.is_dir() and not link(ASSETS), "请确认技能的 assets 目录已完整安装")
    return checked(ASSETS, name).read_text(encoding="utf-8-sig")


@lru_cache(maxsize=1)
def icons():
    return json.loads(asset("lucide.json"))


def icon(name, size=18):
    """The path fragments are a fixed, reviewed subset of Lucide Static 1.98.0."""
    return (
        f'<svg class="icon" width="{size}" height="{size}" viewBox="0 0 24 24" '
        'aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" '
        f'stroke-linecap="round" stroke-linejoin="round">{icons()[name]}</svg>'
    )


def credits():
    return (
        '<template id="lucide-license">Lucide Static 1.98.0\n'
        + e(asset("lucide-LICENSE.txt"))
        + "</template>"
    )


# Folded proof sheets, drawn specifically for this review surface.
def logo():
    return asset("brand.svg").strip().replace(' xmlns="http://www.w3.org/2000/svg"', "")


def topbar(label, *, badge="", extra=""):
    mark = f'<span class="doc-kind">{e(badge)}</span>' if badge else ""
    return (
        f'<header class="appbar"><div class="brand">{logo()}<strong>{e(label)}</strong>{mark}</div>'
        f'<div class="app-actions">{extra}'
        '<label class="tool" title="切换评审页的明暗外观">'
        '<input type="checkbox" id="night" aria-label="深色外观">'
        f'{icon("moon")}<span class="day-icon">{icon("sun")}</span>'
        '<span class="tool-caption">外观</span></label>'
        "</div></header>"
    )


def document(title, content, *, css="", body_class="", stills=False, script_file=None):
    """Only these shipped, static scripts can be enabled, by their content hashes."""
    safe = e(title)
    images = "data:" if stills else "'self' file:"
    script_policy = ""
    if script_file:
        need(
            (script_file, stills)
            in {
                ("inspect.js", True),
                ("tour.js", False),
                ("reel.js", False),
                ("proofroom.js", False),
                ("state-board.js", True),
            },
            "评审页脚本不适用于此类页面",
        )
        script = asset(script_file).replace("\r\n", "\n")
        if script_file == "tour.js":
            for name in ("proofroom.js", "state-board.js"):
                script += "\n" + asset(name).replace("\r\n", "\n")
        code = b64encode(sha256(script.encode()).digest()).decode("ascii")
        script_policy = f" script-src 'sha256-{code}';"
        content += f"<script>{script}</script>"
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src {images};{script_policy} base-uri 'none'; form-action 'none'">
<title>{safe}</title><style>{asset("studio.css")}{css}</style></head>
<body class="{e(body_class)}">{content}{credits()}</body></html>"""
