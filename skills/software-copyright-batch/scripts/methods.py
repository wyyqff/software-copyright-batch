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
        "先试最可能推翻选题的假设。在实际批量下找同行最快做法，算到接手人能用为止。",
        "计入首次准备。找出会扭转结论的未知量，先核实这一项。已被同行解决时重选，指定题只换解法。",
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


def resolve(stage, *, platform="auto", roots=None, issue=None):
    if stage not in ROUTES or platform not in PLATFORMS:
        raise ValueError("未知阶段或平台")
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
            args.stage, platform=args.platform, roots=args.skills_root, issue=args.issue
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
        if not result["local"]:
            print("未找到匹配的本机小节，按下方原文或内置方法继续。")
        print(result["action"])
        print(result["evidence"])
        print("原文", result["source"])
        print("内置", result["fallback"])
    return 0


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    _options(cli)
    raise SystemExit(run(cli.parse_args()))
