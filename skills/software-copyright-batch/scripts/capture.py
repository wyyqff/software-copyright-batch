"""Capture a reviewed set of local web app scenes in a disposable browser context."""

import argparse
import json
import os
from pathlib import Path
import tempfile
from urllib.parse import urlsplit

from batch import clean, link, need


def capture(case, base, replace):
    from playwright.sync_api import sync_playwright

    parsed = urlsplit(base)
    need(
        parsed.scheme in ("http", "https")
        and parsed.hostname in ("127.0.0.1", "localhost", "::1")
        and not parsed.username
        and not parsed.password
        and parsed.path in ("", "/")
        and not parsed.query
        and not parsed.fragment,
        "仅支持本机应用根地址",
    )
    origin = base.rstrip("/")
    plan = json.loads((case / "shots.json").read_text(encoding="utf-8-sig"))
    directory = case / "images"
    need(directory.is_dir() and not link(directory), "缺少独立的 images 目录")
    seen = set()
    for page in plan:
        name = clean(page["file"])
        need(
            name.casefold() not in seen and name.lower().endswith(".png"),
            "请使用唯一的 PNG 文件名",
        )
        seen.add(name.casefold())
        need(
            replace or not (directory / name).exists(),
            f"已有图片 {name}，复拍时明确传入 --replace",
        )
        need(
            page["path"].startswith("/")
            and not page["path"].startswith("//")
            and "\\" not in page["path"],
            "应为本机相对路径",
        )
        need(page.get("ready"), "每个场景都需要可见的就绪选择器")
    need(plan, "没有截图计划")
    with tempfile.TemporaryDirectory(dir=case) as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        try:
            ctx = browser.new_context(
                viewport={"width": 1440, "height": 900},
                accept_downloads=False,
                reduced_motion="reduce",
                service_workers="block",
            )
            ctx.route(
                "**/*",
                lambda r: (
                    r.continue_()
                    if r.request.url.startswith(origin + "/")
                    else r.abort()
                ),
            )
            tab = ctx.new_page()
            tab.set_default_timeout(12000)
            errors = []
            tab.on("pageerror", lambda e: errors.append(str(e)))
            tab.on(
                "response",
                lambda r: (
                    errors.append(str(r.status))
                    if r.status >= 400
                    and r.request.resource_type in ("document", "fetch", "xhr")
                    else None
                ),
            )
            for item in plan:
                tab.goto(origin + item["path"], wait_until="domcontentloaded")
                for action in item.get("steps", []):
                    element = tab.locator(action["selector"])
                    kind = action["action"]
                    if kind == "click":
                        element.click()
                    elif kind == "wait":
                        element.wait_for(state="visible")
                    elif kind == "check":
                        element.check()
                    elif kind == "select":
                        element.select_option(action["value"])
                    elif kind == "fill":
                        element.fill(action["value"])
                    else:
                        raise ValueError("未知动作 " + kind)
                tab.locator(item["ready"]).wait_for(state="visible")
                need(tab.url.startswith(origin + "/"), "页面已离开目标应用")
                tab.screenshot(
                    path=Path(tmp) / item["file"],
                    full_page=item.get("full", False),
                    animations="disabled",
                    caret="hide",
                )
                need(not errors, "页面或请求报错，请检查本机应用：" + str(errors[:2]))
        finally:
            browser.close()
        for item in plan:
            os.replace(Path(tmp) / item["file"], directory / item["file"])
    print("截图完成", len(plan))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("case", type=Path)
    ap.add_argument("--url", required=True)
    ap.add_argument("--replace", action="store_true")
    ns = ap.parse_args()
    capture(ns.case, ns.url, ns.replace)
