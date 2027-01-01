"""Read-only market triage and the link between a real request and a trial."""

import json
import sys
from pathlib import Path

import demand
from batch import load, need
from research_review import example_text

POLICY = "utility-1"
REVIEW = "direct-1"
REVIEWS = ("routine-1", REVIEW)
LABEL = {"covered": "淘汰", "research": "待查", "eligible": "可对照"}


def market_name(value):
    """Open briefs default to mainland users. No free-form disable switch."""
    if value is None:
        return demand.DEFAULT_MARKET
    need(
        isinstance(value, str)
        and 1 < len(value.strip()) <= 48
        and demand.valid_market(value)
        and not any(c in value for c in "\r\n\\/"),
        "目标市场须为委托明确的地区或客户简称，默认中国大陆",
    )
    return value.strip()


def market_option(cmd):
    cmd.add_argument(
        "--market", help="默认中国大陆。仅在委托另有要求时写明地区或客户简称"
    )


def screen(rows, *, market=demand.DEFAULT_MARKET, review=REVIEW):
    need(review is None or review in REVIEWS, "无法识别复用审查版本，请按建档时的规则核实")
    need(
        isinstance(rows, list) and rows and all(isinstance(r, dict) for r in rows),
        "请提供至少一条带 demand 的候选记录",
    )
    cards = demand.pool(
        rows, market=market, routine=review in REVIEWS, direct=review == REVIEW
    )
    return [
        dict(name=str(r.get("name") or "").strip() or f"线索 {i}", **card)
        for i, (r, card) in enumerate(zip(rows, cards), 1)
    ]


def next_step(cards, fixed=False, *, direct=False):
    if any(c["state"] == "eligible" for c in cards):
        if direct:
            return "可对照仅表示结构相符。逐条回读原帖，核实同一人确有输入并反复求取该结果，再做历史排重和同题对照。"
        return "仅对有依据的方向继续历史排重和同题对照。尚未立项。"
    if any(c["state"] == "research" for c in cards):
        return "补查原帖、后续修复和最强替代，未知不能当作市场空白。"
    if fixed:
        return "指定题目已有解法，说明依据，停止立项，不自行换题。"
    return "本轮全被覆盖。更换人群与核心任务继续找，保留本轮反例。"


def report(data, *, market=None):
    brief = data if isinstance(data, dict) and "topics" in data else {}
    rows = brief.get("topics", [data] if isinstance(data, dict) else data)
    archived = brief.get("edition") == 4 and brief.get("policy") == POLICY
    if "demand_review" in brief:
        need(brief["demand_review"] in REVIEWS, "复用审查版本与当前规则不一致")
        need("market" in brief, "新计划缺少目标市场，请恢复原始 market")
    if "market" in brief:
        stored = brief["market"]
        need(
            isinstance(stored, str)
            and market_name(stored) == stored
            and (market is None or market_name(market) == stored),
            "目标市场与计划不一致，按建档时的范围核查",
        )
        market = stored
    elif market is None and archived:
        # A complete V7 brief keeps its old screening rule. Loose rows do not.
        market = None
    else:
        market = market_name(market)
    # Only a versioned plan may use its historical rule. Lists and loose
    # candidates go through the current review even when wrapped in topics.
    review = brief.get("demand_review") if archived else REVIEW
    cards = screen(rows, market=market, review=review)
    fixed = isinstance(data, dict) and bool(data.get("fixed"))
    return {
        "candidates": cards,
        "counts": {k: sum(c["state"] == k for c in cards) for k in LABEL},
        "action": next_step(cards, fixed, direct=review == REVIEW),
    }


def recheck(brief, number, *, core=None, market=None):
    """Replay the whole pool twice but disclose only the requested candidate."""
    topics = brief.get("topics") if isinstance(brief, dict) else None
    need(isinstance(topics, list) and topics, "--recheck 需要含 topics 的计划 JSON")
    need(type(number) is int and 1 <= number <= len(topics), "候选序号从 1 开始，不能超出 topics")
    pos = number - 1
    # A blank slot has no findings. Never drop a slot, reorder by score or use
    # a trial's sample / peer as evidence of the reporter's actual need.
    rows = [{} if row in (None, "") else row for row in topics]
    need(all(isinstance(row, dict) for row in rows), "请核查计划中的候选格式")
    target = market_name(brief.get("market", market))
    need(market is None or market_name(market) == target, "目标市场与计划不一致")
    archived = brief.get("edition") == 4 and brief.get("policy") == POLICY
    previous = brief.get("demand_review")
    if archived:
        before = report(dict(brief, topics=rows))["candidates"][pos]
    else:
        before = {
            "state": "unavailable",
            "reasons": ["缺少可复算的历史初筛规则，不推断当时的结论"],
        }

    row = rows[pos]
    if core is not None:
        source, result = core
        record = row.get("demand")
        record = record if isinstance(record, dict) else {}
        rows[pos] = dict(row, demand=dict(record, core={"input": source, "output": result}))
    after = screen(rows, market=target)[pos]
    if after["state"] == "eligible" and len(rows) > 1:
        # Other historical candidates can lack core. Do not let that hide a
        # collision between formerly viable tasks based on the same reports.
        broad = before if archived and previous == "routine-1" else screen(
            rows, market=target, review="routine-1"
        )[pos]
        if broad["state"] != "eligible":
            after = broad
    return {
        "number": number,
        "name": after["name"],
        "read_only": True,
        "original": dict(review=previous, market=brief.get("market"),
                         state=before["state"], reasons=before["reasons"]),
        "current": dict(review=REVIEW, market=target,
                        state=after["state"], reasons=after["reasons"]),
        "action": "仅按现有记录复盘，未联网或改档。可对照仍须逐人回查原帖，不代表立项。",
    }


def attach(commands):
    cmd = commands.add_parser(
        "scout",
        description="从候选数组、单条记录或 brief.json 排查已有解法。只读本地证据，不联网，不立项。",
    )
    cmd.add_argument("input", metavar="文件或 -", help="UTF-8 JSON，- 表示标准输入")
    market_option(cmd)
    cmd.add_argument("--recheck", type=int, metavar="N", help="只读复盘计划中第 N 项，从 1 开始")
    cmd.add_argument("--core", nargs=2, metavar=("输入短语", "结果短语"),
                     help="仅供 --recheck 临时核对，不修改计划")
    cmd.add_argument("--json", action="store_true", help="供下一步读取，包括逐项原因")


def run(args):
    if args.input == "-":
        # Windows PowerShell can prefix UTF-8 pipeline data with a BOM. Read
        # bytes so the JSON decoder handles it regardless of the console locale.
        stream = getattr(sys.stdin, "buffer", None)
        data = json.loads(
            stream.read()
            if stream is not None
            else sys.stdin.read().removeprefix("\ufeff")
        )
    else:
        data = load(Path(args.input))
    if args.recheck is not None:
        result = recheck(data, args.recheck, core=args.core, market=args.market)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(f"#{result['number']}　{result['name']}")
            for key, title in (("original", "原规则"), ("current", "最新规则")):
                item = result[key]
                print(title, item["review"] or "", LABEL.get(item["state"], "无法复算"))
                for reason in item["reasons"]:
                    print("  ·", reason)
            print(result["action"])
        return 0
    need(args.core is None, "--core 只与 --recheck 配合使用")
    result = report(data, market=args.market)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for row in result["candidates"]:
            print(
                LABEL[row["state"]],
                row["name"],
                " · ".join(row["reasons"]) or row["task"],
            )
            if row["state"] == "eligible" and "breadth" in row:
                info = row["breadth"]
                c, n = info["channels"], info["scenes"]
                note = "同分优先" if min(c, n) >= 2 else "再找不同渠道与场景的交叉印证"
                print(f"  {c} 个渠道 / {n} 个场景 · {note}，不能据此估算用户总数")
        print(result["action"])
    return 0


def witness(record, *, direct=False):
    # Only the task boundary is frozen. Re-reading a source may change the
    # review date or uncover a solution, in which case eligibility is recomputed.
    boundary = {
        k: record[k] for k in ("task", "audience", "input", "output", "gap", "access")
    }
    if direct:
        boundary["core"] = {k: record["core"][k] for k in ("input", "output")}
    return boundary


def _first_file(record):
    return any(str(r.get("cycle", "")).strip() == "per_file" for r in record["signals"])


def trial_fields(record):
    first = record["signals"][0]
    return {
        **({"first_file": True} if _first_file(record) else {}),
        "task": record["task"],
        "sample": record["input"],
        "output": record["output"],
        "need_url": first["url"],
        "peer": first["workaround"],
        "url": first["url"],
    }


def bind(record, trial, name, *, require_paths=False, direct=False):
    """No swap from the user's core task to a convenient demonstration."""
    need(
        trial["task"] == record["task"] and trial["output"] == record["output"],
        f"{name} 对照任务或结果偏离用户原始诉求，恢复 demand.task 与 output",
    )
    need(
        record["input"] in trial["sample"],
        f"{name} 对照样本须保留求助时可拿到的输入，勿另设条件",
    )
    if direct:
        known = demand.required_conditions(record)
        extra = demand.conditions(
            trial["sample"], trial.get("object", ""), trial.get("rule", "")
        ) - known
        need(
            not extra,
            f"{name} 对照样本新增条件或规则涉及{'、'.join(sorted(extra))}，先回到原始需求核实",
        )
    reports = {s["url"]: s for s in record["signals"]}
    # Carry the evidence boundary into both web and native release pricing.
    first = _first_file(record)
    need(
        trial.get("first_file", False) is first,
        f"{name} 逐件口径与原帖不符，按 shortlist 的 first_file 恢复",
    )
    if first:
        switch = trial.get("switching")
        need(
            trial.get("metric") == "steps"
            and isinstance(switch, dict)
            and type(switch.get("uses")) is int
            and switch["uses"] == 1,
            f"{name} 逐件证据只能按一件含准备的全程计步，不能按假定次数摊薄成本",
        )
    source = trial.get("need_url")
    need(
        isinstance(source, str) and source in reports,
        f"{name} 对照要引用该任务仍未解决的求助原帖，不能引用产品介绍",
    )
    # A completed automated baseline would itself be a counterexample. Compare
    # only the actual manual workarounds described by the independent reporters.
    alternatives = trial.get("alternatives", [])
    need(isinstance(alternatives, list), f"{name} 替代方案应为数组")
    seen = set()
    tools = {c["name"].strip().casefold() for c in record["checks"]}
    for i, path in enumerate([trial, *alternatives]):
        need(isinstance(path, dict), f"{name} 需要已核实的手工路径")
        url = path.get("url")
        need(
            isinstance(url, str)
            and url in reports
            and url not in seen
            and (i > 0 or url == source)
            and path.get("peer") == reports[url]["workaround"]
            and path["peer"].strip().casefold() not in tools,
            f"{name} 比较路径须对应不同求助原帖的手工补救。现成工具能完成就淘汰",
        )
        seen.add(url)
    if trial.get("metric") == "blocked":
        need(
            all(s.get("can_finish") is False for s in reports.values()),
            f"{name} 所有同题原帖须明确手工补救仍无法完成，核实 can_finish 后再用受阻指标",
        )
        need(
            trial.get("blocker") == reports[source]["cost"],
            f"{name} 受阻须将原帖已记录的实际损失原样绑定到 blocker，不可自设限制",
        )
    if require_paths and trial.get("metric") != "blocked":
        # Preserve signs and units. Multiple witnesses of the same operation
        # need a single comparison, but don't silently drop a known alternative.
        tested = {example_text(reports[url]["workaround"]) for url in seen}
        need(
            all(
                example_text(s["workaround"]) in tested
                for s in reports.values()
                if s.get("can_finish") is True
            ),
            f"{name} 还有已证实可完成的手工路径，请并入 alternatives 后比较实际代价",
        )
    if trial.get("metric") == "steps":
        need(
            "switching" in trial,
            f"{name} 计步须用 switching 计入真实批量、首次设置与交接成本",
        )
