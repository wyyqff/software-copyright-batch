"""Bind focused tools to their existing tasks and observations. No new scorecard."""

import re
import unicodedata

from batch import need
from discovery import useful
from research_review import norm, repeated_paths
from scope_review import meaningful, verified
from scout import POLICY

ROLES = (
    "input",
    "decision",
    "exception",
    "correct",
    "protect",
    "undo",
    "handoff",
    "reuse",
)
_UI = re.compile(
    r"(?:按钮|菜单|快捷键|切换主题|换肤|皮肤|深色模式|浅色模式|打开(?:设置|首页|帮助|菜单)|"
    r"(?:点击|单击|双击|按下).*(?:按钮|菜单|入口|快捷键)|(?:功能|能力|操作|按钮|指标|任务)\d+)"
)
_RECEIPT = re.compile(
    r"(?:已|已成功)?(?:保存|创建|提交|导出|导入|更新|处理|生成|执行|操作|修改|添加|删除|上传)"
    r"(?:成功|完成|完毕)?|(?:已)?(?:成功|完成|正常|无误|ok|done|success|saved|updated)"
)


def _text(value):
    # Retain punctuation, case and signs when matching the actual item exchanged.
    return " ".join(unicodedata.normalize("NFKC", value).split())


def _contains(text, value):
    """A full business value in context, not '1' in '10' or 'B-1' in 'B-12'."""
    value = _text(value)
    if len(norm(value)) < 2 or not any(c.isalpha() for c in value):
        return False
    return bool(
        re.search(
            r"(?<![a-zA-Z0-9_.+-])" + re.escape(value) + r"(?![a-zA-Z0-9_.+-])",
            _text(text),
        )
    )


def _independent(results):
    names, numbered = set(), set()
    need(not repeated_paths(results), "同一能力的入口、快捷键或读数单位不能拆分计数")
    for i, (name, value) in enumerate(results.items(), 1):
        key, answer = norm(name), norm(value)
        need(
            useful(name)
            and useful(value)
            and not _UI.fullmatch(key)
            and not _RECEIPT.fullmatch(answer)
            and not re.fullmatch(
                rf"(?:已|成功)?{re.escape(key)}(?:完成|成功|完毕)?", answer
            ),
            f"第 {i} 项请给出独立任务与可核对结果，不能只列控件、序号或操作回执",
        )
        # Numbered locations may have genuine separate rules. Reject clones only
        # when both name and outcome differ solely by the corresponding numbers.
        numbered_pair = (re.sub(r"\d+", "#", key), re.sub(r"\d+", "#", _text(value)))
        need(
            key not in names and numbered_pair not in numbered,
            f"第 {i} 项与已有能力仅有别名、标点或编号差异，请合并或核对实际规则",
        )
        names.add(key)
        numbered.add(numbered_pair)


def validate(spec):
    """Called after the normal cardinality, ownership, journey and rule checks."""
    need(
        spec.get("policy") == POLICY
        and spec.get("edition") == 4
        and spec.get("method") == "4.1",
        "小工具 coverage 需要采用 utility-1 的 4.1 规格",
    )
    plan, rows = spec["capabilities"], spec["benchmarks"]
    cover = plan.get("coverage")
    jobs = plan["outcomes"]
    owner = {name: flow for flow, values in jobs.items() for name in values}
    results = {name: jobs[flow][name] for name, flow in owner.items()}
    need(
        isinstance(cover, dict)
        and set(cover) == set(ROLES)
        and all(isinstance(name, str) and name in results for name in cover.values())
        and len(set(cover.values())) == len(ROLES),
        "coverage 八个环节须分别指向已列入 outcomes 的不同能力，不能填写说明或兼用同一项",
    )
    _independent(results)
    flows = {key: owner[name] for key, name in cover.items()}
    evidence = {key: results[name] for key, name in cover.items()}
    first = rows[0]
    need(
        flows["input"] == first["flow"]
        and cover["decision"] == plan["core"][first["flow"]]
        and first["effect"],
        "首条同题流程应有真实输入，decision 对应核心判断并带出下游结果",
    )
    need(
        useful(first.get("preserve"))
        and _text(first["preserve"]) not in set(map(_text, results.values())),
        "请在首流程 preserve 指明原件或未选项，未变化的值不得另算功能",
    )
    need(
        len(set(map(_text, evidence.values()))) == len(ROLES),
        "八个环节需要可分别辨认的结果，不能重复引用同一读数",
    )

    # Connect branches through an actual earlier result, without a second
    # dependency table or an arbitrary similarity threshold on feature names.
    prior = {}
    for n, row in enumerate(rows, 1):
        if n > 1:
            need(
                any(_contains(row["initial"], val) for val in prior.values()),
                f"第 {n} 条流程的 initial 应接手前序流程的一项完整结果，避免拼接无关小工具",
            )
        if row["flow"] == flows["reuse"]:
            need(
                cover["handoff"] in prior
                and _contains(row["initial"], evidence["handoff"]),
                "reuse 须由后续流程实际接收 handoff 的完整产物标识或关键内容",
            )
        prior.update(jobs[row["flow"]])


def _order(index):
    need(
        index["input"] <= index["decision"] <= index["handoff"] < index["reuse"],
        "请按真实输入、判断、交付、接收复用的次序取证，交付与复用须分两幕",
    )
    need(index["exception"] < index["correct"], "须先观察例外，再单独核对纠正结果")
    need(
        index["protect"] < index["undo"], "须先保全原件或选区，再单独核对撤销或无损退出"
    )


def native(cover, data, images):
    """Use only inspected observations. A record alone cannot prove a tool ran."""
    order = {file: n for n, file in enumerate(images)}
    records = {k: data["results"][name] for k, name in cover.items()}
    _order({k: order[row["image"]] for k, row in records.items()})
    demo = {
        data["workspace"].get("demo_image"),
        data["workspace"].get("reset_image"),
    }
    need(
        all(row["image"] not in demo for row in records.values()),
        "八个环节均须使用正式样本，不能引用演示或重置截图",
    )
    error = data["visual"]["states"]["error"]
    need(
        all(records[k]["image"] != error for k in ("handoff", "reuse")),
        "交付与接收不能取拒绝现场的截图",
    )
    item = records["handoff"]["observed"]
    need(
        any(_contains(records["reuse"][k], item) for k in ("control", "observed")),
        "在接收端实图的 control 或 observed 里定位同一份交付物，再核对独立的复用结果",
    )


def browser(spec, scenes, matched):
    """Check the actual action sequence behind the eight already matched results."""
    cover = spec["capabilities"]["coverage"]
    index = {key: matched[name] for key, name in cover.items()}
    _order(index)
    for role, pos in index.items():
        scene = scenes[pos]
        need(
            any(meaningful(s) or s["action"] == "download" for s in scene["steps"])
            and not any(
                q.get("workspace") in ("demo", "reset") for q in scene["checks"]
            ),
            f"{role} 应来自真实操作后的正式样本，不能只等待或引用演示",
        )
        if role in {"handoff", "reuse"}:
            need(
                not any(q.get("trial") == "rejected" for q in scene["checks"]),
                "不能在拒绝现场证明交付或复用",
            )
    send, receive = (scenes[index[k]] for k in ("handoff", "reuse"))
    downloads = [s for s in send["steps"] if s["action"] == "download"]
    if downloads:
        saved = {
            s["save_as"]
            for s in downloads
            if s.get("save_as")
            and "sample" not in s
            and isinstance(s.get("verify", {}), dict)
            and verified(s)
        }
        need(
            saved
            and any(
                s["action"] == "upload" and s.get("from_download") in saved
                for s in receive["steps"]
            ),
            "交付文件需核对内容、save_as，并在接收时用 from_download 读取该次真实导出",
        )
    else:
        item = next(
            group[cover["handoff"]]
            for group in spec["capabilities"]["outcomes"].values()
            if cover["handoff"] in group
        )
        need(
            any(
                _contains(q.get("text", ""), item)
                for q in receive["checks"]
                if isinstance(q.get("text"), str)
            ),
            "非下载交接须在接收界面以完整 text 核对同一产物标识或关键内容",
        )
