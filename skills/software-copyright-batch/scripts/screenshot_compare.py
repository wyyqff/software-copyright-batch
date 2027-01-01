"""Compare two or three explicitly supplied local stills, without opening an application."""

from base64 import b64encode
from html import escape
from io import BytesIO
from itertools import combinations
from pathlib import Path

from batch import checked, need
from delivery import local_folder
import studio_ui as ui


def still(source):
    try:
        from PIL import Image, ImageOps
    except ImportError as exc:
        raise ValueError("实图对照需要 Pillow。也可按相同尺度直接比较原图。") from exc
    path = Path.cwd() / source
    path = checked(local_folder(path.parent), path.name)
    # Raster pixels only, with orientation applied. No EXIF, embedded thumbnails,
    # profile names, paths or source links travel with the review sheet.
    try:
        with Image.open(path, formats=("PNG", "JPEG")) as im:
            need(not getattr(im, "is_animated", False), "对照只接受单帧 PNG 或 JPEG")
            need(
                im.width * im.height <= 32000000,
                "单张图片超过 3200 万像素，改用同尺度的关键窗口",
            )
            with (
                ImageOps.exif_transpose(im) as straight,
                straight.convert("RGBA") as raster,
            ):
                raster.info.clear()
                buf = BytesIO()
                raster.save(buf, "PNG")
                return raster.size, b64encode(buf.getvalue()).decode("ascii")
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("无法读取指定截图，请用本地 PNG 或 JPEG 静态图") from exc


def button(name, symbol, caption, *, group, checked=False):
    icon = ui.icon(symbol, 16) if symbol else ""
    marker = " checked" if checked else ""
    return f'<label><input name="{group}" type="radio" value="{name}"{marker}>{icon}{caption}</label>'


def pair_picker(sizes):
    parts = [button("side", "columns-2", "并排查看", group="mode", checked=True)]
    for (a, size), (b, other) in combinations(sizes.items(), 2):
        if size == other:
            parts.append(button(a + b, "arrow-left-right", f"{a} 与 {b}", group="mode"))
    if len(parts) == 1:
        return '<span class="micro">尺寸不同，保留各图的宽高比并排阅读。</span>'
    return (
        '<fieldset class="segment enhanced"><legend class="sr">并排查看或选择两张同尺寸图滑动对照</legend>'
        + "".join(parts)
        + "</fieldset>"
    )


def image_panel(name, size, png):
    w, h = size
    return (
        f'<figure class="candidate"><figcaption><b>{name}</b>方案 {name} <small>{w} × {h}</small></figcaption>'
        f'<div tabindex="0" role="region" aria-label="方案 {name} 截图，可在原尺寸滚动">'
        f'<img id="picture-{name}" src="data:image/png;base64,{png}" alt="方案 {name} 的完整截图" width="{w}" height="{h}">'
        "</div></figure>"
    )


def build(files, task, blind):
    need(2 <= len(files) <= 3, "请给两张或三张待比较的本地截图")
    goal = task.strip() if task and task.strip() else "对照同一任务的不同界面"
    items = {label: still(path) for label, path in zip("ABC", files)}
    sizes = {k: data[0] for k, data in items.items()}
    panels = "".join(image_panel(key, *item) for key, item in items.items())
    distinct = len({data for size, data in items.values()})
    repeat = (
        '<p class="repeated">有截图的解码画面完全相同，请核对输入。</p>'
        if distinct < len(items)
        else ""
    )
    switch = pair_picker(sizes)
    comparable = len(set(sizes.values())) < len(sizes)
    label = "匿名实图对照" if blind else "实图对照"
    top = ui.topbar("设计评审", badge=label)
    hint = (
        "先看各图。选择同尺寸的两张图，拖动竖线或按方向键看同一位置。"
        if comparable
        else "观察同一对象在各图中的位置和可读性。"
    )
    note = (
        "<noscript>当前以并排模式展示。可切换原尺寸查看各图。</noscript>"
        if comparable
        else ""
    )
    details = (
        f'<header><h1>{escape(goal)}</h1><p class="advice">{hint}</p>{note}{repeat}</header>'
        f'<div class="tools">{switch}'
        '<label class="tool"><input type="checkbox" id="pixels">'
        f"{ui.icon('maximize-2', 16)}原尺寸</label></div>"
    )
    split = ""
    if comparable:
        split = f"""<section id="overlay" hidden aria-label="同位置滑动对比">
<div class="compare-bar">
  <div class="group"><b class="left-key"></b><span>左侧画面</span></div>
  <div class="jump">
    <button type="button" id="show-left">只看左图</button>
    <button type="button" id="reset">{ui.icon("columns-2", 15)}居中</button>
    <button type="button" id="show-right">只看右图</button>
  </div>
  <div class="group"><span>右侧画面</span><b class="right-key"></b></div>
</div>
<div class="stage" role="region" aria-label="原尺寸可滚动" tabindex="0">
  <div class="plane">
    <img class="image-left" alt=""><img class="image-right" alt="">
    <input id="divide" type="range" min="0" max="100" value="50" step="1" aria-label="左图可见百分比">
    <div class="divider"><span>{ui.icon("arrow-left-right", 19)}</span></div>
  </div>
</div>
<p class="prompt">先确认缩放、窗口与数据条件一致。分界线只对照画面，不能证明操作有效。</p>
</section>"""
    page = (
        f'{top}<main class="inspection">{details}<div id="survey" style="--n:{len(items)}">{panels}</div>{split}'
        "<footer>本页已内嵌所选画面。原文件名和照片元数据未写入，画面内的文字与个人信息仍可见。仅供本地评审。</footer></main>"
    )
    return ui.document(
        "实图对照 · " + goal,
        page,
        css=ui.asset("inspect.css"),
        body_class="inspector",
        stills=True,
        script_file="inspect.js" if comparable else None,
    )
