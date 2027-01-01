"""Evidence review for small utilities. Offline checks cannot prove market absence."""

import re
import unicodedata
from datetime import date

from research_review import concrete, norm, reference

DEFAULT_MARKET = "中国大陆"
CYCLES = {"daily", "weekly", "monthly", "term", "batch", "per_file"}
CHANNELS = {
    "builtin": "内置办法",
    "leader": "主流软件",
    "utility": "开源、小工具或插件",
}


def template():
    """An existing solution needs only a task and a single documented hit."""
    return {
        "task": "",
        "audience": "",
        "input": "",
        "output": "",
        "core": {"input": "", "output": ""},
        "gap": "",
        "access": "",
        "reach": {"url": "", "scope": "", "finding": "", "route": ""},
        "checks": [],
        "signals": [],
    }


def _text(item, key):
    value = item.get(key)
    return value.strip() if isinstance(value, str) else ""


_VAGUE = frozenset(
    [
        "待填",
        "待核",
        "待验证",
        "略",
        "tbd",
        "全部用户",
        "所有人",
        "普通用户",
        "目标用户",
        "潜在用户",
        "用户",
        "小工具",
        "手动处理",
        "手工操作",
        "经常",
        "偶尔",
        "一次",
        "仅一次",
        "只有一次",
        "仅发生一次",
        "没用过",
        "浪费时间",
        "提高效率",
        "效率低",
        "方便使用",
        "更方便",
        "省时间",
        "节省时间",
        "更美观",
        "更快",
        "更好用",
        "未找到",
        "没有竞品",
        "未覆盖",
        "不支持",
        "无此功能",
        "没有",
        "可以",
    ]
)


def _specific(text):
    return concrete(text) and norm(text) not in _VAGUE


def valid_market(value):
    return _specific(value) and norm(value) not in {
        "不限",
        "全球",
        "全部",
        "随便",
        "任意",
        "跳过",
        "all",
        "any",
        "off",
        "false",
    }


def _original(item):
    # Share URL safety, credential checks and tracking-alias handling with the
    # fieldbook. Issue threads by different people may share a domain.
    from fieldbook import key

    url = _text(item, "url")
    if not reference(url):
        return None
    try:
        host, path, query = key(url)
    except ValueError:
        return None
    if host == "github.com":
        return host, path.casefold(), ()
    return host, path, query


def _recent(item, key, days=None):
    try:
        then = date.fromisoformat(_text(item, key))
    except ValueError:
        return False
    age = (date.today() - then).days
    return age >= 0 and (days is None or age <= days)


def _competition(checks, reasons):
    seen, names, results, checked = set(), set(), set(), set()
    for check in checks:
        if not isinstance(check, dict):
            reasons.append("逐项记录实际核查过的办法")
            continue
        kind, name, result, finding = (
            _text(check, k) for k in ("kind", "name", "result", "finding")
        )
        # An authorised local replay must not expose a private URL or path.
        local = kind == "history"
        url = None if local else _original(check)
        if (
            kind not in (*CHANNELS, "plugin", "history")
            or not _specific(name)
            or not _specific(finding)
            or not _recent(check, "checked_on")
            or (not local and not url)
        ):
            reasons.append("核实替代办法、七日内复查日期、具体原文及同一任务的结果")
            continue
        # Last week's proof that another tool worked does not expire into a
        # fresh opportunity. Only a new comparison can overturn that finding.
        if result == "covered":
            return name, seen
        if not _recent(check, "checked_on", 7):
            reasons.append(f"请在近七日内重新核实 {name} 的缺口")
            continue
        if result != "gap":
            reasons.append(f"{name} 能否完成核心任务仍待核实")
            continue
        if local:
            continue
        if url in seen or norm(name) in names or norm(finding) in results:
            reasons.append("不同替代办法要有独立的原文、名称和操作结果")
            continue
        seen.add(url)
        names.add(norm(name))
        results.add(norm(finding))
        checked.add("utility" if kind == "plugin" else kind)
    missing = [label for kind, label in CHANNELS.items() if kind not in checked]
    if missing:
        reasons.append("需核对" + "、".join(missing))
    return "", seen


def _reports(signals, competition, reasons):
    urls, actors, events = set(), set(), set()
    for signal in signals:
        if not isinstance(signal, dict):
            reasons.append("请逐条核实用户原帖")
            continue
        url = _original(signal)
        status = _text(signal, "status")
        if status == "solved" and url:
            return True
        if status != "open" or not url or not _recent(signal, "occurred_on", 365):
            reasons.append("核实近一年实际发生的原帖及最新处理结果")
            continue
        actor, workaround, cost, recurrence = (
            _text(signal, k) for k in ("actor", "workaround", "cost", "recurrence")
        )
        if not all(map(_specific, (actor, workaround, cost, recurrence))):
            reasons.append("逐条说明谁在何时重复做了什么、实际损失多少")
            continue
        event = norm(workaround), norm(cost)
        if (
            url in competition
            or url in urls
            or norm(actor) in actors
            or event in events
        ):
            reasons.append("同一原帖、同一报告者、转载或竞品说明不能重复计作需求")
            continue
        urls.add(url)
        actors.add(norm(actor))
        events.add(event)
    if len(urls) < 2:
        reasons.append("需两位独立使用者尚未解决的重复手工任务")
    return False


def _channel(host):
    # Treat mobile views and community subdomains as the same channel.
    parts = host.split(".")
    size = (
        3
        if host.endswith((".com.cn", ".org.cn", ".edu.cn", ".gov.cn", ".co.uk"))
        else 2
    )
    return ".".join(parts[-size:])


def _thread(url):
    """Map known thread and reply aliases without changing V7 research records."""
    host, path, _ = url
    channel = _channel(host)
    if channel == "v2ex.com":
        match = re.fullmatch(r"/(?:amp/)?t/(\d+)", path)
    elif host == "meta.appinn.net":
        match = re.fullmatch(r"/t/[^/]+/(\d+)(?:/\d+)?", path)
    elif host == "bbs.wps.cn":
        match = re.fullmatch(r"/topic/(\d+)", path)
    else:
        return url
    return (channel, match[1]) if match else url


def _later_batch(signal, thread, reserved):
    """Only a new delivery to the same operator counts, not another row or retry."""
    proof = signal.get("next_batch")
    if not isinstance(proof, dict) or not _recent(proof, "occurred_on", 365):
        return False
    later = date.fromisoformat(proof["occurred_on"].strip())
    if later <= date.fromisoformat(signal["occurred_on"].strip()):
        return False
    trigger = _text(proof, "trigger")
    if not _specific(trigger) or norm(trigger) in {
        norm(_text(signal, k)) for k in ("recurrence", "workaround", "cost", "scene")
    } | {"下一批", "又一批", "第二批", "再次使用", "重试", "同批", "重新导入"}:
        return False
    source = _original(proof)
    if not source:
        return False
    ref = _thread(source)
    if ref != thread and ref in reserved:
        return False
    reserved.add(ref)
    return True


def cross_context(record):
    """Stable tie hint for V8. Dates and eligibility are checked outside sorting."""
    reports = record.get("signals") if isinstance(record, dict) else None
    if not isinstance(reports, list):
        return False
    pairs = set()
    for report in reports:
        if not isinstance(report, dict):
            continue
        url = _original(report)
        scene = _text(report, "scene")
        if url and _specific(scene):
            pairs.add((_channel(url[0]), norm(scene)))
    return len({c for c, _ in pairs}) > 1 and len({s for _, s in pairs}) > 1


def _market(data, market, competition, reasons):
    """Check evidence structure, not citizenship, truth of a post or market size."""
    channels, scenes, threads = set(), set(), set()
    used = {_thread(url) for url in competition}
    target = norm(market)
    reserved = used | {_thread(_original(s)) for s in data["signals"]}
    # Match only bare provenance labels. Professionals may work in translation.
    ungrounded = {
        "中文",
        "翻译",
        "中文翻译",
        "中文翻译转载",
        "中文论坛",
        "中文求助",
        "译文",
        "转载",
        "转述",
        "用户",
        "本地",
    }
    for signal in data["signals"]:
        # Basic dates, URLs, actors and unresolved status were checked by _reports.
        original = _original(signal)
        thread = _thread(original)
        if thread in threads or thread in used:
            reasons.append("同一主题的镜像、分页或回复不能作为另一份独立需求")
            continue
        threads.add(thread)
        local = norm(_text(signal, "local"))
        fact = local.removeprefix(target)
        if not local.startswith(target) or not _specific(fact) or fact in ungrounded:
            reasons.append(
                "每份原帖的 local 须写目标市场名和当地工作事实，不能只看语言"
            )
            continue
        cycle = _text(signal, "cycle")
        recurrence = norm(_text(signal, "recurrence"))
        if cycle not in CYCLES or recurrence.startswith(
            ("仅本次迁移", "仅此一次", "只有这一次")
        ):
            reasons.append(
                "核实同一操作者下次独立触发的周期，单次迁移或单批内多条不算复用"
            )
            continue
        if cycle == "batch" and not _later_batch(signal, thread, reserved):
            reasons.append(
                "batch 需补同一人后来独立收件的 next_batch 原文、实际日期与新触发事实"
            )
            continue
        scene = _text(signal, "scene")
        if not _specific(scene) or norm(scene) in {
            norm(_text(signal, "actor")),
            target,
        }:
            reasons.append("在 scene 记录实际岗位和工作环节，不能只改报告者代号")
            continue
        channels.add(_channel(original[0]))
        scenes.add(norm(scene))
    individual = [s for s in data["signals"] if _text(s, "cycle") == "per_file"]
    if individual and not any(
        re.search(r"每.{0,7}(?:不同|收到|收取|新来|发来|换一)", norm(_text(s["per_file"], "repeat")))
        for s in individual
        if isinstance(s.get("per_file"), dict)
    ):
        reasons.append("逐件复核至少一位当事人须明确说明每逢新的原件就独立触发，不能只按单批文件数量推测")
    if len(channels) < 2 and len(scenes) < 2:
        reasons.append("从另一独立渠道或另一真实工作场景查证同一任务")
    reach = data.get("reach")
    reach = reach if isinstance(reach, dict) else {}
    context = _original(reach)
    if not context or _thread(context) in reserved:
        reasons.append("reach.url 需独立于求助和竞品的工作流程原文，说明还会有谁反复用")
    if _text(reach, "scope") not in {"common", "host"}:
        reasons.append("核实输入能从普通文件或常用宿主日常取得，不以冷门平台交集立项")
    finding = _text(reach, "finding")
    route = _text(reach, "route")
    popularity = r"[月日]活(?:跃?[用设人]|达|超|\d|$)|装机量|下载量|点赞数|星数|star数"
    if re.search(popularity, norm(finding)):
        reasons.append(
            "把平台热度留在调研备注，reach.finding 只记录具体工作的实际发生范围"
        )
    if (
        not _specific(finding)
        or not _specific(route)
        or len({norm(finding), norm(route), norm(data["access"]), norm(data["gap"])})
        != 4
    ):
        reasons.append("分别说明同一工作如何普遍发生、在哪里触达操作者并交给谁")
    return {"reports": len(threads), "channels": len(channels), "scenes": len(scenes)}


# Refute explicit contradictions. Do not infer frequency or size from keywords.
_PERIOD = {
    "daily": r"(?:每|逐|按)(?:个)?(?:工作日|天|日)|天天|早晚班|daily",
    "weekly": r"(?:每|逐|按)(?:个)?(?:周|星期|礼拜)|周周|weekly",
    "monthly": r"(?:每|逐|按)(?:个)?月|月月|月度|月初|月底|月末|月结|monthly",
    "term": r"(?:每|按)(?:个)?(?:季度?|学期|结算期|账期|年度?)|季末|quarterly",
}
_SINGLE = re.compile(
    r"(?:仅|只有|只需|只做|就|只发生)(?:了)?(?:这|本)?(?:一次|一批|一回)|"
    r"(?:一次性?|单次|本次|这次|同一批|同一份).{0,12}(?:迁移|换机|搬家|导入|逐|重试|分批|导出)|"
    r"(?:换机|搬家|迁移|导入).{0,12}(?:只此一次|一次性|这一次|再也不用)"
)
_JOINT = re.compile(
    r"(?:两|二|2|多|双)(?:个|款|套|家|种|边的|端的)?(?:专用|特定|不同|冷门|小众)?"
    r"(?:平台|系统|软件|应用|账号|账户|权限|客户端|宿主)|"
    r"同时(?:拥有|开通|使用|持有|安装|登录|接入|具备|取得|获得).{0,30}(?:和|与|及|、|两|双)"
)


def _file_evidence(signal):
    """Separate jobs on distinct files, with no extrapolation to a calendar."""
    unit = signal.get("per_file")
    if not isinstance(unit, dict):
        return False
    fields = [_text(unit, key) for key in ("trigger", "repeat", "outcome")]
    if not all(map(_specific, fields)) or len(set(map(norm, fields))) != 3:
        return False
    # A plural noun in the trigger cannot turn a row loop into separate jobs.
    repeat = norm(fields[1])
    text = norm(" ".join([_text(signal, "recurrence"), *fields]))
    if _SINGLE.search(text) or any(re.search(p, text) for p in _PERIOD.values()):
        return False
    if re.search(
        r"(?:同一?|这|本|单|一)批(?:次|内|里|中|的|清单|文件|附件|表格|报表)|"
        r"一次性(?:收|转|搬|导|传|交|迁)|(?:一次|本次|仅为)搬家|"
        r"(?:同一|同个|这一个|原来那)[个份件张]?(?:文件|文档|工作簿|报表|清单|附件).{0,12}(?:重试|再试|反复)|"
        r"(?:合并|合订|汇总|只交|只出).{0,5}(?:一|1)[份个张件]",
        text,
    ):
        return False
    return bool(
        re.search(r"不同|每[个份件次一]|逐[份个件]|各自|分别", repeat)
        and re.search(r"文件|文档|报表|工作簿|表格|原件|附件|单据|图纸|清单", repeat)
    )


def _routine(data, reasons):
    reach = data["reach"]
    # The narrowest acquisition condition, not the final file extension,
    # determines whose work is actually supported by the independent source.
    joint = any(
        _JOINT.search(data[k])
        and not re.search(r"任[一选意]|二选一|均可|任选其一|不必同时|无需同时", data[k])
        for k in ("input", "access")
    )
    if joint and not (
        _JOINT.search(reach["finding"])
        or re.search(
            r"两端|双方|分别从|同时从|同时拿到|两边|缺一不可", reach["finding"]
        )
    ):
        reasons.append(
            "输入涉及多套来源。查同一岗位日常能否同时取得这些输入，在 reach.finding "
            "核对组合本身。只有单端流程或通用文件格式不足以证明"
        )
    for i, signal in enumerate(data["signals"], 1):
        host, path, _ = _original(signal)
        if host == "github.com" and re.fullmatch(
            r"/[^/]+/[^/]+(?:/(?:issues|pulls|discussions|releases|issues/new))?", path
        ):
            reasons.append(
                f"第{i}条指向 GitHub 项目或列表，追到当事人的具体求助及维护者最新答复"
            )
        cycle = signal["cycle"].strip()
        if cycle == "per_file":
            if not _file_evidence(signal):
                reasons.append(f"第{i}条逐件任务须核 per_file 触发、不同原件的重复动作和分别交出的结果")
            continue
        if cycle == "batch":
            continue  # already backed by a separate, dated delivery
        text = norm(signal["recurrence"])
        seen = {key for key, pattern in _PERIOD.items() if re.search(pattern, text)}
        if seen and cycle not in seen:
            reasons.append(
                f"第{i}条的 cycle 与 recurrence 所述周期不符，回查当事人实际重复的动作"
            )
        elif (
            text in CYCLES
            or not seen
            and (
                _SINGLE.search(text)
                or re.search(
                    r"每(?:次|逢|一批|批)(?:有|来|接|收|导|处理|重试|需|在)|来一批|不定期|偶发|不定时|按批",
                    text,
                )
            )
        ):
            reasons.append(
                f"第{i}条未证明固定周期。查同一人另一次独立任务，"
                "不定期收件用 batch 和 next_batch，逐行、分段或重试仍只算一次"
            )


# These flags can disprove a match, never prove one. In particular, possession
# of several versions does not follow from receiving a large batch of files.
_EXTRA = {
    "同名": r"同名|重名|名称相同|同一文件名",
    "多版本": r"(?:多|两|不同|历次|新旧|[2-9])(?:个|份|套|种)?版本|多版(?:本|对照|比对)|"
    r"(?:多|两|三|四|五|[2-9])(?:份|个)(?:不同的?)?(?:同名|重名|候选)|新旧两版",
    "多端输入": _JOINT.pattern + r"|两端|双方分别|分别从|两边|多源",
    "来源判定": r"(?:倒查|反查|追查|推断|比对|判断|判定|核验|确认|区分|识别).{0,6}(?:来源|源版本)|"
    r"来源(?:核验|判定|追溯)|溯源",
}
_BARE = re.compile(
    r"(?:多个|多份|一份|同名|原始|批量|用户|本地|常用|待处理|已有|现有|原)?"
    r"(?:文件|资料|数据|文档|表格|报表|清单|输入|输出|结果|附件|记录|信息|"
    r"报告|导出|导入|比对|比较|对照|处理|核对|操作|版本|来源|异常|差异|"
    r"csv|pdf|excel|wps|xlsx?|docx?|图片|文本)"
)


def conditions(*fields):
    """Risk prompts for the analyst, including late additions to a trial."""
    return {
        key
        for field in fields
        for key, pattern in _EXTRA.items()
        if re.search(pattern, field)
        and not (
            key == "多端输入"
            and re.search(r"不必同时|无需同时|任选其一|二选一|任一平台", field)
        )
    }


def required_conditions(record):
    return conditions(*(record[k] for k in ("task", "input", "access", "output", "gap")))


def _phrase(text):
    # Preserve qualifiers, decimal points, signs and case-sensitive units.
    return " ".join(unicodedata.normalize("NFKC", text).split()).rstrip("。")


def _mentions(terms, text):
    """Check both sides of *this* event. A negative about supply is not supply."""
    source, result = terms
    line = _phrase(text)
    if not (
        0 <= line.find(source) <= line.rfind(result) - len(source)
        or 0 <= line.find(result) <= line.rfind(source) - len(result)
    ):
        return False
    return not (
        re.search(
            r"(?:没有|缺少|拿不到|无法取得|未持有|未收到|并无|假设有|若有|如有)\s*"
            + re.escape(source),
            line,
        )
        or re.search(
            r"(?:无需|不必|不需要|未要求|不要求|假定要|推测要)\s*" + re.escape(result),
            line,
        )
        or re.search(r"原帖未(?:提|说明)|尚未核实|待核实|只是推测|仅为假设", line)
    )


def _direct(data, reasons):
    """Require the same minimal job per primary source, without pooling authors."""
    core = data.get("core")
    core = core if isinstance(core, dict) else {}
    source, result = (_phrase(_text(core, k)) for k in ("input", "output"))
    if any(
        not _specific(term)
        or len(norm(term)) < 2
        or _BARE.fullmatch(norm(term))
        or term not in _phrase(data[key])
        for key, term in (("input", source), ("output", result))
    ) or source == result:
        reasons.append(
            "用 demand.core.input 和 core.output 从 input、output 各取一个具体短语，"
            "分别指出缺一不可的原件条件和当事人所求的最小结果"
        )
        return

    required = required_conditions(data)
    for i, signal in enumerate(data["signals"], 1):
        cycle = _text(signal, "cycle")
        events = {"recurrence": signal["recurrence"]}
        if cycle == "per_file":
            unit = signal["per_file"]
            events["recurrence"] += "；" + "；".join(
                _text(unit, k) for k in ("trigger", "repeat", "outcome")
            )
        if cycle == "batch":
            events["next_batch.trigger"] = signal["next_batch"]["trigger"]
        for field, event in events.items():
            if not _mentions((source, result), event):
                reasons.append(
                    f"第{i}条 {field} 未同时对应 core.input 与 core.output，"
                    "回查同一人此时实际取得的原件和必须交出的结果"
                )
            if missing := required - conditions(event):
                reasons.append(
                    f"第{i}条 {field} 待核{'、'.join(sorted(missing))}，不能借用他人的条件"
                )
    finding = data["reach"]["finding"]
    if not _mentions((source, result), finding) or not required <= conditions(finding):
        reasons.append(
            "reach.finding 需独立印证该输入条件下同一工作如何发生，不能只查相邻任务"
        )
    if not any(
        result in _phrase(c["finding"])
        for c in data["checks"]
        if _text(c, "kind") != "history"
    ):
        reasons.append(
            "去掉自拟附加功能，再用最强现成办法核实 core.output，查明最小结果是否已覆盖"
        )


def assess(row, *, market=DEFAULT_MARKET, routine=True, direct=True):
    """Return an explainable outcome without reading scores or mutating evidence."""
    data = row.get("demand")
    if not isinstance(data, dict):
        data = {}
    task = _text(data, "task")
    reasons = []
    checks = data.get("checks")
    signals = data.get("signals")
    peer, refs = _competition(checks if isinstance(checks, list) else [], reasons)
    if peer or _reports(signals if isinstance(signals, list) else [], refs, reasons):
        return {
            "state": "covered",
            "task": task,
            "incumbent": peer,
            "reasons": [
                f"{peer} 已覆盖核心任务" if peer else "原帖已确认现成办法能解决核心任务"
            ],
        }
    if not _specific(task) or not _specific(_text(data, "audience")):
        reasons.append("明确使用者和单一核心任务")
    fields = [_text(data, k) for k in ("input", "output", "gap", "access")]
    if not all(map(_specific, fields)) or len(set(map(norm, fields))) != len(fields):
        reasons.append("分别写清手头输入、可用结果、现存缺口和使用者实际取得输入的途径")
    if len(_text(data, "output")) > 80:
        reasons.append("请用不超过 80 字说明同题对照要得到的结果")
    result = {}
    if market is not None and not reasons:
        result["breadth"] = _market(data, market, refs, reasons)
        if routine and not reasons:
            _routine(data, reasons)
            if direct and not reasons:
                _direct(data, reasons)
    return {
        **result,
        "state": "research" if reasons else "eligible",
        "task": task,
        "incumbent": "",
        "reasons": list(dict.fromkeys(reasons)),
    }


def _possible_hit(row):
    data = row.get("demand")
    if not isinstance(data, dict):
        return False
    for key, field, unresolved in (
        ("checks", "result", {"covered", "unknown"}),
        ("signals", "status", {"solved"}),
    ):
        records = data.get(key)
        if isinstance(records, list) and any(
            isinstance(r, dict) and _text(r, field) in unresolved for r in records
        ):
            return True
    return False


def _identities(row, card, market):
    # Use the same punctuation and unit rules as the cross-work catalogue.
    from discovery import problem_key

    for field, value in (
        ("task", card["task"]),
        ("problem", _text(row, "opportunity")),
    ):
        if _specific(value):
            yield field, problem_key(value)
    data = row.get("demand")
    if isinstance(data, dict) and isinstance(data.get("signals"), list):
        refs = frozenset(
            _original(s) for s in data["signals"] if isinstance(s, dict)
        ) - {None}
        if len(refs) >= 2:
            yield "reports", refs if market is None else frozenset(map(_thread, refs))


def _groups(rows, cards, market):
    # A and B can share a task while B and C share a loss. Preserve the input
    # order inside each connected group, including explicitly discarded rows.
    owners = {}
    groups = [[i] for i in range(len(rows))]
    for i, (row, card) in enumerate(zip(rows, cards)):
        for key in _identities(row, card, market):
            owner = owners.setdefault(key, i)
            if groups[owner] is not groups[i]:
                merged = groups[owner] + groups[i]
                for j in merged:
                    groups[j] = merged
    return (sorted(group) for i, group in enumerate(groups) if i == group[0])


def pool(rows, *, market=DEFAULT_MARKET, routine=True, direct=True):
    """Propagate a single counterexample through renamed tasks and sibling routes."""
    from discovery import problem_key

    cards = [
        assess(row, market=market, routine=routine, direct=direct) for row in rows
    ]
    for group in _groups(rows, cards, market):
        if len(group) < 2:
            continue
        peer = next((cards[i]["incumbent"] for i in group if cards[i]["incumbent"]), "")
        covered = any(cards[i]["state"] == "covered" for i in group)
        unresolved = any(_possible_hit(rows[i]) for i in group)
        labels = {
            (problem_key(cards[i]["task"]), problem_key(_text(rows[i], "opportunity")))
            for i in group
            if cards[i]["state"] == "eligible"
        }
        for i in group:
            card = cards[i]
            if covered and card["state"] != "covered":
                card.update(
                    state="covered",
                    incumbent=peer,
                    reasons=[
                        f"同一任务已由 {peer} 完成"
                        if peer
                        else "同一任务原帖已确认解决"
                    ],
                )
            elif card["state"] == "eligible" and (unresolved or len(labels) > 1):
                card.update(
                    state="research",
                    reasons=[
                        "同一任务另有可能覆盖的办法，先核实原文"
                        if unresolved
                        else "同一批求助、核心任务或损失被拆成不同问题，请合并或补齐独立依据"
                    ],
                )
    return cards
