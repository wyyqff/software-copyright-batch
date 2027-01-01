"""离线对照两份已审查的 Skill。会执行本地 Python 代码，子进程不提供安全沙箱。"""

import argparse
import importlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = Path("skills/software-copyright-batch")
FLOW = "test_flow.Lifecycle.test_"
RESEARCH = "test_research_alignment.ResearchAlignment.test_"
REGRESSIONS = (
    FLOW + "skip_modified_pending_topic_keep_developed_topic",
    FLOW + "reject_fabricated_choice_and_official_link_credentials",
    FLOW + "validate_probe_before_requesting_visual_review",
    FLOW + "diagnostics_follow_neighbor_project_changes",
    RESEARCH + "rotating_every_feature_preserves_totals_but_loses_all_flows",
    RESEARCH + "missing_one_planned_feature_despite_coverage_elsewhere",
    RESEARCH + "unreadable_mapping_is_not_treated_as_predevelopment",
    RESEARCH + "linked_scene_parent_rejected_before_file_access",
    RESEARCH + "overlap_after_prepare_with_different_data_and_examples",
    RESEARCH + "license_uncertainty_is_local_to_reuse",
    RESEARCH + "missing_revision_and_unverified_permission_are_independent",
)
CONTROLS = (
    FLOW + "rank_and_history",
    FLOW + "ranking_veto_and_template",
    FLOW + "release_and_resume",
    FLOW + "scene_coverage_and_offline_routes",
    RESEARCH + "before_development_and_many_images_per_flow",
)
METHODS = REGRESSIONS + CONTROLS
PRODUCT = (
    "test_discovery.Direction.test_new_cli_defaults_cover_shortlist_not_legacy",
    "test_discovery.Direction.test_real_advantage_beats_unhelpful_high_scorer",
    "test_discovery.Direction.test_underexplored_shortlist_and_too_few_topics",
    "test_discovery.Direction.test_no_unverified_fallback",
    "test_discovery.Direction.test_unread_claim_and_copied_trial_are_not_evidence",
    "test_discovery.Direction.test_cannot_turn_boolean_into_numeric_improvement",
    "test_discovery.Direction.test_prior_core_work_disqualifies_renamed_product",
    "test_discovery.Direction.test_metric_specific_bounds",
    "test_discovery.Direction.test_edited_selection_cannot_bypass_value_check",
    "test_discovery.Direction.test_third_party_reuse_requires_specific_license",
)
PRODUCT_CONTROLS = (
    "test_discovery.Direction.test_control_qualified_leader",
    "test_discovery.Direction.test_control_domain_impersonation",
    "test_discovery.Direction.test_control_exclude_changes_rank",
    "test_discovery.Direction.test_control_invalid_scores",
)
SUITES = {"prior": (REGRESSIONS, CONTROLS), "product": (PRODUCT, PRODUCT_CONTROLS)}


def groups(suite):
    if suite not in SUITES:
        raise ValueError("请选择内置评测集")
    return SUITES[suite]


LABELS = {
    "passed": "通过",
    "failure": "断言失败",
    "error": "执行错误",
    "skipped": "跳过",
    "missing": "版本或接口缺失",
}


class MethodResult(unittest.TestResult):
    """Retain exception classes for errors. Never export messages or tracebacks."""

    exception = None

    def addError(self, test, err):
        self.exception = err[0].__name__
        super().addError(test, err)

    def addSubTest(self, test, subtest, err):
        if err and not issubclass(err[0], test.failureException):
            self.exception = err[0].__name__
        super().addSubTest(test, subtest, err)


def measure(case):
    """One suite per method. Subtests and cleanup failures share its one result."""
    result = MethodResult()
    unittest.TestSuite([case]).run(result)
    if result.errors or result.unexpectedSuccesses:
        return "error", result.exception or "UnexpectedSuccess"
    if result.failures:
        return "failure", None
    if result.skipped or result.expectedFailures:
        return "skipped", None
    return ("passed", None) if result.testsRun == 1 else ("error", "NoResult")


def run_method(ident):
    module, cls, name = ident.split(".")
    try:
        tests = importlib.import_module(module)
        case = getattr(tests, cls, None)
        if not callable(getattr(case, name, None)):
            return "missing", "MissingMethod"
        return measure(case(name))
    except ModuleNotFoundError as exc:
        # A missing third-party dependency (e.g. Pillow) is an environment error.
        local = exc.name in {"flow", "batch", "replay", "research_review"}
        return ("missing" if local else "error"), type(exc).__name__
    except unittest.SkipTest:
        return "skipped", None
    except Exception as exc:  # noqa: BLE001 - an import error must not erase other methods
        return "error", type(exc).__name__


def worker(suite="prior"):
    """Called only in a new interpreter with the selected temporary tree as cwd."""
    sys.path.insert(0, str(Path.cwd() / "tests"))
    with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
        regression, controls = groups(suite)
        outcomes = {name: run_method(name) for name in regression + controls}
    print(json.dumps(outcomes))


def fingerprint(files):
    manifest = {name: sha256(data).hexdigest() for name, data in files.items()}
    return sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()


def regular(path, directory=False):
    attr = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    if (
        not kind(attr.st_mode)
        or getattr(attr, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise ValueError("请使用非链接的本地目录和普通文件")
    return path


def snapshot(skill):
    regular(skill, directory=True)
    text = regular(skill / "SKILL.md").read_text(encoding="utf-8-sig")
    head = text.split("---", 2)
    if (
        len(head) != 3
        or head[0].strip()
        or not re.search(r"(?m)^name: *software-copyright-batch *$", head[1])
    ):
        raise ValueError("技能标识不符")
    version = re.search(
        r"""(?m)^ +version: *["']?([0-9][0-9a-zA-Z.+_-]*)["']? *$""", head[1]
    )
    scripts = regular(skill / "scripts", directory=True)
    files = {p.name: regular(p).read_bytes() for p in scripts.glob("*.py")}
    if not version or not files:
        raise FileNotFoundError("缺少版本号或脚本")
    return version[1], files


def execute(scripts, tests, suite="prior"):
    regression, controls = groups(suite)
    with tempfile.TemporaryDirectory(prefix="scb-check-") as tmp:
        work = Path(tmp).resolve()
        for target, files in (
            (work / SKILL / "scripts", scripts),
            (work / "tests", tests),
        ):
            target.mkdir(parents=True)
            for name, data in files.items():
                (target / name).write_bytes(data)
        # Do not inherit user-site imports, project settings or browser test flags.
        env = {
            k: os.environ[k]
            for k in ("PATH", "SystemRoot", "WINDIR")
            if k in os.environ
        }
        env.update(TMPDIR=str(work), TEMP=str(work), TMP=str(work))
        proc = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                "-X",
                "utf8",
                "-c",
                "import runpy,sys; runpy.run_path(sys.argv[1])['worker'](sys.argv[2])",
                str(Path(__file__).resolve()),
                suite,
            ],
            env=env,
            cwd=work,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=90,
            check=True,
        )
        result = json.loads(proc.stdout)
        if not isinstance(result, dict) or set(result) != set(regression + controls):
            raise ValueError("子进程结果不完整")
        for record in result.values():
            if (
                not isinstance(record, list)
                or len(record) != 2
                or not isinstance(record[0], str)
                or record[0] not in LABELS
                or record[1] is not None
                and not (isinstance(record[1], str) and record[1].isidentifier())
            ):
                raise ValueError("子进程结果无效")
        return result


def capture(skill):
    info = {"version": None, "scripts_sha256": None}
    try:
        version, scripts = snapshot(skill)
    except FileNotFoundError:
        return info, None
    except (ValueError, OSError) as exc:
        return {**info, "problem": type(exc).__name__}, None
    info.update(version=version, scripts_sha256=fingerprint(scripts))
    return info, scripts


def evaluate(info, scripts, tests, suite="prior"):
    r, c = groups(suite)
    methods = r + c
    if scripts is None:
        status = "error" if "problem" in info else "missing"
        return info, dict.fromkeys(methods, (status, None))
    try:
        return info, execute(scripts, tests, suite)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return {**info, "problem": type(exc).__name__}, dict.fromkeys(
            methods, ("error", None)
        )


def counts(values):
    counter = Counter(values)
    return {s: counter[s] for s in LABELS}


def compare(baseline, candidate, suite="prior"):
    regression, controls = groups(suite)
    methods = regression + controls
    names = {key.split(".")[0] + ".py" for key in methods}
    tests = {name: regular(ROOT / "tests" / name).read_bytes() for name in names}
    # Freeze both inputs before running either version. A self-comparison should
    # execute twice but use the same bytes even if the checkout changes mid-run.
    paths = {"baseline": baseline.absolute(), "candidate": candidate.absolute()}
    inputs = {p: capture(p) for p in dict.fromkeys(paths.values())}
    report = {
        "unit": "unittest_method",
        "suite": suite,
        "python": sys.version.split()[0],
        "suite_sha256": fingerprint({**tests, "methods": json.dumps(methods).encode()}),
        "selected": len(methods),
        "scope": "定向选题反例与正常对照。仅检查规则判断，不测真实产品、市场或登记。"
        if suite == "product"
        else "固定合成用例。浏览器使用测试替身，交付仅用草稿。未测试真实登记、模型路由或完整产品。",
    }
    rows = {
        k: {"id": k, "group": "regression" if k in regression else "control"}
        for k in methods
    }
    for side, path in paths.items():
        info, records = evaluate(*inputs[path], tests, suite)
        outcomes = {key: record[0] for key, record in records.items()}
        report[side] = {
            **info,
            "counts": counts(outcomes.values()),
            "regressions": counts(outcomes[k] for k in regression),
            "controls": counts(outcomes[k] for k in controls),
        }
        for name, (status, exception) in records.items():
            rows[name][side] = status
            if exception:
                rows[name][side + "_exception"] = exception
    report["cases"] = list(rows.values())
    report["comparison"] = paired(report["cases"])
    return report


def paired(rows):
    result = {
        "improved": 0,
        "regressed": 0,
        "both_passed": 0,
        "both_failed": 0,
        "unpaired": 0,
    }
    for row in rows:
        old, new = row["baseline"], row["candidate"]
        if {old, new} - {"failure", "passed"}:
            result["unpaired"] += 1
        elif old == new:
            result["both_passed" if old == "passed" else "both_failed"] += 1
        else:
            result["improved" if new == "passed" else "regressed"] += 1
    result["paired"] = len(rows) - result["unpaired"]
    return result


def describe(report):
    def outcome(row, key):
        suffix = row.get(key + "_exception")
        return LABELS[row[key]] + (f"({suffix})" if suffix else "")

    print(f"共 {report['selected']} 个固定测试方法，每个方法只计一次。")
    for key, label in (("baseline", "基线"), ("candidate", "候选")):
        side = report[key]
        numbers = "，".join(f"{v} {side['counts'][k]}" for k, v in LABELS.items())
        print(f"{label} {side['version'] or '未识别'}　{numbers}")
    for row in report["cases"]:
        group = "回归" if row["group"] == "regression" else "对照"
        print(
            group, outcome(row, "baseline"), "→", outcome(row, "candidate"), row["id"]
        )
    pair = report["comparison"]
    print(
        f"断言失败转通过 {pair['improved']}，通过转断言失败 {pair['regressed']}，无法配对 {pair['unpaired']}。"
    )
    print(report["scope"])


def exit_code(report):
    """A method-level error in an otherwise runnable baseline is a finding."""
    old, new = report["baseline"]["counts"], report["candidate"]["counts"]
    if (
        new["error"]
        or new["missing"]
        or new["skipped"]
        or not report["comparison"]["paired"]
    ):
        return 2
    if old["missing"] or old["skipped"]:
        return 2
    return int(new["failure"] > 0)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="返回码 0 表示候选全通过，1 表示候选断言失败，2 表示版本缺失、跳过或无法完成核验。单项基线错误单列。",
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        required=True,
        help="已审查的本地基线技能目录，内有 SKILL.md 和 scripts",
    )
    parser.add_argument(
        "--candidate",
        type=Path,
        default=ROOT / SKILL,
        help="已审查的候选技能目录，默认用当前仓库",
    )
    parser.add_argument(
        "--json", action="store_true", help="输出可复核的逐方法对照和摘要"
    )
    parser.add_argument(
        "--suite",
        choices=SUITES,
        default="prior",
        help="prior 历史兼容集，product 产品选题集",
    )
    args = parser.parse_args(argv)
    try:
        report = compare(args.baseline, args.candidate, args.suite)
    except (OSError, ValueError):
        parser.error("未找到可读的仓库白名单测试，请检查 tests 目录")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        describe(report)
    return exit_code(report)


if __name__ == "__main__":
    sys.exit(main())
