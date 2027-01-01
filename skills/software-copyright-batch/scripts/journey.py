"""Price the parts of a recurring task that the application's own replay misses."""

import json

from batch import need
from research_review import concrete, norm


def blank():
    # None signals unexamined work. [] is an explicit finding of no outside steps.
    return {"start": "", "finish": "", "entry": None, "exit": None}


def check(trial, name):
    """Record the trigger and downstream outcome once. Do not model unpriced work as free."""
    record = trial.get("journey")
    need(
        isinstance(record, dict) and set(record) == set(blank()),
        f"{name} 需按 references/journey.md 填 journey 的 start、finish、entry、exit",
    )
    for key in ("start", "finish"):
        item = record[key]
        need(
            isinstance(item, str)
            and concrete(item)
            and norm(item) not in {"开始", "结束", "待查", "完成", "已完成"},
            f"{name} 从拿到原件的实际状态写到接收者能用的结果，核对 journey.{key}",
        )
    need(norm(record["start"]) != norm(record["finish"]), f"{name} 起点与验收终点相同")
    for key in ("entry", "exit"):
        steps = record[key]
        need(
            isinstance(steps, list)
            and all(
                isinstance(s, str)
                and concrete(s)
                and norm(s)
                not in {
                    "无",
                    "无操作",
                    "无须",
                    "无须操作",
                    "无额外操作",
                    "待查",
                    "未知",
                    "0",
                    "略",
                }
                for s in steps
            ),
            f"{name} 逐项列出每次都要在软件外做的 journey.{key}，未核实先查证，确无才填 []",
        )
    return record


def outside(trial):
    if trial.get("metric") != "steps" or "journey" not in trial:
        return 0
    record = trial["journey"]
    return len(record["entry"]) + len(record["exit"])


def batches(item):
    """Return observed batch sizes and per-opening costs, including the first."""
    if "reopen" not in item:
        return [item["uses"]], 0, 0
    record = item["reopen"]
    need(
        isinstance(record, dict) and set(record) == {"sizes", "before", "after"},
        "switching.reopen 需同时填写各批笔数 sizes 和每批开工步数 before、after",
    )
    sizes, old, new = record["sizes"], record["before"], record["after"]
    need(
        isinstance(sizes, list) and sizes
        and all(type(n) is int and n > 0 for n in sizes)
        and sum(sizes) == item["uses"],
        "reopen.sizes 须按实际顺序列出每批正整数笔数，合计须与 uses 相同",
    )
    need(
        all(type(n) is int and n >= 0 for n in (old, new)),
        "reopen.before 和 after 为每批开工步数，须填非负整数",
    )
    return sizes, old, new


def rates(trial, paths=()):
    """Manual paths keep separate per-item, one-time and per-opening prices."""
    if paths:
        # Older callers supply (unit, setup) pairs.
        for path in paths:
            yield (*path, 0) if len(path) == 2 else path
        return
    switch = trial["switching"]
    yield trial["before"], switch["before_setup"], batches(switch)[1]
    for other in trial.get("alternatives", []):
        yield other["before"], other.get("setup"), other.get("reopen", 0)


def priced(paths, count):
    return [
        (unit, None if once is None else once + count * opening)
        for unit, once, opening in paths
    ]


def analysis(trial, inside, *, baseline=None, batch_limit=None, paths=()):
    """Same algebra as ranking and release. Figures are estimates, not elapsed time."""
    from discovery import step_target, switching_estimate

    record = trial["journey"]
    front, back = len(record["entry"]), len(record["exit"])
    if trial["metric"] != "steps":
        return dict(
            entry=front,
            exit=back,
            metric=trial["metric"],
            check=(
                "去掉最强限制，让接收人用完整资料重做。若现成方法能完成，只有原帖明确证实该限制才可保留受阻结论。"
                if trial["metric"] == "blocked"
                else "同一原件保留一个正常项和一个易错项，复查接收端是否仍出错，防止为修错而误改正常项。"
            ),
        )
    target = step_target(trial, baseline, batch_limit=batch_limit)
    estimate = switching_estimate(trial, inside, group_paths=paths)
    spare = target - inside
    batch = estimate["uses"]
    manual = estimate.get("best_total", estimate["before_total"])
    if batch_limit is not None:
        manual = min(manual, batch_limit)
    first = estimate["first_saving_use"]
    total = front + inside + back
    # An unpriced alternative is not assumed free. Report whether its unknown
    # setup could actually change the first-use comparison.
    switch = trial["switching"]
    sizes, _, open_tool = batches(switch)
    manual_rates = list(rates(trial, paths))
    first_manual = min(
        unit + once + opening
        for unit, once, opening in manual_rates
        if once is not None
    )
    first_tool = total + switch["after_setup"] + open_tool
    uncertain = any(
        once is None and unit + opening < first_manual
        for unit, once, opening in manual_rates
    )
    repeat = {}
    net = manual - estimate["after_total"]
    setup = switch["after_setup"]
    if "reopen" in switch:
        repeat["openings"] = len(sizes)
        repeat["before_open_total"] = estimate["before_open_total"]
        repeat["after_open_total"] = estimate["after_open_total"]
    elif 0 < net <= (batch - 1) * setup:
        # Sensitivity only: the user may actually have one shared session.
        repeat["break_even_openings"] = 1 + (net + setup - 1) // setup
    if len(sizes) > 1:
        # Compare the smallest later delivery on its own, without charging
        # either side first-time configuration again.
        size = min(sizes[1:])
        old = min(n * size + opening for n, _, opening in manual_rates)
        new = total * size + open_tool
        repeat["smallest_return"] = {
            "uses": size, "manual": old, "tool": new, "net_saved": old - new
        }
    max_open = (manual - total * batch - setup - 1) // len(sizes)
    if 0 <= max_open < open_tool and total + trial["gain"] <= trial["before"]:
        hint = (
            f"保持单笔操作不变，每批开工要从 {open_tool} 步减至最多 {max_open} 步。"
            "换一份新原件，核对上批映射和目录能否安全复用。"
        )
    elif spare < 0:
        hint = f"每笔还需减少 {-spare} 步。先查能否直接读取原件或交还原工具，不能把重复动作移入首次准备。"
    elif estimate.get("unresolved"):
        hint = "先核最可能反超的手工路径准备量，不据此宣布净省。"
    elif uncertain:
        hint = "首笔最省的手工办法还不能确定，先核首次准备。"
    elif "break_even_openings" in repeat:
        hint = (
            f"若首次配置每批都要重做，分到 {repeat['break_even_openings']} 批就不再净省。"
            "换一份原件重新打开，按实际开工次数补算。"
        )
    elif "smallest_return" in repeat and repeat["smallest_return"]["net_saved"] <= 0:
        hint = "最小后续批次单独不省步骤。先核哪些开工动作能保留，再按真实批量决定是否值得换用。"
    elif first and first > 1:
        hint = f"第 {first} 笔才开始有净节省。核实同一人会不会处理到这一笔。"
    else:
        hint = f"每笔再多 {spare + 1} 步就会失去预定优势。先核最容易漏掉的外部动作。"
    return dict(
        entry=front,
        inside=inside,
        exit=back,
        per_item=total,
        first_use=dict(manual=None if uncertain else first_manual, tool=first_tool,
                       net_saved=None if uncertain else first_manual - first_tool),
        uses=batch,
        best_known_manual=manual,
        projected=estimate["after_total"],
        net_saved=net,
        **repeat,
        inside_limit=target,
        margin=spare,
        check=hint,
    )


def rehearsal(trial):
    """One consequence for the next action, without relaying private row values."""
    details = analysis(trial, trial["after"])
    if trial["metric"] != "steps":
        return details["check"]
    first = details["first_use"]
    note = f"软件内每笔最多 {details['inside_limit']} 步。"
    if first["manual"] is not None:
        note += f"首笔含准备预计手工 {first['manual']} 步、工具全程 {first['tool']} 步。"
    return note + details["check"]


def attach(commands):
    cmd = commands.add_parser(
        "pilot", help="只读试算从取得原件到交还结果的整程收益，不建档"
    )
    for flag, label in (
        ("manual", "手工整程"),
        ("inside", "工具内操作"),
        ("entry", "工具外取数"),
        ("exit", "工具外交还"),
    ):
        cmd.add_argument("--" + flag, type=int, required=True, help=label + "每笔步数")
    cmd.add_argument("--uses", type=int, help="总笔数，默认按各批相加，未分批时默认一笔")
    cmd.add_argument("--batches", help="依次写每批笔数，用英文逗号分隔，如 2,1")
    cmd.add_argument("--open", type=int, default=0, help="工具每批开工步数，含首批")
    cmd.add_argument("--manual-open", type=int, default=0, help="手工每批开工步数，含首批")
    cmd.add_argument("--setup", default=0, type=int, help="工具一次性准备步数")
    cmd.add_argument("--manual-setup", default=0, type=int, help="手工一次性准备步数")
    cmd.add_argument("--gain", default=1, type=int, help="每笔期望至少减少的步骤")
    cmd.add_argument("--json", action="store_true")


def run(args):
    try:
        sizes = [int(n) for n in args.batches.split(",")] if args.batches is not None else []
    except ValueError:
        print("--batches 请用英文逗号分隔正整数，如 2,1。")
        return 1
    uses = args.uses if args.uses is not None else sum(sizes) if sizes else 1
    if sizes and (min(sizes) < 1 or sum(sizes) != uses):
        print("--batches 各批笔数须为正整数，合计须与 --uses 相同。")
        return 1
    if (
        min(args.manual, args.inside, args.gain, uses) < 1
        or min(
            args.entry, args.exit, args.setup, args.manual_setup,
            args.open, args.manual_open,
        ) < 0
    ):
        print("手工、工具内、目标和笔数需为正整数，其余步数不能为负。")
        return 1
    # Counts only. Never materialise an array proportional to an untrusted count.
    import sys

    if max(args.entry, args.exit) > sys.maxsize:
        print("外部动作数超出本机计数范围。")
        return 1
    trial = dict(
        before=args.manual,
        gain=args.gain,
        metric="steps",
        journey=dict(entry=range(args.entry), exit=range(args.exit)),
        switching=dict(
            uses=uses,
            before_setup=args.manual_setup,
            after_setup=args.setup,
            basis="只读试算，未核实实际批量",
        ),
    )
    if sizes or args.open or args.manual_open:
        trial["switching"]["reopen"] = dict(
            sizes=sizes or [uses], before=args.manual_open, after=args.open
        )
    report = analysis(trial, args.inside)
    report["estimated"] = True
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("只读推演，未核实真实需求、同题覆盖和使用频率。")
        print(
            f"每笔 {args.entry} 步取数 + {args.inside} 步工具操作 + {args.exit} 步交还 = {report['per_item']} 步。"
        )
        if "openings" in report:
            print(
                f"共开工 {report['openings']} 次。开工合计手工 {report['before_open_total']} 步，"
                f"工具 {report['after_open_total']} 步。"
            )
        net = report["net_saved"]
        result = f"净省 {net} 步" if net > 0 else (f"多做 {-net} 步" if net else "步数相同")
        print(
            f"合计含准备，手工 {report['best_known_manual']} 步，工具 {report['projected']} 步，{result}。"
        )
        first = report["first_use"]
        print(f"只做第一笔时，含准备手工 {first['manual']} 步，工具 {first['tool']} 步。")
        if "smallest_return" in report:
            later = report["smallest_return"]
            print(f"后续最小一批 {later['uses']} 笔，手工 {later['manual']} 步，工具 {later['tool']} 步。")
        print(report["check"])
    return 0


def lesson():
    """The public illustration and CLI use the same threshold as product selection."""
    cases = []
    for read_directly in (False, True):
        for write_directly in (False, True):
            entry = (
                [] if read_directly else ["另存副本", "选择格式", "选择目录", "确认保存"]
            )
            exit_steps = [] if write_directly else ["打开原表", "定位原行", "回填差额"]
            trial = dict(
                metric="steps",
                before=11,
                gain=3,
                journey=dict(entry=entry, exit=exit_steps),
                switching=dict(
                    uses=1, before_setup=0, after_setup=0, basis="只计算一份交接表"
                ),
            )
            result = analysis(trial, 5)
            steps = result["per_item"]
            net = result["net_saved"]
            margin = result["margin"]
            decision = "达到单笔目标" if margin >= 0 else "退回改设计"
            savings = f"省 {net} 步" if net >= 0 else f"多 {abs(net)} 步"
            message = {
                (
                    False,
                    False,
                ): "只数工具内的 5 步，会漏掉前后 7 步。先解决格式转换，再谈扩充功能。",
                (
                    True,
                    False,
                ): "能直接读原表后刚好达标。如果每次还要重新选工作表，就会失去优势。",
                (
                    False,
                    True,
                ): "自动回填后仍差 1 步。再查原件能否直接读取，或者省去一次另存操作。",
                (
                    True,
                    True,
                ): "两端都已打通。继续核实交接人能否直接用副本完成下一步，原表是否保持完整。",
            }[read_directly, write_directly]
            labels = "".join(
                f'<span class="jp-{role}" style="grid-column:span {size}">{label} {size}</span>'
                for role, label, size in [
                    ("out", "取数", len(entry)),
                    ("app", "工具内", 5),
                    ("out", "回填", len(exit_steps)),
                ]
                if size
            )
            key = str(int(read_directly)) + str(int(write_directly))
            cases.append(f"""
            <div class="jp-case jp-{key}">
              <div class="jp-summary"><span>{decision}</span><strong>{savings}</strong></div>
              <div class="jp-bars">
                <div class="jp-rule"><i>目标上限 8 步</i></div>
                <div class="jp-caption">手工处理　<b>11 步</b></div>
                <div class="jp-row"><span class="jp-base" style="grid-column:span 11">从原表核对到交班</span></div>
                <div class="jp-caption">改用工具　<b>{steps} 步</b></div>
                <div class="jp-row">{labels}</div>
                <div class="jp-axis"><b>0</b><b>4</b><b>8</b><b>12</b></div>
              </div>
              <p>{message}</p>
            </div>""")
    return f"""
    <div class="jp spread">
      <div class="deck-title"><div><p>选题试算　/　虚构步骤</p><h1>工具里只要 5 步，真的省事吗？</h1></div>
      <a href="#domestic" class="inline">回看国内案例 ↗</a></div>
      <div class="jp-layout">
        <div class="jp-flow">
          <h2>核对一份交班表</h2>
          <p>收到原表，交还已标明差额的副本。手工要 11 步，期望至少少做 3 步。</p>
          <label><span>01</span><b>能直接读取原表</b><input type="checkbox" id="jp-read"/>
            <small>否则每次都要另存副本、选择格式、选择目录、确认保存。</small></label>
          <div><span>02</span><b>在工具内核对</b><em>固定 5 步</em>
            <small>打开、选表、核对、确认差额、输出。</small></div>
          <label><span>03</span><b>能交还原格式副本</b><input type="checkbox" id="jp-write"/>
            <small>否则还要打开原表、定位原行、回填差额。</small></label>
        </div>
        <div class="jp-result" aria-live="polite" aria-atomic="true">{"".join(cases)}</div>
      </div>
      <p class="jp-bottom">切换上面两个条件试算。这里演示一笔任务，假设双方均无首次设置。实际选题还要复算批量、最快手工办法和换用成本。</p>
      <a href="#atlas" class="inline">继续比较两种操作方式 →</a>
    </div>"""
