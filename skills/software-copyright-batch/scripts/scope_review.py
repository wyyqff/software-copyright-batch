"""Checks for enhanced offline deliveries. These are product quality rules, not law."""

import hashlib
from itertools import combinations
from pathlib import Path
import re

from batch import need, checked, load, select, wrap, check_handoff
from documents import line_grid
import design_report
import diagnostics
import reckon
from manual_review import LANGUAGES, norm, compact

KINDS = {"复算", "规则", "异常", "恢复"}
FIELDS = {
    "summary",
    "cover",
    "limits",
    "edition",
    "origin",
    "cases",
    "resolutions",
    "distribution",
}


def words(value):
    return design_report.single(value) and not re.search(
        r"(?i)^(待定|待补|TODO|示例|略)$", value
    )


def origin(facts):
    need(
        isinstance(facts, dict)
        and set(facts) == {"code", "docs", "form"}
        and all(
            s in ("generated", "unknown", "human", "assisted") for s in facts.values()
        ),
        "分开记录程序、文档及申请材料的真实制作方式",
    )
    names = {"code": "代码", "docs": "文档", "form": "登记材料"}
    output = ["内部核对稿，未签章，不可直接申报。"]
    generated = [names[k] for k in names if facts[k] == "generated"]
    unknown = [names[k] for k in names if facts[k] == "unknown"]
    if generated:
        output.append(
            "、".join(generated)
            + "有 AI 参与。遇到要求声明未使用 AI 的情形，不能按相反事实签署。"
        )
    assisted = [names[k] for k in names if facts[k] == "assisted"]
    if assisted:
        output.append(
            "、".join(assisted) + "使用过辅助工具，需结合实际用途核实声明能否签署。"
        )
    if unknown:
        output.append("、".join(unknown) + "的开发过程有待核实。")
    output.append("请依据实际开发经过、权属依据和当前登记系统要求逐项核对。")
    return "".join(output)


def version(s):
    if not isinstance(s, str) or not re.fullmatch(r"[Vv]?\d+(?:\.\d+){0,5}", s):
        return None
    vals = tuple(map(int, s.lstrip("Vv").split(".")))
    return vals + (0,) * (6 - len(vals))


def edition(data, current, scenes):
    need(
        isinstance(data, dict) and data.get("kind") in ("new", "upgrade"),
        "需核实是否从已有版本升级",
    )
    if data["kind"] == "new":
        need(set(data) == {"kind"}, "新项目不能夹带旧版资料")
        return
    need(
        set(data) == {"kind", "previous", "changes", "compatibility", "scene"},
        "升级件需记录前版、变动和兼容测试",
    )
    old = data["previous"]
    need(words(old) and norm(old) != norm(current), "需要不同的真实前版号")
    if version(current) and version(old):
        need(version(old) < version(current), "升级版号未高于前版")
    changes = data["changes"]
    need(
        isinstance(changes, list)
        and changes
        and all(words(x) for x in changes)
        and len(set(changes)) == len(changes)
        and words(data["compatibility"])
        and data["scene"] in {s["file"] for s in scenes},
        "列明实质变化、旧数据边界及复现场景",
    )


BANNED = re.compile(
    r"(?:(?:禁止|不得|不允许|不可|无权)(?:对外)?(?:提供|交接|交付|打包|转交|再?分发|传播|转售|转发))"
    r"|(?:(?:无|未|未获|未获得|未核实|待核实)(?:授权|许可))"
    r"|(?:(?:授权|许可)(?:范围)?(?:未知|未明|未确认|待核实|不明))"
    r"|(?:仅供(?:研究|学习|个人使用|内部评估))"
    r"|\b(?:no\s+(?:redistribution|distribution)|not\s+licensed|unlicensed|do\s+not\s+(?:re)?distribute)\b",
    re.I,
)
REMOVED = re.compile(
    r"^(?:已(?:经)?(?:删除|移除|排除|剔除)|未(?:采用|使用|引入|打包|分发))"
    r"(?:没有|未(?:获|获得)?|无)(?:授权|许可)的?[^，,。；;]{0,36}$"
    r"|^(?:没有|未(?:获|获得)?|无)(?:授权|许可)的?[^，,。；;]{0,36}?"
    r"(?:(?:均|全部|都)?已(?:经)?(?:删除|移除|排除|剔除)|未(?:采用|使用|引入|打包|分发))$"
)


def cleared(text, *, history=False):
    """Reject explicit gaps. A past removal cannot clear the shipped item itself."""
    import research_review
    import unicodedata

    if not words(text) or not research_review.reuse_evidence(text):
        return False
    for clause in re.split(r"[,，。;；\n]", unicodedata.normalize("NFKC", text)):
        line = clause.strip()
        if history and REMOVED.fullmatch(line) and len(BANNED.findall(line)) == 1:
            continue
        if BANNED.search(line):
            return False
    return True


PROGRAM = {
    ".js",
    ".mjs",
    ".cjs",
    ".ts",
    ".tsx",
    ".jsx",
    ".html",
    ".htm",
    ".vue",
    ".svelte",
    ".css",
    ".py",
    ".wasm",
    ".php",
    ".java",
    ".cs",
    ".go",
    ".rs",
    ".cpp",
    ".c",
    ".h",
}


def distribution(spec, cfg, record):
    """Check authorization to return this local bundle. Does not establish title."""
    need(
        isinstance(record, dict)
        and set(record) - {"scope"}
        == {"audience", "include_source", "basis", "third_party"}
        and record["audience"] in ("requester", "authorized_recipient")
        and record["include_source"] is True
        and words(record["basis"]),
        "合订包包含源码，需核对接收范围及含源码交接的实际依据",
    )
    need(
        cleared(spec["license_review"], history=True)
        and cleared(record["basis"], history=True),
        "许可记录存在分发限制或授权未核实，先排除未获准的内容",
    )
    if record["audience"] == "authorized_recipient" or "scope" in record:
        need(
            isinstance(record.get("scope"), str)
            and re.fullmatch("[a-z][a-z0-9_-]{1,31}", record["scope"])
            and cleared(record["scope"]),
            "分别授权的接收范围需由助手指定脱敏 scope 代号，同一范围仅用一个代号",
        )
    third = record["third_party"]
    need(isinstance(third, list), "标明随包分发的第三方文件")
    permitted = set()
    for item in third:
        need(
            isinstance(item, dict)
            and set(item) == {"file", "license", "evidence"}
            and item["file"] in cfg["runtime"]
            and item["file"] not in permitted
            and all(cleared(item[k]) for k in ("license", "evidence")),
            "第三方文件须列入运行清单，核对其授权与随附声明",
        )
        permitted.add(item["file"])
    suspect = {
        k for k in cfg["runtime"] if Path(k).suffix.casefold() in PROGRAM
    } - permitted
    need(
        not suspect,
        "运行附件含未分类的程序，请移入自有源码或核实第三方许可 "
        + "、".join(sorted(suspect)),
    )


def disposition(notes, resolutions):
    need(isinstance(notes, dict), "本次诊断缺失或已过期，请重新 diagnose")
    need(isinstance(resolutions, list), "诊断处置应为数组")
    expected = {(k, v) for k, items in notes.items() for v in items}
    seen = set()
    for item in resolutions:
        need(
            isinstance(item, dict)
            and set(item) - {"reuse"} == {"group", "finding", "resolution"}
            and words(item["resolution"]),
            "诊断建议应逐项记录处置依据",
        )
        key = (item["group"], item["finding"])
        need(key not in seen and key in expected, "诊断记录重复或与当前报告不符")
        if item["group"] == "选题" and item["finding"].startswith("R08"):
            need(
                item.get("reuse") in ("not_used", "removed", "licensed")
                and (item["reuse"] != "licensed" or cleared(item["resolution"])),
                "复用许可未核实，记录未采用、已移除或许可范围与履约依据",
            )
        else:
            need("reuse" not in item, "复用处置应对应本次 R08 建议")
        seen.add(key)
    need(expected == seen, "尚有诊断建议待处理，逐项复测或解释适用性")


def languages(paths, languages):
    ext = {Path(k).suffix.lower() for k in paths}
    missed = [
        label
        for suffixes, (label, pattern) in LANGUAGES.items()
        if ext.intersection(suffixes.split())
        and not re.search(pattern, norm(languages))
    ]
    need(not missed, "请核对源文件与语言清单，缺少 " + "、".join(missed))


def verified(step):
    rule = step.get("verify", {})
    fmt = rule.get("format")
    if fmt in ("gpx", "gpx-zip"):
        from export_checks import gpx_plans

        try:
            return bool(gpx_plans(rule))
        except ValueError:
            return False
    if fmt == "json":
        return bool(rule.get("expect") or rule.get("required") or "length" in rule)
    if fmt == "csv":
        return bool(rule.get("cells") or ("rows" in rule and rule.get("columns")))
    if fmt == "svg":
        return bool(rule.get("attributes") or rule.get("elements"))
    if fmt == "png":
        return bool(rule.get("size") and rule.get("min_colors", 0) > 1)
    if fmt == "ini":
        return bool(rule.get("fields"))
    return bool(step.get("contains", "").strip())


def observed(scene):
    return {
        v.strip()
        for a in scene["checks"]
        for k, v in a.items()
        if k in ("contains", "value", "text") and isinstance(v, str) and v.strip()
    }


def meaningful(step):
    action = step["action"]
    if action in {"key", "press"}:
        return step.get("value", "").casefold().split("+")[-1] not in {
            "tab",
            "shift",
            "alt",
            "control",
            "meta",
            "escape",
            "",
        }
    return action in {"click", "fill", "select", "check", "uncheck", "upload"}


def changed_result(scenes, start, end, check, field):
    """Use the last explicit observation of this control before the upload."""
    control, value = check["selector"], check[field]
    for previous in reversed(scenes[start:end]):
        before = [
            q[field]
            for q in previous["checks"]
            if q.get("selector") == control and field in q
        ]
        if before:
            if value not in before and (
                field != "contains" or all(value not in b for b in before)
            ):
                return dict(
                    before=previous["file"],
                    after=scenes[end]["file"],
                    selector=control,
                    field=field,
                    value=value,
                    was=before,
                )
            break
    return None


def difference(scenes, start, end, value):
    """Bind the recovery claim to a different observed value on the same control."""
    for check in scenes[end]["checks"]:
        for field in ("text", "value", "contains"):
            if check.get(field) == value:
                result = changed_result(scenes, start, end, check, field)
                if result is not None:
                    return result
    raise ValueError(
        "请核对改动与恢复前后同一控件的不同实测结果，不能只核对提示框或不变的值"
    )


def isolated_upload(steps):
    return sum(s["action"] == "upload" for s in steps) == 1 and not any(
        s["action"] in {"fill", "select", "check", "uncheck"} for s in steps
    )


def sample_candidates(scenes, examples):
    """Infer restore targets only for intentionally distributed V4 examples."""
    choices = {slot: [] for slot in examples}
    changed = {}
    for end, scene in enumerate(scenes):
        for pos, step in enumerate(scene["steps"]):
            if step["action"] == "download" and "sample" in step:
                changed[step["save_as"]] = None
                continue
            if step["action"] != "upload":
                if meaningful(step) or step["action"] == "reload":
                    for slot in changed:
                        if changed[slot] is None:
                            changed[slot] = end
                continue
            slot = step.get("from_download")
            start = changed.get(slot)
            if slot not in choices or start is None:
                continue
            changed[slot] = None
            # A file dialog may need keyboard confirmation. Re-entering text,
            # pasting, or undoing after the upload cannot establish recovery.
            edit = any(
                s["action"] in ("key", "press")
                and s["value"].casefold()
                not in {"enter", "space", "tab", "shift+tab", "escape"}
                for s in scene["steps"][pos + 1 :]
            )
            if (
                scene.get("visual_only")
                or edit
                or not isolated_upload(scene["steps"])
                or any(q.get("trial") == "rejected" for q in scene["checks"])
            ):
                continue
            for q in scene["checks"]:
                if not q.get("feature") or q["feature"] not in scene["features"]:
                    continue
                for field in ("text", "value"):
                    if field in q and q[field].strip():
                        pair = changed_result(scenes, start, end, q, field)
                        if pair:
                            choices[slot].append(dict(pair, slot=slot))
    for slot, options in choices.items():
        need(
            options,
            f"交接样例 {slot} 需先核对实际改动，再单独上传并核对同一控件恢复后的完整业务结果",
        )
    return choices


def rule_change(scenes, scene, item):
    """Qualitative evidence for a domain transition, never inferred from labels."""
    files = [s["file"] for s in scenes]
    start = item.get("from_scene")
    end = files.index(scene["file"])
    need(start in files[:end], "规则变化需要更早的 from_scene 场景")
    i = files.index(start)
    previous = scenes[i]
    need(
        previous["flow"] == scene["flow"]
        and any(meaningful(s) for s in scene["steps"]),
        "规则变化应在同一流程中实际操作并核对结果",
    )
    for check in scene["checks"]:
        for field in ("text", "value"):
            if check.get(field) != item["observe"]:
                continue
            if any(
                q["selector"] == check["selector"]
                and field in q
                and q[field] != item["observe"]
                for q in previous["checks"]
            ):
                return
    raise ValueError("规则变化须以前后同一控件的不同完整断言为证，不能只看局部文字")


def matrix(scenes, facts):
    """Actual counts per flow. Do not extrapolate from an overall test total."""
    kinds = {item["scene"]: item["kind"] for item in facts["cases"]}
    groups = {}
    for i, scene in enumerate(scenes, 1):
        group = groups.setdefault(
            scene["flow"],
            dict(first=i, scenes=0, actions=0, checks=0, features=[], cases=[]),
        )
        group["scenes"] += 1
        group["checks"] += len(scene["checks"])
        group["actions"] += sum(meaningful(step) for step in scene["steps"])
        group["features"] = list(dict.fromkeys(group["features"] + scene["features"]))
        if scene["file"] in kinds:
            group["cases"].append((i, kinds[scene["file"]]))
    return groups


def workflows(scenes, facts):
    index = {s["file"]: s for s in scenes}
    flows = {s["flow"] for s in scenes}
    need(
        len(index) == len(scenes) and facts["cover"] in index,
        "封面必须来自本次实机回放",
    )
    actions = 0
    slots = {}
    restores = []
    downloads = set()
    reloaded = False
    assertions = 0
    touched = set()
    reloads = {}
    transitions = []
    for index_num, scene in enumerate(scenes):
        assertions += len(scene["checks"])
        for step in scene["steps"]:
            op = step["action"]
            if op == "download":
                need(verified(step), "导出文件必须核对具体内容，不能只查后缀")
                suffix = step["suffix"].lstrip(".").upper()
                need(re.fullmatch("[A-Z0-9]{1,12}", suffix), "请核对导出文件后缀")
                downloads.add(suffix)
                if "save_as" in step:
                    slots[step["save_as"]] = None
            elif op == "reload":
                reloaded = True
            elif op == "upload" and "from_download" in step:
                key = step["from_download"]
                need(key in slots, "重新导入必须引用先前实际导出的备份")
                need(
                    slots[key] is not None,
                    "重新导入前应先改动输入、切换记录或改变工作状态",
                )
                restores.append(scene["file"])
                reloads[scene["file"]] = (slots[key], index_num, key)
                slots[key] = None
                actions += 1
                touched.add(scene["flow"])
            elif meaningful(step):
                for slot in slots:
                    if slots[slot] is None:
                        slots[slot] = index_num
                actions += 1
                touched.add(scene["flow"])
    need(actions and reloaded, "未覆盖实际输入和刷新")
    need(downloads and restores, "应验证真实导出和改动后的重导入")
    cases = facts["cases"]
    need(isinstance(cases, list) and cases, "缺少可复算样例")
    seen = set()
    exercised = set()
    kinds = set()
    arithmetic = 0
    for item in cases:
        need(
            isinstance(item, dict)
            and set(item) - {"math", "target", "from_scene"}
            == {"scene", "kind", "observe", "why"}
            and item["kind"] in KINDS
            and words(item["observe"])
            and words(item["why"]),
            "核对场景、结果、样例依据和种类",
        )
        key = item["scene"]
        need(key in index and key not in seen, "样例重复或未指向实测场景")
        seen.add(key)
        kind = item["kind"]
        scene = index[key]
        need(not scene.get("visual_only"), "纯界面场景不能替代业务样例")
        need(item["observe"] in observed(scene), f"{key} 结果未绑定可见断言")
        need("target" not in item or "math" in item, "target 必须指向算式结果")
        need("from_scene" not in item or kind == "规则", "from_scene 仅用于规则变化")
        if "math" in item:
            need(kind == "复算", "计算明细需对应复算场景")
            arithmetic += reckon.verify(
                item["math"], item["observe"], target=item.get("target")
            )
        if kind == "复算":
            need(
                any(c.isdigit() for c in item["observe"])
                and any(c.isdigit() for c in item["why"]),
                f"{key} 复算需给出具体数值和推算依据",
            )
        elif kind == "规则":
            rule_change(scenes, scene, item)
        elif kind == "恢复":
            need(key in restores, "恢复样例需指向实际重导入后的断言")
            steps = scene["steps"]
            need(
                isolated_upload(steps),
                "恢复场景须独立回读。请把填写、选择、其他上传拆到前一场景并验证改动",
            )
            start, end, slot = reloads[key]
            transitions.append(
                dict(difference(scenes, start, end, item["observe"]), slot=slot)
            )
        else:
            need(
                any(meaningful(step) for step in scene["steps"])
                and any(
                    item["observe"] in (a.get("text"), a.get("contains"))
                    for a in scene["checks"]
                ),
                "异常样例需触发业务校验并检查页面反馈",
            )
        exercised.add(scene["flow"])
        kinds.add(kind)
    need(
        {"异常", "恢复"} <= kinds and bool({"复算", "规则"} & kinds),
        "缺少复算或规则变化、异常或恢复证据",
    )
    samples = {
        s["save_as"] for scene in scenes for s in scene["steps"] if "sample" in s
    }
    need(
        samples <= {item["slot"] for item in transitions},
        "每个交接样例均须绑定本文件的实测恢复结果",
    )
    need(
        exercised == flows and touched == flows,
        "业务流程存在未验证结果或缺少实际操作的分支",
    )
    return dict(
        matrix=matrix(scenes, facts),
        assertions=assertions,
        arithmetic=arithmetic,
        restore=restores,
        transitions=transitions,
        downloads=sorted(downloads),
        flows=len(flows),
    )


def source_locations(source, selection):
    parts, trace = select(source, selection)
    total = trace[-1]["end"]
    lookup = {}
    for label, first, rows in parts:
        origin = 1 if first == 1 else total - len(rows) + 1
        for page, n in enumerate(line_grid(len(rows)), first):
            lookup.update(dict.fromkeys(range(origin, origin + n), page))
            origin += n
    locations = {}
    for item in trace:
        file = item["path"]
        current = item["start"]
        captures = {}
        for num, row in enumerate(source[file], 1):
            captures[num] = None
            if row.strip():
                captures[num] = lookup.get(current)
                current += sum(1 for _ in wrap(row))
        need(current == item["end"] + 1, "源码排版位置不符")
        locations[file] = captures
    return locations


def identity(cfg, design, code, images, facts):
    """Exact substantial reuse is a review stop, never a finding of infringement."""
    modules = set()
    for name in code:
        normalized = "\n".join(" ".join(s.split()) for s in code[name] if s.strip())
        if len(normalized) >= 120:
            modules.add(hashlib.sha256(normalized.encode()).hexdigest())
    body = [c["body"] for c in cfg["manual"]["chapters"]] + [
        p for s in design["sections"] for p in s["paragraphs"]
    ]
    return dict(
        title=compact(cfg["name"]) + " " + norm(cfg["version"]),
        screens=set(images.values()),
        modules=modules,
        body={compact(x) for x in body if len(compact(x)) >= 80},
        edition=facts["edition"],
        audience=(
            facts["distribution"]["audience"],
            facts["distribution"].get("scope"),
        ),
    )


def distinct(projects):
    for a, b in combinations(projects, 2):
        need(
            a.get("audience") == b.get("audience"), "接收范围不同，请按授权范围分别交接"
        )
        need(a["title"] != b["title"], "同批软件名称与版本重复")
        for key, kind in (
            ("screens", "实测截图"),
            ("modules", "主要实现文件"),
            ("body", "成段手册或设计内容"),
        ):
            need(
                not a[key] & b[key],
                f"{a['title']} 与 {b['title']} 的{kind}完全一致，请分别复核来源、复用范围与版本关系",
            )


def entry_title(html, cfg):
    """Bind an offline product's declared name and version to its real entry."""
    from html.parser import HTMLParser

    class Titles(HTMLParser):
        inside = False

        def __init__(self):
            super().__init__()
            self.titles = []

        def handle_starttag(self, tag, attrs):
            if tag == "title":
                self.inside = True
                self.titles.append("")

        def handle_endtag(self, tag):
            if tag == "title":
                self.inside = False

        def handle_data(self, data):
            if self.inside:
                self.titles[-1] += data

    source = Titles()
    source.feed(html)
    source.close()
    expected = " ".join((cfg["name"] + " " + cfg["version"]).split())
    need(
        source.titles
        and not source.inside
        and " ".join(source.titles[0].split()) == expected,
        "入口标题须能核对软件全称和真实版本，请检查浏览器标签及版本来源",
    )


def check_package(package, current):
    """A generated default without a package path is not a previous version."""
    value = package.get("version")
    if not package.get("path"):
        if value and value != current:
            return "未发现包配置，分析工具的默认版本不作为版本依据。已核对程序标题和本次软件资料。"
        return ""
    need(
        isinstance(value, str)
        and re.sub(r"^[Vv](?=\d)", "", value) == re.sub(r"^[Vv](?=\d)", "", current),
        "实际包配置的版本与拟交接版本不一致，请回查版本来源",
    )
    return ""


def collected(case, cfg, code):
    from batch import digest
    import materials_bridge

    state_path = case / "bridge-state.json"
    if not state_path.exists():
        return ""
    state = load(checked(case, "bridge-state.json"))
    rel = case / materials_bridge.OUTPUT
    need(rel.is_dir() and not materials_bridge.link(rel), "原版采集目录有链接或缺失")
    analysis = checked(rel, "analysis/project.json")
    need(
        state["analysis"] == digest(analysis)
        and state["evidence"] == digest(checked(rel, "草稿/业务理解证据.json")),
        "原版证据有变化，请重新核对",
    )
    if state.get("evidence_md"):
        need(
            state["evidence_md"] == digest(checked(rel, "草稿/业务理解证据.md")),
            "原版证据说明有变化",
        )
    root = Path(cfg["root"]).resolve(strict=True)
    sources = {
        str(p.relative_to(root)): digest(p)
        for p in materials_bridge.files_under(root, project=True)
    }
    release = ("--software-name", cfg["name"], "--version", cfg["version"])
    need(
        materials_bridge.fingerprint([str(root), release, sources]) == state["source"],
        "采集后程序有变化，先复核原版证据",
    )
    report = load(analysis)
    check = check_package(report.get("package", {}), cfg["version"])
    inventory = report["source"]
    if inventory.get("total_file_count") != len(code) or inventory.get(
        "total_line_count"
    ) != sum(map(len, code.values())):
        check += "原版识别和交付源码范围不同，请另核文件清单、空行和统计方式。"
    if (case / "business.json").exists():
        context = materials_bridge.model_context(
            cfg, load(checked(case, "business.json"))
        )
        if "model" in state:
            need(
                materials_bridge.fingerprint(context) == state["model"],
                "业务稿与本次材料不一致",
            )
    return check


def evaluate(case, plan, cfg, stamp):
    facts = load(checked(case, "assurance.json"))
    design = load(checked(case, "design.json"))
    scenes = load(checked(case, "scenes.json"))
    need(
        isinstance(facts, dict) and set(facts) == FIELDS,
        "按合订指南填写 assurance.json",
    )
    need(
        words(facts["summary"])
        and isinstance(facts["limits"], list)
        and facts["limits"]
        and all(words(s) for s in facts["limits"]),
        "说明用途和已知边界",
    )
    check_handoff({"manual": facts})
    distribution(load(checked(plan, "spec.json")), cfg, facts["distribution"])
    statement = origin(facts["origin"])
    edition(facts["edition"], cfg["version"], scenes)
    disposition(diagnostics.read_current(plan, case, stamp), facts["resolutions"])
    languages(cfg["source"], cfg["fields"]["编程语言"])
    root = Path(cfg["root"]).resolve(strict=True)
    need(
        set(cfg["source"]) == set(cfg["selection"]),
        "完整交接需按运行源码全集排版，再按范围取首尾",
    )
    code = {
        k: checked(root, k).read_text(encoding="utf-8-sig").splitlines()
        for k in cfg["source"]
    }
    need(cfg["entry"] in code, "本地入口应列在源码清单")
    entry_title("\n".join(code[cfg["entry"]]), cfg)
    notice = collected(case, cfg, code)
    locations = source_locations(code, cfg["selection"])
    entries = design_report.check(design, code)
    for entry in entries:
        entry["page"] = locations[entry["source"]][entry["line"]]
    need(any(e["page"] for e in entries), "所选范围未体现任何主要实现，请核实项目")
    pages = design_report.layout(design)
    identity_key = identity(
        cfg, design, code, load(checked(case, "probe.json"))["proof"], facts
    )
    return dict(
        summary=workflows(scenes, facts),
        case=case,
        plan=plan,
        code=code,
        facts=facts,
        design=design,
        scenes=scenes,
        refs=entries,
        identity=identity_key,
        statement=statement,
        notice=notice,
        design_pages=pages,
        cfg=cfg,
    )
