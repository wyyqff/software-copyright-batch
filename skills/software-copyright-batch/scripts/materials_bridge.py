"""Invoke a separately installed software-copyright-materials 2.5 via its CLI.

No automatic approvals. Exit 3 preserves an upstream review boundary.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from batch import check_short_name, checked, clean, digest, link, load, need, save

TOOLS = (
    "check_environment",
    "check_playwright_cli",
    "analyze_project",
    "generate_business_context",
    "propose_code_selection",
    "extract_code_material",
    "generate_application_info",
    "generate_manual_draft",
    "capture_screenshots",
    "build_docx_from_md",
    "confirm_stage",
)
OUTPUT = "软件著作权申请资料"
ALL_CODE = ["代码-全部.md"]
SPLIT_CODE = ["代码-前30页.md", "代码-后30页.md"]


class ReviewRequired(Exception):
    """A pending human decision, not a successful build."""


def stop(action):
    print("STOP_FOR_USER")
    print(f"NEXT_ACTION: {action}")
    raise ReviewRequired


def check_application_input(values, *, bound=False):
    """Keep upstream's nonempty answer overlay away from measured totals."""
    check_short_name(values["软件全称"], values.get("软件简称", ""))
    if not bound:
        for key in ("源程序量", "页数"):
            need(
                not values.get(key),
                f"{key} 由程序自动计算，请从 answers.json 移除手填值",
            )
    status = str(values.get("发表状态", "")).strip()
    first = str(values.get("首次发表日期") or "").strip()
    if (
        status == "未发表"
        and first
        and ("待用户确认" not in first or re.search(r"\d", first))
    ):
        stop("发表状态与首次发表日期冲突，请核实。未发表时首次发表日期应留空。")
    if status == "已发表" and (not first or "待用户确认" in first):
        stop("请按原版登记字段要求补充首次发表日期。")


def check_totals(fields, analysis, manifest, *, required=False):
    """Compare with the collected project and deposited pages, including older 2.5 keys."""
    source = analysis["source"]
    pages = manifest.get("submitted_page_count")
    if pages is None and manifest.get("total_pages"):
        pages = (
            60 if manifest.get("mode") == "front30_back30" else manifest["total_pages"]
        )
    calculated = {
        "源程序量": source.get("total_line_count") or source.get("line_count"),
        "页数": pages,
    }
    for key, value in calculated.items():
        if required or fields.get(key):
            need(
                type(value) is int and value > 0 and fields.get(key) == str(value),
                f"申请表{key}与项目采集或交存清单不符，请核实后重新确认",
            )


def check_application_form(path, answers, analysis, manifest):
    """Check the confirmed Markdown too, including already-bound legacy answers."""
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    fields = {}
    for key in (
        "软件全称",
        "版本号",
        "软件简称",
        "发表状态",
        "首次发表日期",
        "源程序量",
        "页数",
    ):
        parts = [
            s.split("：", 1)[1].strip() for s in lines if s.startswith(f"➤{key}：")
        ]
        need(len(parts) == 1, f"申请表{key}缺失或重复，请核对原稿")
        fields[key] = parts[0]
    for key in ("软件全称", "版本号"):
        need(fields[key] == answers[key], f"申请表{key}与已核对项不一致")
    check_application_input(fields, bound=True)
    check_totals(fields, analysis, manifest, required=True)


def locate(value):
    need(
        value,
        "请用 --skill 指定已审查的 software-copyright-materials 2.5 目录或其 SKILL.md",
    )
    path = Path(value).expanduser().resolve(strict=True)
    if path.name == "SKILL.md":
        path = path.parent
    meta = (path / "SKILL.md").read_text(encoding="utf-8-sig").split("---", 2)
    need(
        len(meta) == 3
        and re.search(r"(?m)^name:\s*software-copyright-materials\s*$", meta[1]),
        "不是 software-copyright-materials",
    )
    need(
        re.search(r"""(?m)^\s*version:\s*['"]?2\.5['"]?\s*$""", meta[1]),
        "仅验证过 2.5，请使用已审查版本",
    )
    scripts = path / "scripts"
    for tool in TOOLS:
        checked(path, f"scripts/{tool}.py")
    return scripts


def fingerprint(value):
    return hashlib.sha256(
        json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()


def payload_hash(data):
    # Ignore only the metadata fields that upstream 2.5 writes at confirmation.
    ignored = {
        "user_confirmed",
        "confirmation_note",
        "confirmed_at",
        "confirmed_content_sha256",
    }
    content = {k: v for k, v in data.items() if k not in ignored}
    return fingerprint(content)


def confirmed(path, flag):
    if not path.is_file():
        return False
    data = load(path)
    if data.get(flag) is not True or not data.get("confirmed_at"):
        return False
    return data.get("confirmed_content_sha256") == payload_hash(data)


def files_under(folder, project=False):
    for base, dirs, files in os.walk(folder):
        here = Path(base)
        if project:
            dirs[:] = [
                d
                for d in dirs
                if not d.startswith(".")
                and d
                not in {
                    "node_modules",
                    "vendor",
                    "dist",
                    "build",
                    "target",
                    "__pycache__",
                    OUTPUT,
                }
            ]
        for name in dirs + files:
            need(not link(here / name), f"不接受链接或目录联接 {here / name}")
        for name in files:
            if not project or not name.startswith(".") or name == ".env.example":
                yield here / name


def model_context(cfg, extra):
    fields, manual = cfg["fields"], cfg["manual"]
    modules, details = [], {}
    for chapter in manual["chapters"]:
        title, source = chapter["title"], chapter["evidence"]
        need(title.strip() and title not in details, f"章节标题为空或重复 {title}")
        need(source in cfg["source"], f"章节证据不在运行源码中 {source}")
        checked(Path(cfg["root"]), source)
        detail = extra["modules"][title]
        for key in ("purpose", "usage", "entry"):
            need(
                isinstance(detail[key], str) and detail[key].strip(),
                f"{title} 缺 {key}",
            )
        for key in (
            "visible_elements",
            "operation_steps",
            "feedback",
            "validation_rules",
        ):
            items = detail[key]
            need(
                isinstance(items, list)
                and (items or key == "validation_rules")
                and all(isinstance(i, str) and i.strip() for i in items),
                f"{title} 缺 {key}",
            )
        details[title] = chapter["body"]
        modules.append(
            {
                **detail,
                "title": title,
                "evidence": [source],
                "screenshot": detail.get("screenshot") or title + "的操作结果",
            }
        )
    need(set(extra["modules"]) == set(details), "业务模块和手册章节不一致")
    return {
        "software_name": cfg["name"],
        "product_positioning": extra.get("product_positioning", manual["intro"]),
        "industry": fields["面向领域 / 行业"],
        "target_users": extra["target_users"],
        "core_value": extra["core_value"],
        "operation_flow": extra["operation_flow"],
        "business_features": list(details),
        "business_feature_details": details,
        "application_purpose": fields["开发目的"],
        "main_functions": fields["软件的主要功能"],
        "technical_characteristics": fields["软件的技术特点"],
        "software_category": fields["软件分类"],
        "software_technical_option": extra.get(
            "software_technical_option", "无对应标签"
        ),
        "manual_modules": modules,
        "manual_sections": extra.get("manual_sections", []),
        "system_requirements": extra["system_requirements"],
        "faq": extra["faq"],
        "glossary": extra["glossary"],
    }


class Bridge:
    def __init__(self, case, skill):
        self.scripts = locate(skill)
        self.case = Path(case).resolve(strict=True)
        self.cfg = cfg = load(checked(self.case, "project.json"))
        need(Path(cfg["root"]).is_absolute(), "项目根目录应为绝对路径")
        self.root = Path(cfg["root"]).resolve(strict=True)
        need(
            self.root.is_dir()
            and not self.case.is_relative_to(self.root)
            and not self.root.is_relative_to(self.case),
            "材料工作区和项目应相互独立",
        )
        self.out = self.case / OUTPUT
        if self.out.exists() or self.out.is_symlink():
            need(not link(self.out), "材料目录不能是链接")
            for _ in files_under(self.out):
                pass
        self.state = self.case / "bridge-state.json"
        self.draft = self.out / "草稿"
        self.analysis = self.out / "analysis/project.json"
        self.business = self.draft / "业务理解.json"
        self.name = ("--software-name", clean(cfg["name"]))
        self.release = (*self.name, "--version", clean(cfg["version"]))
        self.analysis_arg = ("--analysis", self.analysis)
        self.project_arg = ("--project", self.root, *self.analysis_arg)
        self.form_args = (
            *self.analysis_arg,
            *self.release,
            "--business-context",
            self.business,
        )

    def call(self, tool, *args, on_success=None):
        cmd = [sys.executable, "-B", "-X", "utf8", self.scripts / (tool + ".py"), *args]
        env = dict(
            os.environ, OFFICECLI_SKIP_UPDATE="1", OFFICECLI_NO_AUTO_RESIDENT="1"
        )
        env.pop("PYTHONPATH", None)
        run = subprocess.run(
            cmd,
            check=False,
            cwd=self.case,
            env=env,
            text=True,
            encoding="utf8",
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=900,
        )
        print(run.stdout, end="")
        if run.returncode == 0 and on_success is not None:
            # Upstream can both write a valid unconfirmed draft and signal STOP.
            # Record only the inputs/outputs, never a confirmation.
            on_success()
        if "STOP_FOR_USER" in run.stdout.splitlines():
            raise ReviewRequired
        need(run.returncode == 0, f"{tool} 未完成，退出码 {run.returncode}")

    def snapshot(self):
        sources = {
            str(p.relative_to(self.root)): digest(p)
            for p in files_under(self.root, project=True)
        }
        return fingerprint([str(self.root), self.release, sources])

    def collect(self):
        need(not self.business.exists(), "已生成业务稿，请用 resume，换版请新建项目 ID")
        self.call("check_environment", "--out-dir", self.out)
        report = load(self.out / "环境检查.json")
        need(
            report["versions"]["officecli"] == "1.0.151"
            and not report["requires_user_input"],
            "请先检查 OfficeCLI 版本和全局安装状态",
        )
        stamp = self.snapshot()
        self.call("analyze_project", "--project", self.root, "--out", self.analysis)
        self.call(
            "generate_business_context",
            *self.project_arg,
            *self.name,
            "--out-dir",
            self.draft,
        )
        save(
            self.state,
            {
                "source": stamp,
                "analysis": digest(self.analysis),
                "evidence": digest(self.draft / "业务理解证据.json"),
                "evidence_md": digest(self.draft / "业务理解证据.md"),
            },
        )

    def verify_inputs(self):
        state = load(checked(self.case, "bridge-state.json"))
        need(
            state["source"] == self.snapshot()
            and state["analysis"] == digest(self.analysis)
            and state["evidence"] == digest(self.draft / "业务理解证据.json"),
            "项目或证据已变更，请重新采集。已有正式流程草稿时另建项目 ID",
        )
        if "evidence_md" in state:
            need(
                state["evidence_md"] == digest(self.draft / "业务理解证据.md"),
                "业务证据说明已变更，请重新采集并审查",
            )
        extra = load(checked(self.case, "business.json"))
        context = model_context(self.cfg, extra)
        return state, context

    def prepare(self):
        state, context = self.verify_inputs()
        if self.business.exists():
            need(
                not load(self.business).get("user_confirmed")
                and not (self.draft / "代码文件选择.json").exists(),
                "请勿覆盖已确认的业务稿",
            )
        model = self.case / "bridge-model.json"
        save(model, context)

        def record():
            data = load(self.business)
            need(
                not data.get("user_confirmed")
                and data["software_name"] == self.cfg["name"],
                "本次生成的业务稿状态或软件名称异常",
            )
            need(
                self.snapshot() == state["source"]
                and digest(self.draft / "业务理解证据.json") == state["evidence"],
                "生成业务稿期间项目或证据已变化",
            )
            save(
                self.state,
                {
                    **state,
                    "model": fingerprint(context),
                    "evidence_md": digest(self.draft / "业务理解证据.md"),
                    "draft": self.draft_hashes(),
                },
            )

        self.call(
            "generate_business_context",
            *self.project_arg,
            *self.name,
            "--out-dir",
            self.draft,
            "--model-context",
            model,
            on_success=record,
        )
        stop(load(self.business)["next_action"])

    def draft_hashes(self):
        return {
            "md": digest(self.draft / "业务理解.md"),
            "json": payload_hash(load(self.business)),
        }

    def output_hashes(self, extracts):
        need(
            extracts in (ALL_CODE, SPLIT_CODE),
            "原版代码选材卷次不完整",
        )
        name = self.cfg["name"]
        final = self.out / "正式资料"
        expected = {name + "_操作手册.docx"}
        labels = ("全部",) if extracts == ALL_CODE else ("前30页", "后30页")
        expected.update(f"{name}-代码({label}).docx" for label in labels)
        need(
            expected == {p.name for p in final.glob("*.docx")},
            "正式 Word 文件缺失、名称不符或存在旧卷",
        )
        hashes = {}
        for filename in sorted(expected | {"申请表信息.txt", "生成报告.md"}):
            path = final / filename
            need(
                path.is_file() and not link(path) and path.stat().st_size > 0,
                f"正式资料缺失或空文件 {filename}",
            )
            hashes[filename] = digest(path)
        return hashes

    def resume(self):
        state, context = self.verify_inputs()
        need(
            state.get("model") == fingerprint(context),
            "业务输入已变更，需重新核对业务稿",
        )
        if "draft" in state:
            need(
                state["draft"] == self.draft_hashes(),
                "业务稿已变更。未确认时请核实 business.json 后重新生成业务稿，已确认时用新 ID 复核",
            )
        elif not state.get("business"):
            if load(self.business).get("user_confirmed"):
                raise ValueError(
                    "旧版未记录业务稿快照，无法确认内容一致性，请使用新 ID 重新核查"
                )
            stop(
                "旧版未记录业务稿快照。请先另存未确认稿，按 materials_bridge.py business 重新生成，再核实两份业务稿。"
            )
        if not confirmed(self.business, "user_confirmed"):
            stop("请核实草稿/业务理解.md 与 JSON，确认后由原版记录 business。")

        # Reusing later outputs after changing upstream inputs would mix revisions.
        def bind(label, paths):
            current = [digest(p) for p in paths]
            need(
                state.get(label, current) == current,
                f"{label} 已变化，请用新项目 ID 重新审核",
            )
            if label not in state:
                state[label] = current
                save(self.state, state)

        answers = self.case / "answers.json"
        if not answers.exists():
            stop(
                "请按原版申请字段规范确认名称、版本、日期、权属、硬件与系统，记录至本地 answers.json。"
            )
        values = load(checked(self.case, "answers.json"))
        for key in (
            "开发完成日期",
            "著作权人",
            "开发的硬件环境",
            "运行的硬件环境",
            "开发该软件的操作系统",
            "该软件的运行平台 / 操作系统",
            "开发方式",
            "软件说明",
            "发表状态",
            "权利范围",
            "权利取得方式",
        ):
            if not str(values.get(key) or "").strip():
                stop(f"请补充并核实 {key}。")
        need(
            values.get("软件全称") == self.cfg["name"]
            and values.get("版本号") == self.cfg["version"],
            "用户核对的名称或版本和项目不一致",
        )
        check_application_input(values, bound="business" in state)
        bind("business", [self.business, self.draft / "业务理解.md", answers])
        selection = self.draft / "代码文件选择.json"
        if not selection.exists():
            self.call("propose_code_selection", *self.project_arg, "--max-files", "0")
        if not confirmed(selection, "user_confirmed"):
            stop(
                "请核查原版候选源码并填写选择及理由，用户确认后由原版记录 code-selection。"
            )
        files = [item for item in load(selection)["files"] if item.get("selected")]
        need(
            files and all(item.get("model_reason", "").strip() for item in files),
            "缺选材或理由",
        )
        for item in files:
            checked(self.root, item["path"])
        bind("selection", [selection])
        manifest = self.draft / "代码提取清单.json"
        if not manifest.exists():
            self.call(
                "extract_code_material",
                *self.project_arg,
                *self.release,
                "--selection",
                selection,
            )
        code = load(manifest)
        extracts = code["outputs"]
        need(
            extracts in (ALL_CODE, SPLIT_CODE),
            "上游代码选材卷次缺失、顺序不符或混入其他文件",
        )
        bind("extract", [manifest, *(self.draft / name for name in extracts)])
        analysis = load(self.analysis)
        check_totals(values, analysis, code)
        application = self.draft / "申请表信息.md"
        if not application.exists():
            self.call(
                "generate_application_info",
                *self.form_args,
                "--code-manifest",
                manifest,
                "--answers",
                answers,
            )
        fields = self.draft / "申请表字段确认.json"
        if not confirmed(fields, "application_fields_confirmed") or load(fields)[
            "application_md_sha256"
        ] != digest(application):
            stop("请复核申请表并由原版记录 application-fields。")
        check_application_form(application, values, analysis, code)
        bind("application", [application])
        manual = self.draft / "操作手册.md"
        if not manual.exists():
            self.call("generate_manual_draft", *self.form_args)
        rounds = load(self.draft / "操作手册自检记录.json")["rounds"]
        need(
            len(rounds) >= 3 and not rounds[-1]["issues"],
            "原版手册尚未通过三轮检查，请查看自检记录",
        )
        text = manual.read_text(encoding="utf-8-sig")
        if "账号进入" in text and "业务创建" in text and "结果确认" in text:
            stop(
                "请核对手册中默认的账号进入及业务创建描述，改为该项目真实流程后再复核。"
            )
        for title in ("总体设计", "详细设计", "测试案例"):
            if f"《{title}》" in text and not any(
                title in p.stem for p in files_under(self.root, project=True)
            ):
                stop(
                    f"手册可能引用不存在的配套文档《{title}》，请改为真实资料并重新确认。"
                )
        method_file = self.out / "截图方式确认.json"
        if not confirmed(method_file, "screenshot_method_confirmed"):
            stop("请按原版完成手册复核与截图方式选择，原版记录 screenshot-method。")
        method = load(method_file)["screenshot_method"]
        need(method in {"user-supplied", "playwright-cli", "skip"}, "未知截图方式")
        screenshots = self.out / "截图/截图清单.json"
        if method == "skip":
            need(not screenshots.exists(), "跳过截图时仍有旧清单，请核对")
        elif not screenshots.exists():
            if method == "playwright-cli":
                self.call(
                    "check_playwright_cli", "--out", self.out / "截图工具检查.json"
                )
            folder = self.out / (
                "用户截图" if method == "user-supplied" else "截图原始"
            )
            if not folder.is_dir() or not any(folder.iterdir()):
                stop(f"请按已选择的 {method} 准备截图到 {folder.name}。")
            self.call("capture_screenshots", "--input-dir", folder, "--method", method)
            stop("请核对截图清单与操作章节的对应关系，确认后记录 markdown。")
        else:
            shots = load(screenshots)
            need(
                shots["method"] == method and shots["screenshots"], "截图方式或清单异常"
            )
            for item in shots["screenshots"]:
                image = Path(item["path"]).resolve(strict=True)
                need(
                    image.is_relative_to(screenshots.parent) and image.is_file(),
                    "截图不在本项目内",
                )

        approval = self.draft / "最终生成确认.json"
        if not confirmed(approval, "markdown_confirmed"):
            stop("请核实完整 Markdown 草稿，确认后由原版记录 markdown。")
        approval_hash = digest(approval)
        if "final" in state:
            # The builder already checks the snapshot on a fresh run. Recheck
            # the recorded inputs here too when we avoid rewriting the outputs.
            self.verify_final(state, extracts, approval)
            print(
                "已核对原版生成文件，未再次写入。仍须复核报告、分页、图文和签章条件。"
            )
            return
        need(
            not (self.out / "正式资料").exists(),
            "正式资料目录已存在且无本次回执，请先核对并另存",
        )
        self.call("check_environment", "--out-dir", self.out)
        self.call("build_docx_from_md", "--workdir", self.out, *self.release)
        need(
            self.snapshot() == state["source"], "构建期间运行源码变化，请勿沿用本次输出"
        )
        state["final"] = {
            "approval": approval_hash,
            "files": self.output_hashes(extracts),
        }
        self.verify_final(state, extracts, approval)
        save(self.state, state)
        print("原版文件已生成，仍须复查报告、实际页数、图文和签章条件。")

    def verify_final(self, state, extracts, approval):
        receipt = state["final"]
        need(
            receipt["approval"] == digest(approval),
            "上游最终确认记录已变化，不能沿用原版文件",
        )
        hashes = load(approval)["draft_file_sha256"]
        need(hashes and isinstance(hashes, dict), "缺少最终确认的输入摘要")
        current = {
            p.relative_to(self.out).as_posix()
            for p in files_under(self.draft)
            if p.name != approval.name and p.suffix.lower() in {".md", ".json"}
        }
        need(
            current == {k for k in hashes if k.startswith("草稿/")},
            "原版草稿文件清单已变化，请重新核实",
        )
        for key, value in hashes.items():
            file = checked(self.out, key)
            need(digest(file) == value, f"原版输入已变化 {key}，请重新审核")
        need(
            receipt["files"] == self.output_hashes(extracts),
            "原版生成文件已变化，请核对并另存",
        )
        report = (self.out / "正式资料/生成报告.md").read_text(encoding="utf-8-sig")
        warnings = report.partition("## 警告")[2].partition("## DOCX 校验")[0].strip()
        if warnings and warnings != "- 无":
            print(f"原版报告有待核事项，请勿直接提交。\n{warnings}")


def main(argv=None):
    cli = argparse.ArgumentParser(
        description="以独立进程调用本机已审查的软著材料 Skill 2.5"
    )
    cli.add_argument("action", choices=["collect", "business", "resume"])
    cli.add_argument("case", type=Path, help="含 project.json 的单项目工作区")
    cli.add_argument(
        "--skill",
        default=os.getenv("SCB_MATERIALS_SKILL"),
        help="受信任的安装目录或 SKILL.md",
    )
    args = cli.parse_args(argv)
    try:
        bridge = Bridge(args.case, args.skill)
        {
            "collect": bridge.collect,
            "business": bridge.prepare,
            "resume": bridge.resume,
        }[args.action]()
        return 0
    except ReviewRequired:
        return 3
    except (
        KeyError,
        TypeError,
        AttributeError,
        ValueError,
        OSError,
        subprocess.SubprocessError,
    ) as error:
        print(f"材料流程未完成，检查输入与环境：{error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
