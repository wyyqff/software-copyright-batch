"""Export a local DESIGN.md and opt-in semantic values, never a product or a theme guess."""

import argparse
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unicodedata

from batch import checked, digest, link, need, slug


PLATFORMS = {"web": "网页", "windows": "Windows", "service": "服务客户端"}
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


def _front(name, values):
    header = ["---", "version: alpha", "name: " + json.dumps(name, ensure_ascii=False)]
    if values:
        header.append("colors:")
        for key in COLORS:
            header.append(f'  {key.replace("_", "-")}: "{values[key]}"')
        header.extend(
            [
                "typography:",
                "  body:",
                f'    fontFamily: "{values["font"]}"',
                f"    fontSize: {values['size']}px",
                f"    lineHeight: {values['line']}px",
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


def _guide(spec, visual, values, platform, fit):
    name = _plain(spec.get("name")) or _plain(spec["topic"])
    need(name, "请核对项目名或选题")
    lines = [_front(name, values), f"# {name}", "## Overview", PLATFORMS[platform]]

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
                "在 spec.json 的 visual.identity 填入本项目实选的数值。"
                "用 surface 与 on_surface 表示工作面和正文，primary 与 on_primary 表示主操作底色和文字，"
                "另填 error 文字色、focus 外框色。六色写成 #RRGGBB。"
                "font 用本机字体名，size、line、gap、radius 依次填字号、行高、组内间距和控件圆角整数。",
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
            lines.extend(fit.notes(_plain, platform == "windows"))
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
    if pages or dialogs or values or rules:
        lines.append("## Components")
        if values:
            lines.append("正文与错误提示均置于工作面。主操作使用成对的底色和文字色。")
        for area, direction in rules:
            note(area, direction)
        for page, focus in pages.items():
            note(_plain(page), focus)
        if dialogs:
            note("弹窗", "、".join(_plain(label) for label in dialogs))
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


def _xaml(values, fit=None):
    rows = [
        '<ResourceDictionary xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"',
        '    xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml">',
    ]
    for key in COLORS:
        token = key.title().replace("_", "")
        rows.append(f'  <SolidColorBrush x:Key="Scb{token}" Color="{values[key]}"/>')
    rows.append(f'  <FontFamily x:Key="ScbFont">{values["font"]}</FontFamily>')
    for key in METRICS:
        kind = "CornerRadius" if key == "radius" else "x:Double"
        rows.append(f'  <{kind} x:Key="Scb{key.title()}">{values[key]}</{kind}>')
    if fit:
        rows.extend(fit.resources())
    return "\n".join([*rows, "</ResourceDictionary>", ""])


def render(spec, platform="web"):
    """Select only reusable directions. Never copy samples, peer URLs or benchmark inputs."""
    need(platform in PLATFORMS, "请选择 web、windows 或 service")
    visual = spec.get("visual", {})
    need(isinstance(visual, dict), "visual 应为对象")
    values = visual.get("identity")
    if "identity" in visual:
        validate(values)
    import adaptive

    fit = adaptive.derive(visual)
    files = {"DESIGN.md": _guide(spec, visual, values, platform, fit)}
    if values:
        if platform == "windows":
            files["Tokens.xaml"] = _xaml(values, fit)
        else:
            files["tokens.css"] = css(values) + ("\n" + fit.css() if fit else "")
    return files


def _directory(path):
    need(path.is_dir() and not link(path), "只接受已存在的真实目录，禁止链接或目录联接")


def export(work, key, platform="web"):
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
    texts = render(spec, platform)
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


def _options(parser):
    parser.add_argument("work", type=Path)
    parser.add_argument("--id", required=True)
    parser.add_argument("--platform", choices=PLATFORMS, default="web")


def attach(commands):
    _options(
        commands.add_parser("art", help="导出本项 DESIGN.md 和可选的 CSS 或 XAML 资源")
    )


def run(args):
    try:
        target = export(args.work, args.id, args.platform)
    except (ValueError, OSError, TypeError, KeyError, AttributeError) as exc:
        print("未导出视觉规范", exc)
        return 1
    print(target / "DESIGN.md")
    companion = target / ("Tokens.xaml" if args.platform == "windows" else "tokens.css")
    if companion.is_file():
        print(companion)
    else:
        print("当前仅整理已有方向。可按文中提示补充 visual.identity 后再导出。")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="从已选题的计划导出本地视觉规范")
    _options(parser)
    raise SystemExit(run(parser.parse_args()))
