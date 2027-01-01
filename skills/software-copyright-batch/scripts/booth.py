"""Illustrate the four stages of the existing exhibition-cost lesson. No product screenshot."""

from math import cos, pi, sin


def illustration():
    parts = [
        """<svg class="sb-plan" viewBox="0 0 800 490" role="img" aria-label="虚构示意图。六米宽的展墙开有两米高的门洞，地面为六米乘四米。">
    <defs>
      <linearGradient id="sb-night" x2=".8" y2="1"><stop stop-color="#112635"/><stop offset="1" stop-color="#1E3B4A"/></linearGradient>
      <pattern id="sb-grid" width="52" height="32" patternUnits="userSpaceOnUse"><path d="M0 16 26 0 52 16 26 32Z" stroke="#6e9ca8" fill="none" opacity=".18" stroke-width=".65"/></pattern>
      <linearGradient id="sb-wall" x2="0" y2="1"><stop stop-color="#fcf3da"/><stop offset="1" stop-color="#c2bda7"/></linearGradient>
      <linearGradient id="sb-floor" x2="1" y2=".35"><stop stop-color="#acbdb9"/><stop offset="1" stop-color="#e6e5cd"/></linearGradient>
      <linearGradient id="sb-orange" x2=".3" y2=".9"><stop stop-color="#fa995a"/><stop offset="1" stop-color="#de5928"/></linearGradient>
      <filter id="sb-shade" x="-30%" y="-45%" width="160%" height="200%"><feGaussianBlur stdDeviation="10"/></filter>
    </defs>
    <rect width="800" height="490" fill="url(#sb-night)"/><rect width="800" height="490" fill="url(#sb-grid)"/>
    <g fill="#9cb6be" font-family="Consolas,monospace" letter-spacing="1" font-size="13">
    <text x="28" y="34">A06  /  1 : 50</text><text x="28" y="55" fill="#d5e4e7" style="font-family:inherit">入口侧</text></g>
    <g transform="translate(748 55)" stroke="#a5c3cb" fill="none"><circle r="21" stroke-dasharray="1 4"/><path d="M-7 16 7-16 3 2Z" fill="#e2e8df"/><path d="M-7 16 7-16 -3 -2Z" fill="#a1b4b9"/></g>
    """
    ]
    add = parts.append

    def pt(x, y, z):
        return 306 + 66 * x - 52 * y, 182 + 24 * x + 30 * y - 51 * z

    def points(seq):
        return " ".join("%.2f,%.2f" % pt(*v) for v in seq)

    def poly(seq, fill, extra=""):
        add(f'<polygon points="{points(seq)}" fill="{fill}" {extra}/>')

    def top(x, y, z, w, d, fill, extra=""):
        poly([(x, y, z), (x + w, y, z), (x + w, y + d, z), (x, y + d, z)], fill, extra)

    def front(x, y, z, w, h, fill, extra=""):
        poly([(x, y, z), (x + w, y, z), (x + w, y, z + h), (x, y, z + h)], fill, extra)

    def block(x, y, z, w, d, h, face, side, light):
        front(x, y + d, z, w, h, face)
        poly([(x + w, y, z), (x + w, y + d, z), (x + w, y + d, z + h), (x + w, y, z + h)], side)
        top(x, y, z + h, w, d, light)

    def line(seq, color, width=1, props=""):
        add(
            f'<polyline points="{points(seq)}" fill="none" stroke="{color}" stroke-width="{width}" {props}/>'
        )

    def measure(a, b, offset, label, color):
        x, y = pt(*a)
        xx, yy = pt(*b)
        line([a, b], color, 1.15)
        for u, v in ((x, y), (xx, yy)):
            add(f'<path d="M{u - 4:.2f},{v + 4:.2f}l8 -8" stroke="{color}" stroke-width="1.5"/>')
        add(
            f'<text x="{(x + xx) * 0.5:.2f}" y="{(y + yy) * 0.5 + offset:.2f}" fill="{color}" font-size="16" font-family="Consolas,monospace" font-weight="600" text-anchor="middle">{label}</text>'
        )

    top(0.14, 0.12, -0.31, 6, 4, "#05131b", 'filter="url(#sb-shade)" opacity=".84"')
    block(0, 0, -0.14, 6, 4, 0.14, "#617e89", "#455f68", "url(#sb-floor)")
    add('<g opacity=".48">')
    for j in range(1, 8):
        line([(0, j / 2, 0.01), (6, j / 2, 0.01)], "#899b9a", 0.65)
    for j in range(1, 12):
        line([(j / 2, 0, 0.01), (j / 2, 4, 0.01)], "#899b9a", 0.65)
    add("</g>")
    add('<g class="sb-plane" data-layer="3">')
    top(0, 0, 0.012, 6, 4, "#59dccc", 'stroke="#a4ffff" stroke-width="4" fill-opacity=".32"')
    add("</g>")
    # Art print on the left return wall and two wall lights.
    block(0, 0, 0, 0.13, 3.14, 2.35, "#6d8787", "#b6c5bb", "#f1ecd6")
    for i in range(1, 22):
        y = 3.14 * i / 22
        line([(0.13, y, 0.03), (0.13, y, 2.34)], "#91a7a1", 0.65)
    block(0.14, 1.26, 0.78, 0.035, 1.4, 1.25, "#f0e3c2", "#f6efd7", "#fffbe9")

    def wall(seq, c):
        poly([(0.18, y, z) for y, z in seq], c)

    wall([(1.38, 0.9), (2.54, 0.9), (2.54, 1.9), (1.38, 1.9)], "#1e475b")
    wall(
        [(1.82 + 0.32 * cos(a * pi / 20), 1.51 + 0.33 * sin(a * pi / 20)) for a in range(40)],
        "#fa8a50",
    )
    wall(
        [(1.38, 0.9), (1.38, 1.24), (1.9, 1.15), (2.32, 1.51), (2.54, 1.32), (2.54, 0.9)], "#75b5aa"
    )
    wall([(1.9, 0.9), (2.54, 1.14), (2.54, 0.9)], "#f5d796")
    # Folded panel, a recessed opening and full-height timber slats.
    for n, w in enumerate((1.2, 2.4, 2.4, 1.8)):
        left = 3 - w / 2
        right = 3 + w / 2
        add(f'<g data-drawing="{n}"' + ("" if n == 1 else ' style="display:none"') + ">")
        for start, length in ((0, left), (right, 6 - right)):
            top(start, 0.15, 0.03, length, 0.35, "#68716c", 'opacity=".2"')
            block(start, 0, 0, length, 0.16, 2, "url(#sb-wall)", "#827961", "#efe6ce")
        block(0, 0, 2, 6, 0.16, 1, "#eee6cd", "#968b76", "#fff9e1")
        front(left, 0.16, 0, w, 2, "#102634")
        front(left + 0.035, 0.16, 0.08, w - 0.07, 1.91, "#2e4850")
        front(left + 0.07, 0.16, 0.09, w - 0.2, 1.76, "#193141")
        for k in range(3):
            top(left + 0.04, 0.15 + k * 0.08, 0.065 - k * 0.025, w - 0.08, 0.08, "#e49256")
        for start in (left - 0.075, right):
            block(start, 0.16, 0, 0.075, 0.07, 2.08, "#fa844c", "#c35d33", "#ffba7e")
        block(left, 0.16, 2, w, 0.07, 0.08, "#fc8750", "#ca6734", "#ffb882")
        add('<g class="sb-plane" data-layer="1">')
        line(
            [
                (0, 0.16, 0.03),
                (0, 0.16, 3),
                (6, 0.16, 3),
                (6, 0.16, 0.03),
                (right, 0.16, 0.03),
                (right, 0.16, 2),
                (left, 0.16, 2),
                (left, 0.16, 0.03),
                (0, 0.16, 0.03),
            ],
            "#ed7945",
            3,
        )
        add("</g>")
        for k in range(12):
            block(4.72 + 0.095 * k, 0.16, 0.04, 0.044, 0.057, 2.92, "#b76034", "#794128", "#ecac68")
        for x in (left, right):
            line([(x, 0.22, 0.02), (x, 4.65, 0.02)], "#c96130", 1.4, 'stroke-dasharray="6 4"')
        add('<g data-layer="0">')
        measure((left, 4.48, 0), (right, 4.48, 0), 24, f"{w:.1f} m", "#ffb276")
        add("</g>")
        add("</g>")
    # Wayfinding on the building face and a low product plinth.
    add(
        '<g transform="matrix(1 .3636 0 1 327 82)"><text fill="#1c3842" font-family="Segoe UI, sans-serif" font-weight="750" font-size="34">A06</text><rect y="12" width="59" height="3" fill="#da6e39"/><rect y="23" width="46" height="2" fill="#73817a"/><rect y="31" width="30" height="2" fill="#73817a"/></g>'
    )
    for x in (0.7, 2.35, 4.03):
        block(x, 0.18, 2.71, 0.31, 0.13, 0.058, "#304348", "#273940", "#67756a")
    for x, y, w, d, h in ((0.55, 2.35, 1.18, 0.82, 0.57), (1.32, 3.01, 0.56, 0.56, 0.37)):
        top(x + 0.13, y + 0.05, 0.03, w, d, "#152d35", 'opacity=".23"')
        block(x, y, 0, w, d, h, "#f4ead0", "#bdad93", "#fffae4")
        block(x + 0.095, y + 0.1, h, w * 0.64, d * 0.62, 0.058, "#435763", "#273e4a", "#5e928a")
        block(
            x + 0.135,
            y + 0.12,
            h + 0.058,
            w * 0.37,
            d * 0.47,
            0.045,
            "#d65f2d",
            "#974629",
            "#fa975f",
        )
    # Counter and registration number.
    top(4.3, 2.67, 0.02, 1.4, 0.86, "#314548", 'opacity=".22"')
    block(4.19, 2.57, 0, 1.35, 0.73, 0.81, "url(#sb-orange)", "#a24c2e", "#ffe1a7")
    block(4.15, 2.53, 0.81, 1.43, 0.81, 0.055, "#fef1cb", "#d1c8ae", "#fffee8")
    for i in range(3):
        block(
            4.95,
            2.8,
            0.87 + 0.045 * i,
            0.4,
            0.27,
            0.045,
            "#e8eee2",
            "#a5ae9f",
            ["#698594", "#d06c41", "#3d736c"][i],
        )
    block(4.28, 2.68, 0.86, 0.35, 0.077, 0.35, "#325562", "#2d414b", "#9ebaba")
    add('<g class="sb-plane" data-layer="2">')
    top(4.10, 2.48, 0.89, 1.56, 0.91, "none", 'stroke="#ff9351" stroke-width="3"')
    add("</g>")
    measure((0, 0, 3.38), (6, 0, 3.38), -9, "6.0 m", "#acc7cb")
    measure((6.42, 0, 0), (6.42, 4, 0), 21, "4.0 m", "#acc7cb")
    add("""<g fill="#b1c6cc" font-family="Consolas,monospace" font-size="11">
    <path d="M28 451h88" stroke="#b1c6cc" stroke-width="2"/><path d="M28 447v8m44-8v8m44-8v8" stroke="#b1c6cc"/>
    <text x="28" y="470">0</text><text x="111" y="470">1 m</text></g></svg>""")
    return "".join(parts)
