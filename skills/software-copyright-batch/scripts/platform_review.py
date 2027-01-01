"""Compare records from real native runs. Never launches the product or contacts a service."""

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import NamedTuple

import batch
import capabilities
import visual_plan
from batch import checked, clean, digest, load, need
from discovery import measured, unknown_cost, useful
from research_review import norm
from reuse_review import local

_PHASES = ("before", "after", "error", "recovered")
_SERVICE = ("ready", "conflict", "stop")
_VERDICTS = ("pass", "fail", "blocked")


def _fields(row, names):
    return isinstance(row, dict) and all(useful(row.get(k)) for k in names)


def _value_key(value):
    """Ignore spacing and width for distinctness only. Preserve signs and case."""
    return "".join(unicodedata.normalize("NFKC", value).split())


def _observation(value):
    return norm(value) not in {*_VERDICTS, "保存成功", "操作成功", "提交成功"}


def _business_value(value, name):
    return value.strip() not in {
        "通过",
        "正常",
        "保存成功",
        "操作成功",
        "提交成功",
        "成功",
        name,
    }


class _Scope(NamedTuple):
    stamp: str
    root: Path
    files: dict
    images: dict
    mode: str
    inventory: dict
    expected: dict
    visual: dict | None
    trial: dict | None
    core: str | None
    related: dict[str, set[str]]
    rules: dict
    coverage: dict | None


def _inspect(case, spec):
    case = local(case)
    cfg = load(checked(case, "project.json"))
    root = local(Path(cfg["root"]))
    entry = cfg["entry"]
    need(
        Path(entry).suffix.casefold() not in {".html", ".htm", ".url", ".lnk"},
        "静态网页或快捷方式不能替代真实桌面或服务入口",
    )
    source, runtime = cfg["source"], cfg["runtime"]
    need(
        isinstance(source, list) and source and isinstance(runtime, list),
        "缺少源码或运行清单",
    )
    keys = [*source, *runtime] + ([] if entry in source else [entry])
    need(
        all(
            isinstance(k, str)
            and not k.startswith("/")
            and "\\" not in k
            and ":" not in k
            for k in keys
        ),
        "入口、源码和运行文件仅使用相对路径及正斜线",
    )
    need(len({k.casefold() for k in keys}) == len(keys), "声明清单内文件重复")
    files = {k: digest(checked(root, k)) for k in keys}
    need(cfg["checks"]["tested_build_sha256"] == files[entry], "入口已变化，请重测")
    need(
        _fields(cfg["checks"], ("smoke_test", "rule_review")), "缺少启动实测与规则复核"
    )
    manual = cfg["manual"]
    pictures = batch.images_for(case, manual, source)
    images = {p.name: digest(p) for p, *_ in pictures}
    for c in manual["chapters"]:
        clean(c["image"])
    scope, expected, visual = "chapters", {}, None
    trial = core = None
    related = {}
    if spec is not None:
        need(spec.suffix.lower() == ".json", "请指定规格 JSON")
        plan = load(local(spec))
        need(all(cfg[k] == plan[k] for k in ("name", "version")), "规格与当前项目不符")
        if plan.get("edition", 3) == 4:
            scope = "v4"
            capabilities.validate(plan)
            visual = plan["visual"]
            visual_plan.validate(visual, modern=plan.get("method") == "4.1")
            for flow, values in plan["capabilities"]["outcomes"].items():
                expected.update(values)
                primary = plan["capabilities"]["core"][flow]
                related[primary] = set(values) - {primary}
            if plan.get("topic"):
                trial = load(checked(spec.parent, "brief.json"))["trials"][
                    plan["topic"]
                ]
                first = plan["benchmarks"][0]
                need(
                    _fields(trial, ("sample", "task"))
                    and first["initial"] == trial["sample"]
                    and first["action"] == trial["task"],
                    "首条流程未沿用同题实测的样本与任务",
                )
                core = plan["capabilities"]["core"][first["flow"]]
        else:
            need(
                plan.get("edition", 3) == 3 and "capabilities" not in plan,
                "规格版本缺失或不兼容",
            )
            scope = "features"
        tasks = plan["features"]
        need(
            isinstance(tasks, list) and tasks and all(useful(n) for n in tasks),
            "缺少能力清单",
        )
        inventory = {n: "" for n in tasks}
        need(len(inventory) == len(tasks), "能力名重复")
    else:
        plan = None
        inventory = {c["title"]: c["image"] for c in manual["chapters"]}
        need(len(inventory) == len(pictures), "手册章节重名，请另附能力规格")
    snapshot = json.dumps(
        [cfg, files, images, plan, trial], sort_keys=True, ensure_ascii=False
    )
    stamp = hashlib.sha256(snapshot.encode()).hexdigest()
    return _Scope(
        stamp,
        root,
        files,
        images,
        scope,
        inventory,
        expected,
        visual,
        trial,
        core,
        related,
        capabilities.business_rules(plan) if scope == "v4" else {},
        plan["capabilities"].get("coverage") if scope == "v4" else None,
    )


def template(case, spec=None, *, include_reuse=True):
    """Output the declared scope and blank observations. Do not copy expected values."""
    scope = _inspect(case, spec)
    record = {
        "stamp": scope.stamp,
        "kind": "",
        "environment": "",
        "runtime": "",
        "launch": "",
        "service": dict.fromkeys(_SERVICE, ""),
        "results": {
            name: {"image": image, "control": "", "observed": ""}
            for name, image in scope.inventory.items()
        },
        "restart": {"method": "", "before": "", "after": ""},
        "workspace": None,
        "failure": {"invalid": "", "message": "", "feature": "", "corrected": ""},
    }
    if scope.visual:
        record["service"]["verdicts"] = dict.fromkeys(_SERVICE, "")
        record["workspace"] = {
            "demo": "",
            "reset": "",
            "demo_image": "",
            "reset_image": "",
        }
        fields = ["main", "linked"]
        if any(row.get("factor") for row in scope.rules.values()):
            fields.append("factor")
        if any(row.get("preserve") for row in scope.rules.values()):
            fields.append("preserve")
        record["transition"] = {
            "linked_feature": "",
            **{stage: dict.fromkeys(fields, "") for stage in _PHASES},
        }
        record["visual"] = visual_plan.review_template(scope.visual)
    if scope.trial:
        record["advantage"] = {
            "metric": scope.trial["metric"],
            "feature": scope.core,
            "image": "",
            "workspace": "",
            "observed": None,
            "record": "",
        }
        if scope.trial["metric"] == "steps":
            record["advantage"]["actions"] = []
    if scope.mode == "v4" and include_reuse:
        import product_review

        record["reuse"], _ = product_review.prepare_reuse(case, [])
    return record


def _copy_matches(root, files, copy):
    """Do not descend into unexpected folders or follow a directory junction."""
    copy = local(copy)
    need(
        copy.is_dir()
        and not copy.is_relative_to(root)
        and not root.is_relative_to(copy),
        "解压副本必须位于独立目录",
    )
    dirs = {p.as_posix() for k in files for p in Path(k).parents}
    pending, seen = [copy], set()
    while pending:
        for item in pending.pop().iterdir():
            need(not batch.link(item), "解压副本含目录联接或链接")
            key = item.relative_to(copy).as_posix()
            if item.is_dir():
                need(key in dirs, "解压副本含额外目录")
                pending.append(item)
            else:
                need(key in files, "解压副本含额外文件")
                need(
                    item.is_file()
                    and not item.samefile(root / key)
                    and digest(item) == files[key],
                    "解压副本不是独立的同版本文件",
                )
                seen.add(key)
    need(seen == set(files), "解压副本缺少声明文件")


def _observations(data, images, inventory, expected, *, separate_recovery=False):
    # Use specification order (or chapter order), never the supplied JSON order.
    # Only fixed field names and ordinals may appear in failure messages.
    results = data.get("results")
    need(isinstance(results, dict), "实测能力清单 results 应为对象")
    missing = [str(i) for i, name in enumerate(inventory, 1) if name not in results]
    extra = len(results.keys() - inventory.keys())
    if missing or extra:
        details = []
        if missing:
            positions = "、".join(missing[:8])
            rest = f"（共 {len(missing)} 项）" if len(missing) > 8 else ""
            details.append(f"缺少第 {positions} 项{rest}")
        if extra:
            details.append(f"多出 {extra} 项")
        raise ValueError("实测能力清单与所选范围不符，按模板顺序" + "，".join(details))
    controls = {}
    for i, (name, image) in enumerate(inventory.items(), 1):
        item = results[name]
        where = f"模板第 {i} 项"
        need(isinstance(item, dict), f"{where}应记录截图、控件和实测值")
        for key in ("image", "control", "observed"):
            need(useful(item.get(key)), f"{where}的 {key} 缺失或无效")
        need(item["image"] in images, f"{where}的 image 未引用当前手册截图")
        if image:
            need(image == item["image"], f"{where}的结果与手册章节截图不符")
        control = item["image"], "".join(item["control"].split()).casefold()
        if control in controls:
            raise ValueError(
                f"{where}与第 {controls[control]} 项同图同控件重复计入，请具体到字段或行"
            )
        controls[control] = i
        value = item["observed"]
        need(
            _business_value(value, name),
            f"{where}请记录真实业务值，不以提示或功能名代替",
        )
        if expected:
            need(
                value == expected[name],
                f"{where}实测业务值与预期不同，请复查样本及软件",
            )
    fail = data.get("failure")
    need(
        _fields(fail, ("invalid", "message", "feature", "corrected"))
        and fail["feature"] in results
        and fail["message"] != fail["corrected"]
        and (
            separate_recovery
            or fail["corrected"] == results[fail["feature"]]["observed"]
        ),
        "请记录错误输入、提示及纠正后可核对的能力结果",
    )
    restart = data.get("restart")
    need(
        _fields(restart, ("method", "before", "after"))
        and restart["before"] == restart["after"],
        "重启方式缺失或重启前后同一业务值不同",
    )
    demo = data.get("workspace")
    if expected or demo is not None:
        need(
            _fields(demo, ("demo", "reset"))
            and len({restart["before"], demo["demo"], demo["reset"]}) == 3,
            "正式、演示修改、演示重置的观测值应可区分",
        )
        if expected:
            # Formatting differences alone cannot establish storage isolation.
            # Preserve signs, decimals and case in identifiers and measurements.
            values = {
                _value_key(v) for v in (restart["before"], demo["demo"], demo["reset"])
            }
            need(
                len(values) == 3
                and values.isdisjoint(map(_value_key, inventory))
                and all(_observation(v) for v in values),
                "重启与演示需三个不同的业务值，不能只换格式或填写成功提示",
            )


def _transition(data, scope):
    """Re-use the four actual state captures; never infer field values from them."""
    states = data["visual"]["states"]
    order = {name: i for i, name in enumerate(scope.images)}
    indexes = [order[states[stage]] for stage in _PHASES]
    need(
        indexes == sorted(set(indexes)),
        "请按操作前、变更、拒绝、恢复顺序关联四张独立实图",
    )
    trial = data.get("transition")
    main = data["failure"]["feature"]
    need(
        _fields(trial, ("linked_feature",))
        and trial["linked_feature"] in scope.related.get(main, set()),
        "联动需选择同一流程的核心能力与另一项下游能力",
    )
    fields = {"main": main, "linked": trial["linked_feature"]}
    effect, factor = capabilities.trial_roles(scope.rules, main)
    if effect:
        need(
            trial["linked_feature"] == effect, f"请核对规格指定的下游联动结果 {effect}"
        )
        # Other outcomes may share a later capture. A starting value or a value
        # preserved on rejection does not show that the handoff succeeded.
        excluded = (
            states["before"],
            states["error"],
            data["workspace"].get("demo_image"),
            data["workspace"].get("reset_image"),
        )
        for row in scope.rules.values():
            name = row["effect"]
            if name:
                need(
                    data["results"][name]["image"] not in excluded,
                    f"请在实际操作成功后记录下游结果 {name}，不能引用起点或拒绝现场",
                )
        if factor and isinstance(factor, str):
            fields["factor"] = factor
    auxiliary = capabilities.supporting_values(scope.rules.get(main, {}))
    keys = fields.keys() | auxiliary.keys()
    need(
        all(
            _fields(trial.get(stage), keys)
            and trial[stage].keys() == keys
            and all(
                _business_value(trial[stage][k], name) for k, name in fields.items()
            )
            for stage in _PHASES
        ),
        "逐图记录联动前后的业务值，含拒绝、恢复及已指定的第二影响因素与受保护对象",
    )
    for name, expected in auxiliary.items():
        need(
            tuple(trial[stage][name] for stage in _PHASES) == expected,
            f"逐图核对 {name} 条件或受保护内容，不能计为新功能",
        )
    before, after, error, recovered = (trial[k] for k in _PHASES)
    need(
        all(before[k].strip() != after[k].strip() for k in ("main", "linked")),
        "请用会引起下游联动的样本核对两项变化",
    )
    need(error == after, "拒绝无效输入后，主值和下游值均应保留上次有效结果")
    if factor:
        capabilities.check_factor(
            [trial[stage]["factor"] for stage in _PHASES],
            before["main"].strip(),
            recovered["main"].strip(),
            before["linked"].strip(),
            recovered["linked"].strip(),
        )
    elif effect and before["main"].strip() == recovered["main"].strip():
        need(
            before["linked"] == recovered["linked"],
            "恢复原核心结果后下游结果未还原，请核对独立影响因素",
        )
    # A user can finish the normal task before a deliberate rejection test.
    # Keep the successful capture separate from the correction. Preserve the
    # original V4 contract and require the final combination for a second factor.
    if effect:
        need(
            data["failure"]["corrected"] == recovered["main"],
            "纠正后的记录须与恢复图中的主值一致",
        )
    successful = ("after", "recovered") if effect and not factor else ("recovered",)
    need(
        any(
            all(
                data["results"][name]["image"] == states[phase]
                and data["results"][name]["observed"] == trial[phase][field]
                for field, name in fields.items()
            )
            for phase in successful
        ),
        "主值和下游结果应在同一成功画面达到预期，核对变更图与恢复图",
    )
    need(
        recovered["main"].strip() != error["main"].strip(),
        "纠正后请核实已恢复可用且有变化的主业务值",
    )
    demo = [data["workspace"].get(k, "") for k in ("demo_image", "reset_image")]
    need(
        all(isinstance(img, str) and (not img or img in scope.images) for img in demo)
        and (not demo[0] or demo[0] != demo[1]),
        "演示修改与重置如有实图，应分别指向实测清单中的截图",
    )


def _comparison(data, scope):
    # The named core's screenshot, control and observed value were checked against
    # its task already. Re-use that evidence rather than copying a second result.
    row = data.get("advantage")
    need(
        _fields(row, ("record", "feature")) and row["feature"] == scope.core,
        "请关联首条流程的核心能力和同题实测过程",
    )
    need(row.get("metric") == scope.trial["metric"], "不能更换原定优势指标")
    evidence = data["results"][scope.core]
    image = row.get("image")
    need(
        row.get("workspace") == "formal"
        and image == evidence["image"]
        and image != data["visual"]["states"]["error"]
        and image
        not in (
            data["workspace"].get("demo_image"),
            data["workspace"].get("reset_image"),
        ),
        "同题实测应指向正式区核心结果图，不能使用错误现场、演示或重置图",
    )
    if scope.rules:
        effect = scope.rules[scope.core]["effect"]
        order = list(scope.images)
        need(
            image != data["visual"]["states"]["before"]
            and (
                not effect
                or order.index(image) >= order.index(data["results"][effect]["image"])
            ),
            "同题计步须覆盖核心与下游结果，不能用变更前的截图提前结束",
        )
    count = row.get("observed")
    need(measured(scope.trial, count), "实际效果未达到预先约定的同题优势")
    if row["metric"] == "steps":
        if scope.coverage:
            need(
                not unknown_cost(scope.trial, count),
                "实测后其他手工路径可能抵消收益，先复核准备量",
            )
        actions = row.get("actions")
        need(
            isinstance(actions, list)
            and len(actions) == count
            and all(useful(a) for a in actions),
            "实际步骤数和逐步记录不一致",
        )


def _review(case, spec, copy):
    data = load(checked(local(case), "platform.json"))
    scope = _inspect(case, spec)
    need(
        isinstance(data, dict) and data.get("stamp") == scope.stamp,
        "入口、源码、依赖、记录或规格已变化，请重测后更新实录",
    )
    batch.check_handoff({"checks": data})
    need(
        data.get("kind") in ("desktop", "service")
        and _fields(data, ("environment", "runtime", "launch")),
        "请核实平台、依赖和实际启动过程",
    )
    if data["kind"] == "service":
        need(
            _fields(data.get("service"), _SERVICE),
            "服务须记录就绪、端口冲突及关闭结果",
        )
        if scope.mode == "v4":
            verdicts = data["service"].get("verdicts")
            need(
                isinstance(verdicts, dict) and set(verdicts) == set(_SERVICE),
                "服务须分别记录就绪、冲突与退出的实测结论",
            )
            for key in _SERVICE:
                outcome = verdicts[key]
                need(outcome in _VERDICTS, f"服务 {key} 尚无明确结论")
                need(
                    outcome == "pass", f"服务 {key} 为 {outcome}，请解决问题并重新实测"
                )
    _observations(
        data,
        scope.images,
        scope.inventory,
        scope.expected,
        separate_recovery=bool(scope.rules),
    )
    if scope.visual:
        visual_plan.check(scope.visual, data, [{"file": f} for f in scope.images])
        _transition(data, scope)
    if scope.trial:
        _comparison(data, scope)
    if scope.coverage:
        import utility_depth

        utility_depth.native(scope.coverage, data, scope.images)
    if copy is not None:
        _copy_matches(scope.root, scope.files, copy)
    return data, scope


def review(case, spec=None, copy=None):
    data, scope = _review(case, spec, copy)
    return {
        "kind": data["kind"],
        "scope": scope.mode,
        "files": len(scope.files),
        "images": len(scope.images),
        "tasks": len(scope.inventory),
        "comparison_checked": scope.trial is not None,
        "transition_checked": scope.visual is not None,
        "copy_checked": copy is not None,
        "workspace_checked": data.get("workspace") is not None,
        "executed": False,
    }


def _release_fields(case, plan, evidence, record):
    """Bind only observations from this release to the prescribed first task."""
    need(
        isinstance(record, dict)
        and record.get("ids") == [case.name]
        and record.get("status") == "verified"
        and record.get("design") is False
        and all(
            isinstance(record.get(k), str) and re.fullmatch("[0-9a-f]{64}", record[k])
            for k in ("stamp", "zip_sha256")
        ),
        "解压复测需当前项目独立交付回执",
    )
    feature = plan["capabilities"]["core"][plan["benchmarks"][0]["flow"]]
    binding = json.dumps(
        [record, plan, evidence], sort_keys=True, ensure_ascii=False
    ).encode()
    return dict(
        kind=evidence["kind"],
        feature=feature,
        zip_sha256=record["zip_sha256"],
        stamp=hashlib.sha256(binding).hexdigest(),
    )


def unpacked_template(case, spec_file, copy, receipt):
    """Print a blank review only for a complete independent copy of a V4 release."""
    import delivery
    from volumes import APP

    need(copy is not None and spec_file is not None, "请同时提供 V4 规格与独立解压副本")
    case = local(case)
    need(local(receipt) == checked(case, "delivery.json"), "请指定本项当前独立交付回执")
    need(
        not (case / "delivery.pending.json").exists(),
        "交付回执尚未收尾，请先恢复本次交付",
    )
    record = load(receipt)
    data, scope = _review(case, spec_file, copy)
    need(scope.mode == "v4", "此模板只用于 V4，旧版可只核对解压副本")
    identity = _release_fields(case, load(spec_file), data, record)
    need(
        record["stamp"]
        == delivery.input_token(spec_file.parent, case, platform=True, design=False),
        "交付回执与当前依据不符，请先复核并重新交付",
    )
    need(
        isinstance(record.get("files"), dict)
        and {
            k.removeprefix(APP): v
            for k, v in record["files"].items()
            if k.startswith(APP)
        }
        == scope.files,
        "解压复测的软件清单与交付回执不同",
    )
    return identity | dict(launch="", observed="", stop="", verdict="")


def check_unpacked(case: Path, spec_file: Path | None, record: dict) -> bool:
    """The caller has verified the ZIP and the original platform evidence.

    This separate local record can only follow packaging. It does not alter
    delivery inputs and can never attest a program was executed by this script.
    """
    if spec_file is None:
        return False
    try:
        plan = load(local(spec_file))
        if plan.get("edition", 3) == 3 and "capabilities" not in plan:
            return False
        need(plan.get("edition") == 4, "解压复测规格版本不符")
        case = local(case)
        need(record == load(checked(case, "delivery.json")), "解压复测回执已变化")
        data = load(checked(case, "platform.json"))
        expected = _release_fields(case, plan, data, record)
        actual = load(checked(case, "unpacked.json"))
        need(isinstance(actual, dict), "实录格式不符")
        batch.check_handoff({"checks": actual})
        result = data["results"][expected["feature"]]["observed"]
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        RecursionError,
    ) as exc:
        raise ValueError("解压复测缺失或无效，请核实本次实录 unpacked.json") from exc
    need(
        all(actual.get(k) == v for k, v in expected.items()),
        "解压复测对应其他版本、项目或能力",
    )
    need(actual.get("verdict") == "pass", "解压复测未通过或受阻，先核实副本运行结果")
    facts = ("launch", "observed", "stop")
    need(
        _fields(actual, facts)
        and all(_observation(actual[k]) for k in facts)
        and len({_value_key(actual[k]) for k in facts}) == len(facts)
        and actual["observed"] == result,
        "解压复测需确认实际入口、同一核心结果和退出情况",
    )
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description="只读核对原生程序实测记录，不启动程序")
    parser.add_argument("case", type=Path)
    parser.add_argument(
        "--spec", type=Path, help="本次规格 spec.json，省略时仅按手册章节"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--template", action="store_true", help="输出 platform.json 空白实录结构"
    )
    group.add_argument("--copy", type=Path, help="另核刚解压的独立软件本体目录")
    parser.add_argument(
        "--receipt",
        type=Path,
        help="配合 --copy，核对当前独立交付回执并打印空白解压复测模板",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.receipt:
            blank = unpacked_template(args.case, args.spec, args.copy, args.receipt)
            print(json.dumps(blank, ensure_ascii=False, indent=2))
            return 0
        if args.template:
            print(
                json.dumps(template(args.case, args.spec), ensure_ascii=False, indent=2)
            )
            return 0
        info = review(args.case, args.spec, args.copy)
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        RecursionError,
    ) as exc:
        message = "请核对目录、记录和文件格式"
        if type(exc) is ValueError and not any(c in str(exc) for c in "/\\\r\n"):
            message = str(exc)
        print(
            json.dumps({"error": message}, ensure_ascii=False)
            if args.json
            else message,
            file=sys.stderr,
        )
        return 1
    if args.json:
        print(json.dumps(info, ensure_ascii=False))
    else:
        scope = "手册章节" if info["scope"] == "chapters" else "规格能力"
        print(
            f"已核对{scope} {info['tasks']} 项，文件 {info['files']} 个，截图 {info['images']} 张。"
        )
        print(
            "副本文件一致。" if info["copy_checked"] else "未核对解压副本。",
            "已核对演示区记录。" if info["workspace_checked"] else "未核演示区。",
        )
        print("仅核对记录，未执行程序或判断实测真实性。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
