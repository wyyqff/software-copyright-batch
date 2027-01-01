"""Compare interaction mechanisms, then emit just the chosen design and control copy."""

from dataclasses import dataclass
from html import escape
import re
import unicodedata

from batch import need


@dataclass(frozen=True)
class Approach:
    name: str
    layout: str
    compact: str


@dataclass(frozen=True)
class Study:
    task: str
    test: str
    options: dict[str, Approach]


# The two alternatives change the gesture, the evidence available at decision time,
# or the unit of work. A different grid or color scheme alone changes none of these.
STUDIES = {
    "direct": Study(
        "单件转换",
        "换一次输入。能否直接取走新结果，旧结果会不会被误拿？",
        {
            "live": Approach(
                "随输入更新",
                "输入和结果共用一条起始线。结果占最大连续空间，可直接复制或另存。输入改变即撤下过期操作。",
                "结果接在输入下方，取用命令贴住结果。格式选项放入展开区。",
            ),
            "proof": Approach(
                "先校样再生成",
                "原件居中，参数就近排列。先看影响范围与目标位置，确认后再写出，避免预览与成品同名。",
                "只留原件缩略、修改摘要、目标位置和生成命令。其余参数按组展开。",
            ),
        },
    ),
    "queue": Study(
        "批量处理",
        "放入一条失败项和一条已成功项。能否只修失败项，同时看清会写入哪些对象？",
        {
            "inline": Approach(
                "逐行就地改",
                "行首固定对象标识，差异列共用基线。编辑器替换当前单元格，错误紧跟当前行，批量命令随选择出现。",
                "每项保留标识与差异两行，次要列收进本行详情。选中数量跟随主操作。",
            ),
            "exceptions": Approach(
                "逐项处理例外",
                "先看下一条未解决的对象。旁边只放改变决定的依据和修正入口，完成后跳到下一项，已完成项可追溯。",
                "依据移到当前对象下方，保留本项与剩余量。展开全部时回到原行。",
            ),
        },
    ),
    "compare": Study(
        "核对差异",
        "让两边总量相等、局部方向相反。能否看出改了哪一处、保留哪一侧？",
        {
            "paired": Approach(
                "双列同步对照",
                "两份对象按稳定标识配对，同步滚动，突出变化片段。方向和采用结果放在分歧旁。",
                "保留来源与目标标签，将对应行上下配对。逐项决定仍与该对内容相邻。",
            ),
            "delta": Approach(
                "差异逐处审阅",
                "原文或原表占主面，差异直接标在原位置。前后可跳转，展开上下文后仍保留修改点。",
                "逐处显示原值和候选，先收起无变化段。保留完整上下文入口与跳回位置。",
            ),
        },
    ),
    "canvas": Study(
        "空间定位",
        "选中一个靠近边界的小目标。放大、修正并取消，选区和参照物是否始终可辨？",
        {
            "handles": Approach(
                "在原件上调节",
                "整片画布让给原件。控制柄落在真实选区，数值与单位随目标移动，标注自动让开边界。",
                "检查器收进底部抽屉。缩略定位和恢复视野命令避开选区。",
            ),
            "inspector": Approach(
                "选中后精调",
                "画布固定参照范围，量值在独立检查器按单位对齐。同步标示修改前后的轮廓与越界部分。",
                "数值区移到画布下，展开时让选区回到剩余视野。保留应用和复原。",
            ),
        },
    ),
    "timeline": Study(
        "时间定位",
        "选两段间隔很短的内容。能否只移动一处边界，并恢复到原先的时间点？",
        {
            "range": Approach(
                "按时间区间选取",
                "时间尺贯穿轨道，播放点与区间边界分开，编辑命令紧随当前选段。轨名固定。",
                "收起次轨，始终露出当前区间的起止值、时间尺与回到选段入口。",
            ),
            "cue": Approach(
                "按事件跳转",
                "事件行按时码对齐，选中一行定位原片段。行内保留开始与结束值，预览跟随选中项。",
                "预览缩为当前片段，保留相邻事件的时间差和向前、向后切换。",
            ),
        },
    ),
    "form": Study(
        "填写与校验",
        "改动会使后续字段失效的条件。能否看懂原因、原地修正而不丢失其他输入？",
        {
            "sections": Approach(
                "分组连续录入",
                "按资料来源分组并共享标签基线，关联字段就地联动。出错处给出原因，汇总能回到相应字段。",
                "长标签放到输入框上方，复核摘要收拢，保留已填项和出错位置。",
            ),
            "guided": Approach(
                "按条件分步",
                "只出现当前条件需要的字段，完成前显示交付摘要。返回修改时标明哪些后续值需要重新确认。",
                "保留步骤名、上一步和下一步，侧边摘要改为可展开的复核区。",
            ),
        },
    ),
}

ROLES = ("primary", "undo", "secondary", "more", "danger")
MESSAGES = {"blocked": "未满足条件", "busy": "执行中", "failed": "失败", "done": "完成"}


def study_text(shape):
    trial = STUDIES[shape]
    lines = [trial.task, "用同一份脱敏材料比较两个操作过程。", trial.test]
    for key, opt in trial.options.items():
        lines.extend([f"{key}　{opt.name}", opt.layout, "收窄时" + opt.compact])
    lines.append(
        "按 references/art.md 在 visual.interaction 记录 shape、trials、winner、commands 和 messages。"
        "两种方式都不能保住关键信息时，先重新设计。"
    )
    return "\n".join(lines)


def _key(s):
    return "".join(unicodedata.normalize("NFKC", s).casefold().split())


def _copy(value, field, limit):
    # These strings may become native resources. Keep them literal, single-line
    # and separate from the private observations and task-specific specimen.
    need(
        isinstance(value, str)
        and 0 < len(value) <= limit
        and value == value.strip()
        and all(not unicodedata.category(c).startswith("C") for c in value)
        and re.fullmatch(r"[\w \-·，。？！、（）…＋％%+]+", value)
        and _key(value) not in {"待补", "待填写", "占位", "tbd", "todo", "示例"}
        and any(c.isalnum() for c in value),
        f"{field} 需要不超过 {limit} 字的可见短句，去掉路径、链接、标记与控制字符",
    )
    return value


@dataclass(frozen=True)
class Command:
    label: str
    role: str
    effect: str


def _commands(rows):
    need(isinstance(rows, list) and rows, "请给出当前任务的操作区 commands")
    effects, labels = {}, {}
    for row in rows:
        need(
            isinstance(row, dict) and set(row) == {"label", "effect", "role"},
            "每条命令填 label、effect、role",
        )
        label = _copy(row["label"], "命令文字", 32)
        role = row["role"]
        need(role in ROLES, "role 可选 " + "、".join(ROLES))
        need(
            _key(label) not in {"确定", "确认", "开始", "操作", "执行", "提交", "处理", "应用", "点击这里", "ok", "更多"},
            "命令请写明操作对象或结果，例如“生成副本”",
        )
        effect = row["effect"]
        need(
            isinstance(effect, str) and re.fullmatch(r"[a-z][a-z0-9-]{0,39}", effect),
            "effect 使用小写字母开头的结果标识，相同范围和后果用同一标识",
        )
        need(
            labels.setdefault(_key(label), effect) == effect,
            "同名命令指向不同结果，请在文字中说明对象与影响范围",
        )
        old = effects.get(effect)
        if old:
            need(
                role == old.role or {role, old.role}.isdisjoint({"undo", "danger"}),
                "同一结果不能混用撤销、危险操作与普通命令",
            )
            if ROLES.index(old.role) <= ROLES.index(role):
                continue
        effects[effect] = Command(label, role, effect)
    result = sorted(effects.values(), key=lambda command: ROLES.index(command.role))
    need(sum(c.role == "primary" for c in result) == 1, "同一操作区只设一个主操作")
    need(sum(c.role == "undo" for c in result) <= 1, "请把撤销指向最近一次可恢复的动作")
    return result


@dataclass(frozen=True)
class ActionDesign:
    study: Study
    selected: Approach
    commands: list[Command]
    messages: dict
    merged: int

    def split(self, narrow):
        shown = {"primary", "undo"}
        if not narrow:
            shown.add("secondary")
        return (
            [c for c in self.commands if c.role in shown],
            [c for c in self.commands if c.role not in shown],
        )


def resolve(visual):
    if "interaction" not in visual:
        return None
    data = visual["interaction"]
    need(
        isinstance(data, dict) and set(data) == {"shape", "trials", "winner", "commands", "messages"},
        "visual.interaction 需要 shape、trials、winner、commands、messages",
    )
    shape, winner = data["shape"], data["winner"]
    need(isinstance(shape, str) and shape in STUDIES, "shape 可选 " + "、".join(STUDIES))
    study = STUDIES[shape]
    trials = data["trials"]
    need(
        isinstance(trials, dict) and trials.keys() == study.options.keys(),
        f"{shape} 要用同一材料分别记录 " + " 和 ".join(study.options),
    )
    need(isinstance(winner, str) and winner in trials, "winner 应是本次对照中的一种操作方式")
    observations = set()
    for note in trials.values():
        need(
            isinstance(note, str) and len(_key(note)) >= 6 and _key(note) not in observations,
            "两种操作要分别描述可见依据、丢失的信息或多出的步骤",
        )
        observations.add(_key(note))
    messages = data["messages"]
    need(
        isinstance(messages, dict) and messages.keys() == MESSAGES.keys(),
        "messages 需说明 blocked、busy、failed、done 四种状态",
    )
    for key, title in MESSAGES.items():
        _copy(messages[key], title, 100)
    need(len({_key(x) for x in messages.values()}) == len(MESSAGES), "四种操作状态应能区分")
    commands = _commands(data["commands"])
    return ActionDesign(study, study.options[winner], commands, messages, len(data["commands"]) - len(commands))


def notes(design, visual, windows, literal, *, wpf=False):
    """Transfer a decision, never the two observations or the input that led to it."""
    if design is None:
        sample = visual.get("specimen")
        views = sample.get("views") if isinstance(sample, dict) else {}
        main = views.get("主区") if isinstance(views, dict) else {}
        kind = main.get("kind") if isinstance(main, dict) else None
        shape = {"path": "canvas", "timeline": "timeline", "compare": "compare"}.get(kind)
        if shape:
            yield "### 可验证的两种操作方式"
            yield study_text(shape)
        return
    yield "### " + design.study.task + " · " + design.selected.name
    yield design.selected.layout
    yield "窄窗　" + design.selected.compact
    yield "用同一对象复核　" + design.study.test
    yield (
        "先画原件和决定点。只有跨任务切换才能占用常驻导航。"
        "让数字与所属对象共用基线，连续状态用行内文字。移除无助于定位的深色侧栏、彩色统计卡和重复胶囊。"
    )
    yield "### 操作区"
    for narrow in (False, True):
        kept, more = design.split(narrow)
        visible = "、".join(literal(c.label) for c in kept)
        suffix = "。更多菜单依次放入" + "、".join(literal(c.label) for c in more) if more else ""
        yield ("窄窗" if narrow else "常规") + "直接保留" + visible + suffix + "。"
    if design.merged:
        yield f"同一范围和结果的重复入口已合并 {design.merged} 处。"
    if any(c.role == "danger" for c in design.commands):
        yield "破坏性命令置于菜单末尾，独立分隔。执行前说明影响范围，默认落在安全选项。"
    yield "只强调「" + literal(design.commands[0].label) + "」。空间不足时，动作文字换行或整组下移，保留对象与影响范围。"
    for k, title in MESSAGES.items():
        yield title + "　" + literal(design.messages[k])
    yield (
        "未满足条件时让原因常驻。忙时阻止重复写入。拒绝后保留输入和既有结果，错误贴近修正入口。"
        "完成后核查真实结果与未改项。检查悬停、按下、焦点和禁用反馈，焦点与选中要能分别识别。"
    )
    if "identity" in visual:
        yield (
            "参照 Commands.html 对照宽窄与失败状态。"
            + (
                ("WPF" if wpf else "WinUI") + " 按钮引用 ScbCommandPrimary 或 ScbCommandSecondary。"
                "ScbAction1 起依次为主操作、撤销、常规、菜单和危险命令的文字，缺项跳过。"
                "保留系统控件模板，检查指针经过与按下状态的前景和底色。"
                if windows else
                "命令栏使用 scb-actions。按钮用 scb-command，主按钮另加 scb-command-primary。"
                "菜单内危险命令另加 scb-command-danger。用原生 disabled 或 aria-busy 配合执行逻辑，实际折叠由容器可用宽度决定。"
            )
        )


def xaml(design, *, wpf=False):
    scalar = "sys" if wpf else "x"
    for n, command in enumerate(design.commands, 1):
        yield f'  <{scalar}:String x:Key="ScbAction{n}">{escape(command.label)}</{scalar}:String>'
    for key in MESSAGES:
        yield f'  <{scalar}:String x:Key="ScbCommand{key.title()}">{escape(design.messages[key])}</{scalar}:String>'
    for style, fg, bg in (("Primary", "ScbOnPrimary", "ScbPrimary"), ("Secondary", "ScbOnSurface", "ScbSurface")):
        yield f'  <Style x:Key="ScbCommand{style}" TargetType="Button">'
        props = {
            "FontFamily": "{StaticResource ScbFont}",
            "FontSize": "{StaticResource ScbSize}",
            "Foreground": "{StaticResource " + fg + "}",
            "Background": "{StaticResource " + bg + "}",
            "CornerRadius": "{StaticResource ScbRadius}",
            "MinHeight": "32",
            "Padding": "13,5",
        }
        if wpf:
            # WPF exposes CornerRadius on Border, not Button. Keep the native template.
            props.pop("CornerRadius")
        for name, val in props.items():
            yield f'    <Setter Property="{name}" Value="{val}"/>'
        yield "  </Style>"


COMMAND_CSS = """
.scb-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--scb-gap);
}
.scb-command {
  box-sizing: border-box;
  max-inline-size: 100%;
  min-block-size: 32px;
  overflow-wrap: anywhere;
  text-align: center;
  padding: 5px 13px;
  font: 500 var(--scb-size)/var(--scb-line) var(--scb-font), sans-serif;
  border: 1px solid currentColor;
  border-radius: var(--scb-radius);
  color: var(--scb-on-surface);
  background: var(--scb-surface);
}
.scb-command-primary {
  color: var(--scb-on-primary);
  background: var(--scb-primary);
  border-color: var(--scb-primary);
}
.scb-command-danger { color: var(--scb-error); }
.scb-command:enabled:hover { box-shadow: inset 0 0 0 1px currentColor; }
.scb-command:enabled:active { box-shadow: inset 0 0 0 2px currentColor; }
.scb-command:focus-visible {
  outline: 2px solid var(--scb-focus);
  outline-offset: 2px;
}
.scb-command:disabled, .scb-command[aria-busy="true"] {
  color: var(--scb-on-surface);
  background: var(--scb-surface);
  border: 1px dashed currentColor;
  cursor: not-allowed;
}
.scb-command[aria-busy="true"] { cursor: progress; }
"""


def _rail(design, narrow):
    kept, more = design.split(narrow)
    title = "收窄后" if narrow else "常规宽度"
    text = design.selected.compact if narrow else design.selected.layout
    summary = f"直接可见 {len(kept)} 项"
    if more:
        summary += f"　更多 {len(more)} 项"
    parts = [
        f'<section class="{"small" if narrow else "wide"}">',
        f'<header><h2>{title}</h2><p>{text}</p></header>',
        f'<div class="frame"><div class="summary">{summary}</div>',
        '<div class="scb-actions">',
    ]
    # A specimen, not a working application. Only the radio inputs and native
    # disclosures are actionable. No fake submit handlers and no event injection.
    for item in kept:
        role = " scb-command-primary" if item.role == "primary" else ""
        parts.append(f'<span class="scb-command{role}">{escape(item.label)}</span>')
    if more:
        parts.append("<details><summary>更多</summary><ul>")
        for item in more:
            role = ' class="scb-command-danger"' if item.role == "danger" else ""
            parts.append(f"<li{role}>{escape(item.label)}</li>")
        parts.append("</ul></details>")
    parts.append("</div>")
    for key, message in design.messages.items():
        parts.append(f'<p class="message {key}">{escape(message)}</p>')
    parts.append("</div></section>")
    return "".join(parts)


def board(design, palette):
    """A script-free specimen, never an acceptance screenshot or an end-user artifact."""
    choices = {"ready": "可操作", **MESSAGES}
    inputs = "".join(
        f'<input type="radio" name="phase" id="{k}"{" checked" if k == "ready" else ""}>'
        f'<label for="{k}">{v}</label>'
        for k, v in choices.items()
    )
    reveal = "\n".join(f"#{k}:checked ~ section .{k} {{ display: block; }}" for k in MESSAGES)
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>操作区试排 · {design.study.task}</title>
<style>
{palette}
{COMMAND_CSS}
:root {{
  --rule: color-mix(in srgb, var(--scb-on-surface) 16%, var(--scb-surface));
  --soft: color-mix(in srgb, var(--scb-on-surface) 4%, var(--scb-surface));
}}
body {{ margin:0 auto; max-width:68rem; padding:clamp(18px,4vw,52px); overflow-wrap:anywhere;
  background:var(--scb-surface); color:var(--scb-on-surface); font:var(--scb-size)/var(--scb-line) var(--scb-font),sans-serif; }}
body, .scb-command {{ -webkit-font-smoothing:antialiased; }}
.intro {{ border-inline-start:4px solid var(--scb-primary); padding-inline-start:1rem; }}
h1 {{ font-size:1.55em; line-height:1.35; margin:0; }} h2 {{ font-size:1.08em; margin:0; }}
p {{ margin:.5rem 0 0; }}
fieldset {{ border:0; min-inline-size:0; padding:0; margin:1.6rem 0 0; }}
input, legend {{ position:absolute; clip-path:inset(50%); width:1px; height:1px; margin:0; }}
label {{ display:inline-block; padding:.6em .15em; margin-inline-end:1.4em; cursor:pointer;
  border-block-end:3px solid transparent; }}
input:checked + label {{ border-block-end-color:var(--scb-primary); font-weight:600; }}
input:focus-visible + label,
:focus-visible {{ outline:2px solid var(--scb-focus); outline-offset:3px; }}
section {{ display:grid; grid-template-columns:minmax(14rem,28%) minmax(0,1fr); gap:2.5rem;
  align-items:start; padding-block:1.8rem; border-block-start:1px solid var(--rule); }}
header p, footer, .summary {{ font-size:.91em; line-height:1.65; }}
.frame {{ min-width:0; background:var(--soft); border-block:1px solid var(--rule); padding:1rem; }}
.small .frame {{ max-width:23rem; }}
.summary {{ display:flex; align-items:center; gap:1em; font-variant-numeric:tabular-nums; }}
.summary::after {{ content:""; flex:1; border-top:1px dashed var(--rule); }}
.scb-actions {{ align-items:baseline; margin-block-start:1rem; }}
summary {{ cursor:pointer; padding:6px; }}
ul {{ list-style:none; padding:.25em .85em; margin:0; border:1px solid var(--rule); background:var(--scb-surface); }}
li {{ padding:6px 0; }} li.scb-command-danger {{ border-top:1px solid var(--rule); }}
.message {{ display:none; padding:.6rem .8rem; margin-block-start:1rem; background:var(--scb-surface);
 border-inline-start:3px solid currentColor; }}
.failed {{ color:var(--scb-error); }}
footer {{ border-block-start:1px solid var(--rule); padding-block-start:1rem; }}
@media(max-width:48rem) {{ section {{ grid-template-columns:minmax(0,1fr); gap:1rem; }} }}
@media(forced-colors:active) {{ input:checked + label {{ border-color:Highlight; }} }}
#blocked:checked ~ section .scb-command-primary, #busy:checked ~ section .scb-command-primary {{
  color:var(--scb-on-surface); background:var(--scb-surface); border:1px dashed currentColor;
}}
{reveal}
</style></head><body>
<header class="intro"><h1>{design.study.task} · {design.selected.name}</h1>
<p>{design.study.test}</p></header>
<fieldset><legend>切换命令状态</legend>{inputs}
{_rail(design, False)}
{_rail(design, True)}
</fieldset>
<footer>仅供设计比对。命令文字为静态样式，菜单可展开。试排不会读写业务数据。</footer>
</body></html>
"""
