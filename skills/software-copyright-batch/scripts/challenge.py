"""Suggest counterexamples for a product plan. Never launch it or assign a score."""

import argparse
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from batch import checked, clean, load
from native_index import _assigned, _rows
from reuse_review import local


# A prompt names a possible wrong implementation, not a claim that the bug exists.
@dataclass(frozen=True)
class Trial:
    code: str
    cue: str
    risk: str
    change: str
    observe: str
    decision: str


TASKS = (
    Trial(
        "identity",
        r"同名|重名|近似名|相似名|同姓|同编号|同一编号|多个版本|多版本",
        "只取第一个同名项，数量仍能对上。",
        "让甲乙同名但关键值不同，另加一个只差一字的丙。明确选乙，再倒转输入顺序。",
        "乙的后续结果不随顺序改变，甲丙不受影响。无法区分时保留歧义，不代选。",
        "能误选就补来源辨认和纠正。只显示加入数量，归回导入。",
    ),
    Trial(
        "scope",
        r"筛选|筛查|过滤|搜索|查找|检索|关键[字词]|缩小范围|按.{1,6}查看",
        "一直返回全部行，或只搜隐藏字段，标题和输入框仍然正确。",
        "甲的可见字段命中，乙仅内部路径或隐藏字段含该词，丙完全不含。查一次，再清除。",
        "甲出现、丙排除。乙按承诺范围处理，包含它时指出命中字段。清除后还原原集合。",
        "若漏筛会影响下一操作，补范围提示和结果联动。多个入口只改变同一集合，合并计数。",
    ),
    Trial(
        "revision",
        r"重发|补交|改稿|变更|已修改|更正|修订|改过|替换|过期|旧版",
        "总是采用第一次的结果，改动恰巧没有体现在样本里。",
        "保留原标识，只改第二条的决定性条件。让旧版和新版同时可选。",
        "接手人能分出哪一条须重办，另一条沿用。旧版不能悄悄覆盖有效决定。",
        "若接手人仍要逐项抄回，补受影响项定位或更正后的交接。",
    ),
    Trial(
        "selection",
        r"批量|批次|分批|整批|选中项|勾选|多选|所选范围",
        "对所有对象一起执行，仍能得到同一条成功提示。",
        "选中一个有效项和一个冲突项，留一个同类邻项未选。只纠正冲突项后再试。",
        "逐项看结果和受影响范围。按规则整批回退或仅处理可用项，邻项不变，重试不重复入账。",
        "发现越界或遗漏就补处理范围与失败恢复。单件任务无需增加批处理。",
    ),
    Trial(
        "handoff",
        r"交接|发给|分发|转交|交给|导出|回填|接收方|接收人|上报|交付",
        "只生成了同名空文件，或接手人打开的仍是旧件。",
        "保持名称相同，只改变一项应当交给下游的结果。关闭原流程，在隔离目录重开本次产物。",
        "按接收用途读出变更项和一个未改项。原件应保持不变时，另读本次决定记录。",
        "多个文件服务同一个决定就合并。若仍需手工比对，优先补接收端复用。",
    ),
    Trial(
        "calculation",
        r"换算|计算|合计|总数|总额|分摊|舍入|差额|汇总|阈值|上限|下限",
        "只核对合计，交换两个对象的结果也能通过。",
        "在两条记录间挪动一个最小计量单位，让总量不变，至少一条跨过业务边界。",
        "逐条检查归属、单位和下游动作，再核合计。边界按实际领域规则选取。",
        "若只能看合计，补到明细的回查。统计列不能各算一种能力。",
    ),
    Trial(
        "retry",
        r"重试|重复提交|中断|断点|掉线|断网|再次提交|恢复进度",
        "失败后整批重做，同一个对象产生两份生效结果。",
        "在首项生效后让下一项失败，恢复条件后重试一次。",
        "核对首次成功项仍只有一份、失败项得到新结果，原始记录仍可追溯。",
        "若要人工查重，补可安全重试或明确的回退路径。",
    ),
    Trial(
        "undo",
        r"撤回|撤销|撤下|取消更改|回滚|复原|重置",
        "只复原了屏幕文字，下一步仍使用错误值。",
        "先处理甲，再改乙。撤回最后一步，继续一次真实的后续操作。",
        "甲保持生效。乙在后续结果中恢复。已发生的外部事实不随预览撤销。",
        "确认撤回范围。不可逆时给出明确的更正路径，不许诺虚假的撤销。",
    ),
)

OTHER = {
    t.code: t
    for t in (
        Trial(
            "control",
            "",
            "按钮、表头或输入值本身就能满足预期。",
            "让输入合法但主操作被拒绝，保留相同标题。再用有效对象执行。",
            "两个场景的下游结果应可区分。拒绝时上次有效值保留。",
            "改看处理后的对象和关联值。只有切换入口的，归回其服务的动作。",
        ),
        Trial(
            "shared",
            "",
            "多项能力共用同一个控件位置，可能只是同一句结论的不同片段。",
            "保持其中一个判断成立，只翻转另一个。先问这在真实规则下是否可能。",
            "两项应能被分别观察，或能分别改变接收人的决定。",
            "属于同一结论就合并。确实独立时补一笔可分开的反例。",
        ),
        Trial(
            "status",
            "",
            "只有状态词，无法区分处理了哪一个对象。",
            "让两个对象处于同一状态，只更正其中一项。",
            "定位目标的具体变化和未改邻项。仅看状态文案无法区分两者。",
            "若只是同一操作的另一种状态，归入该操作的验收分支。",
        ),
        Trial(
            "line",
            "",
            "指定的控件行与记录读数对不上，或该行不在可见区域。",
            "在本次原图和控件表中按行定位对象，检查单位、正负号与编号边界。",
            "沿当前对象找到真实结果。另一行恰有相同文字不能替代。",
            "先纠正证据位置。数据确实不一致时回查实现。",
        ),
        Trial(
            "effect",
            "",
            "对象变了，交接结果仍可能沿用上一项。",
            "拿两个外观相近但处理结果应不同的对象。先写下哪一项决定必须翻转。",
            "实际执行到下一步，找出受这个决定影响的结果和一个应保留的邻项。",
            "做不到独立验收就先合并。若删除后无人受影响，考虑放弃该项。",
        ),
    )
}

_FILE = re.compile(r"[^/\\\s]+[.](?:csv|xlsx?|docx?|pdf|html?|json|xml|zip|txt|png|jpg|svg)", re.I)
_STATUS = {
    "一致",
    "差异",
    "待处理",
    "未处理",
    "完成",
    "已完成",
    "已生成",
    "成功",
    "失败",
    "通过",
    "正常",
    "异常",
    "已选择",
    "已保存",
    "已复核",
    "可用",
    "不可用",
}
_LINE = re.compile(r"(?:控件表|控件行)\s*第?\s*(\d+)\s*行")
_ACTIONS = {
    "Button",
    "Hyperlink",
    "MenuItem",
    "SplitButton",
    "TabItem",
    "RadioButton",
    "CheckBox",
    "ComboBox",
    "Header",
    "HeaderItem",
    "ColumnHeader",
    "Edit",
    "SearchBox",
}
_COUNT = re.compile(r"(?:已加入|导入|共|读取|找到|选中|加载|识别)\s*\d+\s*(?:份|个|项|条|行|张)")
_DELIVERY = re.compile(r"交接|报告|交付|导出|生成|打包|封存|清单")
_NEGATIVE = re.compile(
    r"(?:明确|本轮|暂时|暂)?(?:不做|不含|不提供|不支持|不涉及|不需要|无需|禁止|排除)"
)


def _has(cue, phrase):
    return any(
        re.search(cue, part) and not _NEGATIVE.search(part)
        for part in re.split("[。；，\\n]", phrase)
    )


def _spec(path, task):
    doc = {}
    if path is not None:
        p = local(Path(path))
        if p.suffix.lower() != ".json":
            raise ValueError
        doc = load(checked(p.parent, p.name))
    plan = doc.get("capabilities", {})
    names, expected = [], {}
    for group in plan.get("outcomes", {}).values():
        for name, value in group.items():
            if (
                not isinstance(name, str)
                or not name.strip()
                or name in expected
                or not isinstance(value, str)
            ):
                raise ValueError
            expected[name] = value.strip()
            names.append(name)
    order = doc.get("features") or names
    if not isinstance(order, list) or len(order) != len(names) or set(order) != set(names):
        raise ValueError
    cues = [task, doc.get("topic")]
    for b in doc.get("benchmarks", []):
        cues.extend(b.get(k) for k in ("initial", "action", "rule", "failure"))
    brief = "\n".join(s for s in cues if isinstance(s, str))
    if not names and not brief.strip():
        raise ValueError
    return {i: (name, expected[name]) for i, name in enumerate(order, 1)}, brief


def _contains(value, field):
    """Allow a result embedded in a caption, but not 4 in -4 or D4 in D40."""
    key, text = (" ".join(s.split()) for s in (value, field))
    if not key:
        return False
    if key == text:
        return True
    left = r"(?<![A-Za-z0-9_.+−-])" if key[0].isascii() and key[0].isalnum() else ""
    right = r"(?![A-Za-z0-9_]|[.]\d)" if key[-1].isascii() and key[-1].isalnum() else ""
    return re.search(left + re.escape(key) + right, text) is not None


def _locate(jobs, observed, controls):
    """Use only explicitly attributed rows in named captures, never implicit ordering."""
    if not observed:
        if controls:
            raise ValueError
        return {}, 0
    if not jobs:
        raise ValueError
    record = _assigned(observed)
    if not record.keys() & {name for name, _ in jobs.values()}:
        raise ValueError
    root = local(Path(controls)) if controls else None
    if root and not root.is_dir():
        raise ValueError
    frames = defaultdict(list)
    used = 0
    for i, (name, goal) in jobs.items():
        r = record.get(name)
        if not isinstance(r, dict) or not goal or r.get("observed") != goal:
            continue
        used += 1
        match = _LINE.search(r.get("control") or "")
        if root and match and r.get("image"):
            image = r["image"]
            clean(image)
            if Path(image).suffix.lower() != ".png":
                raise ValueError
            frames[Path(image).stem.casefold()].append((i, image, int(match[1])))
    loc = {}
    for frame, items in frames.items():
        key = Path(items[0][1]).with_suffix(".txt").name
        try:
            (root / key).lstat()
        except FileNotFoundError:
            continue
        p = checked(root, key)
        if p.stat().st_size > 8 * 1024 * 1024:
            raise ValueError
        wanted = {n for _, _, n in items}
        fields = defaultdict(list)
        for value, info in _rows(p):
            if info["line"] in wanted:
                fields[info["line"]].append(value)
        with p.open(encoding="utf-8-sig") as stream:
            kinds, signatures = {}, {}
            for n, line in enumerate(stream, 1):
                if n not in wanted:
                    continue
                cols = line.split("\t")
                kinds[n] = cols[1] if len(cols) == 6 else ""
                if len(cols) == 6 and cols[2]:
                    signatures[n] = tuple(cols[1:5])
        for i, _, n in items:
            found = any(_contains(jobs[i][1], t) for t in fields[n])
            loc[i] = (frame, n, kinds.get(n, "") if found else None, signatures.get(n))
    return loc, used


def inspect(spec=None, *, task="", observed=None, controls=None):
    jobs, brief = _spec(spec, task)
    loc, used = _locate(jobs, observed, controls)
    cards = []

    def propose(trial, numbers, basis):
        cards.append(
            dict(
                code=trial.code,
                basis=basis,
                features=sorted(numbers),
                lines={str(i): loc[i][1] for i in numbers if i in loc},
                risk=trial.risk,
                change=trial.change,
                observe=trial.observe,
                decision=trial.decision,
            )
        )

    groups = defaultdict(list)
    repeated = defaultdict(list)
    conflict, controls_only, weak = [], [], []
    for i, (frame, line, kind, signature) in loc.items():
        if kind is None:
            conflict.append(i)
        elif kind in _ACTIONS:
            controls_only.append(i)
        else:
            groups[frame, line].append(i)
            if signature:
                repeated[signature].append(i)
    if conflict:
        propose(OTHER["line"], conflict, "指定行未见相符读数")
    if controls_only:
        propose(OTHER["control"], controls_only, "指定行是入口、表头或输入项")
    for ids in groups.values():
        if len(ids) > 1:
            propose(OTHER["shared"], ids, "同一张图同一行")
    for i, (name, value) in jobs.items():
        if (value in _STATUS or value == name) and i not in controls_only and i not in conflict:
            weak.append(i)

    # Keep an actionable missing branch above routine tests of existing outcomes.
    priority, routine = [], []
    for trial in TASKS:
        ids = [i for i, (name, _) in jobs.items() if _has(trial.cue, name)]
        basis = "已有能力，试一次反例"
        if trial.code == "handoff":
            files = [
                i
                for i, (name, value) in jobs.items()
                if _DELIVERY.search(name) and (_FILE.fullmatch(value) or value.endswith("交接包"))
            ]
            if files:
                priority.append((trial, files, "预期只有产物名称"))
                continue
        if trial.code == "identity" and any(_COUNT.search(jobs[i][1]) for i in ids):
            priority.append((trial, ids, "同名判断含数量，核对是否辨清来源"))
            continue
        if trial.code == "scope" and ids:
            # The same label was already visible in an independently cited frame.
            # Do not infer which was earlier, or link controls using the text alone.
            targets = set(ids)
            pair = None
            for group in repeated.values():
                others = {loc[j][0]: j for j in group if j not in targets}
                # Two distinct frames suffice to pick one other than this row's frame.
                choices = list(others.items())[:2]
                pair = next(
                    (
                        (i, j)
                        for i in group
                        if i in targets
                        for frame, j in choices
                        if frame != loc[i][0]
                    ),
                    None,
                )
                if pair:
                    break
            if pair:
                i, j = pair
                basis = f"#{i} 与另一图 #{j} 的控件标识及内容相同，核对筛选是否实际生效"
            else:
                basis = "需要同时核对命中与排除"
            priority.append((trial, ids, basis))
            continue
        if ids:
            routine.append((trial, ids, basis))
        elif _has(trial.cue, brief):
            priority.append((trial, [], "任务提及，能力名称未直接对应" if jobs else "从任务先试"))
    for item in priority:
        propose(*item)
    if weak:
        propose(OTHER["status"], weak, "预期仅为状态或能力名")
    for item in routine:
        propose(*item)
    if not cards:
        propose(OTHER["effect"], [], "先找可独立变化的一步")
    return dict(mode="advisory", features=len(jobs), matched=used, inspected=len(loc), cards=cards)


def attach(commands):
    p = commands.add_parser("challenge", help="从任务与现有能力找最小反例，识别只有表面证据的功能")
    p.add_argument("spec", nargs="?", type=Path, help="本机 spec.json，无规格时用 --task")
    p.add_argument("--task", default="", help="脱敏的一句用户任务，可单独使用")
    p.add_argument("--observed", type=Path, help="同版原生实录，含 results")
    p.add_argument("--controls", type=Path, help="实录对应控件表目录，按记录中的图名与行号定位")
    p.add_argument("--limit", type=int, help="只显示前几组，默认文本 6 组，JSON 全部")
    p.add_argument("--json", action="store_true")


def run(args):
    try:
        if args.limit is not None and args.limit <= 0:
            raise ValueError
        report = inspect(args.spec, task=args.task, observed=args.observed, controls=args.controls)
    except (ValueError, TypeError, OSError, KeyError, AttributeError, RecursionError):
        print("无法定位。请核对本机规格、实录与控件表。未建档时仅用 --task，--limit 需为正整数。")
        return 1
    limit = args.limit if args.limit is not None else (None if args.json else 6)
    total = len(report["cards"])
    report["cards"] = report["cards"][:limit]
    report["remaining"] = total - len(report["cards"])
    if args.json:
        print(json.dumps(report, ensure_ascii=False))
        return 0
    print("只给试做建议，不判断通过。先挑一项会改变取舍的反例。")
    if args.observed:
        print(
            f"规格 {report['features']} 项，同名同值 {report['matched']} 项，按控件行检查 {report['inspected']} 项。"
        )
    for item in report["cards"]:
        targets = "、".join(
            f"#{i}" + (f" 第{item['lines'][str(i)]}行" if str(i) in item["lines"] else "")
            for i in item["features"]
        )
        print(f"\n{item['basis']}　{targets}".rstrip())
        print(item["risk"], item["change"])
        print(item["observe"], item["decision"])
    if report["remaining"]:
        print(f"\n另有 {report['remaining']} 组，可用 --json 查阅。")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    attach(parser.add_subparsers(dest="cmd", required=True))
    raise SystemExit(run(parser.parse_args(["challenge", *sys.argv[1:]])))
