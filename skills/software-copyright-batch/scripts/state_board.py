"""Four reversible stages. The tour uses a diagram. A local review uses only its four actual PNGs."""

import base64
import json
from hashlib import sha256
from html import escape
from io import BytesIO
from pathlib import Path

import studio_ui as ui
from batch import checked
from delivery import local_folder
from reuse_review import local
from studio_ui import icon
from transition import TIPS
from window_fit import FitError

TITLES = ("修改前", "修改生效", "无效输入被拒绝", "纠正后")


def attr(value):
    return escape(json.dumps(value, ensure_ascii=False, separators=(",", ":")), quote=True)


def _panel(captures, fields, notes, demo=False):
    text = (
        (
            ("保留初始宽度", "净宽 1.2 米，先看报价。"),
            ("扩大入口", "净宽 2.4 米，饰面减少。"),
            ("输入超出墙宽", "试填 7 米，复核原报价。"),
            ("修正宽度", "改为 1.8 米，重新计价。"),
        )
        if demo
        else (
            ("修改前", "先认清操作对象，找到初始值。"),
            ("修改生效", "查看修改结果、联动值与邻项。"),
            ("无效输入被拒绝", "核对错误提示和上次生效的值。"),
            ("纠正后", "核对新值，再确认受保护项。"),
        )
    )
    steps = "".join(
        f"""<button type="button" class="sb-step" data-step="{n}" aria-pressed="{str(n == 1).lower()}">
        <span class="sb-no">0{n + 1}</span><span><strong>{title}</strong><small>{desc}</small></span>{icon("chevron-right", 16)}</button>"""
        for n, (title, desc) in enumerate(text)
    )
    size_mode = (
        f"""<button type="button" data-zoom aria-pressed="false">{icon("zoom-in", 16)}局部</button>"""
        if not demo
        else ""
    )
    caption = "展位 A06　/　入口与饰面" if demo else "同一对象的四次操作"
    hint = (
        "示例不计入项目实测。切换下方读数，看哪些值要联动，哪些必须保持。"
        if demo
        else "包含原始截图，仅在获准范围内保管。表行号可回查控件，原图才是判断依据。"
    )
    footer = (
        """<a href="#proof">继续试排样式 """ + icon("chevron-right", 15) + """</a>"""
        if demo
        else ""
    )
    extra = (
        """<details class="sb-how"><summary>如何接入自己的实图</summary><p>在本地保留四次操作的原始 PNG 和同名控件表。用本机实际控件标识替换示例标识。</p><code>python -B scripts/flow.py transition $before $after $denied $fixed --offscreen --change main total --keep neighbor --board $out</code><p>示例为 WPF 离屏表。桌面采集表去掉 --offscreen。输出为本地独立网页，含完整截图。</p></details>"""
        if demo
        else ""
    )
    warning = '<span class="sb-rejected">7 米超出墙宽，已保留 2.4 米</span>' if demo else ""
    return f"""
<div class="sb" data-fields="{attr(fields)}" data-example="{int(demo)}">
  <header class="sb-head"><div><h1>交互复盘</h1><p>{"调整展位入口，追踪面积和报价。" if demo else "从结果反查动作，确认改对了对象。"}</p></div>
  <div class="sb-tools">
   <button type="button" data-backward aria-label="上一步">{icon("chevron-right", 16)}</button><span data-order>02 / 04</span>
   <button type="button" data-forward aria-label="下一步">{icon("chevron-right", 16)}</button>
   <button type="button" data-compare aria-pressed="false">{icon("arrow-left-right", 16)}<span>对照上一步</span></button>
  </div></header>
  <div class="sb-layout">
    <div class="sb-board">
     <div class="sb-toolbar"><div>{icon("layers", 17)}<b>{caption}</b></div>
       <div>{size_mode}<button type="button" data-mark aria-pressed="true">{icon("scan", 16)}定位</button></div></div>
     <div class="sb-picture">{captures}{warning}<i class="sb-outline" hidden></i></div>
     <div class="sb-data" aria-label="跟踪字段"></div>
    </div>
    <aside class="sb-track"><div class="sb-sequence"><strong>操作顺序</strong><span>{"虚构样例" if demo else "本地图像"}</span></div>
    <div class="sb-steps">{steps}</div>
    <div class="sb-outcome" role="status"><b></b><p></p></div></aside>
  </div>
  <div class="sb-tail"><span>{icon("circle-help", 16)}{hint}</span>{footer}</div>
  {extra}
  {"".join('<p class="sb-notice">' + escape(n) + "</p>" for n in notes)}
</div>"""


def demo():
    from booth import illustration

    fields = [
        (
            "入口净宽",
            "米",
            ["1.2", "2.4", "2.4", "1.8"],
            "输入宽度不能超过 6 米。被拒绝后应留在同一展位。",
        ),
        (
            "饰面面积",
            "㎡",
            ["15.6", "13.2", "13.2", "14.4"],
            "墙体共 18 平方米，扣除门洞。门洞高 2 米，净宽每增加 0.6 米，饰面减少 1.2 平方米。",
        ),
        (
            "饰面费用",
            "元",
            ["1,560", "1,320", "1,320", "1,440"],
            "单价 100 元/㎡。若报价仍按原面积计费，说明操作没有传到计价环节。",
        ),
        (
            "展台地面",
            "㎡",
            ["24", "24", "24", "24"],
            "只改门洞宽度，展台进深与墙长都没动。地面仍是 6 × 4 米。",
        ),
    ]
    specs = [
        dict(label=k, unit=u, readings=v, hint=h, issues=[], keep=i == 3)
        for i, (k, u, v, h) in enumerate(fields)
    ]
    return _panel(illustration(), specs, [], True)


def write(out, paths, frames, trace, labels, images=None):
    """Embed approved same-stem originals only. Never load scripts or attributes from user data."""
    from visual_report import publish

    try:
        from PIL import Image
    except ImportError:
        raise FitError("本地复盘页需 Pillow 核图。去掉 --board 仍可对照读数。") from None
    if labels and (
        len(labels) != len(trace["fields"]) or any(not k.strip() or len(k) > 36 for k in labels)
    ):
        raise FitError("字段名依次对应 --change 与 --keep，每个名称 1 至 36 字。")
    sources = []
    seen = {}
    image_keys = set()
    repeated = []
    used = 0
    for n, (table, frame) in enumerate(zip(paths, frames)):
        p = Path(table).absolute()
        folder = local(Path(images).absolute() if images else p.parent)
        try:
            png = checked(folder, p.stem + ".png")
        except (OSError, ValueError):
            raise FitError(f"第 {n + 1} 幅缺少可用的同名 PNG。请核对目录。") from None
        metadata = png.stat()
        key = (metadata.st_dev, metadata.st_ino) if metadata.st_ino else png.resolve()
        if key in image_keys:
            raise FitError("四次操作指向同一份图片。请把各自的原始 PNG 放在对应控件表旁。")
        image_keys.add(key)
        used += metadata.st_size
        if used > 48 * 1024 * 1024 or frame.size[0] * frame.size[1] > 40_000_000:
            raise FitError("复盘图超过单图 4000 万像素或四张共 48 MiB 的限制。")
        data = png.read_bytes()
        try:
            with Image.open(BytesIO(data), formats=["PNG"]) as im:
                if im.size != frame.size or getattr(im, "is_animated", False):
                    raise FitError(f"第 {n + 1} 幅需为同名静态 PNG，尺寸与控件表头一致。")
                im.verify()
            with Image.open(BytesIO(data), formats=["PNG"]) as im:
                im.load()
        except (OSError, SyntaxError, Image.DecompressionBombError):
            raise FitError(f"第 {n + 1} 幅 PNG 过大或损坏。") from None
        digest = sha256(data).digest()
        if digest in seen:
            repeated.append(
                f"第 {seen[digest]} 和第 {n + 1} 幅图片文件完全相同。请核对采图时点及错误提示。"
            )
        else:
            seen[digest] = n + 1
        encoded = base64.b64encode(data).decode("ascii")
        sources.append(
            f'<img alt="{TITLES[n]}原图" data-photo="{n}" src="data:image/png;base64,{encoded}"{"" if n == 1 else " hidden"}>'
        )
    fields = []
    locations = [{r.line: r.rect for group in f.controls.values() for r in group} for f in frames]
    for i, item in enumerate(trace["fields"]):
        protected = item["expected"] == "keep"
        boxes = []
        for lookup, lines in zip(locations, item["lines"]):
            boxes.append(lookup[lines[0]] if len(lines) == 1 else None)
        fields.append(
            dict(
                label=labels[i] if labels else ("保持项" if protected else "应变项") + f" {i + 1}",
                issues=[TIPS[k] for k in item["issues"]],
                keep=protected,
                pattern=item["pattern"],
                lines=item["lines"],
                boxes=boxes,
            )
        )
    notes = (
        repeated
        + trace["notes"]
        + [
            "字段字母只表示同一字段的文本是否相同。重复字母不能证明数值或选中对象正确，点选字段复看原图。"
        ]
    )
    page = ui.document(
        "交互复盘 · 四次操作",
        ui.topbar("交互复盘", badge="本地原图")
        + '<main class="sb-main">'
        + _panel("".join(sources), fields, notes)
        + "</main>",
        css=ui.asset("state-board.css"),
        stills=True,
        script_file="state-board.js",
    )
    base = local_folder(Path.cwd() / out)
    base.mkdir(parents=True, exist_ok=True)
    return publish(base, "交互复盘", page)
