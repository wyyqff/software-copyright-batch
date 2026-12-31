"""Replay reviewed offline scenarios without shell commands or user profiles."""

from pathlib import Path
from urllib.parse import urlsplit, unquote
import os
import tempfile

from batch import checked, clean, digest, link, need

SIZES = [
    (1440, 900, 1),
    (1280, 720, 1),
    (1366, 768, 1),
    (1920, 1080, 1),
    (1229, 691, 1.25),
    (1024, 576, 1.5),
]


def check_plan(scenes, features):
    seen, covered, paths = set(), set(), set()
    need(scenes and features, "缺少回放场景或功能")
    for scene in scenes:
        key = clean(scene["file"]).casefold()
        need(key.endswith(".png") and key not in seen, "重复或无效的场景文件名")
        seen.add(key)
        paths.add(clean(scene["flow"]))
        need(
            scene["steps"] and scene["checks"] and scene["features"],
            "场景缺失操作、功能或断言",
        )
        covered.update(scene["features"])
        for item in scene["checks"]:
            need(
                item["selector"].strip()
                and sum(k in item for k in ("text", "contains", "value", "count")) == 1,
                "断言须有选择器和一个期望值",
            )
            if "contains" in item:
                need(item["contains"].strip(), "不能使用空子串断言")
    need(
        len(paths) >= 3 and set(features) == covered,
        "至少覆盖三条业务流程及规格里的全部功能，核对名称",
    )


def act(page, scene, expect):
    for step in scene["steps"]:
        op = step["action"]
        if op == "reload":
            page.reload()
            continue
        target = page.locator(step["selector"])
        if op in ("click", "check", "uncheck", "hover"):
            getattr(target, op)()
        elif op == "download":
            with page.expect_download() as ticket:
                target.click()
            item = ticket.value
            need(
                item.suggested_filename.lower().endswith(step["suffix"].lower())
                and item.path().stat().st_size > 0,
                "下载格式不符或内容为空",
            )
            if step.get("contains"):
                need(
                    step["contains"] in item.path().read_text(encoding="utf-8-sig"),
                    "下载文件缺失预期内容",
                )
            item.delete()
        elif op == "fill":
            target.fill(step["value"])
        elif op == "select":
            target.select_option(step["value"])
        elif op == "press":
            target.press(step["value"])
        elif op == "wait":
            target.wait_for(state="visible")
        else:
            raise ValueError(f"未知操作 {op}")
    for query in scene["checks"]:
        target = page.locator(query["selector"])
        if "count" in query:
            expect(target).to_have_count(query["count"])
            continue
        expect(target).to_be_visible()
        if "value" in query:
            expect(target).to_have_value(query["value"])
        elif "text" in query:
            expect(target).to_have_text(query["text"], use_inner_text=True)
        else:
            expect(target).to_contain_text(query["contains"], use_inner_text=True)
    page.evaluate(
        "async () => { await document.fonts.ready; await Promise.all(Array.from(document.images, e=>e.decode())); }"
    )
    need(
        page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),
        "页面整体横向溢出",
    )
    for selector in scene.get("fit", []):
        el = page.locator(selector)
        expect(el).to_be_visible()
        need(
            el.evaluate("""e=>{const r=e.getBoundingClientRect();
        return r.left>=-1 && r.right<=innerWidth+1 && e.scrollWidth<=e.clientWidth+1 &&
        e.scrollHeight<=e.clientHeight+1}"""),
            f"关键控件内容被截断 {selector}",
        )


def local_request(url, root):
    u = urlsplit(url)
    if u.scheme in {"blob", "data"}:
        return True
    if u.scheme != "file" or u.netloc:
        return False
    path = unquote(u.path)
    if os.name == "nt":
        path = path.removeprefix("/")
        if path.startswith(("/", "\\")):
            return False
    return Path(path).resolve().is_relative_to(root.resolve())


def replay(root, entry, scenes, case=None):
    from playwright.sync_api import expect, sync_playwright

    file = checked(root, entry)
    need(file.suffix.lower() in {".html", ".htm"}, "自动回放只适用于本地静态页面")
    if case:
        for name in ("images", "screens"):
            dest = case / name
            dest.mkdir(exist_ok=True)
            need(not link(dest), "截图目录不能是链接")
    results = []
    with tempfile.TemporaryDirectory(dir=case) as td, sync_playwright() as pw:
        tmp = Path(td)
        browser = pw.chromium.launch(channel="chrome", headless=True)
        try:
            for w, h, dpr in SIZES if case else SIZES[:1]:
                ctx = browser.new_context(
                    viewport=dict(width=w, height=h),
                    device_scale_factor=dpr,
                    accept_downloads=True,
                    service_workers="block",
                    reduced_motion="reduce",
                    offline=True,
                )
                errors = []

                def route(r):
                    if local_request(r.request.url, root):
                        r.continue_()
                    else:
                        errors.append("非项目资源")
                        r.abort()

                ctx.route("**/*", route)
                page = ctx.new_page()
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on(
                    "console",
                    lambda c: errors.append(c.text) if c.type == "error" else None,
                )
                page.on("requestfailed", lambda req: errors.append(req.failure))
                page.set_default_timeout(7500)
                page.goto(file.as_uri())
                for scene in scenes:
                    try:
                        act(page, scene, expect)
                        need(
                            page.url.split("#")[0] == file.as_uri(),
                            "页面已离开本地入口",
                        )
                        if case:
                            name = clean(scene["file"])
                            key = (
                                "images/" + name
                                if w == 1440
                                else f"screens/{w}-" + name
                            )
                            out = tmp / key
                            out.parent.mkdir(exist_ok=True)
                            page.screenshot(
                                path=out,
                                animations="disabled",
                                caret="hide",
                                scale="css",
                            )
                        need(not errors, f"浏览器报错 {errors[:2]}")
                        results.append(
                            dict(
                                scene=scene["file"],
                                viewport=[w, h, dpr],
                                checks=len(scene["checks"]),
                            )
                        )
                    except Exception as e:
                        raise ValueError(
                            f"{w}×{h} {scene['file']} 回放失败 {str(e)[:700]}"
                        ) from e
                ctx.close()
        finally:
            browser.close()
        evidence = {}
        for out in tmp.glob("*/*.png"):
            key = out.relative_to(tmp).as_posix()
            evidence[key] = digest(out)
            os.replace(out, case / key)
    return dict(replay=results, proof=evidence)
