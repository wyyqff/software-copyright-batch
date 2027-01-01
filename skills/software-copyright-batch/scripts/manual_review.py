"""Read-only editorial review of Chinese handover materials. Hints, not registration rules."""

import argparse
import json
import re
import stat
import unicodedata
from collections import defaultdict
from pathlib import Path

ADVICE = {
    "M01": "正文提到的软件版本与项目不一。确认是旧版迁移说明还是误留版本。",
    "M02": "在运行条件或开头交代实际入口名称和启动方式，核实安装后入口是否改名。",
    "M03": "运行平台与手册列出的系统没有交集。区分开发机、测试机与用户环境。",
    "M04": "对照源码清单核实编程语言，区分标记、样式和编程语言，按实际填报口径处理。",
    "M05": "目的、功能或技术特点重复。分别说明谁遇到什么问题、可以完成什么任务、如何实现。",
    "M06": "功能概述中的操作未在手册中找到。核对是否已实现，补充真实用法或收窄范围。",
    "M07": "章节名难以查找任务。用具体对象和操作命名，如“恢复上次保存的方案”。",
    "M08": "多章存在近似整段复用。保留必要警告，核对每个场景的操作差异。",
    "M09": "缺少可执行动作。指出从哪个控件或界面开始，以及读者要做的操作。",
    "M10": "读者完成后应看到什么？说明提示、状态、示例结果或输出文件。",
    "M11": "不只靠位置、颜色或形状指代控件。补上用户实际看到的控件名。",
    "M12": "在不可逆操作前交代影响范围、备份或撤销方式，按软件真实能力说明。",
    "M13": "已提到在本机保存。请说明保存范围、迁移、备份或清理数据后的影响。",
    "M14": "章节引用超出实际操作章节数。按当前目录核对，必要时改用标题。",
    "M15": "同一套材料同时出现离线可用和必须联网的表述。区分首次激活、同步与本地功能。",
    "M16": "回放中的数值输入在本章未找到。核对示例参数、单位和小数点。",
    "M17": "本章未找到对应数值或同单位读数不符。核对示例输出、正负号、换算和舍入。",
    "M18": "本章未提及实际下载格式。核对导出用途、扩展名和接收者的打开方式。",
    "M19": "回放涉及失败或禁用状态。补充如何修正、重试及确认恢复。",
    "M20": "回放依赖组合键或功能键。核实手册是否交代按键或可替代操作。",
}

PLATFORM_ADVICE = {
    "M21": "正文与同图实测记录的单位相同，读数未对应。核对当前对象、正负号和是否已经应用。",
    "M22": "两章的独有读数互相出现在对方正文。并排打开原图，核对图序、操作阶段和对应说明。",
}

LANGUAGES = {
    ".js .mjs .cjs .jsx": ("JavaScript", r"javascript|ecmascript|\bjs\b"),
    ".ts .tsx": ("TypeScript", r"typescript|\bts\b"),
    ".py .pyw": ("Python", "python"),
    ".java": ("Java", r"java(?!script)"),
    ".cpp .cxx .cc": ("C++", r"c\+\+"),
    ".cs": ("C#", r"c#|csharp"),
    ".go": ("Go", r"(?<![a-z])go(?:lang)?(?![a-z])"),
    ".kt": ("Kotlin", "kotlin"),
    ".swift": ("Swift", "swift"),
    ".rs": ("Rust", "rust"),
    ".php": ("PHP", "php"),
    ".html .htm": ("HTML", "html"),
    ".css": ("CSS", "css"),
}

TASKS = (
    "导入|载入文件",
    "导出|下载|另存",
    "打印",
    "备份",
    "批量|批处理",
    "同步",
    "回滚|撤销",
)
ACTIONS = "打开|启动|登录|单击|点击|双击|按下|选择|选中|选取|点选|切换|输入|填写|填入|录入|修改|改为|设置|启用|关闭|下载|导出|导入|保存|拖动|拖入|粘贴|勾选|调整|执行|运行|确认|查看|搜索|添加|扫描|进入|新建|编辑|提交|上传|检查|核对"
RESULTS = "显示|出现|提示|返回|生成|得到|输出|结果|新增|更新|合计|位于|列出|可见|变化|隐藏|保存到|变为|消失|恢复|仍在|生效|呈现|成功|完成|下载到|存入|写入|自动|即可|跳转|替换|选中|带回|下载|获得"
PLATFORMS = {
    "windows": "windows|win(?:7|8|10|11|32|64)",
    "安卓": "android|安卓",
    "苹果桌面": "macos|mac os|os x",
    "linux": "linux|ubuntu|debian|fedora|centos",
    "苹果移动端": "(?<![a-z])ios|ipados|iphone",
}
NUMBER = re.compile(r"(?<![a-zA-Z0-9.])[-+]?\d+(?:\.\d+)?(?![0-9.])")
QUANTITY = re.compile(
    rf"({NUMBER.pattern})\s*(万元|元|件|箱|份|张|页|辆|套|条|人|次|小时|分钟|秒|"
    r"千克|公斤|克|毫升|升|毫米|厘米|米|%|(?:mm|cm|kg|ml|mb|gb)(?![a-z]))"
)


def norm(value):
    if not isinstance(value, str):
        raise TypeError("请检查材料文字类型")
    return unicodedata.normalize("NFKC", value).lower().strip()


def _numeric_text(value):
    # Keep the original sign. Ignore grouping commas only when they look like thousands.
    return re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", norm(value).replace("−", "-"))


def _decimal(n):
    return n.rstrip("0").rstrip(".") if "." in n else n


def numbers(value):
    return {_decimal(n) for n in NUMBER.findall(_numeric_text(value))}


def _quantity_conflicts(body, readings):
    """A correct count or input elsewhere must not mask a different amount."""
    actual = defaultdict(set)
    for value, unit in QUANTITY.findall(_numeric_text(body)):
        actual[unit].add(_decimal(value))
    compared = False
    conflicts = []
    for index, reading in readings:
        for value, unit in QUANTITY.findall(_numeric_text(reading)):
            if unit not in actual:
                continue
            compared = True
            if _decimal(value) not in actual[unit]:
                conflicts.append(index)
                break
    return conflicts if compared else None


def compact(value):
    return re.sub(r"[\W_]+", "", norm(value))


def mentions(text, pattern):
    for part in re.split("[。！？；，、\n]", text):
        if re.search(pattern, part) and not re.search(
            "暂不|不支持|无需|不能|不含|不提供|无法|尚未|未实现|不涉及|不具备|不包含|计划|拟增加",
            part,
        ):
            return True
    return False


def check_fields(cfg, manual, chapters, text, add):
    fields = cfg["fields"]
    names = [cfg["name"], fields.get("软件简称", ""), "本软件", "本系统"]
    named = "|".join(re.escape(norm(name)) for name in names if norm(name))
    product = re.compile(
        rf"(?:{named})\s*(?:的?版本(?:号)?(?:为|是)?\s*[:为]?)?\s*(v\d+(?:\.\d+)+)(?![\d.])"
    )
    version = norm(cfg["version"]).removeprefix("v")
    for key, value in [
        ("手册", text),
        ("交接说明", cfg.get("handoff", "")),
        ("填表参考", "\n".join(fields.values())),
    ]:
        if any(v[1:] != version for v in product.findall(norm(value))):
            add("M01", key)
    launch = norm(
        manual.get("intro", "")
        + "\n"
        + manual.get("requirements", "")
        + "\n"
        + "\n".join(c["body"] for c in chapters[:2])
    )
    entry = Path(cfg.get("entry", "")).name
    if entry and (
        norm(entry) not in launch
        or not re.search("运行|双击|打开|安装|启动|访问|执行|进入", launch)
    ):
        add("M02", "开头与运行条件")

    def platforms(raw):
        return {key for key, rx in PLATFORMS.items() if re.search(rx, norm(raw))}

    a = platforms(fields.get("该软件的运行平台 / 操作系统", ""))
    b = platforms(manual.get("requirements", ""))
    if a and b and a.isdisjoint(b):
        add("M03", "运行条件与平台")
    ext = {Path(path).suffix.lower() for path in cfg.get("source", [])}
    lang = norm(fields.get("编程语言", ""))
    gaps = [
        name
        for suffixes, (name, pattern) in LANGUAGES.items()
        if ext.intersection(suffixes.split()) and not re.search(pattern, lang)
    ]
    if gaps:
        add("M04", "编程语言 · " + "、".join(gaps))
    seen = {}
    for field in ("开发目的", "软件的主要功能", "软件的技术特点"):
        key = compact(fields.get(field, ""))
        if key and key in seen:
            add("M05", f"{seen[key]}与{field}")
        seen[key] = field
    for task in TASKS:
        if mentions(fields.get("软件的主要功能", ""), task) and not mentions(
            text, task
        ):
            add("M06", "主要功能 · " + task.split("|")[0])
    if re.search(
        "本地存储|本机存储|存到本机|本机保存|保存在本机|当前浏览器|浏览器的本地", text
    ) and not re.search("备份|迁移|清理|清除|换机|换.*电脑|丢失|转移", text):
        add("M13", "本地存储")
    joint = "\n".join([text, cfg.get("handoff", ""), *fields.values()])
    if re.search("无需联网|不需要联网|离线可用|完全离线|可离线", joint) and re.search(
        "必须联网|仅可在线|必须连接互联网|需保持联网|离线不可用", joint
    ):
        add("M15", "运行条件与交接说明")


def check_chapter(chapter, location, seen, add):
    title = norm(chapter["title"])
    body = chapter["body"]
    task_title = re.sub(r"^第?\s*[\d一二三四五六七八九十]+[章节步.、\s]*", "", title)
    if re.fullmatch(
        r"(?:截图|操作步骤|功能介绍|功能说明|操作说明|操作页面|页面展示|界面说明|页面|使用方法|功能|模块|图示|步骤|操作|界面)?[\d\s]*",
        task_title,
    ):
        add("M07", location)
    for para in body.splitlines():
        key = re.sub(r"\d+", "#", compact(para))
        if len(key) >= 28:
            if key in seen and seen[key] != location:
                add("M08", f"{location}与{seen[key]}")
                break
            seen[key] = location
    if not re.search(ACTIONS, body):
        add("M09", location)
    if not re.search(RESULTS, body):
        add("M10", location)
    if re.search(
        r"(?:点击|单击|按下|选择|点选)(?:左侧|右侧|上方|下方|[左右][上下]角|[红黄蓝绿黑白橙]色|圆形|方形)(?:的)?(?:按钮|图标|箭头)(?:[，,。；、\s]|$)",
        body,
    ):
        add("M11", location)
    danger = re.search(
        "永久删除|删除全部|全部删除|清空(?:全部)?(?:数据|记录|列表|历史|库)|覆盖原文件|恢复出厂",
        body,
    )
    if danger and not re.search(
        "备份|无法撤销|不可撤销|不可恢复|无法恢复|确认|慎重|谨慎|不要|请勿|切勿|撤回|回收站",
        body[: danger.start()],
    ):
        add("M12", location)


def check_scene(scene, body, location, add):
    steps, checks = scene["steps"], scene["checks"]
    actual = numbers(body)
    missing_inputs = []
    numeric_checks = []
    results = set()
    formats = set()
    shortcuts = []
    for index, step in enumerate(steps, 1):
        action = step["action"]
        value = norm(str(step.get("value", "")))
        if (
            action == "fill"
            and re.fullmatch(r"[+-]?\d+(?:\.\d+)?", value)
            and numbers(value) - actual
        ):
            missing_inputs.append(index)
        if action == "download":
            suffix = norm(step["suffix"]).lstrip(".")
            if suffix and not re.search(
                r"(?<![a-z0-9])" + re.escape(suffix) + r"(?![a-z0-9])", norm(body)
            ):
                formats.add(suffix)
        if action in ("key", "press") and re.match(
            r"(?:(?:control|alt|meta|shift)\+|f\d{1,2}$)", value
        ):

            def key(raw):
                return (
                    re.sub(r"\s+", "", norm(raw))
                    .replace("control", "ctrl")
                    .replace("command", "meta")
                    .replace("⌘", "meta+")
                )

            if key(value) not in key(body):
                shortcuts.append(index)
    recovery = []
    for index, check in enumerate(checks, 1):
        expected = str(check.get("text", check.get("contains", "")))
        if hits := numbers(expected):
            numeric_checks.append((index, expected))
            results.update(hits)
        if (
            re.search(
                "错误|无法|无效|失败|超出|不足|放不下|不能为空|不合法|格式不正确",
                expected,
            )
            or check.get("enabled") is False
            or (":disabled" in check.get("selector", "") and check.get("count", 1) > 0)
        ):
            recovery.append(index)

    def at(kind, indexes):
        return f"{location} · {kind} " + "、".join(map(str, indexes))

    if missing_inputs:
        add("M16", at("步骤", missing_inputs))
    if results and results.isdisjoint(actual):
        add("M17", at("检查", [i for i, _ in numeric_checks]))
    elif mismatch := _quantity_conflicts(body, numeric_checks):
        add("M17", at("检查", mismatch))
    if formats:
        add(
            "M18",
            location
            + " · "
            + "、".join(
                s.upper() for s in sorted(formats) if re.fullmatch("[a-z0-9]{1,10}", s)
            ),
        )
    if recovery and not re.search(
        "重试|重新|改回|修正|调整|检查|恢复|再次|更换|重选|重填|重置|撤销|修改|重启|改用|纠正",
        body,
    ):
        add("M19", at("检查", recovery))
    if shortcuts:
        add("M20", at("步骤", shortcuts))


def review(cfg, scenes=None):
    findings = []

    def add(code, location):
        findings.append({"code": code, "location": location, "advice": ADVICE[code]})

    manual = cfg["manual"]
    chapters = manual["chapters"]
    if (
        not isinstance(chapters, list)
        or not chapters
        or not isinstance(cfg["fields"], dict)
    ):
        raise ValueError("请检查手册章节与填表字段")
    blocks = [
        manual.get(k, "")
        for k in ("intro", "features", "requirements", "faq", "glossary")
    ]
    blocks.extend(c["title"] + "\n" + c["body"] for c in chapters)
    text = "\n".join(blocks)
    check_fields(cfg, manual, chapters, text, add)
    if any(
        int(n) > len(chapters) or int(n) == 0
        for n in re.findall(
            r"(?:见|参阅|参考|转到|回到)\s*第\s*(\d{1,5})\s*章", norm(text)
        )
    ):
        add("M14", "手册交叉引用")
    by_image = {}
    if scenes is not None:
        if not isinstance(scenes, list):
            raise ValueError("请检查场景结构")
        for scene in scenes:
            if scene["file"] in by_image or any(
                not isinstance(scene[k], list) for k in ("steps", "checks")
            ):
                raise ValueError("请核对场景步骤、检查条件与图名")
            by_image[scene["file"]] = scene
    seen = {}
    unmatched = []
    matched = 0
    for i, chapter in enumerate(chapters, 1):
        loc = f"操作章节 {i}"
        check_chapter(chapter, loc, seen, add)
        scene = by_image.get(chapter["image"])
        if scene:
            check_scene(scene, chapter["body"], loc, add)
            matched += 1
        else:
            unmatched.append(i)
    skipped = [] if matched else ["M16", "M17", "M18", "M19", "M20"]
    return {
        "checked": [code for code in ADVICE if code not in skipped],
        "skipped": skipped,
        "chapters": len(chapters),
        "matched": matched,
        "unmatched": unmatched,
        "findings": sorted(findings, key=lambda item: item["code"]),
    }


def _platform_review(cfg, data, inventory):
    """Use checked observations, not expected values or a second replay."""
    result = review(cfg)
    chapters = cfg["manual"]["chapters"]
    readings = defaultdict(list)
    for i, task in enumerate(inventory, 1):
        row = data["results"][task]
        readings[row["image"]].append((i, row["observed"]))

    def add(code, location):
        result["findings"].append(
            {"code": code, "location": location, "advice": PLATFORM_ADVICE[code]}
        )

    def wording(text):
        return " ".join(unicodedata.normalize("NFKC", text).split())

    missing, bodies, markers = [], {}, defaultdict(set)
    comparable = 0
    for pos, chapter in enumerate(chapters, 1):
        rows = readings.get(chapter["image"])
        if not rows:
            missing.append(pos)
            continue
        bodies[pos] = wording(chapter["body"])
        mismatch = _quantity_conflicts(chapter["body"], rows)
        if mismatch is not None:
            comparable += 1
        if mismatch:
            add("M21", f"操作章节 {pos} · 实测模板 " + "、".join(map(str, mismatch)))
        for _, value in rows:
            mark = wording(value)
            if 4 <= len(mark) <= 100 and any(c.isalpha() for c in mark):
                markers[mark].add(pos)

    # A shared label, bare number or a one-way cross-reference is not a swap.
    links = defaultdict(set)
    for mark, owners in markers.items():
        if len(owners) != 1:
            continue
        token = re.compile(
            r"(?<![A-Za-z0-9.+-])" + re.escape(mark) + r"(?![A-Za-z0-9.+-])"
        )
        owner = next(iter(owners))
        links[owner].update(pos for pos, body in bodies.items() if token.search(body))
    for first, targets in sorted(links.items()):
        if len(targets) == 1:
            second = next(iter(targets))
            if first < second and links.get(second) == {first}:
                add("M22", f"操作章节 {first} 与 {second}")

    result["platform"] = {
        "matched": len(bodies),
        "unmatched": missing,
        "observations": len(inventory),
        "comparable": comparable,
    }
    result["checked" if comparable else "skipped"].append("M21")
    result["checked" if len(links) > 1 else "skipped"].append("M22")
    return result


def review_case(case, *, platform=False, spec=None):
    base = Path(case)

    def linked(p):
        return p.is_symlink() or bool(
            getattr(p.lstat(), "st_file_attributes", 0)
            & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
        )

    def read(name, optional=False):
        path = base / name
        if optional and not path.is_symlink() and not path.exists():
            return None
        if linked(path) or not path.is_file() or path.stat().st_size > 8_000_000:
            raise ValueError("配置须为普通文件且大小合理")
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if data is None:
            raise ValueError("配置为空")
        return data

    if platform or spec is not None:
        # An explicit request authorizes the same reads as platform_review.
        # Do not silently fall back to a web replay when a record is stale.
        import platform_review
        from reuse_review import local

        base = local(base)
        cfg = read("project.json")
        data, scope = platform_review._review(base, spec, None)
        if cfg != read("project.json"):
            raise ValueError("复核期间项目记录发生变化")
        return _platform_review(cfg, data, scope.inventory)
    if linked(base) or not base.is_dir():
        raise ValueError("请使用普通项目目录")
    return review(read("project.json"), read("scenes.json", optional=True))


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="按填表参考与场景复核中文手册，只读且仅提供提示"
    )
    parser.add_argument("case", type=Path)
    parser.add_argument(
        "--platform",
        action="store_true",
        help="按同版 platform.json 逐章核对原生实测记录",
    )
    parser.add_argument("--spec", type=Path, help="原生实测所用规格，隐含 --platform")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = review_case(args.case, platform=args.platform, spec=args.spec)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        RecursionError,
        ImportError,
    ):
        message = (
            "未完成原生手册复核。请先用相同规格运行 platform_review.py，核实当前版本、记录和填表字段。"
            if args.platform or args.spec is not None
            else "未完成复核，请检查项目目录、project.json、可选的 scenes.json 及其结构。"
        )
        print(
            json.dumps({"error": message}, ensure_ascii=False) if args.json else message
        )
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        native = result.get("platform")
        if native:
            print(
                f"手册共 {result['chapters']} 章，原生记录关联 {native['matched']} 章，"
                f"其中 {native['comparable']} 章有同单位数值可比。"
                f"发现 {len(result['findings'])} 条编辑建议。未核网页回放，仍须看图。"
            )
            if native["unmatched"]:
                print("未关联实测读数的章节", "、".join(map(str, native["unmatched"])))
        else:
            print(
                f"手册共 {result['chapters']} 章，匹配回放 {result['matched']} 章，发现 {len(result['findings'])} 条编辑建议。"
            )
        if not native and result["matched"] < result["chapters"]:
            print(
                "以下章节跳过 M16 至 M20，请另核实际操作",
                "、".join(map(str, result["unmatched"])),
            )
        for item in result["findings"]:
            print(item["code"], item["location"], item["advice"])
        print("仅作编辑提醒，逐项核实后再决定如何处理。结果不代表登记资格。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
