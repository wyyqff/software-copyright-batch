"""A local visual bench. Export only identity fields, never the plan or the illustration."""

import json
from html import escape
from urllib.parse import quote

import art
from studio_ui import icon


def theme(surface, ink, main, reverse, error, focus, scale):
    result = dict(zip(art.COLORS, (surface, ink, main, reverse, error, focus), strict=True))
    result.update(zip(art.METRICS, scale, strict=True))
    result["font"] = "Microsoft YaHei UI"
    art.validate(result)
    return result


# Only used in the public demonstration, never chosen for project work.
SAMPLES = {
    "墨绿": theme(
        "#F7F8F5", "#1C302C", "#10614F", "#FFFFFF", "#A12F26", "#126956", (15, 23, 10, 5)
    ),
    "钴蓝": theme("#FFFFFF", "#1B2339", "#2745AE", "#FFFFFF", "#AD2631", "#224DA6", (14, 21, 7, 3)),
    "暗房": theme(
        "#20252C", "#F1F4F2", "#FFC082", "#252525", "#FFADA2", "#9CD4FF", (16, 25, 12, 7)
    ),
}

COLOR_CAPTIONS = dict(
    zip(art.COLORS, ("工作面", "正文", "主操作", "按钮文字", "报错文字", "焦点"), strict=True)
)
LIMITS = {
    "size": ("字号", 11, 24),
    "line": ("行高", 14, 38),
    "gap": ("间距", 0, 28),
    "radius": ("圆角", 0, 20),
}


def pack(data):
    return escape(json.dumps(data, ensure_ascii=False, separators=(",", ":")), quote=True)


def editor(values=None):
    demo = values is None
    if demo:
        values = next(iter(SAMPLES.values()))
    art.validate(values)
    presets = ""
    if demo:
        choices = "".join(
            f'<button type="button" data-sample="{pack(row)}" aria-pressed="{str(i == 0).lower()}">'
            f'<i style="background:{row["primary"]}"></i>{title}</button>'
            for i, (title, row) in enumerate(SAMPLES.items())
        )
        presets = f'<div class="pr-presets" role="group" aria-label="示例外观">{choices}</div>'
    colors = "".join(
        f'<label><input type="color" aria-label="{label}" data-ink="{k}" value="{values[k]}">'
        f"<span>{label}</span></label>"
        for k, label in COLOR_CAPTIONS.items()
    )
    ranges = "".join(
        f'<label><span>{label}</span><input type="range" aria-label="{label}" data-value="{k}"'
        f' min="{min(lo, values[k])}" max="{max(hi, values[k])}" value="{values[k]}">'
        f"<output>{values[k]}</output></label>"
        for k, (label, lo, hi) in LIMITS.items()
    )
    ratios = "".join(
        f'<li data-pair="{fg} {bg}" data-limit="{cut}"><span>{caption}</span>'
        f"<b>{art.contrast(values[fg], values[bg]):.2f}∶1</b></li>"
        for fg, bg, cut, caption in art.PAIRS
    )
    foot = (
        "仅导出样式参数，不包含样画和文字。"
        if demo
        else "只调整工作区试排。导出不改变原规格与已定稿的页面角色。"
    )
    return f"""<div class="pr-editor" data-baseline="{pack(values)}">
      <div class="pr-head"><h2>样式参数</h2><button type="button" data-restore>恢复原值</button></div>
      {presets}
      <div class="pr-colors">{colors}</div>
      <div class="pr-metrics">{ranges}</div>
      <details class="pr-ratios"><summary><span>{icon("circle-check", 16)}<b data-contrast>四组对比合格</b></span>{icon("chevron-down", 16)}</summary>
        <ul>{ratios}</ul>
        <small>用原值判断，文字需达到 4.5∶1，焦点需达到 3∶1。只核这里指定的前景和底色。</small>
      </details>
      <p role="status" data-alert hidden></p>
      <button class="pr-download" type="button" data-save>{icon("download", 17)}导出样式参数</button>
      <small>{foot}</small>
    </div>"""


def panel(values):
    return f"""<aside class="pr-panel" aria-label="调整项目样式">
      <details><summary>{icon("palette", 17)}调样式</summary>{editor(values)}</details>
    </aside>"""


def illustration(index):
    """A printed landscape with registered title, river, receding ridges and ink grain."""
    title, site, date, sky, sun, near, mid, water, sx, sy = (
        (
            "江潮",
            "钱塘江口",
            "九月",
            "#F6DFAC",
            "#E8502E",
            "#103C40",
            "#33797A",
            "#6BA8A1",
            570,
            157,
        ),
        (
            "松岭",
            "黄山西海",
            "十月",
            "#D4E9E4",
            "#F28A3C",
            "#193353",
            "#466C94",
            "#9FBACF",
            635,
            138,
        ),
        (
            "暮汀",
            "鄱阳湖畔",
            "冬月",
            "#FFD7AD",
            "#FFF0BF",
            "#412B47",
            "#995363",
            "#CA8477",
            505,
            184,
        ),
    )[index]
    k = f"pr{index}"
    import random

    rand = random.Random(1498 + index)
    # The horizon is shared so the registration line can be compared between sheets.
    streaks = []
    for _ in range(122):
        x = rand.randrange(730)
        y = rand.randrange(308, 492)
        streaks.append(f"M{x} {y}h{rand.randrange(2, 46)}")
    glints = []
    for y in range(310, 461, 4):
        w = rand.randrange(14, 67)
        glints.append(f"M{sx - w + rand.randrange(-23, 23)} {y}h{2 * w}")
    ridges = []
    for n in range(6):
        # Parallel contours follow the headland, not the trim box.
        ridges.append(f"M-25 {313 + 6 * n}Q110 {313 + 5 * n} 193 {354 + 3 * n}T458 {394 + 5 * n}")
    birds = []
    for dx, dy, scale in [(32, 10, 0.90), (136, -37, 0.48), (-34, 58, 0.36)]:
        birds.append(f"""<g transform="translate({372 + dx + index * 12} {147 + dy}) scale({scale}) rotate(-10)">
          <path d="M-4 2Q-28-42-92-47L-66-33-86-37-57-21-72-25-33-2-5 8Z" fill="{near}"/>
          <path d="M-21 4Q-39-15-65-29Q-31-23-3 0Q33-49 85-46L62-35 80-38 53-22 68-25 31-8 7 6Q1 14-21 4Z" fill="{near}"/>
          <path d="M-47 -23 Q-19-19-4 2Q23-26 54-32L20-4Q6 9-12 7Z" fill="#FFF5D4"/>
          <path d="M-52 16L-8 5Q8 3 17-1L34-3 19 2Q9 11-8 9Z" fill="{near}"/></g>""")
    return f"""<svg viewBox="0 0 740 490" class="pr-art" role="img" aria-label="{site}，{title}，候鸟飞过水面和远山">
    <defs>
      <filter id="{k}grain" x="0" y="0" width="100%" height="100%">
        <feTurbulence type="fractalNoise" baseFrequency=".59" numOctaves="3" stitchTiles="stitch" seed="{16 + index}"/>
        <feColorMatrix type="saturate" values="0"/>
      </filter>
      <pattern id="{k}hatch" width="4" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(32)">
        <path d="M0 0V6" stroke="{sky}" stroke-width=".85" opacity=".48"/>
      </pattern>
    </defs>
    <rect width="740" height="490" fill="{sky}"/>
    <circle cx="{sx}" cy="{sy}" r="94" fill="{sun}"/>
    <path fill="#fff5da" opacity=".65" d="M-30 198H192Q230 184 253 191Q279 169 339 195H422L359 202H171ZM509 99H582Q598 80 640 93Q681 62 726 87L758 91V103Z"/>
    <path fill="{water}" d="M0 254L122 267 188 232 209 235 235 222 289 239 383 192 426 210 459 205 543 250 676 161 740 190V490H0Z"/>
    <path fill="{mid}" d="M0 253L73 235 101 240 146 223 171 225 238 264 297 237 358 253 394 249 488 275 552 241 579 244 629 216 715 204 740 178V298H0Z"/>
    <path fill="url(#{k}hatch)" d="M0 253L73 235 101 240 146 223 171 225 238 264 297 237 358 253 394 249 488 275 552 241 579 244 629 216 715 204 740 178V298H0Z"/>
    <path fill="{sky}" opacity=".8" d="M0 282H740V320H0Z"/>
    <path d="M0 260Q69 252 176 276L311 281 386 298 0 303ZM740 221L702 230 652 257 601 270 586 269 510 285 453 294 740 310Z" fill="{near}"/>
    <path d="{"".join(streaks)}" stroke="{sky}" stroke-width="1.4" opacity=".62"/>
    <path d="{"".join(glints)}" stroke="#FFF0C5" opacity=".92" stroke-width="2.7"/>
    <path d="M0 302C89 294 146 322 209 333S305 377 416 375L509 392Q374 396 335 415T115 455L0 473Z" fill="{near}"/>
    <path d="{"".join(ridges)}" stroke="{water}" fill="none" opacity=".45" stroke-width="1.3"/>
    <path d="M740 361Q696 383 557 406Q350 426 295 441T0 459V490H740Z" fill="{near}"/>
    <path d="M740 369Q661 403 491 427T300 470L4 489H740Z" fill="url(#{k}hatch)"/>
    <g transform="translate(408 336)" fill="{near}"><path d="M-28 1H30L22 6H-19Z"/><path d="M-3-42V0H-5V-42ZM-7-39V-5H-24ZM0-31L17-6H0Z"/><path d="M-16 10H20L-10 13Z"/></g>
    {"".join(birds)}
    <g fill="{near}" font-family="SimSun,Songti SC,serif">
      <text x="44" y="61" font-size="15" letter-spacing="5">山川物候志</text>
      <text x="39" y="165" font-size="102" font-weight="700" letter-spacing="5">{title}</text>
      <text x="48" y="201" font-size="16" letter-spacing="4">{site}　·　{date}</text>
    </g>
    <rect x="263" y="91" width="25" height="49" rx="2" fill="#AD3824"/>
    <g fill="#FFF4D4" font-family="SimSun,serif" font-size="17"><text x="267" y="111">江</text><text x="267" y="131">南</text></g>
    <text x="658" y="448" font-family="Georgia,serif" font-size="24" fill="#fff4d4">0{index + 1}</text>
    <rect width="740" height="490" filter="url(#{k}grain)" opacity=".21" style="mix-blend-mode:multiply"/>
    </svg>"""


def demo(layout=None):
    project = (
        f'<a href="{quote(layout.name)}">用改稿明细试排 {icon("chevron-right", 15)}</a>'
        if layout
        else ""
    )
    pages = [
        ("江潮", "钱塘江口", "江南水系与迁徙鸟类观测特刊"),
        ("松岭", "黄山西海", "徽州山地与云海气象观测特刊"),
        ("暮汀", "鄱阳湖畔", "江湖湿地及越冬候鸟观测特刊"),
    ]
    pieces, pickers = [], []
    for i, (title, loc, long_name) in enumerate(pages):
        pieces.append(
            f'<div class="pr-paper" data-page="{i}"{"" if i == 0 else " hidden"}>{illustration(i)}</div>'
        )
        pickers.append(
            f'<button type="button" data-pick="{i}" data-short="{title}" data-label="0{i + 1} {title} {loc}" data-long="{long_name}" aria-pressed="{str(not i).lower()}"><span>0{i + 1}</span>{title}<i>{loc}</i></button>'
        )
    return f"""
    <div class="pr-top"><div><h1>界面试排</h1><p>用同一份校样，调出能看清原件和操作的工作区。</p></div>
      <div class="pr-tools">
        <label>{icon("text-search", 16)}<input type="checkbox" id="pr-long">长标题</label>
        <label>{icon("columns-2", 16)}<input type="checkbox" id="pr-thin">窄窗口</label>
        <label>{icon("zoom-in", 16)}<input type="checkbox" id="pr-big">大字号</label>
      </div>
    </div>
    <div class="pr-main">
      <div class="pr-object">
        <div class="pr-window">
          <div class="pr-toolbar"><span>{icon("layers", 18)}<b data-name>江潮</b><i>校样</i></span>
            <div><button type="button" id="pr-guides" aria-pressed="true">{icon("scan", 17)}安全线</button>
            <button type="button" class="pr-approve" id="pr-confirm">{icon("check", 17)}标为已核</button></div></div>
          <div class="pr-desk">
            <div class="pr-rule-x"></div><div class="pr-rule-y"></div>
            <div class="pr-sheet">{"".join(pieces)}<i class="pr-trim"></i><span class="pr-marks"></span></div>
          </div>
          <div class="pr-tray">{"".join(pickers)}</div>
        </div>
        <div class="pr-note"><span id="pr-update" role="status">已核 0 / 3　·　试切换校样，检查选中和完成能否分辨。</span>
          <button id="pr-undo" type="button" disabled>{icon("corner-down-left", 15)}撤销</button>
        </div>
      </div>
      <aside>{editor()}</aside>
    </div>
    <div class="pr-how"><span>虚构校样只用于试排。导出的参数可用于网页、WinUI 3 和 WPF。</span>{project}<a href="#atlas">按任务比较操作 {icon("chevron-right", 15)}</a></div>"""
