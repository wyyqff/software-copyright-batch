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
    first_manual = trial["before"] + switch["before_setup"]
    known = [(p["before"], p.get("setup")) for p in trial.get("alternatives", [])]
    options = paths or [(trial["before"], switch["before_setup"]), *known]
    first_manual = min([first_manual] + [n + setup for n, setup in options if setup is not None])
    first_tool = total + switch["after_setup"]
    uncertain = any(setup is None and n < first_manual for n, setup in options)
    if spare < 0:
        hint = f"每笔还需减少 {-spare} 步。先查能否直接读取原件或交还原工具，不能把重复动作移入首次准备。"
    elif estimate.get("unresolved"):
        hint = "先核最可能反超的手工路径准备量，不据此宣布净省。"
    elif uncertain:
        hint = "首笔最省的手工办法还不能确定，先核首次准备。"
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
        net_saved=manual - estimate["after_total"],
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
    cmd.add_argument("--uses", default=1, type=int, help="有依据的本批笔数，默认一笔")
    cmd.add_argument("--setup", default=0, type=int, help="工具一次性准备步数")
    cmd.add_argument("--manual-setup", default=0, type=int, help="手工一次性准备步数")
    cmd.add_argument("--gain", default=1, type=int, help="每笔期望至少减少的步骤")
    cmd.add_argument("--json", action="store_true")


def run(args):
    if (
        min(args.manual, args.inside, args.gain, args.uses) < 1
        or min(args.entry, args.exit, args.setup, args.manual_setup) < 0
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
            uses=args.uses,
            before_setup=args.manual_setup,
            after_setup=args.setup,
            basis="只读试算，未核实实际批量",
        ),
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
        net = report["net_saved"]
        result = f"净省 {net} 步" if net > 0 else (f"多做 {-net} 步" if net else "步数相同")
        print(
            f"本批含准备，手工 {report['best_known_manual']} 步，工具 {report['projected']} 步，{result}。"
        )
        first = report["first_use"]
        print(f"只做第一笔时，含准备手工 {first['manual']} 步，工具 {first['tool']} 步。")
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
