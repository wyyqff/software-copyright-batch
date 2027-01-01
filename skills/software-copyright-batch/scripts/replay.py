"""Replay reviewed offline scenarios without shell commands or user profiles."""

from pathlib import Path
from urllib.parse import urlsplit, unquote
import os
import json
import re
import tempfile

import export_checks
from batch import checked, clean, digest, link, need, check_handoff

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


def visual_only(scene):
    """A dedicated UI capture can show an empty page or dialog without a task result."""
    flag = scene.get("visual_only", False)
    need(type(flag) is bool, "visual_only 须为布尔值")
    if flag:
        checks = scene.get("checks")
        need(
            scene.get("features") == []
            and isinstance(checks, list)
            and all(
                isinstance(q, dict)
                and not {"feature", "trial", "workspace"}.intersection(q)
                for q in checks
            )
            and any("count" not in q and _nonblank(q.get("selector")) for q in checks),
            "纯界面场景应保留可见断言，features 用空数组，不得标记业务能力、联动或工作区",
        )
    return flag


def _scene_checks(scene, *, edition=None):
    """Reject vacuous or malformed plans before any action touches a browser."""
    visual = visual_only(scene)
    need(not visual or edition in (None, 4), "纯界面场景仅用于 V4")
    for name in ("steps", "checks", "features"):
        need(
            isinstance(scene.get(name), list)
            and (scene[name] or (visual and name == "features")),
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
    return visual


def check_plan(scenes, features, *, edition=3):
    seen, covered, paths = set(), set(), set()
    need(scenes and features, "缺少回放场景或功能")
    for scene in scenes:
        key = clean(scene["file"]).casefold()
        need(key.endswith(".png") and key not in seen, "重复或无效的场景文件名")
        seen.add(key)
        flow = clean(scene["flow"])
        if not _scene_checks(scene, edition=edition):
            paths.add(flow)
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
  if (mode==='unclipped' || mode==='proof') {
    if (el.scrollWidth>el.clientWidth+1 || el.scrollHeight>el.clientHeight+1)
      return '控件内容被截断';
    if (mode==='unclipped') return '';
    if (!r.width || !r.height || (el.checkVisibility &&
        !el.checkVisibility({opacityProperty:true,visibilityProperty:true})))
      return '实际截图中控件不可见';
  }
  const passive = mode==='proof' && getComputedStyle(el).pointerEvents==='none';
  for (const [x,y] of [[.5,.5],[.2,.5],[.8,.5],[.5,.2],[.5,.8]]) {
    const hit=el.getRootNode().elementFromPoint(r.left+x*r.width,r.top+y*r.height);
    if (!hit || (!el.contains(hit) && !(passive && hit.contains(el))))
      return '控件受遮挡或无法命中';
  }
  return '';
}"""


def samples(scenes):
    """Publishing a synthetic example is explicit, never inferred from a download."""
    found = {}
    consumed = set()
    names = set()
    for scene in scenes:
        for step in scene["steps"]:
            if "sample" in step:
                sample = step["sample"]
                rule = step.get("verify", {})
                need(
                    step["action"] == "download"
                    and step.get("suffix", "").lower() == ".json"
                    and rule.get("format") == "json"
                    and rule.get("expect")
                    and isinstance(sample, dict)
                    and set(sample) == {"name", "instruction"}
                    and _nonblank(sample["instruction"]),
                    "交接样例必须是明确授权的虚构 JSON，需检查实际值及写明导入方法",
                )
                check_handoff({"manual": sample})
                name = clean(sample["name"]).casefold()
                slot = export_checks.slot(step.get("save_as"))
                need(
                    name.endswith(".json") and name not in names and slot not in found,
                    "样例名称或引用冲突",
                )
                found[slot] = step
                names.add(name)
            if step["action"] == "upload" and step.get("from_download") in found:
                consumed.add(step["from_download"])
    need(set(found) == consumed, "样例必须用于同轮实际恢复")
    return found


def sample_bytes(raw, step):
    export_checks.validate(raw, step["verify"])
    data = json.loads(raw.decode("utf-8-sig"))
    check_handoff({"manual": data})

    def inspect(node):
        if isinstance(node, dict):
            for k, v in node.items():
                need(
                    not re.search(
                        r"(?i)password|api[_-]?key|secret|auth[_-]?token|cookie|证件号|身份证|手机号|联系电话|邮箱|登录密码",
                        k,
                    ),
                    "样例中疑似存在身份或授权字段",
                )
                inspect(v)
        elif isinstance(node, list):
            for v in node:
                inspect(v)
        elif isinstance(node, (str, int)):
            need(
                not re.search(
                    r"(?i)(?<![0-9])1[3-9][0-9]{9}(?![0-9])|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|\b\d{17}[\dX]\b|BEGIN [A-Z ]*PRIVATE KEY",
                    str(node),
                ),
                "样例中疑似存在个人信息或密钥",
            )

    inspect(data)
    return raw


class _FeatureControls:
    """Track actual DOM nodes across V4 scenes without annotating the product."""

    def __init__(self, page):
        self.page = page
        self.last_alert = None
        self.reset()
        page.on("domcontentloaded", self.reset)

    def reset(self):
        self.identity = None
        self.owners = {}
        self.begin()

    def begin(self):
        self.seen = set()
        self.inputs = set()

    def key(self, locator):
        if self.identity is None:
            self.identity = self.page.evaluate_handle("""() => {
                const ids = new WeakMap();
                let next = 0;
                return el => {
                    if (!ids.has(el)) ids.set(el, ++next);
                    return ids.get(el);
                };
            }""")
        return locator.evaluate("(el, identify) => identify(el)", self.identity)

    def observe(self, locator, query):
        node = self.key(locator)
        name = query["feature"]
        if "value" in query:
            value = query["value"]
            need((node, value) not in self.inputs, f"{name} 不能只核对刚输入的原值回显")
        else:
            value = " ".join(query["text"].split())
        need(
            node not in self.seen
            and self.owners.setdefault((node, value), name) == name,
            f"{name} 重复引用同一控件的结果，请核实选择器和实际业务区别",
        )
        self.seen.add(node)

    def independent(self, selector, role):
        node = self.key(self.page.locator(selector))
        need(
            node not in self.seen and all(node != item for item, _ in self.inputs),
            f"{role} 与业务结果或刚编辑的输入是同一控件，请核对未改对象或独立条件",
        )
        self.seen.add(node)

    def correction(self, checks):
        """A recovered value must not leave the earlier conflict active on screen."""
        for q in checks:
            if q.get("trial") == "rejected":
                selector = q.get("reason")
                prompts = [
                    c["text"]
                    for c in checks
                    if c.get("selector") == selector and c.get("text")
                ]
                need(selector and len(prompts) == 1, "拒绝时请指明实际错误提示")
                self.last_alert = selector, " ".join(prompts[0].split())
            elif q.get("trial") == "recovered" and self.last_alert:
                selector, original = self.last_alert
                # A correction may remove, hide or reuse the same live region. Logs
                # elsewhere on the page can legitimately retain the previous error.
                stale = self.page.locator(selector).evaluate_all(
                    r"""(nodes, old) => nodes.some(el =>
                    el.getClientRects().length && el.checkVisibility({opacityProperty:true,visibilityProperty:true}) &&
                    (el.innerText || '').replace(/\s+/gu, ' ').includes(old))""",
                    original,
                )
                need(not stale, f"纠正后仍显示上一次错误提示 {selector}")
                self.last_alert = None


# Resolve Playwright selectors first, then observe one state in a single browser
# turn. Separately awaited expectations can pass at mutually exclusive times.
_SNAPSHOT = (
    r"""nodes => {
    const geometry = """
    + _GEOMETRY
    + r""";
    const normalized = value => value.replace(/[\u200b\u00ad]/gu,'').trim().replace(/\s+/gu,' ');
    const claimed = new Set();
    for (const [i, item] of nodes.entries()) {
        const {el, expected, field, distinct} = item;
        if (!el.isConnected) return [i, '结果节点已替换'];
        if (distinct && claimed.has(el)) return [i, '重复引用同一控件'];
        if (distinct) claimed.add(el);
        const issue=geometry(el,'proof');
        if (issue) return [i,issue];
        const same = field==='value'
          ? (el.control||el).value===expected
          : normalized(el.innerText ?? el.textContent ?? '')===normalized(expected);
        if (!same) return [i,'截图前的联动结果已经改变'];
    }
    return null;
}"""
)


def visible_evidence(page, scene, support=()):
    """Check the capture, including late changes after individual assertions."""
    if scene.get("visual_only", False):
        for q in scene["checks"]:
            if "count" not in q and not page.locator(q["selector"]).evaluate(
                _GEOMETRY, "proof"
            ):
                return
        raise ValueError("纯界面场景至少应有一处实际可见的断言")
    alerts = {
        q["reason"]
        for q in scene["checks"]
        if q.get("trial") == "rejected" and q.get("reason")
    }
    selectors = []
    nodes = page.evaluate_handle("() => []")
    try:
        for q in scene["checks"]:
            selector = q["selector"]
            if not ({"text", "value"} & q.keys()):
                continue
            distinct = "feature" in q or selector.strip() in support
            if not distinct and selector not in alerts:
                continue
            field = "value" if "value" in q else "text"
            page.locator(selector).evaluate(
                "(el, a) => { a.nodes.push({el, ...a.item}); }",
                dict(
                    nodes=nodes,
                    item=dict(expected=q[field], field=field, distinct=distinct),
                ),
            )
            selectors.append(selector)
        if selectors:
            failure = nodes.evaluate(_SNAPSHOT)
            if failure:
                index, reason = failure
                raise ValueError(
                    f"{reason} {selectors[index]}，请在同一画面展示稳定结果再截图"
                )
    finally:
        nodes.dispose()


def act(
    page,
    scene,
    expect,
    memory=None,
    supplied=None,
    monitor=None,
    *,
    controls=None,
    support=None,
):
    if memory is None:
        memory = {}
    if controls:
        controls.begin()
    for step in scene["steps"]:
        op = step["action"]
        if op == "reload":
            page.reload()
            continue
        if op == "key":
            page.keyboard.press(step["value"])
            continue
        target = page.locator(step["selector"])
        if controls and op in ("fill", "select"):
            controls.inputs.add((controls.key(target), step["value"]))
        if op in ("click", "check", "uncheck", "hover"):
            getattr(target, op)()
        elif op == "download":
            if monitor and "save_as" in step:
                monitor.snapshot(page, step["save_as"])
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
                    slot = step["save_as"]
                    # During unpacking use the actual name recipients will see.
                    filename = (
                        step["sample"]["name"]
                        if supplied and slot in supplied
                        else item.suggested_filename
                    )
                    export_checks.remember(memory, slot, filename, raw)
            item.delete()
        elif op == "upload":
            payload = export_checks.upload(step, memory)
            slot = step.get("from_download")
            if supplied and slot in supplied:
                payload = dict(payload, buffer=supplied[slot])
            if monitor and slot:
                monitor.before_upload(page, scene, slot)
            target.set_input_files(payload)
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
        if controls and "feature" in query:
            controls.observe(target, query)
    page.evaluate(
        "async () => { await document.fonts.ready; await Promise.all(Array.from(document.images, e=>e.decode())); }"
    )
    need(
        page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),
        "页面整体横向溢出",
    )
    if controls:
        active = (
            support if support and any(q.get("trial") for q in scene["checks"]) else {}
        )
        for selector, role in active.items():
            controls.independent(selector, role)
        controls.correction(scene["checks"])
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
    if controls:
        visible_evidence(page, scene, active)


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


def windows(edition=3):
    if edition == 4:
        return [SIZES[0], SIZES[-1]]
    return SIZES


def replay(
    root,
    entry,
    scenes,
    case=None,
    *,
    supplied=None,
    transitions=(),
    edition=3,
    support=None,
):
    need(scenes, "无回放场景")
    for scene in scenes:
        _scene_checks(scene, edition=edition)
    examples = samples(scenes)
    candidates = None
    if edition == 4 and examples:
        from scope_review import sample_candidates

        candidates = sample_candidates(scenes, examples)
    if supplied is not None:
        need(
            set(supplied) == set(examples) and case is None,
            "解压样例数量不符或与采图混用",
        )
        for key, raw in supplied.items():
            sample_bytes(raw, examples[key])
    from playwright.sync_api import expect, sync_playwright

    file = checked(root, entry)
    need(file.suffix.lower() in {".html", ".htm"}, "自动回放只适用于本地静态页面")
    if case:
        for name in ("images", "screens", *(("samples",) if examples else ())):
            dest = case / name
            dest.mkdir(exist_ok=True)
            need(not link(dest), "截图目录不能是链接")
    results = []
    with tempfile.TemporaryDirectory(dir=case) as td, sync_playwright() as pw:
        tmp = Path(td)
        browser = pw.chromium.launch(channel="chrome", headless=True)
        try:
            for w, h, dpr in windows(edition):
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
                from recovery import Monitor

                monitor = Monitor(transitions, candidates)
                memory = {}
                page.goto(file.as_uri())
                controls = _FeatureControls(page) if edition == 4 else None
                for scene in scenes:
                    try:
                        act(
                            page,
                            scene,
                            expect,
                            memory,
                            supplied,
                            monitor,
                            controls=controls,
                            support=support,
                        )
                        monitor.observe(page, scene)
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
                monitor.finish()
                if case and w == 1440 and examples:
                    output = tmp / "samples"
                    output.mkdir()
                    for key, step in examples.items():
                        (output / step["sample"]["name"]).write_bytes(
                            sample_bytes(memory[key]["buffer"], step)
                        )
                ctx.close()
        finally:
            browser.close()
        evidence = {}
        for out in tmp.glob("*/*.png"):
            key = out.relative_to(tmp).as_posix()
            evidence[key] = digest(out)
            os.replace(out, case / key)
        captures = {}
        if case:
            for step in examples.values():
                name = step["sample"]["name"]
                out = tmp / "samples" / name
                captures[name] = digest(out)
                os.replace(out, case / "samples" / name)
    return dict(replay=results, proof=evidence, samples=captures)
