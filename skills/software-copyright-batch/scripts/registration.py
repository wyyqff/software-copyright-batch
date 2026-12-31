"""Local, de-identified routing hints. No identity data, uploads or filing decisions."""

from datetime import date, timedelta

_PARTS = {"code": "代码", "docs": "文档", "form": "登记申请材料"}
_PROOFS = {
    "independent": "实际独立开发经过，自然人另核是否属于职务开发",
    "employment": "职务开发目标、职责或单位投入及责任依据",
    "joint": "合作开发协议、其他权利人和申请人资格",
    "commission": "委托合同及权属条款，不能仅凭付款认定",
    "task": "国家机关下达的项目任务书或合同及权属依据",
    "transfer": "转让合同及取得的权项范围",
    "succession": "承受或继承关系的证明",
}


class _Check:
    def __init__(self):
        self.missing = []
        self.warnings = []
        self.conflict = False

    def block(self, reason):
        self.conflict = True
        self.warnings.append(reason)

    def need(self, condition, item):
        if not condition:
            self.missing.append(item)


def _date(value):
    if type(value) is date:
        return value
    if isinstance(value, str):
        try:
            day = date.fromisoformat(value)
            if day.isoformat() == value:
                return day
        except ValueError:
            pass
    return None


def _statement(check, record, origin, registration):
    # A partial real record must not inherit "human" for its missing fields.
    stated = record.get("origin")
    actual = stated if origin is None else origin
    actual = actual if isinstance(actual, dict) else {}
    facts = {}
    for key, name in _PARTS.items():
        value = actual.get(key)
        facts[key] = value if value in ("generated", "human", "assisted") else "unknown"
        if (
            isinstance(stated, dict)
            and stated.get(key) == "generated"
            and value != "generated"
        ):
            check.block(name + "有 AI 生成记录，与本次来源不一致，先核实实际经过。")
        if (
            isinstance(stated, dict)
            and stated.get(key) == "assisted"
            and value == "human"
        ):
            check.block(name + "有 AI 辅助记录，与本次人工来源不一致，先核实实际经过。")

    # A contradiction in two records matters for every action. The R11 sample
    # declaration, however, is not evidence of terms in any other procedure.
    if not registration:
        return facts
    page = record.get("page")
    if page == "no_ai":
        basis = "当次签章页的未使用 AI 声明"
        limit = ""
    else:
        basis = "深圳市软件行业协会公开的 R11 签章页样式"
        if page == "other":
            limit = "当次样式不同，不判定本件适用该声明。"
            check.missing.append("实际签章页与公开样式不同，须核实登记机构适用口径")
        else:
            limit = "当次签章页未核实，不判定本件适用该声明。"
            check.missing.append("当次申请确认签章页全文及适用范围")
    generated = [name for key, name in _PARTS.items() if facts[key] == "generated"]
    if generated:
        check.block(
            "、".join(generated)
            + f"有 AI 生成内容，与{basis}冲突，不能作相反承诺。{limit}"
        )
    elif record.get("planned") is True:
        check.block(
            f"预计会用 AI 生成代码、文档或申请材料，与{basis}有预期冲突。{limit}"
        )
    for key, name in _PARTS.items():
        if facts[key] == "unknown":
            check.missing.append(name + "的实际制作经过")
        elif facts[key] == "assisted":
            check.missing.append(name + "使用 AI 辅助的具体方式及登记机构适用口径")
    return facts


def _dates(check, record, today, *, supplement=False):
    completed = _date(record.get("completed"))
    if not supplement or record.get("completed") is not None:
        check.need(completed, "本版本全部固定在载体上的开发完成日")
    if completed and completed > today:
        check.block("开发完成日晚于核对日。")
    if record.get("publication") == "unpublished":
        if supplement:
            check.block("仍未发表，不能补充首次发表日期和地点。")
        return
    published = _date(record.get("publication"))
    check.need(
        published, "首次发表日期" if supplement else "首次发表日期或确未发表的事实"
    )
    if published:
        check.need(record.get("place_checked") is True, "首次发表地点是否已核实")
        if published > today or (completed and published < completed):
            check.block(
                "首次发表日期晚于核对日或早于所填完成日，请核对版本、发布及展示记录。"
            )


def _prior(check, r):
    check.need(type(r.get("registered")) is bool, "原软件是否已登记")
    if r.get("registered") is True:
        check.need(r.get("certificate") is True, "原登记号、原证书及相关变更或补充证明")


def _registration(check, r, edition, today):
    stated = r.get("edition")
    info = stated if edition is None else edition
    info = info if isinstance(info, dict) else {}
    kind = info.get("kind")
    if (
        isinstance(stated, dict)
        and stated.get("kind") in ("new", "upgrade")
        and stated["kind"] != kind
    ):
        check.block("版本性质与实际工程记录不一致，按工程版本核对。")
    if kind == "new" and (
        info.get("previous") or info.get("changes") or r.get("third_party") is True
    ):
        check.block("新作记录含前版或修改他人软件的信息，核实作品性质及许可。")
    check.need(kind in ("new", "upgrade"), "本版本为新作还是修改版")
    route = "R11 软件著作权登记"
    rights = r.get("rights")
    if isinstance(rights, str) and rights in _PROOFS:
        check.need(r.get("proof") is True, _PROOFS[rights])
    elif rights != "disputed":
        check.missing.append("权利取得依据及相应证明")
    if rights == "transfer":
        if r.get("party") == "transferor":
            check.block("R11 受让登记的申请人应为受让方，核对所需证书和申请人。")
        else:
            check.need(r.get("party") == "transferee", "确认由受让方申请 R11")
    check.need(type(r.get("agent")) is bool, "著作权人自办或委托代理")
    _dates(check, r, today)
    if kind == "upgrade":
        route = "R11 修改版按需另行登记"
        changes = info.get("changes")
        check.need(
            isinstance(info.get("previous"), str)
            and info["previous"].strip()
            and isinstance(changes, list)
            and changes
            and all(isinstance(v, str) and v.strip() for v in changes),
            "真实前版及功能或性能重要改进说明",
        )
        check.need(type(r.get("third_party")) is bool, "是否修改他人软件")
        if r.get("third_party") is True:
            check.need(r.get("permission") is True, "原著作权人许可证明")
    if kind == "upgrade" or rights in ("transfer", "succession"):
        _prior(check, r)
    if rights in ("transfer", "succession") and r.get("registered") is True:
        check.warnings.append(
            "已登记软件的继受登记须核对原证和既往变更或补充证明原件寄回要求，电子证处理另向中心核实。"
        )
    if check.conflict:
        return route, "保留真实记录，核实冲突前仅作内部使用，不签署相反承诺。"
    return route, "核对实际开发、权利依据及整页声明，仅作内部复核。"


def _contract(check, r, action):
    if action == "transfer":
        if r.get("business") != "R21":
            check.need(r.get("proof") is True, _PROOFS["transfer"])
            check.missing.append("要取得软件著作权登记证书还是合同登记证书")
            return (
                "受让登记 R11 或转让合同登记 R21",
                "R11 由受让方申请。R21 由转让方或受让方申请，仅登记合同。",
            )
        check.need(
            r.get("proof") is True, "转让合同中的软件名称、版本、权项、地域和生效日期"
        )
        check.need(
            r.get("party") in ("transferor", "transferee"), "申请人是转让方或受让方"
        )
        route = "R21 转让合同登记"
    else:
        if r.get("exclusive") is False:
            check.block("非专有许可不属于 R21 专有许可合同登记范围。")
        else:
            check.need(r.get("exclusive") is True, "是否属于专有许可")
        check.need(
            r.get("proof") is True,
            "许可合同中的软件名称、版本、权项、地域和专有许可期限",
        )
        check.need(
            r.get("party") in ("licensor", "licensee"), "申请人是许可人或被许可人"
        )
        route = "R21 专有许可合同登记"
    check.need(type(r.get("agent")) is bool, "合同当事人自办或委托代理")
    _prior(check, r)
    return route, "核对合同和当事人。涉及既往登记时核原证扫描件或电子证书 PDF。"


def _registered(check, r, code):
    if r.get("registered") is False:
        check.block(f"{code} 只能用于已经登记的事项。")
    else:
        check.need(r.get("registered") is True, "原事项是否已经登记")


def _change(check, r, action, edition, today):
    _registered(check, r, "R41")
    if r.get("rights") in ("transfer", "succession"):
        check.block("本次权利转移不适用 R41 变更或补充。")
        return "权利继受核对", "查明转让、承受或继承依据。"
    upgrade = isinstance(edition, dict) and edition.get("kind") == "upgrade"
    if (upgrade and r.get("edition_registered") is not True) or r.get(
        "same_software"
    ) is False:
        check.block(
            "软件有修改记录或与原登记不一致，先确认是否为已登记的同一版本，不能用 R41 登记功能、性能变化。"
        )
        return "修改版核对", "先对照原登记版本，功能或性能有重要改进时按需另行登记。"
    check.need(r.get("certificate") is True, "原登记号和证书")
    check.need(r.get("same_software") is True, "权利主体、软件功能及性能均未改变")
    if action == "rename":
        field = r.get("field")
        check.need(field in ("software", "holder"), "变更软件名称或同一主体姓名、名称")
        if field == "holder":
            check.need(r.get("proof") is True, "变更前后为同一主体的更名证明")
        return (
            "R41 名称变更核对",
            "对照软件全称或简称，主体更名核查变更前后的名称证明。",
        )
    if action == "publish":
        if r.get("previously_unpublished") is False:
            check.block("原登记已发表，不能通过补充修改已登记的首次发表日期。")
        else:
            check.need(r.get("previously_unpublished") is True, "原登记时确为未发表")
        _dates(check, r, today, supplement=True)
        return (
            "R41 首次发表补充核对",
            "核对未发表登记后首次发表的日期和地点，不能改原有日期。",
        )
    old, new = r.get("previous"), r.get("version")
    if not all(isinstance(v, str) and v.strip() for v in (old, new)):
        check.missing.append("原版本号及拟变更版本号")
    elif not (
        (new == "V" + old and not old.startswith(("V", "v")))
        or (old == "V" + new and not new.startswith(("V", "v")))
    ):
        check.block("仅允许增删一个前缀 V，不得同时修改版本数字。")
    return "R41 版本号前缀变更核对", "比对原证书与拟用版本号，不能借此改日期。"


def _business(check, r, allowed):
    value = r.get("business")
    scope = "、".join(allowed)
    if value in ("R11", "R21", "R41", "R42", "R44") and value not in allowed:
        check.block(f"业务类别与本次事项不一致，应核对 {scope}。")
    else:
        check.need(value in allowed, f"核对业务是否属于 {scope}")


def _co_sign(check, r, label):
    check.need(type(r.get("shared")) is bool, "软件著作权是否共有")
    if r.get("shared") is True:
        check.need(r.get("co_signed") is True, label)


def _cancel(check, r):
    check.need(r.get("holder") is True, "原软件著作权登记人或合同登记人资格")
    _co_sign(check, r, "共同登记人同意撤销并签章")
    medium = r.get("certificate_type")
    if medium == "paper":
        advice = "核对纸质原证扫描件，并核实原件及既往纸质变更或补充证明的寄回要求。"
    elif medium == "lost_paper":
        check.need(r.get("loss_statement") is True, "纸证遗失的签章说明")
        advice = "核对签章的遗失说明照片或扫描件及既往变更或补充证明。"
    elif medium == "electronic":
        advice = "核对未经修改的电子证书 PDF，电子证无需邮寄。遗失可重新下载。"
    else:
        check.missing.append("原证为纸证、遗失纸证还是电子证")
        advice = "先核对原证类型、撤销理由及既往变更或补充证明。"
    return "R44 登记人申请撤销或放弃登记", advice


def _procedure(check, r, action, today):
    if action == "correction":
        sent = _date(r.get("notice"))
        check.need(sent, "实际补正通知的发出日期及所列要求")
        if sent and sent > today:
            check.block("补正通知发出日晚于核对日。")
        elif sent and (date.max - sent).days < 30:
            check.missing.append("日期超出计算范围，请核对补正通知")
        elif sent:
            point = sent + timedelta(days=30)
            timing = "已到或超过" if today >= point else "尚未到"
            check.warnings.append(
                f"发出日不计，第30日为 {point}，{timing}此核对点。另核法定节假日顺延、延期和实际状态。"
            )
        return (
            "在办申请补正",
            "对照通知、原提交副本和本件签章要求，查看站内流水号状态，勿自行认定撤回。",
        )
    if action == "withdraw":
        _business(check, r, ("R11", "R21", "R41"))
        check.warnings.append(
            "一经填报撤回，原流水号无法继续办理，未上传签章页或删除撤回申请也无法恢复。"
        )
        check.need(type(r.get("approved")) is bool, "原申请是否已批准")
        if r.get("approved") is True:
            check.block("批准后不能撤回在办申请，另核原业务适用的登记后手续。")
        if r.get("original_applicant") is False:
            check.block("撤回应由原申请人提出。")
        else:
            check.need(r.get("original_applicant") is True, "是否由原申请人请求撤回")
        _co_sign(check, r, "共有时共同申请人签章")
        return (
            "批准前撤回申请",
            "禁止在线试填，先核对原流水号、办理状态、撤回理由和后果。",
        )
    if action in ("revoke", "cancel"):
        _business(check, r, ("R11", "R21"))
        _registered(check, r, "R42" if action == "revoke" else "R44")
    if action == "revoke":
        check.need(
            r.get("decision") is True, "利害关系及最终司法判决或著作权行政处罚决定"
        )
        return "R42 利害关系人请求撤销登记", "核对请求人资格、决定和登记范围。"
    if action == "cancel":
        return _cancel(check, r)
    check.missing.append("适用的业务类别及办理依据")
    return "不适用或业务待辨明", "查相应业务指南，不套用软件著作权登记规则。"


def evaluate(record=None, *, origin=None, edition=None, today=None):
    """Assess local evidence only. Keyword facts override preliminary answers."""
    r = record if isinstance(record, dict) else {}
    check = _Check()
    now = date.today() if today is None else _date(today)
    if not now:
        raise ValueError("核对日应为 YYYY-MM-DD")
    action = r.get("action", "register")
    if r.get("business") is not None:
        if action == "register":
            _business(check, r, ("R11",))
        elif action == "transfer":
            _business(check, r, ("R11", "R21"))
        elif action == "license":
            _business(check, r, ("R21",))
        elif action in ("prefix", "rename", "publish"):
            _business(check, r, ("R41",))
        if check.conflict:
            action = "other"
    if action == "transfer" and r.get("business") == "R11":
        if r.get("rights") not in (None, "transfer", "disputed"):
            check.block("所填权利来源与受让登记不符，核对转让依据。")
        if r.get("rights") != "disputed":
            r = dict(r, rights="transfer")
        action = "register"
    facts = _statement(check, r, origin, action == "register")
    if (
        action in ("register", "prefix", "rename", "publish", "transfer", "license")
        and r.get("rights") == "disputed"
    ):
        check.block("权属存在争议，先处理争议。")
    if r.get("agent") is True:
        check.need(r.get("authorization") is True, "代理范围、权限和授权期限")
    if action == "register":
        route, advice = _registration(check, r, edition, now)
    elif action in ("transfer", "license"):
        route, advice = _contract(check, r, action)
    elif action in ("prefix", "rename", "publish"):
        route, advice = _change(
            check, r, action, r.get("edition") if edition is None else edition, now
        )
    else:
        route, advice = _procedure(check, r, action, now)
    status = "unknown" if check.missing else "review"
    return {
        "status": "conflict" if check.conflict else status,
        "route": route,
        "warnings": check.warnings,
        "missing": check.missing,
        "next": advice,
        "never_submit": True,
        "origin": facts,
    }
