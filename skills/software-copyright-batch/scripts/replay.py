"""Replay reviewed offline scenarios without shell commands or user profiles."""

from pathlib import Path
from urllib.parse import urlsplit, unquote
import os
import tempfile

import export_checks
from batch import checked, clean, digest, link, need

SIZES = [
    (1440, 900, 1),
    (1280, 720, 1),
    (1366, 768, 1),
    (1920, 1080, 1),
    (1229, 691, 1.25),
    (1024, 576, 1.5),
]


_FLAGS = {"focused", "unclipped", "unobstructed"}
_PREDICATES = _FLAGS | {
    "count",
    "text",
    "contains",
    "value",
    "accessible_name",
    "enabled",
    "checked",
    "attribute",
    "editable",
}
_ACTIONS = {
    "reload",
    "click",
    "check",
    "uncheck",
    "hover",
    "download",
    "upload",
    "fill",
    "select",
    "press",
    "wait",
    "key",
}


def _nonblank(text):
    return isinstance(text, str) and text.strip()


def _scene_checks(scene):
    """Reject vacuous or malformed plans before any action touches a browser."""
    for name in ("steps", "checks", "features"):
        need(
            isinstance(scene.get(name), list) and scene[name],
            f"场景缺失非空数组 {name}",
        )
    need(all(_nonblank(v) for v in scene["features"]), "功能名不能为空")
    fit = scene.get("fit", [])
    need(
        isinstance(fit, list) and all(_nonblank(s) for s in fit),
        "fit 应为有效选择器列表",
    )
    for step in scene["steps"]:
        need(
            isinstance(step, dict)
            and _nonblank(step.get("action"))
            and step["action"] in _ACTIONS,
            "无效的回放操作",
        )
        op = step["action"]
        if op not in {"key", "reload"}:
            need(_nonblank(step.get("selector")), f"{op} 缺少选择器")
        if op == "wait":
            need(
                step.get("state", "visible")
                in {"visible", "hidden", "attached", "detached"},
                "未知的等待状态",
            )
        if op in {"key", "press"}:
            need(_nonblank(step.get("value")), "请指定按键")
        if op in {"select", "fill"}:
            need(isinstance(step.get("value"), str), f"{op} 的 value 应为文本")
        if op == "upload":
            if "from_download" in step:
                export_checks.slot(step["from_download"])
            else:
                export_checks.upload(step, {})
        if op == "download":
            need(_nonblank(step.get("suffix")), "下载必须核对文件后缀")
            if "contains" in step:
                need(_nonblank(step["contains"]), "下载内容断言不能为空")
    for assertion in scene["checks"]:
        need(
            isinstance(assertion, dict) and _nonblank(assertion.get("selector")),
            "断言需要选择器",
        )
        names = _PREDICATES.intersection(assertion)
        need(len(names) == 1, "每条断言须有一个有效期望值")
        name = names.pop()
        value = assertion[name]
        if name in _FLAGS:
            need(value is True, f"{name} 只能用 true")
        elif name in {"enabled", "checked", "editable"}:
            need(type(value) is bool, f"{name} 必须为布尔值")
        elif name == "attribute":
            need(
                isinstance(value, dict)
                and _nonblank(value.get("name"))
                and isinstance(value.get("value"), str),
                "属性需指定名称和文本值",
            )
        elif name == "count":
            need(type(value) is int and value >= 0, "count 必须为非负整数")
        elif name == "value":
            need(isinstance(value, str), "value 必须为字符串")
        else:
            need(_nonblank(value), f"{name} 不得为空")
    need(
        any(q.get("count") != 0 for q in scene["checks"]),
        "不能只断言元素不存在，请增加页面结果断言",
    )


def check_plan(scenes, features):
    seen, covered, paths = set(), set(), set()
    need(scenes and features, "缺少回放场景或功能")
    for scene in scenes:
        key = clean(scene["file"]).casefold()
        need(key.endswith(".png") and key not in seen, "重复或无效的场景文件名")
        seen.add(key)
        paths.add(clean(scene["flow"]))
        _scene_checks(scene)
        covered.update(scene["features"])
    need(
        len(paths) >= 3 and set(features) == covered,
        "至少覆盖三条业务流程及规格里的全部功能，核对名称",
    )


# Strict opt-in for key controls at the current scroll position. Deliberately do
# not auto-scroll or force-click: either could hide a real overlay problem.
_GEOMETRY = """(el, mode) => {
  const r = el.getBoundingClientRect();
  const outside = (box, bound, axis) => axis === 'x'
    ? box.left < bound.left - 1 || box.right > bound.right + 1
    : box.top < bound.top - 1 || box.bottom > bound.bottom + 1;
  const windowBox = {left:0, top:0, right:innerWidth, bottom:innerHeight};
  if (outside(r,windowBox,'x') || outside(r,windowBox,'y')) return '控件未完整进入视口';
  for (let node=el; node; node=node.parentElement) {
    const style=getComputedStyle(node);
    if (Number(style.opacity)===0) return '控件或祖先透明';
    if (node===el || style.display==='contents' || style.display==='inline') continue;
    const b=node.getBoundingClientRect();
    const bounds={left:b.left+node.clientLeft,top:b.top+node.clientTop};
    bounds.right=bounds.left+node.clientWidth;
    bounds.bottom=bounds.top+node.clientHeight;
    if ((style.overflowX!=='visible' && outside(r,bounds,'x')) ||
        (style.overflowY!=='visible' && outside(r,bounds,'y'))) return '控件被祖先裁切';
  }
  if (mode==='unclipped') {
    if (el.scrollWidth>el.clientWidth+1 || el.scrollHeight>el.clientHeight+1)
      return '控件内容被截断';
    return '';
  }
  for (const [x,y] of [[.5,.5],[.2,.5],[.8,.5],[.5,.2],[.5,.8]]) {
    const hit=el.getRootNode().elementFromPoint(r.left+x*r.width,r.top+y*r.height);
    if (!hit || !el.contains(hit)) return '控件受遮挡或无法命中';
  }
  return '';
}"""


def act(page, scene, expect, memory=None):
    if memory is None:
        memory = {}
    for step in scene["steps"]:
        op = step["action"]
        if op == "reload":
            page.reload()
            continue
        if op == "key":
            page.keyboard.press(step["value"])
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
            if "filename" in step:
                need(item.suggested_filename == step["filename"], "下载文件名不符")
            if "verify" in step or "save_as" in step:
                need(
                    item.path().stat().st_size <= export_checks.LIMIT,
                    "导出样本超过 16 MiB",
                )
                raw = item.path().read_bytes()
                if "verify" in step:
                    export_checks.validate(raw, step["verify"])
                if "save_as" in step:
                    export_checks.remember(
                        memory, step["save_as"], item.suggested_filename, raw
                    )
            item.delete()
        elif op == "upload":
            target.set_input_files(export_checks.upload(step, memory))
        elif op == "fill":
            target.fill(step["value"])
        elif op == "select":
            target.select_option(step["value"])
        elif op == "press":
            target.press(step["value"])
        elif op == "wait":
            target.wait_for(state=step.get("state", "visible"))
        else:
            raise ValueError(f"未知操作 {op}")
    for query in scene["checks"]:
        target = page.locator(query["selector"])
        if "count" in query:
            expect(target).to_have_count(query["count"])
            continue
        expect(target).to_be_visible()
        if "enabled" in query:
            expect(target).to_be_enabled(enabled=query["enabled"])
        elif "editable" in query:
            expect(target).to_be_editable(editable=query["editable"])
        elif "checked" in query:
            expect(target).to_be_checked(checked=query["checked"])
        elif "attribute" in query:
            attr = query["attribute"]
            expect(target).to_have_attribute(attr["name"], attr["value"])
        elif "focused" in query:
            expect(target).to_be_focused()
        elif "accessible_name" in query:
            expect(target).to_have_accessible_name(query["accessible_name"])
        elif "unobstructed" in query or "unclipped" in query:
            continue  # Check final geometry after fonts and images are ready.
        elif "value" in query:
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
    for query in scene["checks"]:
        for mode in ("unclipped", "unobstructed"):
            if mode in query:
                reason = page.locator(query["selector"]).evaluate(_GEOMETRY, mode)
                need(not reason, f"{reason} {query['selector']}")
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
    need(scenes, "无回放场景")
    for scene in scenes:
        _scene_checks(scene)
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
            for w, h, dpr in SIZES:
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
                memory = {}
                page.goto(file.as_uri())
                for scene in scenes:
                    try:
                        act(page, scene, expect, memory)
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
