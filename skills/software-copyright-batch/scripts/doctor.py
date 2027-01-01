"""Check the running interpreter and optional local tools without installing anything."""

from __future__ import annotations

import argparse
from importlib.metadata import version
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import re
import shutil
import sys
import tempfile


DEPENDENCIES = {
    "draft": ("python", "pillow"),
    "word": ("python", "pillow", "officecli"),
    "native": ("python", "pillow", "officecli", "word"),
    "delivery": ("python", "pillow", "officecli", "word", "pdf"),
    "web": ("python", "pillow", "playwright", "chrome"),
    "materials": ("python", "officecli", "upstream"),
    "bundle": ("python", "pillow", "playwright", "chrome", "officecli", "word", "pdf"),
}
LABELS = {
    "ready": "通过",
    "detected": "已发现，未实测",
    "blocked": "不可用",
    "skipped": "未选择",
}
OFFICE = "1.0.151"


def check(state, detail):
    return {"status": state, "detail": detail}


def attempt(action, fix):
    try:
        return action()
    except Exception as err:
        # Logs can be published as JSON. Never include paths, environment or command dumps.
        return check("blocked", f"{type(err).__name__}。{fix}")


def package(name, minimum, before):
    actual = version(name)
    release = tuple(map(int, actual.split(".")[:2]))
    if not minimum <= release < before:
        raise ValueError(name)
    return actual


def pillow():
    from PIL import Image, ImageStat

    ver = package("Pillow", (10, 3), (14, 0))
    for codec in ("PNG", "JPEG"):
        data = BytesIO()
        Image.new("RGB", (8, 8), "white").save(data, format=codec)
        with Image.open(data) as im:
            if ImageStat.Stat(im.convert("L")).mean[0] < 250:
                raise ValueError(codec)
    return check("ready", f"Pillow {ver}，PNG、JPEG 读写正常")


def playwright():
    from playwright.sync_api import sync_playwright

    if not callable(sync_playwright):
        raise ImportError("sync_playwright")
    return check("ready", "Playwright " + package("playwright", (1, 49), (2, 0)))


def browser(smoke):
    if not smoke:
        candidates = [
            Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            Path("/opt/google/chrome/chrome"),
        ]
        for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            if os.getenv(var):
                candidates.append(
                    Path(os.environ[var]) / "Google/Chrome/Application/chrome.exe"
                )
        if (
            not any(p.is_file() for p in candidates)
            and not shutil.which("google-chrome")
            and not shutil.which("chrome")
        ):
            return check("blocked", "未在常见路径发现 Chrome，使用 --require web 实测")
        return check("detected", "发现 Chrome，可用 --require web 确认离线运行")
    from replay import replay

    with tempfile.TemporaryDirectory(prefix="scb 网页 ") as td:
        root = Path(td)
        (root / "首页.html").write_text(
            '<meta charset="utf-8"><button onclick="this.innerText=42">计算</button>',
            encoding="utf8",
        )
        replay(
            root,
            "首页.html",
            [
                {
                    "file": "01.png",
                    "features": ["离线交互"],
                    "flow": "自检",
                    "steps": [{"action": "click", "selector": "button"}],
                    "checks": [{"selector": "button", "text": "42"}],
                }
            ],
        )
    return check("ready", "Chrome 无痕离线页面启动、点击和结果断言通过")


def writer(path, smoke):
    from documents import office, make_doc

    if not shutil.which("officecli"):
        return check(
            "blocked", f"PATH 未发现全局 OfficeCLI {OFFICE}。已安装时请重启宿主后重查"
        )
    current = office("--version")
    found = re.search(r"\d+\.\d+\.\d+(?:[-.+][\w.-]+)?", current)
    actual = found[0] if found else "未知"
    if actual != OFFICE:
        return check(
            "blocked", f"OfficeCLI 版本 {actual}，本流程仅支持 {OFFICE}，可先生成 draft"
        )
    if not smoke:
        return check("detected", f"OfficeCLI {OFFICE}，用 --require word 试建 DOCX")
    make_doc(path, "临时环境检查", 1, [("text", "排版验证", None)], False, False)
    return check("ready", f"OfficeCLI {OFFICE}，DOCX 生成、校验、主题与正文回读通过")


def native(path, smoke):
    if sys.platform != "win32":
        return check("blocked", "实测分页需要 Windows 和桌面 Word，可先生成 word 版")
    if not smoke:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"Word.Application\CLSID"):
            return check("detected", "已发现 Word 注册项，用 --require native 实测分页")
    from documents import office

    pages = office("view", path, "stats", "--page-count").get("pages")
    if type(pages) is not int or pages != 1:
        raise ValueError("unexpected page count")
    return check("ready", "桌面 Word 已实测单页样本，正式文件仍须逐份核页")


def print_check(path, smoke):
    from print_review import (
        combine,
        dependencies,
        export,
        reviewed_pdf,
        inspect_page,
        same_text,
    )

    dependencies()
    pdfium = package("pypdfium2", (4, 30), (6, 0))
    pdf = package("pypdf", (6, 14), (7, 0))
    tools = f"pypdfium2 {pdfium}、pypdf {pdf}"
    if not smoke:
        return check("detected", f"{tools}，用 --require delivery 实测打印与回读")
    raw = combine(export([path]), "临时环境检查", [("排版验证", 1)])
    with reviewed_pdf(raw, 1) as (doc, _):
        with inspect_page(doc, 0) as (_, text, width, height):
            same_text(
                text.get_text_bounded(0, 0, width, height - 50), "排版验证", "试排正文"
            )
    return check("ready", f"{tools}，已从 Word 输出并回读 A4 测试页")


def upstream(value):
    from materials_bridge import locate

    locate(value)
    return check("ready", "材料 Skill 2.5 元数据与必要脚本存在，未执行上游代码")


def aggregate(rows, names):
    states = {rows[key]["status"] for key in names}
    for state in ("blocked", "skipped", "detected"):
        if state in states:
            return state
    return "ready"


def diagnose(required, smoke=False, skill=None):
    requested = {dep for mode in required for dep in DEPENDENCIES[mode]}
    web = smoke or "chrome" in requested
    page = smoke or "word" in requested
    doc = smoke or "officecli" in requested
    pdf = "pdf" in requested
    py = platform.python_version()
    rows = {
        "python": check("ready", py)
        if sys.version_info >= (3, 10)
        else check("blocked", f"{py}，请用 Python 3.10 或更高版本"),
        "pillow": attempt(
            pillow, "请在本解释器核对 Pillow 版本及图片编解码支持，要求 10.3 至 14 之前"
        ),
    }
    if pdf and not web:
        rows["playwright"] = check("skipped", "独立打印交付无需 Playwright")
        rows["chrome"] = check("skipped", "如需网页回放，请同时指定 web")
    else:
        rows["playwright"] = attempt(
            playwright, "请核对 requirements-web.txt，要求 Playwright 1.49 至 2 之前"
        )
        if web and rows["playwright"]["status"] != "ready":
            rows["chrome"] = check("blocked", "Playwright 未就绪，无法实测 Chrome")
        else:
            rows["chrome"] = attempt(
                lambda: browser(web), "检查桌面 Chrome 安装和本地页面运行权限"
            )

    def documents(path):
        rows["officecli"] = attempt(
            lambda: writer(path, doc), f"检查全局 OfficeCLI {OFFICE} 及临时目录写权限"
        )
        if page and rows["officecli"]["status"] != "ready":
            rows["word"] = check("blocked", "没有通过试建的 DOCX，无法验证分页")
        else:
            rows["word"] = attempt(
                lambda: native(path, page),
                "检查 Windows 桌面 Word 授权与首次启动状态，可先使用 word 模式",
            )

        if pdf and rows["word"]["status"] != "ready":
            rows["pdf"] = check("blocked", "尚未通过 Word 实测，暂不进行 PDF 试印")
        else:
            rows["pdf"] = attempt(
                lambda: print_check(path, pdf),
                "请检查 pypdf、pypdfium2、PowerShell 和桌面 Word 的 PDF 导出与中文字体",
            )

    if doc:
        try:
            with tempfile.TemporaryDirectory(prefix="scb 试排 ") as td:
                documents(Path(td) / "核验.docx")
        except OSError:
            rows["officecli"] = check(
                "blocked", "无法创建或清理临时目录，检查可用空间及权限"
            )
            rows["word"] = check("blocked", "临时文档检查未完成")
            rows["pdf"] = check("blocked", "临时文档检查未完成")
    else:
        documents(None)
    rows["upstream"] = (
        attempt(
            lambda: upstream(skill),
            "请用 --skill 指定已审查的 software-copyright-materials 2.5 目录或 SKILL.md",
        )
        if skill or "materials" in required
        else check("skipped", "可通过 --skill 检查独立安装的原版 2.5")
    )
    modes = {key: aggregate(rows, names) for key, names in DEPENDENCIES.items()}
    if rows["upstream"]["status"] == "skipped":
        modes["materials"] = "skipped"
    ok = all(modes[k] == "ready" for k in required)
    return {"ok": ok, "required": list(required), "checks": rows, "capabilities": modes}


def main(argv=None):
    cli = argparse.ArgumentParser(description="检查本机软著制作能力，不安装或升级组件")
    cli.add_argument(
        "--require",
        choices=DEPENDENCIES,
        nargs="+",
        help="默认 draft。桌面独立交付用 delivery，网页独立交付用 web delivery，合订用 bundle",
    )
    cli.add_argument(
        "--smoke",
        action="store_true",
        help="额外试运行离线 Chrome、生成 Word 和实测分页",
    )
    cli.add_argument(
        "--skill", help="已审查的本地材料 Skill 2.5，指定时要求材料接口通过"
    )
    cli.add_argument("--json", action="store_true", help="输出机器可读结果")
    args = cli.parse_args(argv)
    required = args.require or ["draft"]
    if args.skill and "materials" not in required:
        required.append("materials")
    result = diagnose(
        required, args.smoke, args.skill or os.getenv("SCB_MATERIALS_SKILL")
    )
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("本机能力检查")
        for key, row in result["checks"].items():
            print(f"  {key}　{LABELS[row['status']]}　{row['detail']}")
        print(
            "　".join(
                f"{key} {LABELS[state]}"
                for key, state in result["capabilities"].items()
            )
        )
        print("要求项全部通过" if result["ok"] else "要求项尚未满足，请按提示检查")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
