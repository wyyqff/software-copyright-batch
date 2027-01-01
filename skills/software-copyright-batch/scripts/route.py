"""Read-only task guide. The same steps describe a plan and its next operation."""

import argparse
import json
import re
import sys
from typing import NamedTuple


class Step(NamedTuple):
    guide: str
    action: str
    done_when: str
    command: str | None = None


class Goal(NamedTuple):
    title: str
    inputs: str
    read_only: str
    stop: str
    stages: tuple[str, ...]


# Keep whole-task guides short. Only next needs the individual recovery steps.
GOALS = {
    "new": Goal(
        "从方向做软件",
        "用途或指定题目、款数、交付范围。未指定平台时优先 Windows 解压即用。",
        "先联网找重复手工求助。内置命令、龙头软件、开源工具或插件能完成就淘汰。仅在授权范围建档。",
        "只交获准的软件与同版内部稿。未核页的稿件标明限制，不代签或申报。",
        ("start", "choose", "design", "product"),
    ),
    "assess": Goal(
        "只评估方向",
        "方向、使用者和限制。指定题目时在题内比较做法。",
        "只查公开原文及获准参考的资料。",
        "先排除已覆盖的任务。可以零推荐，列依据和下一条调查线索。不建档、不开发。",
        ("research", "select"),
    ),
    "upgrade": Goal(
        "改已有软件或界面",
        "单个授权项目根目录、要改的操作和必须保留的行为。",
        "先只读盘点该项目。授权实测用隔离副本。",
        "只交委托的改动和验证结果。不重选题，不主动生成登记材料。",
        ("scan", "change", "verify"),
    ),
    "visual": Goal(
        "只比较已有布局",
        "同一任务下的原图、布局 JSON 或已有项目规格。",
        "只看获准的资料。未获准另存评审页就直接对照原件。",
        "给推荐和取舍即止。不改方案、不写回选择、不运行作品。",
        ("inputs", "compare"),
    ),
    "materials": Goal(
        "做内部稿或补正",
        "准确版本、获准的程序与截图、当次要求。补正另需原通知及原稿。",
        "先核对原件，只改获准的稿件。保留手改件与不明事实。",
        "只交所需内部稿。禁止交源码时不用含程序的打包命令。不代确认、签章或申报。",
        ("facts", "draft", "proof"),
    ),
    "audit": Goal(
        "只核对已有 PDF",
        "指定且可信的本地程序或文档 PDF、已知名称版本和核对要求。",
        "仅查指定文件，不扫描目录、不启动软件、不另存或上传。",
        "按页列出问题、依据和未核实处。未获授权不修稿。",
        ("pdf", "report"),
    ),
    "resume": Goal(
        "查进度或续做",
        "原工作区和本轮项目 ID。独立 cases 目录的上一级用 --standalone。",
        "next 只读指定项，不取得写锁，不修回执，不运行软件。",
        "只查进度就报告后停止。获准续做才处理当前一步，受阻项目保留原件。",
        ("next", "continue"),
    ),
    "handoff": Goal(
        "取已完成的独立包",
        "原工作区、本轮 ID 和原选项。独立目录加 --standalone，网页设计说明保留 --design，本次另存用 --to。",
        "先用 next 核实所选项。只核包用 verify-delivery，不另存。",
        "只交本轮核实成功的路径。证据过期或同名异版时保留原件，不重打包、不外发。",
        ("next", "ready"),
    ),
    "destination": Goal(
        "只改今后交付位置",
        "明确指定的本机绝对目录。仅查询时无需路径。",
        "只查个人偏好，不读作品或历史包。",
        "只在明确要求时保存并回读目录。不建目录、不搬文件。",
        ("destination", "save-location"),
    ),
    "maintain": Goal(
        "只维护本 Skill",
        "现有机制的缺口、授权修改的范围及能复现问题的匿名样例。",
        "先查旧行为和上游改法，只使用仓库及隔离夹具。",
        "验证改动和正常对照即止。不制作或改动真实作品，不申请登记。",
        ("inspect", "recheck"),
    ),
}

PLATFORMS = {
    "auto": "按入口选择。Windows 测实际窗口，离线 HTML 测浏览器，本机服务测启动、读写和退出。",
    "web": "用可信离线 HTML 在实际浏览器走宽窄窗口，重载并读回导出文件。",
    "windows": "从中文带空格的解压副本隔离启动，代码导入、核对布局与重开，注明未实测的显示缩放。勿接管用户键鼠。",
    "service": "在隔离库按真实启动器实测，核对业务读写、端口冲突及退出释放。",
}

STEPS = {
    "screen": Step(
        "registration",
        "只交软件用 guide new --product-only。含内部稿才核当次声明并用 screen --planned 分流，需打印核页再用 doctor。",
        "已区分可据实填写的内容和待核事项。打印条件不足时继续软件与可用底稿。",
        "flow.py screen --planned",
    ),
    "start": Step(
        "lifecycle",
        "明确谁反复遇到什么损失。指定题也要查重，已覆盖就说明现成解法，不能自行换题。",
        "每款各有独立记录，与已有项目隔离，范围和委托一致。",
        "flow.py start $W --id {id} --direction $direction",
    ),
    "research": Step(
        "product-playbook",
        "默认查中国大陆的独立求助、反复使用场景和普遍可得的输入，查完采纳回复与最新修复。",
        "能指出实际输入、失败原因及当前版本是否已修复。",
        "flow.py methods discover --platform {platform}",
    ),
    "select": Step(
        "research-review",
        "已有工具能完成核心任务就淘汰，未知先查。可用 scout - 直接读入证据，算剩余手工成本，不建档。涉及功能深度或布局时，分别查 references/capabilities.md 和 references/visual-plan.md。",
        "给出可复核的改善目标。没有优势时说明换题或改解法的依据。",
    ),
    "choose": Step(
        "research-review",
        "按 references/demand.md 逐人查原件、重复任务与最小结果，先排除同题与过窄受众。国内日常工作优先。按 references/journey.md 从原件算到接收，区分每次取数、回填和首次设置。",
        "能够说出谁会因此换工具、能省下什么、哪条新事实会让这项优势消失。",
        "flow.py next $W --only {id} --json",
    ),
    "shortlist": Step(
        "research-review",
        "用 scout 查候选的原帖和现有解法。证据成立才补齐 brief.json 与待做的同题对照。",
        "同题样本与结果齐备，已有能达到约定改善量的候选。",
        "flow.py shortlist $W --id {id} --explain",
    ),
    "rank": Step(
        "research-review",
        "核准同批对照范围后定题，保留同一任务和样本。",
        "decision.json 锁定题目，spec.json 沿用同题起点。",
        "flow.py rank $W --id {id}",
    ),
    "inputs": Step(
        "visual-plan",
        "先找原图、布局 JSON 或项目规格，选同一笔任务。获准另存时才任选一种生成比选页。",
        "可用同一对象对照。只有数据、没有方案时先定位原稿，不另画三案。",
    ),
    "visual": Step(
        "visual-plan",
        "找一笔只改一个条件就该反选的样本。在 visual.specimen 放脱敏数据，选 views。条件变了会改判时，用 change 对照联动结果，再盲比三种布局。",
        "能在宽窄两档找到同一对象，看清首要操作及下游信息。",
        "flow.py visual $W --id {id} --layout --blind",
    ),
    "compare": Step(
        "ui-playbook",
        "指出哪里容易选错，哪一案更适合这笔任务，换什么条件会改选。",
        "说明图上可见的依据。切换、键盘和恢复等未实测行为留待验证。",
    ),
    "design": Step(
        "capabilities",
        "按 references/utility-depth.md 从接收人倒推八个环节。先试业务决定能否改变交接物。用同一笔样本比较两种动作顺序，盲比三种布局。按 references/art.md 核对五种按钮状态。",
        "关键条件能分别改变实际结果。宽窄窗口都能辨认当前对象、相关变化和下一步操作。",
        "flow.py design $W --id {id}",
    ),
    "scan": Step(
        "workflow",
        "只盘点指定根目录，找出真实入口、数据和待改操作。",
        "已定位可复现的旧行为、需保留的数据格式和快捷键。",
        "batch.py scan $app",
    ),
    "change": Step(
        "ui-playbook",
        "保留基线，用同一笔样本改最费力的操作。",
        "改动限于委托范围，旧数据仍能读回。",
    ),
    "product": Step(
        "engineering-playbook",
        "先让最难的一次操作从输入走到交接。实机看过最容易误读的一页，再把设计用到相邻页面和弹窗。{verify}",
        "有效变更、拒绝、纠正和重开都有实测结果，交接物可读回。只做软件时在此交接。",
    ),
    "verify": Step(
        "design-review",
        "{verify}",
        "同一输入下已解决原问题，旧流程、键盘和异常恢复仍可用。",
    ),
    "prepare": Step(
        "lifecycle",
        "从刚刚实测过的版本整理软件入口、运行依赖和可交付源码，核对授权范围。",
        "清单与实际运行文件一致，每个依赖和启动位置都找得到。",
        "flow.py prepare $W --id {id} --root $app",
    ),
    "project.json": Step(
        "commands",
        "据 inventory.json 填本项 project.json 的入口、运行依赖、源码顺序和启动办法。",
        "清单对应实测版本，可从入口辨别网页、桌面或服务。",
    ),
    "scenes.json": Step(
        "capabilities",
        "按真实操作填写本项 scenes.json，写明每项结果断言。",
        "包含有效变化、错误、纠正和重开，预期值可独立复核。",
    ),
    "probe": Step(
        "lifecycle",
        "审阅并获准执行离线网页后，保留原图，再回放场景。",
        "probe.json 与当前版本相符，宽窄窗口实图齐全。",
        "flow.py probe $W --id {id}{design}",
    ),
    "diagnose": Step(
        "ui-review",
        "先看本次实图并核对手册。只在已审阅且获准运行时诊断。",
        "诊断已覆盖当前版本、场景与手册。",
        "flow.py diagnose $W --id {id} --trusted",
    ),
    "checklist": Step(
        "design-review",
        "首次建立复核表，按实图和复测结果填写。",
        "review.json 逐项记录发现、处理和复验。",
        "flow.py checklist $W --id {id} --init",
    ),
    "review.json": Step(
        "design-review",
        "对照回放、原图和手册逐项核实 review.json，保留人工结论。",
        "每条发现有处理依据，未解决问题已修复并复测。",
    ),
    "platform.json": Step(
        "platform-review",
        "用真实入口和隔离样本实测，首次建立并填写 platform.json。",
        "实际窗口或服务的结果、异常、恢复和重开均可核对。",
        "flow.py checklist $W --id {id}{target} --init",
    ),
    "facts": Step(
        "registration",
        "先查当次表单和实际开发情况。已有脱敏事实记录时用 --record。",
        "明确哪些事实可据实填写，哪些留待核实。",
        "flow.py screen --record $facts",
    ),
    "draft": Step(
        "materials-draft",
        "需材料时按实际交接版本写稿。补正对照通知，只改受影响部分。",
        "名称、版本、操作、截图和源码相符，权属及日期有据可查或留空。",
    ),
    "platform-draft": Step(
        "platform-review",
        "用真实启动入口、实机截图和重开后读到的结果编写操作手册，核对同版程序和登记字段。",
        "手册里的操作可以重现。截图、源码、名称与版本相符，待核事项保持空白。",
        "flow.py checklist $W --id {id} --platform --init",
    ),
    "web-draft": Step(
        "lifecycle",
        "按预期业务结果准备场景。只回放已审阅且获准运行的离线网页，记录宽窄窗口和失败后的纠正过程。",
        "同版手册与实图一致。核过排版、操作、异常和恢复，未确认的事实留空。",
        "flow.py probe $W --id {id}{design}",
    ),
    "proof": Step(
        "manual-review",
        "逐章检查图文对应，回读字段，核对分页和版本。",
        "交付物明确为内部稿，列明未核实处。",
    ),
    "pdf": Step(
        "pdf-audit",
        "确认文件来源、授权和可信性后，只保留实际给出的文件参数。",
        "获得逐份页码和疑点，识别无法读出的文件。",
        "pdf_audit.py --trusted-local --source $source --manual $manual",
    ),
    "report": Step(
        "pdf-audit",
        "对照原页复查图文、名称版本和异常分页。",
        "结论区分已见问题、估计值和无法判断项。",
    ),
    "next": Step(
        "lifecycle",
        "只查本轮 ID。独立工作区另加 --standalone。",
        "每项都有进度、原因和下一步，原版确认状态单列。",
        "flow.py next $W --only {id} --json",
    ),
    "continue": Step(
        "lifecycle",
        "按委托读当前 guide。只有获准续做时才执行 action。",
        "只补受影响部分，保留原件。重新查验后再进入下一步。",
    ),
    "run": Step(
        "lifecycle",
        "确认可运行该网页且获准交付源码后，核页并复测解压副本。",
        "status --mode native --require-ready 通过。",
        "flow.py run $W --only {id} --mode native",
    ),
    "build": Step(
        "commands",
        "核实源码交付授权后，按原生实测记录构建并核页。",
        "本项 native.json 与当前内部包相符。",
        "batch.py build {batch} --only {id} --mode native",
    ),
    "deliver": Step(
        "lifecycle",
        "核准交付范围后制作独立包。中断时沿用原选项，保留旧包。",
        "本项独立包与 delivery.json 一致，待发布记录已正常消除。",
        "flow.py deliver $W --only {id}{target}{design}",
    ),
    "verify-delivery": Step(
        "lifecycle",
        "按原选项核对独立包、回执和当前依据。",
        "核对成功，未覆盖旧件。",
        "flow.py verify-delivery $W --only {id}{target}{design}",
    ),
    "platform-copy": Step(
        "platform-review",
        "将本次 ZIP 解压至空目录。用 --copy 和 --receipt 核实后，从副本启动并记录 unpacked.json。",
        "实际业务读回值与本次原实录一致，退出和复测结论可核对。",
    ),
    "ready": Step(
        "lifecycle",
        "仅在包已核实且获准转交时，按原选项交到本机目录。",
        "转交成功的每个文件都有实际路径。工作区内完成核对后仍要确认转交结果。",
        "flow.py handoff $W --only {id}{target}{design}",
    ),
    "package": Step(
        "lifecycle",
        "核对最终分页和源码交付范围。逐款打包，从解压副本启动，重做核心操作，核对接手人读到的文件。",
        "只交本轮核实成功的中文压缩包。单项受阻时保留原件，继续其余项目。",
        "flow.py next $W --only {id} --json",
    ),
    "destination": Step(
        "lifecycle",
        "查当前交付位置。",
        "已读到现值，null 表示沿用工作区。",
        "flow.py destination --json",
    ),
    "save-location": Step(
        "lifecycle",
        "仅按用户明确指定的绝对目录保存。",
        "回读目录与指定值一致。",
        "flow.py destination --set $directory",
    ),
    "inspect": Step(
        "maintenance",
        "定位旧行为和真实反例，阅读维护者的修复及适用边界。",
        "指出会改变实际决策或结果的一处缺口。",
        "flow.py methods maintain --platform {platform}",
    ),
    "recheck": Step(
        "maintenance",
        "只改对应机制，用同一匿名反例与正常对照复核。",
        "能说明修复、未覆盖项和旧版兼容范围。",
    ),
}


def guide(stage):
    return f"references/{STEPS[stage].guide}.md"


def step(
    stage, platform="auto", *, key="$id", standalone=False, desktop=False, design=False
):
    """Expand trusted templates only. No paths, filenames or instructions from a project."""
    item = STEPS[stage]
    command = None
    if item.command:
        target = " --standalone" if standalone else " --platform" if desktop else ""
        command = "python -B scripts/" + item.command.format(
            id=key,
            target=target,
            design=" --design" if design and not target else "",
            batch="$W" if standalone else "(Join-Path $W 'batch')",
            platform=platform,
        )
    return {
        "stage": stage,
        "action": item.action.format(verify=PLATFORMS[platform]),
        "command": command,
        "done_when": item.done_when,
        "guide": guide(stage),
    }


def advice(row, standalone=False):
    """Decorate a read-only next result without inspecting the workspace again."""
    stage, key = row["stage"], row["id"]
    if row["status"] == "blocked" or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", key):
        return {
            "guide": guide(stage),
            "action": "先按受阻原因复核本步依据，保留原件。修复后只读复查本项。",
            "command": None,
            "done_when": STEPS[stage].done_when,
        }
    return step(
        stage,
        key=key,
        standalone=standalone,
        desktop=row["route"] == "platform",
        design=row.get("design") is True,
    )


def option(when, command):
    return {"when": when, "command": "python -B scripts/" + command}


def describe(intent, platform="auto", *, product_only=False):
    if product_only and intent != "new":
        raise ValueError("--product-only 只用于 guide new")
    if intent is None:
        return {"platform": platform, "intents": {k: v.title for k, v in GOALS.items()}}
    goal = GOALS[intent]
    desktop = platform in {"windows", "service"}
    names = goal.stages
    stop = goal.stop
    if intent == "new" and not product_only:
        draft = {"auto": "draft", "web": "web-draft"}.get(platform, "platform-draft")
        names = ("screen", *names, "prepare", draft, "package")
    stages = [step(name, platform, desktop=desktop) for name in names]
    first = stages[0]
    if product_only:
        first["action"] = "只做软件，用 start --product-only。" + first["action"]
        first["command"] += " --product-only"
        stop = "交可用软件、启动方法和实测限制即止，不建登记档案。"
    elif intent == "new":
        first["options"] = []
        if platform != "web":
            first["options"].append(
                option("桌面或服务需打印核页时", "doctor.py --require delivery")
            )
        if platform in {"web", "auto"}:
            first["options"].append(
                option("网页需回放并打印核页时", "doctor.py --require web delivery")
            )
    elif intent == "visual":
        first["options"] = [
            option(
                "两三张已脱敏的 PNG 或 JPEG，两张时去掉 $c",
                "flow.py preview $out --images $a $b $c --task $task --blind",
            ),
            option("独立脱敏布局 JSON", "flow.py preview $out --input $file --blind"),
            {"when": "已有 V4 项目布局", "command": step("visual")["command"]},
        ]
    if intent == "new":
        by_stage = {s["stage"]: s for s in stages}
        by_stage["start"]["options"] = [
            option(
                "只指定一个题目，用这一条代替普通立项",
                "flow.py start $W --id $id --direction $direction --fixed $title"
                + (" --product-only" if product_only else ""),
            )
        ]
        by_stage["choose"]["options"] = [
            option("只读重看旧档第一项，替换序号与输入、结果短语", "flow.py scout $brief --recheck 1 --core $source $outcome"),
            option("追查求助原帖与后续修复", "flow.py methods discover --case 旧故障"),
            option(
                "有一条线索就查，无需先评分",
                'flow.py scout (Join-Path $W "plans/$id/brief.json") --json',
            ),
            option(
                "补齐本轮行业依据，比较含换用成本和软件外动作的候选",
                "flow.py shortlist $W --id $id --explain",
            ),
            option("快速推演一笔全程，数字换成实际观察", "flow.py pilot --manual 11 --entry 4 --inside 5 --exit 3 --gain 3"),
            option("每批都要开工时，改按实际批量试算", "flow.py pilot --manual 11 --entry 0 --inside 5 --exit 3 --gain 3 --batches '2,1' --open 5"),
            option("有同题优势且确认比对范围后定题", "flow.py rank $W --id $id"),
        ]
        by_stage["design"]["options"] = [
            option("用一句核心任务找可能做错的结果，先选最有区分力的一例", "flow.py challenge --task $task"),
            option("查对应主题的原文和验证动作，例如按钮", "flow.py library 按钮"),
            option("按实际任务替换 compare，对照两条操作路径", "flow.py art --study compare"),
            option(
                "填完样片和布局后先盲比", "flow.py visual $W --id $id --layout --blind"
            ),
            option("选定结构并填写项目样式后，拿同一笔内容试字号和用色",
                   "flow.py visual $W --id $id --layout --tune"),
        ]
        by_stage["product"]["options"] = [
            option("用功能清单排查只验证了入口的风险。已留读数可加 --observed $record --controls $shots", "flow.py challenge $spec"),
            option(
                "探查目标平台的成熟界面方法",
                f"flow.py methods design --platform {platform}",
            ),
        ]
        if platform == "windows":
            by_stage["product"]["options"].append(
                option(
                    "按 windows-utility.md 查窄窗主操作。桌面填写实测缩放，离屏加 --offscreen 并用位图比例",
                    'flow.py window-fit $wide $narrow --scale 100 150 --map | Out-File "$W/窗口交叠定位.html" -Encoding utf8 -NoClobber',
                )
            )
            by_stage["product"]["options"].append(
                option(
                    "已有同一对象四张 WPF 离屏表时对照变化，替换字段标识。桌面采集表去掉 --offscreen",
                    "flow.py transition $before $after $denied $fixed --offscreen --change main result --keep neighbor",
                )
            )
            by_stage["product"]["options"].extend([
                option(
                    "核对宽窄与恢复后的同名队列，缩放示例对应 96、144、96 dpi",
                    "flow.py window-fit $wide $narrow --scale 100 150 --restored $back --restore-scale 100 --offscreen --queue RowA RowB --viewport rows.viewport",
                ),
                option(
                    "获准在本机复看四张同名 PNG 时，可在同一页逐项定位。输出包含完整截图",
                    "flow.py transition $before $after $denied $fixed --offscreen --change main result --keep neighbor --board $out",
                ),
            ])
        if "platform-draft" in by_stage and platform == "windows":
            by_stage["platform-draft"]["options"] = [
                option(
                    "已有本次脱敏控件表时，先找业务值和重复画面。没有表就直接核原图",
                    "flow.py evidence $spec $dir --images $images --inspect-images",
                ),
                option(
                    "按当前版本的手册场景复看实际操作与错误恢复",
                    "flow.py visual $W --id $id --platform",
                ),
            ]
        if "web-draft" in by_stage:
            by_stage["web-draft"]["options"] = [
                option(
                    "先核对联动和可能只回显输入的场景，不启动软件",
                    "flow.py probe $W --id $id --plan-only",
                ),
                option(
                    "要附设计说明时，采图用此命令代替普通回放",
                    "flow.py probe $W --id $id --design",
                ),
                option(
                    "按业务结果找原图，对照前后状态与窄窗",
                    "flow.py visual $W --id $id",
                ),
            ]
        if platform != "auto":
            by_stage["product"]["options"].append(
                option(
                    ("WinUI 3 按此命令，WPF 请将 art 的平台参数换成 wpf"
                     if platform == "windows" else "主工作区定稿后再复用样式"),
                    f"flow.py art $W --id $id --platform {platform} --require-actions",
                )
            )
    return {
        "intent": intent,
        "title": goal.title,
        "platform": platform,
        "inputs": goal.inputs,
        "first": first["action"],
        "stages": stages,
        "read_only": goal.read_only,
        "stop": stop,
    }


def arguments(parser):
    parser.add_argument("intent", nargs="?", choices=GOALS, help="省略时列出常用委托")
    parser.add_argument(
        "--platform", choices=PLATFORMS, default="auto", help="目标平台"
    )
    parser.add_argument(
        "--product-only", action="store_true", help="仅供 new，只显示软件制作与实测"
    )
    parser.add_argument("--json", action="store_true", help="输出结构化步骤")


def attach(subparsers):
    arguments(subparsers.add_parser("guide", help="按委托查步骤和停止条件，不读取项目"))


def run(args):
    try:
        plan = describe(
            args.intent,
            args.platform,
            product_only=getattr(args, "product_only", False),
        )
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
    elif not args.intent:
        print("按目标选入口。仅显示指引，不读取项目或执行步骤。")
        for intent, title in plan["intents"].items():
            print(f"  {intent:12} {title}")
        print("示例  python -B scripts/flow.py guide new --platform windows")
        print("看导览与界面  python -B scripts/flow.py preview 输出目录 --tour")
    else:
        print(plan["title"], "·", plan["inputs"])
        print("范围", plan["read_only"])
        for n, item in enumerate(plan["stages"], 1):
            print(f"{n}. {item['action']}  {item['guide']}")
            if item["command"]:
                print("  ", item["command"])
            for option in item.get("options", ()):
                print("  ", option["when"], "·", option["command"])
            print("   验收", item["done_when"])
        print("止于", plan["stop"])
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="按任务查下一步。只显示，不执行。")
    arguments(parser)
    raise SystemExit(run(parser.parse_args()))
