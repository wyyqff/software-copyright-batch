"""Export a local DESIGN.md and opt-in semantic values, never a product or a theme guess."""

import argparse
import json
import os
import re
import unicodedata
from dataclasses import dataclass
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

import action_design
from batch import checked, digest, link, need, slug

PLATFORMS = {"web": "网页", "windows": "Windows · WinUI 3", "wpf": "Windows · WPF", "service": "服务客户端"}
DESKTOP = {"windows", "wpf"}
COLORS = ("surface", "on_surface", "primary", "on_primary", "error", "focus")
METRICS = ("size", "line", "gap", "radius")
# These are the actual foreground/background pairs specified below, not
# a claim about arbitrary backgrounds, states or the rendered application.
PAIRS = (
    ("on_surface", "surface", 4.5, "正文"),
    ("on_primary", "primary", 4.5, "主操作文字"),
    ("error", "surface", 4.5, "错误文字"),
    ("focus", "surface", 3, "焦点外框"),
)


def contrast(a, b):
    """WCAG 2.2 relative luminance, with no rounding at the pass threshold."""

    def luminance(value):
        def channel(i):
            c = int(value[i : i + 2], 16) / 255
            return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

        return 0.2126 * channel(1) + 0.7152 * channel(3) + 0.0722 * channel(5)

    dark, light = sorted((luminance(a), luminance(b)))
    return (light + 0.05) / (dark + 0.05)


def validate(identity):
    """Accept one designer-chosen palette, one local face and concrete metrics."""
    keys = (*COLORS, "font", *METRICS)
    need(
        isinstance(identity, dict) and set(identity) == set(keys),
        "visual.identity 请只填写 " + "、".join(keys),
    )
    for key in COLORS:
        value = identity[key]
        need(
            isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value),
            f"identity.{key} 须为不透明的 #RRGGBB",
        )
    for fg, bg, limit, title in PAIRS:
        ratio = contrast(identity[fg], identity[bg])
        need(
            ratio >= limit,
            f"{title} {fg} 与 {bg} 对比度 {ratio:.4f}，须达到 {limit}，按未舍入值核对",
        )
    font = identity["font"]
    need(
        isinstance(font, str)
        and font == font.strip()
        and re.fullmatch(r"[\w -]{1,100}", font)
        and any(c.isalnum() for c in font),
        "identity.font 填单个本机字体名，只用文字、数字、空格、下划线或短横线",
    )
    for key in METRICS:
        need(
            type(identity[key]) is int and 0 <= identity[key] <= 4096,
            f"identity.{key} 须为 0 至 4096 的整数",
        )
    need(0 < identity["size"] <= identity["line"], "字号须为正，行高不能小于字号")


TYPE_ROLES = {
    "title": "页面标题",
    "heading": "分组标题",
    "metric": "关键数值",
    "caption": "辅助说明",
}
WEIGHTS = {400: "Normal", 500: "Medium", 600: "SemiBold", 700: "Bold"}
STATE_MARKS = {
    "selected": "●",
    "warning": "!",
    "success": "✓",
    "error": "×",
    "info": "i",
}


@dataclass(frozen=True)
class Role:
    name: str
    values: dict
    page: str = ""
    index: int = 0

    @property
    def key(self):
        return f"page-{self.index}-{self.name}" if self.index else self.name

    @property
    def resource(self):
        return "Scb" + self.key.title().replace("-", "")

    @property
    def text(self):
        return self.name in TYPE_ROLES

    @property
    def label(self):
        return STATE_MARKS[self.name] + " " + self.values["label"]


def _check_role(name, values):
    if name in TYPE_ROLES:
        need(
            set(values) == {"size", "line", "weight"}
            and all(type(number) is int for number in values.values())
            and 0 < values["size"] <= values["line"] <= 4096
            and values["weight"] in WEIGHTS,
            f"{name} 须填正整数字号 size、行高 line（不小于字号）和字重 weight（400、500、600、700）",
        )
        return
    need(
        set(values) == {"ink", "fill", "label"}
        and all(
            isinstance(values[k], str) and re.fullmatch(r"#[a-fA-F0-9]{6}", values[k])
            for k in ("ink", "fill")
        ),
        f"{name} 须填文字色 ink、底色 fill（#RRGGBB）和状态文字 label",
    )
    need(
        contrast(values["ink"], values["fill"]) >= 4.5,
        f"{name} 文字与底色对比度须达到 4.5",
    )
    label = values["label"]
    need(
        isinstance(label, str)
        and label == label.strip()
        and re.fullmatch(r"[\w ！？，、（）·-]{1,36}", label)
        and any(c.isalnum() for c in label),
        f"{name} 需给出简短可见的状态文字，不含标记、链接或控制字符",
    )


def validate_roles(visual):
    """Resolve small, explicit page differences once for all three export targets."""
    if "roles" not in visual:
        return []
    validate(visual.get("identity"))
    roles, pages = visual["roles"], visual.get("pages", {})
    need(
        isinstance(roles, dict) and set(roles) <= {"type", "states", "pages"},
        "visual.roles 只填写 type、states 和可选的 pages",
    )
    overrides = roles.get("pages", {})
    need(
        isinstance(pages, dict)
        and isinstance(overrides, dict)
        and set(overrides) <= set(pages),
        "roles.pages 须引用 visual.pages 中的页面",
    )
    result, defaults = [], {}

    def add(block, page="", index=0):
        need(
            isinstance(block, dict) and block and set(block) <= {"type", "states"},
            "每组角色至少定义一项排版或状态",
        )
        for group, allowed in (("type", TYPE_ROLES), ("states", STATE_MARKS)):
            if group not in block:
                continue
            entries = block[group]
            need(
                isinstance(entries, dict) and entries and set(entries) <= set(allowed),
                f"roles.{group} 可选 " + "、".join(allowed),
            )
            for name in allowed:
                if name not in entries:
                    continue
                values = entries[name]
                need(isinstance(values, dict) and values, f"请填写 {name} 的具体样式")
                if index:
                    need(name in defaults, f"{name} 须先在全局定义")
                    values = defaults[name] | values
                    need(values != defaults[name], f"请去掉 {page} 中未变化的 {name}")
                else:
                    defaults[name] = values
                _check_role(name, values)
                result.append(Role(name, values, page, index))

    add({k: v for k, v in roles.items() if k != "pages"})
    for index, page in enumerate(pages, 1):
        if page in overrides:
            need(isinstance(page, str) and page.strip(), "请核对覆盖页名称")
            add(overrides[page], page, index)
    return result


def role_preview(visual):
    """Non-blind specimen. Only fixed style names and validated values enter inline CSS."""
    roles = validate_roles(visual)
    if not roles:
        return ""
    identity = visual["identity"]
    font = escape(identity["font"])
    css = (
        f"background:{identity['surface']};color:{identity['on_surface']};"
        f"font:{identity['size']}px/{identity['line']}px &quot;{font}&quot;,sans-serif;"
        f"padding:1rem;border-radius:{identity['radius']}px;overflow-wrap:anywhere;"
        "display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,21rem),1fr));"
        "gap:1.5rem 2rem;align-items:start;min-width:0;overflow:auto"
    )
    rows = [f'<section class="scb-role-preview" style="{css}" aria-label="角色试排">']
    current = None
    digits = "（示例数字）" if any(r.name == "metric" for r in roles) else ""
    for role in roles:
        if role.index != current:
            if current is not None:
                rows.append("</div>")
            current = role.index
            heading = (
                f"局部调整　{escape(role.page)}"
                if current
                else "共用字阶与状态" + digits
            )
            rows.append(
                '<div style="display:grid;gap:.75rem;min-width:0">'
                f'<strong style="padding-bottom:.65rem;border-bottom:1px solid {identity["on_surface"]}33">'
                f"{heading}</strong>"
            )
        v = role.values
        if role.text:
            sample = {
                "title": role.page or next(iter(visual.get("pages", {})), "工作台"),
                "heading": "分组标题",
                "caption": "显示单位与取值范围",
                "metric": "−1,208.50",
            }[role.name]
            style = (
                f"font-size:{v['size']}px;line-height:{v['line']}px;"
                f"font-weight:{v['weight']}"
            )
            if role.name == "metric":
                style += ";font-variant-numeric:tabular-nums"
            note = (
                f"{TYPE_ROLES[role.name]}　{v['size']}/{v['line']}　字重 {v['weight']}"
            )
        else:
            sample = role.label
            style = f"color:{v['ink']};background:{v['fill']};padding:.25em .55em"
            note = f"{v['ink']} / {v['fill']}　{contrast(v['ink'], v['fill']):.2f}∶1"
        rows.append(
            '<div style="display:flex;flex-wrap:wrap;align-items:center;'
            'justify-content:space-between;gap:.35rem 1rem">'
            f'<span style="{style}">{escape(sample)}</span>'
            f'<span style="font-size:.875em;font-variant-numeric:tabular-nums">{note}</span></div>'
        )
    rows.append("</div></section>")
    return "".join(rows)


def _plain(value):
    """One literal line of design notes. Do not turn plan text into markup or refs."""
    if not value:
        return ""
    need(isinstance(value, str), "界面方向、页面名和说明须为文字")
    line = " ".join(value.split())
    line = "".join(c for c in line if not unicodedata.category(c).startswith("C"))
    line = re.sub(r"(?i)(?:\w+://|mailto:|www\.)[^\s，。；）]+", "（链接略）", line)
    return line.translate(_LITERAL)


_LITERAL = str.maketrans({c: chr(ord(c) + 0xFEE0) for c in r"\`<>[]{}@|*&~#!_$"})


def _front(name, values, roles=()):
    header = ["---", "version: alpha", "name: " + json.dumps(name, ensure_ascii=False)]
    if values:
        header.append("colors:")
        for key in COLORS:
            header.append(f'  {key.replace("_", "-")}: "{values[key]}"')
        for role in roles:
            if not role.text:
                for part in ("ink", "fill"):
                    header.append(f'  {role.key}-{part}: "{role.values[part]}"')
        header.extend(
            [
                "typography:",
                "  body:",
                f'    fontFamily: "{values["font"]}"',
                f"    fontSize: {values['size']}px",
                f"    lineHeight: {values['line']}px",
            ]
        )
        for role in roles:
            if role.text:
                header.extend(
                    [
                        f"  {role.key}:",
                        f'    fontFamily: "{values["font"]}"',
                        f"    fontSize: {role.values['size']}px",
                        f"    lineHeight: {role.values['line']}px",
                        f"    fontWeight: {role.values['weight']}",
                    ]
                )
        header.extend(
            [
                "spacing:",
                f"  gap: {values['gap']}px",
                "rounded:",
                f"  control: {values['radius']}px",
                "components:",
                "  workspace:",
                '    backgroundColor: "{colors.surface}"',
                '    textColor: "{colors.on-surface}"',
                '    typography: "{typography.body}"',
                "  button-primary:",
                '    backgroundColor: "{colors.primary}"',
                '    textColor: "{colors.on-primary}"',
                '    rounded: "{rounded.control}"',
                "  error-message:",
                '    backgroundColor: "{colors.surface}"',
                '    textColor: "{colors.error}"',
                "  focus-ring:",
                '    backgroundColor: "{colors.focus}"',
            ]
        )
        for role in roles:
            if not role.text:
                header.extend(
                    [
                        f"  state-{role.key}:",
                        f'    backgroundColor: "{{colors.{role.key}-fill}}"',
                        f'    textColor: "{{colors.{role.key}-ink}}"',
                    ]
                )
    return "\n".join([*header, "---"])


# Relationships survive a change of palette. Do not transfer sample text,
# identifiers, project paths or screenshots into a reusable design document.
PATTERNS = {
    "path": "横纵轴等比例显示，逐行连接同一连续段的点。保留断点和点标识，换条件时固定范围。",
    "list": "把标识和正文首行对齐，换行缩进正文。状态紧跟对象，选中和键盘焦点要能区分。",
    "timeline": "同一时间用同一标尺。分清当前点与所选范围，密集处另列索引，不改变时间间隔。",
    "compare": "让原值与修订值按同一标识对齐。保留完整上下文，只强调实际变化的字符。",
    "bars": "从共同零点绘制正负值，明确单位，保留可读数字。相邻表格按标识联动，不能只靠行号。",
    "detail": "沿用主区选择。切换后立即更新依据，缺失时明确标出，不能继续展示上一条。",
    "table": "保留列名和单位。连续核对时保证标识可见，优先为有效区别而非相同前缀留宽。",
}


def component_rules(visual, selected):
    """Infer layout guidance from selected region roles, never from arbitrary sample cells."""
    specimen = visual.get("specimen")
    if not selected or not isinstance(specimen, dict) or not specimen.get("views"):
        return []
    from visual_plan import tracks

    views = specimen["views"]
    need(isinstance(views, dict), "请核对 visual.specimen.views")

    def names(key):
        return list(
            dict.fromkeys(area for row in tracks(selected[key]) for area in row)
        )

    large, small = names("grid"), names("compact")
    rules = []
    for area in dict.fromkeys(large + small):
        data = views.get(area, {})
        need(
            isinstance(data, dict) and isinstance(data.get("kind", "table"), str),
            "请核对布局的视图类型",
        )
        kind = data.get("kind", "table")
        need(kind in PATTERNS, "请核对布局的视图类型")
        direction = PATTERNS[kind]
        if kind == "path" and (data.get("ranges") or data.get("links")):
            direction += (
                " 把两种条件的完整范围画在相同标尺上。"
                "图例说明范围与单位，假设连线用虚线单列，不能写入原始分段。"
            )
        if kind == "detail" and "pair" in data:
            direction += " 两份依据地位相同，只突出分歧，不用正误色代替人工判断。"
        rules.append((_plain(area), direction))
    if "change" in specimen:
        rules.append(
            (
                "切换条件",
                "用同一标识保留当前对象。只更新受影响的值，复核未改记录。两次比较固定刻度和顺序。",
            )
        )
    collapsed = [_plain(area) for area in large if area not in small]
    if collapsed:
        rules.append(
            (
                "窄窗返回",
                "收起"
                + "、".join(collapsed)
                + "时，给出找回入口，返回后保留当前对象、焦点和工作位置。",
            )
        )
    return rules


def _role_notes(roles, windows):
    yield "## 角色与页面差异"
    yield (
        "页面只改列出的角色，未列出项沿用共用定义。"
        "状态需显示文字和标记，图形不可只靠颜色传达区别。"
    )
    if windows:
        yield "字阶引用 TextBlock 样式。状态文字引用 Label，前景和容器背景分别引用 Ink 与 Fill。"
    else:
        yield "把页面类放在相应容器，子项继续用共用类名。状态文字写入元素正文，标记由样式提供。"
    current = None
    for role in roles:
        if current != role.index:
            current = role.index
            if not current:
                yield "### 共用定义"
            else:
                scope = f"ScbPage{current}" if windows else f".scb-page-{current}"
                yield f"### {_plain(role.page)}　{scope}"
        v = role.values
        key = role.resource if windows else ".scb-" + role.name
        if role.text:
            yield (
                f"{key}　{TYPE_ROLES[role.name]}，字号 {v['size']}，"
                f"行高 {v['line']}，字重 {v['weight']}。"
            )
        else:
            yield (
                f"{key}　{_plain(role.label)}，文字 {v['ink']}，底色 {v['fill']}，"
                f"对比度 {contrast(v['ink'], v['fill']):.2f}∶1。"
            )


def _guide(spec, visual, values, platform, fit, roles=(), actions=None):
    name = _plain(spec.get("name")) or _plain(spec["topic"])
    need(name, "请核对项目名或选题")
    lines = [
        _front(name, values, roles),
        f"# {name}",
        "## Overview",
        PLATFORMS[platform],
    ]

    def note(title, value):
        sentence = _plain(value)
        if sentence:
            lines.append(f"**{title}**　{sentence}")

    note("选题", spec["topic"])
    note("设计方向", spec.get("design"))
    note("取舍", visual.get("reason"))
    if not values:
        lines.extend(
            [
                "现有方向尚未指定数值。以下仅整理已写明的设计决定，不生成平台样式。",
                (
                    "在 spec.json 的 visual.identity 填入本项目实选的数值。"
                    "用 surface 与 on_surface 表示工作面和正文，primary 与 on_primary 表示主操作底色和文字，"
                    "另填 error 文字色、focus 外框色。六色写成 #RRGGBB。"
                    "font 用本机字体名，size、line、gap、radius 依次填字号、行高、组内间距和控件圆角整数。"
                ),
            ]
        )
    if values or visual.get("color"):
        lines.append("## Colors")
        note("用色", visual.get("color"))
    if values:
        pairs = [
            f"{title} {contrast(values[fg], values[bg]):.2f}∶1"
            for fg, bg, _, title in PAIRS
        ]
        lines.append("指定纯色配对的对比度为" + "，".join(pairs) + "。")
        lines.append(
            "焦点外框画在工作面上，和主操作底色之间留出工作面间隔。"
            "若靠填充辨认按钮，另核按钮与相邻背景的边界。"
        )
    if values or visual.get("type"):
        lines.append("## Typography")
        note("排版", visual.get("type"))
        if values:
            lines.append(
                f"正文采用 {values['font']}，字号 {values['size']}，行高 {values['line']}。"
            )
    lines.append("## Layout")
    note("布局", spec.get("layout"))
    selected = None
    choice = visual.get("choice")
    if choice is not None:
        options = visual.get("options")
        need(
            type(choice) is int
            and isinstance(options, list)
            and 1 <= choice <= len(options)
            and isinstance(options[choice - 1], dict),
            "请核对 visual.choice 和对应方案",
        )
        selected = options[choice - 1]
        note("常规窗口", selected.get("grid"))
        note("窄窗口", selected.get("compact"))
        note("方案得失", selected.get("tradeoff"))
        if fit:
            lines.extend(fit.notes(_plain, platform in DESKTOP))
    # Preserve task vocabulary at design handoff. Never include outcome
    # values, source links or raw material from the trial.
    if platform in DESKTOP and spec.get("policy") == "utility-1":
        from utility_depth import ROLES

        cover = spec.get("capabilities", {}).get("coverage", {})
        if isinstance(cover, dict) and all(cover.get(k) for k in ROLES):
            lines.append("### Windows 工作区")
            note(
                "首屏",
                f"从「{cover['input']}」开始，当前对象和「{cover['decision']}」的依据同屏。把强调色留给下一项决定。",
            )
            note(
                "纠错",
                f"在「{cover['exception']}」发生处提供「{cover['correct']}」，保留相邻项，修正后焦点回到原对象。",
            )
            note(
                "退路",
                f"执行前看清「{cover['protect']}」的范围，执行后让「{cover['undo']}」始终可达。",
            )
            note(
                "结果",
                f"「{cover['handoff']}」的产物要能接着用于「{cover['reuse']}」。不要用成功提示代替结果。",
            )
            note(
                "贴靠与恢复",
                "缩窄时先折叠次要命令，保留差异、选区和主操作。恢复后复看未提交编辑、焦点与滚动位置。",
            )
    note("间距", visual.get("spacing"))
    if values:
        lines.extend(
            [
                f"组内间距 {values['gap']}。尺寸在网页按 CSS 像素、在 Windows 按有效像素使用。",
                "## Shapes",
                f"控件圆角半径 {values['radius']}。",
            ]
        )
    if visual.get("feedback"):
        lines.append("## Motion & Micro-interaction")
        note("操作反馈", visual["feedback"])
    pages, dialogs = visual.get("pages", {}), visual.get("dialogs", [])
    need(isinstance(pages, dict) and isinstance(dialogs, list), "请核对页面与弹窗清单")
    rules = component_rules(visual, selected)
    if pages or dialogs or values or rules or actions:
        lines.append("## Components")
        if values:
            lines.append("正文与错误提示均置于工作面。主操作使用成对的底色和文字色。")
        for area, direction in rules:
            note(area, direction)
        for page, focus in pages.items():
            note(_plain(page), focus)
        if dialogs:
            note("弹窗", "、".join(_plain(label) for label in dialogs))
        lines.extend(action_design.notes(actions, visual, platform in DESKTOP, _plain, wpf=platform == "wpf"))
    if roles:
        lines.extend(_role_notes(roles, platform in DESKTOP))
    return "\n\n".join(lines) + "\n"


def css(values):
    """Custom properties shared by the design board and the web export."""
    validate(values)
    rows = [":root {"]
    for key in COLORS:
        rows.append(f"  --scb-{key.replace('_', '-')}: {values[key]};")
    rows.append(f'  --scb-font: "{values["font"]}";')
    for key in METRICS:
        rows.append(f"  --scb-{key}: {values[key]}px;")
    return "\n".join([*rows, "}", ""])


def _role_css(roles):
    """Page classes set inherited variables. Only the global roles emit selectors."""
    groups = {}
    rules = []
    for role in roles:
        scope = f".scb-page-{role.index}" if role.index else ":root"
        declarations = groups.setdefault(scope, [])
        name = role.name
        prefix = f"--scb-{name}-"
        for part in ("size", "line", "weight") if role.text else ("ink", "fill"):
            unit = "px" if part in ("size", "line") else ""
            declarations.append(f"  {prefix}{part}: {role.values[part]}{unit};")
        if role.index:
            continue
        if role.text:
            rules.extend(
                [
                    f".scb-{name} {{",
                    f"  font: var({prefix}weight) var({prefix}size)/var({prefix}line) var(--scb-font), sans-serif;",
                ]
            )
            if name == "metric":
                rules.append("  font-variant-numeric: tabular-nums;")
            rules.append("}")
        else:
            rules.extend(
                [
                    f".scb-{name} {{",
                    f"  background-color: var({prefix}fill);",
                    f"  color: var({prefix}ink);",
                    "}",
                    f'.scb-{name}::before {{ content: "{STATE_MARKS[name]}"; margin-inline-end: .4em; }}',
                ]
            )
    blocks = [
        scope + " {\n" + "\n".join(lines) + "\n}" for scope, lines in groups.items()
    ]
    return "\n".join(["", *blocks, *rules, ""])


def _role_xaml(role, *, scalar="x"):
    key, v = role.resource, role.values
    if not role.text:
        return [
            f'  <SolidColorBrush x:Key="{key}Ink" Color="{v["ink"]}"/>',
            f'  <SolidColorBrush x:Key="{key}Fill" Color="{v["fill"]}"/>',
            f'  <{scalar}:String x:Key="{key}Label">{escape(role.label)}</{scalar}:String>',
        ]
    rows = [
        f'  <Style x:Key="{key}" TargetType="TextBlock">',
        '    <Setter Property="FontFamily" Value="{StaticResource ScbFont}"/>',
        f'    <Setter Property="FontSize" Value="{v["size"]}"/>',
        f'    <Setter Property="FontWeight" Value="{WEIGHTS[v["weight"]]}"/>',
        f'    <Setter Property="LineHeight" Value="{v["line"]}"/>',
        '    <Setter Property="LineStackingStrategy" Value="BlockLineHeight"/>',
    ]
    if role.name == "metric":
        rows.append(
            '    <Setter Property="Typography.NumeralAlignment" Value="Tabular"/>'
        )
    return [*rows, "  </Style>"]


def _xaml(values, fit=None, roles=(), actions=None, *, wpf=False):
    scalar = "sys" if wpf else "x"
    system = ' xmlns:sys="clr-namespace:System;assembly=mscorlib"' if wpf else ""
    rows = [
        '<ResourceDictionary xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"',
        f'    xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"{system}>',
    ]
    for key in COLORS:
        token = key.title().replace("_", "")
        rows.append(f'  <SolidColorBrush x:Key="Scb{token}" Color="{values[key]}"/>')
    rows.append(f'  <FontFamily x:Key="ScbFont">{values["font"]}</FontFamily>')
    for key in METRICS:
        kind = "CornerRadius" if key == "radius" else f"{scalar}:Double"
        rows.append(f'  <{kind} x:Key="Scb{key.title()}">{values[key]}</{kind}>')
    for role in roles:
        rows.extend(_role_xaml(role, scalar=scalar))
    if actions:
        rows.extend(action_design.xaml(actions, wpf=wpf))
    if fit:
        rows.extend(fit.resources(scalar=scalar))
    return "\n".join([*rows, "</ResourceDictionary>", ""])


def render(spec, platform="web", *, require_actions=False):
    """Select only reusable directions. Never copy samples, peer URLs or benchmark inputs."""
    need(platform in PLATFORMS, "请选择 web、windows、wpf 或 service")
    visual = spec.get("visual", {})
    need(isinstance(visual, dict), "visual 应为对象")
    values = visual.get("identity")
    if "identity" in visual:
        validate(values)
    import adaptive

    fit = adaptive.derive(visual)
    roles = validate_roles(visual)
    actions = action_design.resolve(visual)
    if require_actions or "market" in spec:
        need(
            values and actions,
            "请按 references/art.md 补齐 visual.identity 和 visual.interaction",
        )
    files = {"DESIGN.md": _guide(spec, visual, values, platform, fit, roles, actions)}
    if values:
        if actions:
            files["Commands.html"] = action_design.board(actions, css(values))
        if platform in DESKTOP:
            files["Tokens.xaml"] = _xaml(values, fit, roles, actions, wpf=platform == "wpf")
        else:
            files["tokens.css"] = css(values) + ("\n" + fit.css() if fit else "")
            if roles:
                files["tokens.css"] += _role_css(roles)
            if actions:
                files["tokens.css"] += action_design.COMMAND_CSS
    return files


def _directory(path):
    need(path.is_dir() and not link(path), "只接受已存在的真实目录，禁止链接或目录联接")


def export(work, key, platform="web", *, require_actions=False):
    """Publish an immutable directory in the selected plan, not in the application."""
    import flow

    plan = Path(work).absolute() / "plans" / slug(key)
    for part in (*reversed(plan.parents), plan):
        _directory(part)
    sources = ["spec.json", "brief.json", "decision.json"]
    if os.path.lexists(plan / "edition.json"):
        sources.append("edition.json")
    for name in sources:
        need(checked(plan, name).stat().st_nlink == 1, "计划文件禁止硬链接")
    before = digest(plan / "spec.json")
    spec, _ = flow.plan_spec(plan)
    texts = render(spec, platform, require_actions=require_actions)
    need(before == digest(checked(plan, "spec.json")), "导出期间规格有变化，请重试")
    files = {name: text.encode("utf-8") for name, text in texts.items()}
    folder = plan / "art"
    if not os.path.lexists(folder):
        folder.mkdir()
    _directory(folder)
    target = folder / f"{platform}-{flow.hash_data(texts)[:12]}"
    if os.path.lexists(target):
        _directory(target)
        message = "该版视觉规范已有修改，已保留原件，请先另存后再导出"
        need({item.name for item in target.iterdir()} == set(files), message)
        for name, data in files.items():
            path = checked(target, name)
            info = path.stat()
            need(
                info.st_nlink == 1
                and info.st_size == len(data)
                and path.read_bytes() == data,
                message,
            )
    else:
        with TemporaryDirectory(dir=folder) as td:
            stage = Path(td) / target.name
            stage.mkdir()
            for name, data in files.items():
                with (stage / name).open("xb") as stream:
                    stream.write(data)
            stage.rename(target)
    return target


def study_brief(shape):
    """A blank patch, never a default skin, invented trial or automatic winner."""
    from dataclasses import asdict

    topic = {
        "direct": "按钮与命令", "queue": "列表与表格", "compare": "文字与层级",
        "form": "表单与反馈", "canvas": "布局与导航", "timeline": "动态与可达性",
    }[shape]
    study = action_design.STUDIES[shape]
    return {
        "exercise": asdict(study),
        "library": topic,
        "roles": action_design.ROLES,
        "instructions": "先对照同一笔材料，再填空。只合并 visual_patch 里的两个字段，不覆盖其他设计或已有手改。",
        "visual_patch": {
            "identity": {**dict.fromkeys((*COLORS, "font"), ""), **dict.fromkeys(METRICS)},
            "interaction": {
                "shape": shape,
                "trials": dict.fromkeys(study.options, ""),
                "winner": "",
                "commands": [{"label": "", "effect": "", "role": "primary"}],
                "messages": dict.fromkeys(action_design.MESSAGES, ""),
            },
        },
    }


def resource(path, platform):
    """Convert an isolated tuning export. Do not load an application or execute XAML."""
    from batch import load
    from delivery import local_folder

    path = Path(path).absolute()
    source = checked(local_folder(path.parent), path.name)
    need(source.suffix.lower() == ".json" and source.stat().st_size <= 32768,
         "仅接受样式试排导出的小型 JSON 文件")
    patch = load(source)
    need(isinstance(patch, dict) and set(patch) == {"identity"},
         "输入需为仅含 identity 的样式试排文件")
    values = patch["identity"]
    validate(values)
    if platform in DESKTOP:
        return _xaml(values, wpf=platform == "wpf")
    return css(values)


def _options(parser):
    parser.add_argument("work", type=Path, nargs="?", help="导出时指定工作区")
    parser.add_argument("--id", help="导出时指定计划 ID")
    parser.add_argument("--platform", choices=PLATFORMS, default="web")
    parser.add_argument("--json", action="store_true", help="配合 --study 返回试排问题和待填字段")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--identity", type=Path, help="把试排参数转成基础 XAML 或 CSS，输出到标准输出")
    group.add_argument(
        "--study", choices=action_design.STUDIES, help="不读写项目，比较两种操作方式"
    )
    group.add_argument(
        "--require-actions", action="store_true", help="导出时要求命令分层和状态试排"
    )


def attach(commands):
    _options(
        commands.add_parser("art", help="导出本项 DESIGN.md 和可选的 CSS 或 XAML 资源")
    )


def run(args):
    try:
        if getattr(args, "identity", None):
            need(not args.work and not args.id and not args.json, "--identity 只转换试排参数，不能与工作区或 --json 同用")
            print(resource(args.identity, args.platform), end="")
            return 0
        if getattr(args, "study", None):
            need(not args.work and not args.id, "--study 不读取工作区，请单独调用")
            if getattr(args, "json", False):
                print(json.dumps(study_brief(args.study), ensure_ascii=False, indent=2))
            else:
                print(action_design.study_text(args.study))
            return 0
        need(not getattr(args, "json", False), "art --json 仅用于 --study 试排")
        need(args.work and args.id, "导出须提供工作区和 --id，试排方法可用 --study")
        target = export(
            args.work, args.id, args.platform,
            require_actions=getattr(args, "require_actions", False),
        )
    except (ValueError, OSError, TypeError, KeyError, AttributeError) as exc:
        print("未导出视觉规范", exc)
        return 1
    print(target / "DESIGN.md")
    companion = target / ("Tokens.xaml" if args.platform in DESKTOP else "tokens.css")
    if companion.is_file():
        print(companion)
        if (target / "Commands.html").is_file():
            print(target / "Commands.html")
    else:
        print("当前仅整理已有方向。可按文中提示补充 visual.identity 后再导出。")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="从已选题的计划导出本地视觉规范")
    _options(parser)
    raise SystemExit(run(parser.parse_args()))
