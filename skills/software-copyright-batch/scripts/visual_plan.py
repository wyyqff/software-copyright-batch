"""Validate layouts and scene references. Only check_captures reads actual web evidence."""

import unicodedata
from functools import lru_cache
from hashlib import sha256
from itertools import groupby

import fieldbook
from batch import checked, clean, digest, need
from replay import visual_only, windows
from research_review import concrete, norm, reference

_STATES = dict(baseline="before", changed="after", rejected="error", recovered="recovered")


def template(*, modern=False):
    value = dict(
        peers=[dict(url="", note="") for _ in range(2)],
        options=[dict(grid="", tradeoff="") for _ in range(3)],
        choice=None,
        reason="",
        type="",
        color="",
        spacing="",
        feedback="",
        pages={},
        dialogs=[],
    )
    if modern:
        value["specimen"] = dict(
            redacted=False, task="", locator="", panels={"主区": [[""], [""]]}
        )
        for option in value["options"]:
            option["compact"] = ""
    return value


def review_template(value, scenes=None):
    """Pre-fill the inventory and available scene links, never the reviewer's findings."""
    need(
        isinstance(value, dict)
        and isinstance(value.get("pages"), dict)
        and isinstance(value.get("dialogs"), list),
        "请先提供页面和弹窗清单",
    )
    _distinct(value["dialogs"], "弹窗名称")
    states = dict.fromkeys((*_STATES.values(), "empty"), "")
    if scenes is not None:
        states.update(_evidence(scenes)[1])
    return dict(
        pages=dict.fromkeys(value["pages"], ""),
        dialogs={k: dict(file="", return_focus="") for k in value["dialogs"]},
        states=states,
        compact="",
        keyboard="",
        critique=dict(mode="", reason="", observation="", action="", recheck=""),
    )


def _distinct(items, label):
    seen = set()
    for item in items:
        key = norm(item) if isinstance(item, str) else ""
        need(
            concrete(key) and key not in {"tbd", "待补", "待填写", "占位"},
            f"请填写{label}",
        )
        need(key not in seen, f"{label}重复，请写清差异")
        seen.add(key)


@lru_cache(maxsize=96)
def _pixels(path, size, file_sha):
    """Cache only a tiny digest, keyed by current file contents, across release checks."""
    from PIL import Image

    try:
        with Image.open(path, formats=("PNG",)) as im:
            need(
                im.size == size and not im.is_animated,
                f"窗口截图应为 {size[0]} × {size[1]} 的静态图 {path.name}",
            )
            with im.convert("RGBA") as view:
                fingerprint = sha256(view.tobytes()).digest()
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError(f"实测截图不可读 {path.name}，请重新 probe") from exc
    need(digest(path) == file_sha, "截图在核对期间发生变更，请重新 probe")
    return fingerprint


def check_captures(case, record):
    """After structural checks, compare only peers within one viewport and one group."""
    for width, height, _ in windows(4):
        folder = "images/" if width == 1440 else f"screens/{width}-"
        for group, label in (("pages", "页面"), ("dialogs", "弹窗")):
            seen = {}
            for name, item in record[group].items():
                filename = item["file"] if group == "dialogs" else item
                path = checked(case, folder + clean(filename))
                pixels = _pixels(path, (width, height), digest(path))
                if pixels in seen:
                    raise ValueError(
                        f"{width} 窗口的{label}「{seen[pixels]}」和「{name}」截图完全相同，"
                        "请核对进入路径、展示状态与实测图"
                    )
                seen[pixels] = name


def tracks(grid):
    """Use the same region boundaries when validating and drawing the layout."""
    need(isinstance(grid, str), "线框应为文本")
    rows = [r.split() for r in unicodedata.normalize("NFKC", grid).split("/")]
    need(rows[0] and len({len(r) for r in rows}) == 1, "线框每行需相同列数")
    areas = {}
    for i, row in enumerate(rows):
        for j, name in enumerate(row):
            areas.setdefault(name, []).append((i, j))
    need("主区" in areas, "线框缺少主区")
    for points in areas.values():
        ys, xs = zip(*points)
        area = (max(ys) - min(ys) + 1) * (max(xs) - min(xs) + 1)
        need(area == len(points), "线框中的每个区域须是连续矩形")
    return rows


def regions(rows):
    result = {}
    for i, row in enumerate(rows, 1):
        for j, label in enumerate(row, 1):
            result.setdefault(label, []).append((i, j))
    for label, points in result.items():
        ys, xs = zip(*points)
        yield label, (min(ys), min(xs), max(ys) + 1, max(xs) + 1)


def _wireframe(grid):
    """Compare area geometry, ignoring renames, proportions and mirror images."""
    rows = tracks(grid)
    # Collapse adjacent equivalent tracks on both axes and restore orientation.
    for _ in range(2):
        rows = [line for line, _ in groupby(zip(*rows))]

    def shape(vertical, horizontal):
        names = {"主区": 0}
        return tuple(
            tuple(names.setdefault(k, len(names)) for k in row[::horizontal])
            for row in rows[::vertical]
        )

    return min(shape(v, h) for v in (-1, 1) for h in (-1, 1))


def records(rows):
    return rows[1:] if len(rows[0]) > 1 else rows


def located(rows, locator):
    """Only match complete data cells, never headings or a prefix of an ID."""
    return bool(locator) and any(locator in row for row in records(rows))


def validate_layout(value, *, modern=False, distinct=True):
    """A draft only needs three layouts and the content shared by their previews."""
    need(isinstance(value, dict), "缺少界面规划 visual")
    options = value.get("options")
    need(
        isinstance(options, list)
        and len(options) == 3
        and all(isinstance(item, dict) for item in options),
        "请比较三种主工作区线框",
    )
    shapes = {_wireframe(o.get("grid")) for o in options}
    need(not distinct or len(shapes) == 3, "线框结构重复，改标签、比例或镜像不算新方案")
    if not modern:
        return

    specimen = value.get("specimen")
    need(
        isinstance(specimen, dict) and specimen.get("redacted") is True,
        "请先准备脱敏样片并确认 specimen.redacted 为 true",
    )
    _distinct([specimen.get("task")], "样片的中性任务目标")
    panels = specimen.get("panels")
    need(isinstance(panels, dict) and "主区" in panels, "样片 panels 缺少主区")
    for label, rows in panels.items():
        need(
            isinstance(label, str)
            and label.strip()
            and isinstance(rows, list)
            and rows
            and all(
                isinstance(row, list)
                and row
                and all(isinstance(cell, str) and cell.strip() for cell in row)
                for row in rows
            )
            and len({len(row) for row in rows}) == 1,
            f"样片「{label}」需填写等列的非空文本行",
        )
    need(
        len({tuple(cell.strip() for cell in row) for row in records(panels["主区"])}) >= 2,
        "主区样片至少需要两行不同内容，表头不计入样本",
    )
    if "views" in specimen or "change" in specimen:
        import representations

        representations.validate(specimen)
    locator = specimen.get("locator", "")
    need(
        isinstance(locator, str) and locator == locator.strip(),
        "样片 locator 用同一对象的完整短标识，不设时留空",
    )
    shared = {label for label, rows in panels.items() if located(rows, locator)}
    connected = False
    for i, option in enumerate(options, 1):
        for key in ("grid", "compact"):
            need(option.get(key), f"方案 {i} 缺少 {key} 线框")
            areas = {area for row in tracks(option[key]) for area in row}
            for area in sorted(areas):
                need(area in panels, f"方案 {i} 的 {key} 区域「{area}」缺少样片")
            connected |= "主区" in shared and len(areas & shared) > 1
    need(
        not locator or connected,
        "启用 locator 时，同一标识应在主区和至少一处关联区域的数据格中完整出现，且至少有一种布局能同时看到两区",
    )


def validate(value, *, modern=False, require_actions=False):
    """Validate a prospective design, not the appearance or provenance of its result."""
    need(isinstance(value, dict), "缺少界面规划 visual")
    peers, options = value.get("peers"), value.get("options")
    need(isinstance(peers, list) and len(peers) >= 2, "请比较两处实际产品界面")
    refs = set()
    for row in peers:
        url = row.get("url") if isinstance(row, dict) else None
        page = reference(url) if isinstance(url, str) else None
        need(page, "同类界面需提供具体 HTTPS 原文")
        host, path, query = fieldbook.key(url)
        refs.add((host, page[1] if host == "github.com" else path, query))
    need(len(refs) == len(peers), "同类界面原文重复")
    _distinct((p.get("note") for p in peers), "各界面的实际借鉴点")
    validate_layout(value, modern=modern)
    if require_actions:
        need(
            "identity" in value and "interaction" in value,
            "新计划请按 references/art.md 确认视觉参数和操作。用 art --study 任务类型比较两种走法，再填写 visual.identity 和 visual.interaction",
        )
    if "interaction" in value:
        import action_design

        action_design.resolve(value)
    if "identity" in value:
        import art

        art.validate(value["identity"])
    if "roles" in value:
        import art

        art.validate_roles(value)
    _distinct((o.get("tradeoff") for o in options), "各线框的使用得失")
    choice = value.get("choice")
    need(type(choice) is int and 1 <= choice <= 3, "choice 需为选中线框序号 1 至 3")
    _distinct(
        (value.get(k) for k in ("reason", "type", "color", "spacing", "feedback")),
        "选择理由、字体、用色、间距与交互反馈",
    )
    pages, dialogs = value.get("pages"), value.get("dialogs")
    need(isinstance(pages, dict) and pages, "pages 应逐页写明任务与视觉重心")
    need(isinstance(dialogs, list), "dialogs 应列出所有弹窗，无弹窗用空数组")
    _distinct(pages, "页面名称")
    _distinct(pages.values(), "页面的任务与视觉重心")
    _distinct(dialogs, "弹窗名称")


def _evidence(scenes):
    """Reuse the business trial when available. Native captures may only have file names."""
    need(isinstance(scenes, list) and scenes, "缺少实测截图清单")
    order, seen, linked = {}, set(), {}
    for i, scene in enumerate(scenes):
        name = clean(scene.get("file") if isinstance(scene, dict) else None)
        key = name.casefold()
        need(
            key.endswith((".png", ".jpg", ".jpeg")) and key not in seen,
            "请核对实测截图名称和格式",
        )
        order[name] = i
        seen.add(key)
        if visual_only(scene):
            continue
        checks = scene.get("checks", [])
        need(isinstance(checks, list), "场景 checks 应为数组")
        for item in checks:
            need(isinstance(item, dict), "场景断言需为对象")
            if "trial" not in item:
                continue
            phase = item["trial"]
            need(
                isinstance(phase, str)
                and phase in _STATES
                and _STATES[phase] not in linked
                and name not in linked.values(),
                "场景 trial 标记无效或重复",
            )
            linked[_STATES[phase]] = name
    need(
        not linked or tuple(linked) == tuple(_STATES.values()),
        "场景 trial 证据不全或顺序有误",
    )
    return order, linked


def check(value, review, scenes):
    """The caller verifies real captures. Here we audit coverage and event order."""
    validate(value)
    record = review.get("visual") if isinstance(review, dict) else None
    need(isinstance(record, dict), "review.json 缺少 visual 复核")
    order, linked = _evidence(scenes)

    def index(file, where):
        need(isinstance(file, str) and file in order, f"{where} 未引用当前实测截图")
        return order[file]

    for key, label in (("pages", "页面"), ("dialogs", "弹窗")):
        actual = record.get(key)
        need(
            isinstance(actual, dict) and set(actual) == set(value[key]),
            f"{label}复核清单与规划不一致",
        )
        used = set()
        for name, item in actual.items():
            if key == "dialogs":
                need(isinstance(item, dict), "弹窗需记录打开截图和关闭后的焦点")
                _distinct([item.get("return_focus")], "关闭弹窗后的焦点位置")
                item = item.get("file")
            used.add(index(item, name))
        need(len(used) == len(actual), f"不同{label}需分别提供对应截图")

    states = record.get("states")
    need(isinstance(states, dict), "缺少操作与异常恢复状态图")
    empty = states.get("empty")
    if isinstance(empty, dict):
        _distinct([empty.get("why")], "没有空状态的原因")
        empty = empty.get("file")
    index(empty, "empty")
    for key, file in linked.items():
        need(states.get(key, "") in ("", file), f"{key} 与对应的 trial 截图不符")
    states = {**states, **linked}
    for a, b in (("before", "after"), ("error", "recovered")):
        need(
            index(states.get(a), a) < index(states.get(b), b),
            f"请按发生顺序提供 {a}、{b} 两张不同的实测图",
        )
    _distinct([record.get("compact"), record.get("keyboard")], "窄窗口与键盘实测结果")
    critique = record.get("critique")
    need(
        isinstance(critique, dict) and critique.get("mode") in ("independent", "self"),
        "请区分独立盲评 independent 与自查 self",
    )
    if critique["mode"] == "self":
        _distinct([critique.get("reason")], "改用自查的原因")
    _distinct(
        (critique.get(k) for k in ("observation", "action", "recheck")),
        "审美观察、调整决定和复测结果",
    )
