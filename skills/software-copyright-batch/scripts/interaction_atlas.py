"""Six small, reversible, self-contained demonstrations of the art studies."""

from html import escape

from action_design import STUDIES


def swap(a, b):
    return f'<span class="at-before">{a}</span><span class="at-after">{b}</span>'


def diagram(w, h, description, body):
    return (
        f'<svg role="img" aria-label="{escape(description)}" viewBox="0 0 {w} {h}" '
        f'xmlns="http://www.w3.org/2000/svg">{body}</svg>'
    )


def rail(left, right):
    return f'<div class="at-rail"><span>{left}</span><strong>{right}</strong></div>'


def timeline():
    """Time has a single coordinate space. Only the right edge of clip 2 moves."""
    ruler = "".join(
        f'<path d="M{x * 25 + 10} 24v5" stroke="currentColor"/>'
        for x in range(17)
    )
    ticks = "".join(
        f'<text x="{x * 25 + 10}" y="16" text-anchor="middle">{x}</text>'
        for x in range(0, 17, 4)
    )
    # Illustrative levels only. This drawing contains no audio or timed score.
    levels = (
        4, 9, 20, 17, 27, 8, 17, 2, 6, 20, 24, 16, 29, 21, 18, 9, 7, 5, 9, 4,
        11, 17, 22, 17, 30, 23, 11, 4, 7, 14, 22, 20, 29, 13, 28, 18, 25, 8,
        5, 3, 5, 13, 11, 3, 6, 15, 21, 18, 27, 12, 11, 3, 5, 16, 32, 21, 12,
        17, 29, 21, 7, 11, 6, 3,
    )
    # Draw a dense envelope in signal coordinates, without stretching the ruler.
    samples = [
        min(34, round(level * scale) + (i * 7 % 5))
        for i, level in enumerate(levels)
        for scale in (0.58, 0.96, 0.73)
    ]
    def bars(a, b):
        return "".join(
            f"M{11 + i * 400 / len(samples):.2f} {70 - samples[i]}v{2 * samples[i]}"
            for i in range(a, b)
        )
    wave = bars(0, len(samples))
    highlight = bars(60, 132)
    cutoff = bars(60, 120)

    def region(end, state):
        x = 10 + end * 25
        return f"""<g class="{state}">
          <rect x="135" y="30" width="{x-135}" height="79" fill="var(--wash)"/>
          <rect x="135" y="109" width="{x-135}" height="22" fill="var(--brand)"/>
          <path d="M135 109V30H{x}V109" fill="none" stroke="var(--brand)" stroke-width="2"/>
          <rect x="{x-5}" y="28" width="10" height="12" fill="var(--brand)"/>
          <text x="146" y="125" fill="var(--on)">02</text></g>"""

    end = swap("11", "10")
    duration = swap("6", "5")
    figure = diagram(
        420, 140, "十六秒的波形，橙色选段从第五秒开始，第三段固定从第十一秒开始",
        f"""{ticks}{ruler}
        <path fill="var(--tint)" d="M10 30h400v101H10Z"/>
        {region(11, "at-before")}{region(10, "at-after")}
        <path d="M10 70H410" stroke="#9dbcca" stroke-opacity=".45"/>
        <g stroke="var(--body)" stroke-width="1.52" stroke-linecap="round">
          <path opacity=".72" d="{wave}"/>
          <path class="at-before" stroke="var(--signal)" d="{highlight}"/>
          <path class="at-after" stroke="var(--signal)" d="{cutoff}"/>
          <rect class="at-after" x="261" y="31" width="23" height="76" fill="var(--paper)"/>
        </g>
        <path d="M285 30v101" stroke="currentColor" stroke-dasharray="3 2"/>
        <text x="20" y="125">01</text><text x="295" y="125">03</text>""",
    )
    rows = "".join(
        f'<li><span>0{n}</span><b>{name}</b><span>00:{start} — 00:{stop}</span></li>'
        for n, (name, start, stop) in enumerate(
            [("开场", "00", "05"), ("路口", "05", end), ("过桥", "11", "16")], 1
        )
    )
    return {
        "range": rail("轨道 01　环境声", "16 秒") + figure + rail("路口　05 — " + end + " 秒", duration + " 秒"),
        "cue": rail("片段目录", "03 段") + f'<ol class="at-lines">{rows}</ol>'
        + rail("路口与过桥之间", swap("无间隔", "间隔 1 秒"))
        + '<div class="at-track" aria-hidden="true"><i></i><i></i><i></i></div>',
    }


def compare():
    counts = [("封面", 18, 16), ("扉页", 6, 6), ("插页", 9, 11)]
    rows = "".join(
        f'<tr><th scope="row">{name}</th><td>{a}</td><td>{b}</td>'
        + (f'<td class="at-mark">{b-a:+d}</td>' if a != b else '<td>0</td>') + '</tr>'
        for name, a, b in counts
    )
    return {
        "paired": (
            '<table><caption>印刷清单 · 张' + swap("", "　封面 −2，插页 +2") + '</caption>'
            '<thead><tr><th>部位</th><th>原单</th>'
            '<th>修订</th><th>增减</th></tr></thead>'
            f'<tbody>{rows}</tbody><tfoot><tr><th>总计</th><td>33</td><td>33</td><td>0</td></tr></tfoot></table>'
        ),
        "delta": (
            rail("改稿批注", "2 处变动")
            + '<p class="at-edit">封面改印 <del>18</del> <ins>16</ins> 张</p>'
            + '<details><summary>展开未改的 1 行</summary>扉页保持 6 张</details>'
            + '<p class="at-edit">插页改印 <del>9</del> <ins>11</ins> 张</p>'
            + rail(swap("合计沿用原单", "封面减，插页增"), "33 张")
        ),
    }


def queue():
    state = swap('<em>同名</em>', '<strong>完成</strong>')
    corrected = swap("西区", "西区-2")
    return {
        "inline": (
            rail("导出名称", swap("待处理 1 份", "全部完成"))
            + '<ol class="at-lines"><li><span>01</span><b>东区</b>完成</li>'
            '<li><span>02</span><b>西区</b>完成</li>'
            f'<li class="at-active"><span>03</span><b>{corrected}</b>{state}</li></ol>'
            + rail(swap("重试范围", "本次写入"), "仅 03")
        ),
        "exceptions": (
            rail("例外队列", swap("1 / 1", "剩余 0 份"))
            + '<p class="at-label">03　导出文件</p>'
            + f'<strong class="at-name">{corrected}.pdf</strong>'
            + swap("<em>与 02 同名，未覆盖。</em>", "<strong>已另存，原件未修改。</strong>")
            + '<details><summary>查看已完成的 2 份原文件</summary>01　东区.pdf<br>02　西区.pdf</details>'
        ),
    }


def landscape(portrait):
    w, h = (100, 150) if portrait else (225, 150)
    return diagram(
        w, h, "裁切比例示意",
        f"""<rect width="{w}" height="{h}" fill="#aecfdb"/>
        <circle cx="62" cy="42" r="19" fill="#ffedaf"/>
        <path d="M0 80L37 57L85 85L154 36L225 88V150H0Z" fill="#719daa"/>
        <path d="M0 106L68 85L142 100L225 58V150H0Z" fill="#396878"/>
        <path d="M0 110H225V150H0Z" fill="#254657"/>
        <path d="M33 113L87 113L51 119L81 123L32 136L65 124L41 119Z" fill="#f6bf7c"/>""",
    )


def direct():
    picture = swap(landscape(False), landscape(True))
    size = swap("900 × 600", "600 × 900")
    return {
        "live": (
            rail("最长边 900 px", swap("横向", "纵向"))
            + f'<div class="at-photo">{picture}</div>' + rail("当前预览", size + " px")
        ),
        "proof": (
            rail("生成前校样", "1 份")
            + f'<div class="at-proof"><div class="at-photo">{picture}</div>'
            f'<div>另存为副本<br><b>河岸_900.jpg</b><br>{size} px</div></div>'
            + rail(swap("源图 1200 × 800", "源图 800 × 1200"), "尚未写入")
        ),
    }


def canvas():
    def page(controls):
        def outline(x, state):
            mark = (
                f'<rect x="{x-5}" y="65" width="10" height="10" fill="var(--brand)"/>'
                if controls else ""
            )
            return f"""<g class="{state}">
              <path d="M60 30H{x}V110H60Z" fill="var(--brand)" fill-opacity=".15"
                stroke="var(--brand)" stroke-width="2"/>{mark}</g>"""
        # Two display units per mm, origin at 0. The edge limit is x=312.
        return diagram(
            350, 140, "右侧虚线是安全线，实线是选框，调整时外框不变",
            f"""<rect x="1" y="1" width="348" height="138" fill="var(--soft)" stroke="var(--line)"/>
            <path d="M12 126L85 40L161 96L220 56L338 126Z" fill="var(--blue-bg)"/>
            <circle cx="172" cy="46" r="18" fill="var(--chart-a)"/>
            <path d="M60 30H328V110H60Z" fill="none" stroke="var(--muted)" stroke-dasharray="3 4"/>
            {outline(328, "at-before")}{outline(304, "at-after")}
            <path d="M312 4V136" stroke="currentColor" stroke-width="2" stroke-dasharray="4 3"/>""",
        )
    x = swap("164", "152") + " mm"
    return {
        "handles": (
            rail("原图选框", "安全线 156 mm") + page(True)
            + rail("右边界 " + x, swap("<em>越界 8 mm</em>", "余量 4 mm"))
        ),
        "inspector": (
            rail("边距检查", "单位 mm")
            + f'<div class="at-inspect">{page(False)}<div>右边界 <b>{x}</b><br>安全线 156 mm</div></div>'
            + rail("边界检查", swap("<em>超出 8 mm</em>", "通过，余 4 mm"))
        ),
    }


def form():
    mode = swap("到店取件", "快递寄送")
    last = rail(swap("取件点", "收件地址"), swap("南门店", "<em>请补充地址</em>"))
    return {
        "sections": (
            rail("联系人", "小林") + rail("份数", "12 份") + rail("交付方式", mode)
            + last + rail("待补项目", swap("无", "1 项"))
        ),
        "guided": (
            rail("第 2 步 / 共 3 步", "交付方式") + f'<b class="at-name">{mode}</b>'
            + last + '<details><summary>上一步的内容</summary>小林　12 份</details>'
        ),
    }


# Each switch changes one condition in both alternatives. Keep both cases in
# text as well as graphics so the lesson survives monochrome and small windows.
CASES = {
    "timeline": (timeline, "只改「路口」的结束时间，下一段仍从第 11 秒开始。", "提前 1 秒收尾",
                 "要看相邻声音是否相接，保留连续标尺。按名称查找并改准确时码，事件行更直接。"),
    "compare": (compare, "总数都是 33 张，哪一项少印了两张？", "标出改动",
                "连续复核看双列和总计。少量修订看原文批注，保留展开未改行的入口。"),
    "queue": (queue, "第 03 份与第 02 份同名，只修最后一份。", "另存第 03 份",
              "要看写入范围就保留原表。大量文件中只剩几条失败时，例外队列能省下逐行寻找。"),
    "canvas": (canvas, "把右边界往左移 12 mm，虚线内才可印刷。", "向左移 12 mm",
               "要保住画面构图，直接看选框。对照精确限值时，数值应靠近选区且不挡边界。"),
    "form": (form, "改成寄送后，联系人和份数都应该保留。", "改为快递寄送",
             "短表可直接看出缺项。分步时要能回查上一页，避免重复录入。"),
    "direct": (direct, "最长边固定为 900 px，换图后哪一边会缩短？", "换用竖图",
               "参数轻、可逆时即时预览。要写出文件时，先看到目标名和尺寸再执行。"),
}


def _case(shape):
    draw, task, change, choice = CASES[shape]
    study = STUDIES[shape]
    demos = draw()
    sides = []
    keys = list(study.options)
    for letter, (key, method) in zip("AB", study.options.items(), strict=True):
        sides.append(f"""<figure data-method="{key}">
          <figcaption><span>{letter}</span>{escape(method.name)}</figcaption>
          <div class="at-demo">{demos[key]}</div>
          <p class="at-compact-note">{escape(method.compact)}</p>
        </figure>""")
    return f"""<div class="at-case" data-study="{shape}">
      <div class="at-exercise"><h2>{task}</h2>
      <label><input type="checkbox" class="at-change" aria-controls="at-pair-{shape}">{change}</label></div>
      <div class="at-pair" id="at-pair-{shape}">{''.join(sides)}</div>
      <div class="at-opinion"><b>设计取舍</b><p>{choice}</p></div>
      <details class="at-decision"><summary>查看这组方案的试排命令</summary>
        <p>在技能目录查看比选方法，A 对应 <code>{keys[0]}</code>，B 对应 <code>{keys[1]}</code>。</p>
        <code>python -B scripts/flow.py art --study {shape}</code>
      </details>
    </div>"""


def render():
    """Return an inert, network-free fragment. The tour provides the stylesheet."""
    options = "".join(
        f'<label><input name="at-task" value="{key}" type="radio"'
        f'{" checked" if i == 0 else ""}>{escape(STUDIES[key].task)}</label>'
        for i, key in enumerate(CASES)
    )
    return f"""<div class="atlas">
      <div class="at-head"><div><p>交互设计　/　六类任务示例</p>
      <h1>同一项任务，两种做法</h1></div>
      <label><input id="at-narrow" type="checkbox">模拟窄窗</label></div>
      <fieldset><legend class="sr">选择任务</legend>{options}</fieldset>
      {''.join(_case(shape) for shape in CASES)}
    </div>"""
