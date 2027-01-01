"""Find one relevant local method without executing third-party code or a project."""

import argparse
import csv
import io
import json
import os
import re
import stat
import sys
from hashlib import sha256
from pathlib import Path
from typing import NamedTuple


class Route(NamedTuple):
    sections: tuple
    action: str
    evidence: str
    source: str
    guide: str


GITHUB = "https://github.com/"
SUPER = GITHUB + "obra/superpowers/blob/main/skills/"
CHECK = ("verification-before-completion", "The Gate Function")
ROUTES = {
    "discover": Route(
        (("prioritize-assumptions", "Instructions"),),
        "从近期求助还原手工补救，再用相同输入和目标结果查系统、同类工具与龙头产品的当前做法。",
        "已有可用路径完成核心任务就淘汰。核不清则暂缓，继续找题。少点几次、换皮或组合现成功能不能翻案。",
        GITHUB
        + "phuryn/pm-skills/blob/main/pm-product-discovery/skills/prioritize-assumptions/SKILL.md",
        "product-playbook",
    ),
    "design": Route(
        (
            (
                "frontend-design",
                "Process: plan, review against the brief, build, critique",
            ),
        ),
        "先用一笔难例比较两种表达，再换布局。检查改动后用户能否看出影响范围、原选中对象和纠错入口。",
        "在 spec.visual 指出哪种布局减少了对象切换，并说明窄窗保留哪些信息。",
        GITHUB + "anthropics/skills/blob/main/skills/frontend-design/SKILL.md",
        "ui-playbook",
    ),
    "build": Route(
        (("test-driven-development", "Red-Green-Refactor"),),
        "先算一笔让关键规则独立生效的例子，固定其他条件，跨过临界值，核对一条下游明细。",
        "记录失败原因与修正后的下游值。异常输入不得覆盖已保存结果。",
        SUPER + "test-driven-development/SKILL.md",
        "engineering-playbook",
    ),
    "verify": Route(
        (CHECK,),
        "用同名的两条记录操作其中一条，触发拒绝后修正并重开。",
        "对照两条记录和导出结果，标明是否误改邻项、显示旧值或丢失改动。",
        SUPER + "verification-before-completion/SKILL.md",
        "design-review",
    ),
    "materials": Route(
        (("documents", "Review and delivery"), ("pdf", "Final Checks")),
        "从指定版本手册抽一项关键操作，对照实际界面、源码入口与打印页。",
        "标出版本、页码和具体差异。未核实的权属与日期留空，实机分页另核。",
        GITHUB + "Fokkyp/SoftwareCopyright-Skill",
        "materials-draft",
    ),
    "deliver": Route(
        (CHECK,),
        "复核本次指定归档的版本与回执。需要复测时仅在授权的解压副本重做交接。",
        "逐包记录实际回读结果与未覆盖项。只取包时不启动软件或重打包。",
        SUPER + "verification-before-completion/SKILL.md",
        "lifecycle",
    ),
    "maintain": Route(
        (
            ("skill-creator", "Progressive Disclosure in Practice"),
            ("writing-skills", "Overview"),
        ),
        "用一对只差授权范围的匿名委托，对照旧版与新版选取的第一步。",
        "记录是否正确选路、漏做或越界。只测路由时不要运行作品。",
        "https://agentskills.io/skill-creation/evaluating-skills",
        "maintenance",
    ),
}
PLATFORMS = ("auto", "windows", "web", "service")
WINUI = {
    "design": ("controls-layout-and-adaptive-ui", "Adaptive Layout Guidance"),
    "build": ("build-run-and-launch-verification", "Exit Criteria"),
    "verify": ("accessibility-input-and-localization", "Review Checklist"),
}


class Case(NamedTuple):
    stage: str
    action: str
    evidence: str
    sources: tuple
    guide: str
    platform: str = ""


# These are local decisions learned from public examples, independent of the
# versioned UI UX Pro Max table. An issue alone never proves an unmet need.
POWERTOYS = GITHUB + "microsoft/PowerToys/"
CASES = {
    "求助": Case(
        "discover",
        "还原当事人上次遇到问题的操作。找他实际重复做的手工步骤、输入和交付物，再写一句能推翻需求的事实。",
        "找另一位当事人或另一次发生的原始记录。只有点赞、愿望或转载就继续找证据，不把设想写成使用经历。",
        (
            GITHUB + "garrytan/gstack/blob/main/office-hours/SKILL.md",
            GITHUB
            + "phuryn/pm-skills/blob/main/pm-product-discovery/commands/discover.md",
        ),
        "product-playbook",
    ),
    "同题": Case(
        "discover",
        "从最终结果反查系统入口、快捷键、内置命令及现成扩展。PowerRename #12088 请求撤销，微软文档说明资源管理器可用 Ctrl+Z 撤销上次重命名。",
        "写出目标版本、对象、命令和结果。现成路径覆盖核心任务即淘汰，入口难找不构成空白。不要把单次撤销推断为任意历史恢复。",
        (
            "https://learn.microsoft.com/en-us/windows/powertoys/powerrename",
            POWERTOYS + "issues/12088",
        ),
        "product-playbook",
    ),
    "同数异义": Case(
        "discover",
        "先按原帖写明接收人要判断什么。拿甲2乙1分别对照甲3乙1和甲1乙2。"
        "第一组编号相同但甲多一份，第二组总数相同但甲乙各反向差一份。"
        "用同行现版本最强路径核对两组，记录输入、选项、真实输出和还要手工判断的行。",
        "PowerShell 的 Compare-Object 只比较编号时两组都没有差异，连同数量比较能列出变化明细。"
        "现成路径能支持原决定就淘汰。只有原帖确需而对方漏掉的结果才是缺口。"
        "无法核实就待查，不靠附加功能或自设条件翻案。",
        (
            "https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/compare-object",
            "https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/measure-object",
        ),
        "demand",
    ),
    "旧故障": Case(
        "discover",
        "读到报告末尾，核对复现条件、版本、处理结果和原作者回访。ShareX #8483 的报告者在 20.1.0 复测原场景，确认可截图保存。",
        "剔除已解决的旧证据，不能据此立项。仅关闭、重复或无法复现时继续追上游和现版，不能直接断言修好或仍有缺口。",
        (GITHUB + "ShareX/ShareX/issues/8483",),
        "product-playbook",
    ),
    "预览": Case(
        "build",
        "让前一轮预览晚于后一轮返回。只接受当前输入对应的结果，过期结果不得覆盖新值或解锁写入。",
        "用一条变化项和一条未选项核对预览、执行按钮状态与实际输出。旧预览能提交、邻项误变或只等固定秒数就判成功，都要修正。",
        (
            POWERTOYS
            + "blob/main/.github/skills/powertoys-verification/references/modules/power-rename.md",
        ),
        "engineering-playbook",
    ),
    "窄窗": Case(
        "design",
        "拿末尾不同的两个长名称，比较侧置输入与上下配对。把留白让给区分字符，先折叠次要操作，再查主命令和纠错入口。",
        "用已有两幕控件表运行 window-fit，传实际显示缩放。对照原图确认差异可读，恢复后仍选中原对象。只有截图时直接看图。",
        (
            POWERTOYS + "issues/14164",
            GITHUB + "pbakaus/impeccable/blob/main/skill/reference/operate.md",
        ),
        "windows-utility",
        "windows",
    ),
}


def _route(stage, platform):
    base = ROUTES[stage]
    if platform == "windows" and stage in WINUI:
        file, heading = WINUI[stage]
        return base._replace(
            sections=(("winui-app", heading, f"references/{file}.md"),),
            action={
                "design": "仅 WinUI 3 参考本机控件指南。缩窄窗口，让次要命令进溢出菜单，明确列表由谁滚动。",
                "build": "按实际打包模型启动，核实目标窗口标题、响应和首条可操作路径。",
                "verify": "用键盘打开菜单和对话框，关闭后回到原对象。放大文字再走一次。",
            }[stage],
            evidence={
                "design": "对照宽窄两张图，检查当前对象、主命令和错误提示能否同时找到。",
                "build": "留下启动方式、顶层窗口与交互后的值。仅发现进程不能证明启动成功。",
                "verify": "记录焦点去向、不可达控件与截断位置，保留修复前后的同一操作。",
            }[stage],
            source=GITHUB + "microsoft/WinUI-Gallery",
            guide="ui-playbook" if stage == "design" else "platform-review",
        )
    if stage == "verify" and platform in ("web", "service"):
        return Route(
            (
                ("playwright-cli", "Snapshots"),
                ("playwright", "Core workflow"),
                ("webapp-testing", "Reconnaissance-Then-Action Pattern"),
            ),
            "确认服务身份与就绪状态，模拟请求超时后重试并回读结果。有网页时对照操作前后快照。"
            if platform == "service"
            else "确认允许离线回放后对照操作前后快照，缩窄后按 Tab 和 Enter，等待目标结果变化。",
            "核对同一请求只写入一次。端口可连不能证明服务正确。"
            if platform == "service"
            else "记录目标值、键盘焦点和实际截图。网络空闲或命中元素均不足以验收。",
            GITHUB
            + "microsoft/playwright-cli/blob/main/skills/playwright-cli/SKILL.md",
            "platform-review" if platform == "service" else "ui-review",
        )
    return base


def _roots(roots, stage, platform):
    if roots is not None:
        return [(f"--skills-root[{i}]", Path(p)) for i, p in enumerate(roots, 1)]
    home = Path.home()
    codex = Path(os.environ.get("CODEX_HOME") or home / ".codex")
    paths = [
        ("$CODEX_HOME/skills", codex / "skills"),
        ("~/.agents/skills", home / ".agents/skills"),
    ]
    if stage == "maintain":
        paths.append(("$CODEX_HOME/skills/.system", codex / "skills/.system"))
    if stage == "verify" and platform in ("web", "service") and os.getenv("APPDATA"):
        npm = "npm/node_modules/@playwright/cli/skills"
        paths.append((f"%APPDATA%/{npm}", Path(os.environ["APPDATA"]) / npm))
    return paths


def _read(root, relative):
    """Only fixed paths. Never follow a link or Windows junction under a skill root."""
    if not root.is_absolute() or root.drive.startswith("\\\\") or ".." in root.parts:
        raise ValueError
    path = root
    for part in ("", *Path(relative).parts):
        path /= part
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ValueError
    limit = 256 * 1024
    if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
        raise ValueError
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError
    return raw.decode("utf-8-sig").replace("\r\n", "\n")


def _skill(root, name):
    data = _read(root, f"{name}/SKILL.md")
    meta, separator, _ = data.partition("\n---\n")
    names = re.findall(r"^name:[ \t]*(.*)$", meta, re.MULTILINE)
    if not (
        data.startswith("---\n")
        and separator
        and len(names) == 1
        and names[0].strip() in (name, f'"{name}"', f"'{name}'")
    ):
        raise ValueError
    return data


def _local(route, paths):
    for skill, section, *ref in route.sections:
        for label, root in paths:
            try:
                page = _skill(root, skill)
                file = f"{skill}/SKILL.md"
                if ref:
                    index = _read(root, f"{skill}/references/_sections.md")
                    if f"- `{Path(ref[0]).name}`" not in index.splitlines():
                        continue
                    file = f"{skill}/{ref[0]}"
                    page = _read(root, file)
                for line, text in enumerate(page.splitlines(), 1):
                    if text.strip() == "## " + section:
                        return [
                            {
                                "skill": skill,
                                "root": label,
                                "file": file,
                                "section": section,
                                "line": line,
                            }
                        ]
            except (OSError, ValueError):
                continue
    return []


UX_VERSION = "c5bf3c9af7498dd38ffc0cf74b3c244208d42ea6"
UX_FILE = "ui-ux-pro-max/data/ux-guidelines.csv"
UX_SOURCE = GITHUB + "nextlevelbuilder/ui-ux-pro-max-skill/blob/{}/src/" + UX_FILE
UX_ASSET = "assets/ux/ux-guidelines.csv"
UX_PINNED = UX_SOURCE.format(UX_VERSION)


def _source_line(number):
    # At this revision the header is followed by one physical line per numbered item.
    return UX_PINNED + f"#L{int(number) + 1}"


def _catalog(data, *, local_issue=None):
    """Only the pinned excerpt supplies Chinese search terms and checks."""
    rows = csv.DictReader(io.StringIO(data), strict=True)
    columns = rows.fieldnames or []
    required = {"No", "Issue", "Platform", "Do", "Don't"}
    if local_issue is None:
        required.update(("Aliases", "Check", "Cues"))
    if len(set(columns)) != len(columns) or not required.issubset(columns):
        raise ValueError
    for row in rows:
        if None in row or None in row.values():
            raise ValueError
        if local_issue is not None and row["Issue"].casefold() != local_issue:
            continue
        if not re.fullmatch(r"[0-9]{1,6}", row["No"]):
            raise ValueError
        if not all(
            row[key].isprintable() and 1 <= len(row[key].strip()) <= 400
            for key in required
        ):
            raise ValueError
        yield {key: row[key] for key in required}


def _guideline(rows, issue, allowed):
    """An exact name or alias must resolve to one applicable row."""
    match = None
    for row in rows:
        names = [row["Issue"].casefold(), *row.get("Aliases", "").split("|")]
        if row["Platform"] not in allowed or issue not in names:
            continue
        if match:
            raise ValueError
        match = {
            "status": "matched",
            "number": row["No"],
            "issue": row["Issue"],
            "platform": row["Platform"],
            "do": row["Do"],
            "avoid": row["Don't"],
        }
        if "Check" in row:
            match["check"] = row["Check"]
    return match


def _candidates(rows, issue, allowed):
    """Prefer specific phrases. A web-only phrase also masks weaker generic hints."""
    query = "".join(issue.split())
    hits = []
    for row in rows:
        words = set()
        for cue in row["Cues"].split("|"):
            terms = cue.casefold().split("+")
            if all(term and term in query for term in terms):
                words.update(terms)
        if words:
            terms = [w for w in words if not any(w != v and w in v for v in words)]
            hits.append((sorted(terms, key=query.index), row))
    hits.sort(key=lambda hit: (-sum(map(len, hit[0])), query.index(hit[0][0])))
    covered = []
    found = []
    for terms, row in hits:
        if all(any(term in word for word in covered) for term in terms):
            continue
        covered.extend(terms)
        if row["Platform"] not in allowed:
            continue
        found.append(
            {
                "number": row["No"],
                "label": row["Aliases"].split("|")[0],
                "issue": row["Issue"],
                "platform": row["Platform"],
                "terms": terms,
                "check": row["Check"],
                "source": _source_line(row["No"]),
            }
        )
        if len(found) == 3:
            break
    return found


def _ux(paths, issue, platform):
    # Resolve Chinese aliases using only the pinned data. Local row numbers may differ.
    issue = issue.strip().casefold()
    allowed = {"All", "Web"} if platform == "web" else {"All"}
    try:
        data = _read(Path(__file__).resolve().parents[1], UX_ASSET)
        rows = list(_catalog(data))
        bundled = _guideline(rows, issue, {"All", "Web"})
    except (OSError, csv.Error, ValueError):
        rows, bundled = [], None
    topics = [r["Aliases"].split("|")[0] for r in rows if r["Platform"] in allowed]
    if issue in ("?", "？"):
        return {"status": "topics", "topics": topics, "source": UX_PINNED}
    result = {"status": "unmatched", "source": UX_PINNED}
    if bundled and bundled["platform"] not in allowed:
        return dict(result, reason="web-only", topics=topics)
    name = bundled["issue"].casefold() if bundled else issue
    for label, root in paths:
        try:
            _skill(root, "ui-ux-pro-max")
            data = _read(root, UX_FILE)
            local = _guideline(_catalog(data, local_issue=name), name, allowed)
        except (OSError, csv.Error, ValueError):
            continue
        if local:
            if bundled:
                local["check"] = bundled["check"]
            return dict(
                local,
                origin="local",
                root=label,
                file=UX_FILE,
                source=UX_SOURCE.format("main"),
                version="sha256:" + sha256(data.encode()).hexdigest()[:12],
            )
    if bundled:
        return dict(
            bundled,
            origin="bundled",
            root=".",
            file=UX_ASSET,
            source=_source_line(bundled["number"]),
            version=UX_VERSION,
        )
    if candidates := _candidates(rows, issue, allowed):
        return dict(result, candidates=candidates)
    return dict(result, topics=topics)


def resolve(stage, *, platform="auto", roots=None, issue=None, case=None):
    if stage not in ROUTES or platform not in PLATFORMS:
        raise ValueError("未知阶段或平台")
    available = [
        key
        for key, item in CASES.items()
        if item.stage == stage and item.platform in ("", platform)
    ]
    if case is not None:
        if issue is not None:
            raise ValueError("--case 和 --issue 每次只选一种")
        if case not in available:
            raise ValueError(
                "该方法不适用于当前阶段或平台，请核对 --case 和 --platform"
            )
        item = CASES[case]
        return {
            "stage": stage,
            "platform": platform,
            "case": case,
            "local": [],
            "action": item.action,
            "evidence": item.evidence,
            "source": item.sources[0],
            "related": list(item.sources[1:]),
            "fallback": f"references/{item.guide}.md",
        }
    if issue is not None and (stage not in ("design", "verify") or not issue.strip()):
        raise ValueError("--issue 仅供 design 或 verify，需填界面问题")
    route = _route(stage, platform)
    paths = _roots(roots, stage, platform)
    result = {
        "stage": stage,
        "platform": platform,
        "local": _local(route, paths),
        "action": route.action,
        "evidence": route.evidence,
        "source": route.source,
        "fallback": f"references/{route.guide}.md",
    }
    if issue is not None:
        result["ux"] = _ux(paths, issue, platform)
        if check := result["ux"].get("check"):
            result["action"] = check
            result["evidence"] = (
                "把这项操作放进同一组候选布局试走，说明选定方案的取舍。"
                if stage == "design"
                else "在授权范围内记录操作前后的实际结果与未覆盖项。准则本身不能证明通过。"
            )
    elif available:
        result["cases"] = available
    return result


def _options(parser):
    parser.add_argument("stage", choices=ROUTES)
    parser.add_argument("--platform", choices=PLATFORMS, default="auto")
    parser.add_argument(
        "--skills-root",
        type=Path,
        action="append",
        help="只查指定的可信技能父目录，使用绝对路径，可重复",
    )
    parser.add_argument(
        "--case",
        choices=CASES,
        help="按阶段取一条内置做法。discover 查求助、同题、同数异义或旧故障，build 查预览，design --platform windows 查窄窗",
    )
    parser.add_argument(
        "--issue",
        help="输入中文问题或 Issue 全名，如“表格行高与焦点”。用 ? 查看适用问题",
    )
    parser.add_argument("--json", action="store_true")


def attach(subparsers):
    _options(subparsers.add_parser("methods", help="按阶段只读查找本机方法和验证步骤"))


def _print_ux(ux):
    if ux["status"] == "matched":
        local = ux["origin"] == "local"
        kind = f"本机表 {ux['version']}" if local else "内置节选"
        print(f"UI UX Pro Max {kind} 第 {ux['number']} 项　{ux['issue']}")
        if "check" in ux:
            print(ux["check"])
        if local:
            print("建议", ux["do"])
            print("避免", ux["avoid"])
        print("上游对照" if local else "原文", ux["source"])
    elif candidates := ux.get("candidates"):
        print("候选试法，按实际问题选用。")
        for row in candidates:
            words = "、".join(row["terms"])
            print(f"{row['label']}（命中{words}，第 {row['number']} 项）{row['check']}")
        print("UI UX Pro Max 原文", ux["source"])
    elif not ux["topics"]:
        print("内置节选不可用，请核对原表。", ux["source"])
    elif ux["status"] == "topics":
        print("当前平台可用 --issue 查询", "、".join(ux["topics"]))
    else:
        reason = (
            "该项仅适用于网页。"
            if ux.get("reason") == "web-only"
            else "当前平台未命中。"
        )
        print(reason, "用 --issue '?' 列出适用问题。")


def run(args):
    try:
        result = resolve(
            args.stage,
            platform=args.platform,
            roots=args.skills_root,
            issue=args.issue,
            case=args.case,
        )
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif "ux" in result:
        _print_ux(result["ux"])
    else:
        for item in result["local"]:
            print(
                f"本机参考 {item['root']}/{item['file']} 第 {item['line']} 行　{item['section']}"
            )
        if "case" in result:
            print("内置方法", result["case"])
        elif not result["local"]:
            print("未找到匹配的本机小节，按下方原文或内置方法继续。")
        print(result["action"])
        print(result["evidence"])
        print("原文", result["source"])
        for url in result.get("related", []):
            print("对照", url)
        print("内置", result["fallback"])
        if names := result.get("cases"):
            print("可用 --case 细查", "、".join(names))
    return 0


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    _options(cli)
    raise SystemExit(run(cli.parse_args()))
