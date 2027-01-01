"""Opt in to a real offline Chrome session with SCB_TEST_CHROME=1."""

from pathlib import Path
import os
import sys
import tempfile
import unittest

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import replay


@unittest.skipUnless(os.getenv("SCB_TEST_CHROME") == "1", "需要 Playwright 与 Chrome")
class RealReplay(unittest.TestCase):
    def test_visual_only_capture_keeps_both_viewports_and_order(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            (root / "one.html").write_text(
                "<p>Import first</p><output>2</output>", encoding="utf8"
            )
            scenes = [
                dict(
                    file="empty.png",
                    flow="汇总",
                    visual_only=True,
                    features=[],
                    steps=[dict(action="wait", selector="p")],
                    checks=[dict(selector="p", text="Import first")],
                ),
                dict(
                    file="result.png",
                    flow="汇总",
                    features=["数量"],
                    steps=[dict(action="wait", selector="output")],
                    checks=[dict(selector="output", text="2", feature="数量")],
                ),
            ]
            case = root / "case"
            case.mkdir()
            result = replay.replay(root, "one.html", scenes, case, edition=4)
            self.assertEqual(
                [row["scene"] for row in result["replay"]],
                ["empty.png", "result.png"] * 2,
            )
            self.assertEqual(
                set(result["proof"]),
                {
                    "images/empty.png",
                    "images/result.png",
                    "screens/1024-empty.png",
                    "screens/1024-result.png",
                },
            )

    def test_v4_selector_aliases_do_not_multiply_a_single_observation(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            (root / "one.html").write_text(
                '<output id="a">2</output><output id="b">2</output>', encoding="utf8"
            )
            first = dict(selector="#a", text="2", feature="出发数")
            other = dict(selector="#b", text="2", feature="抵达数")
            alias = dict(selector="output[id=a]", text="2", feature="抵达数")

            def scene(file, *checks):
                return dict(
                    file=file,
                    features=[q["feature"] for q in checks],
                    steps=[dict(action="wait", selector="#a")],
                    checks=list(checks),
                )

            good = [scene("a.png", first, other), scene("b.png", first)]
            result = replay.replay(root, "one.html", good, edition=4)
            self.assertEqual(len(result["replay"]), 4)
            for scenes in (
                [scene("a.png", first, alias)],
                [scene("a.png", first), scene("b.png", alias)],
            ):
                with (
                    self.subTest(count=len(scenes)),
                    self.assertRaisesRegex(ValueError, "同一控件|重复"),
                ):
                    replay.replay(root, "one.html", scenes, edition=4)

    def test_v4_evidence_must_be_visible_in_the_actual_capture(self):
        from test_capabilities import valid_case, dom_page

        _, scenes = valid_case()
        empty = dict(
            file="empty.png",
            flow="空场景",
            visual_only=True,
            features=[],
            steps=[dict(action="wait", selector="#status")],
            checks=[dict(selector="#status", text="首次加载")],
        )
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            for css, trace, reason in (
                ("#metrics{opacity:0}", scenes[:1], "透明"),
                ("#metrics{transform:translateY(1500px)}", scenes[:1], "视口"),
                (
                    "#metrics{position:relative} #metrics::after{content:'';position:absolute;inset:0;background:white}",
                    scenes[:1],
                    "遮挡",
                ),
                ("#conflict{opacity:0}", scenes[:3], "透明"),
                ("#status{opacity:0}", [empty], "透明|可见"),
            ):
                (root / "one.html").write_text(
                    dom_page(scenes) + "<style>" + css + "</style>", encoding="utf8"
                )
                with self.subTest(css=css), self.assertRaisesRegex(ValueError, reason):
                    replay.replay(root, "one.html", trace, edition=4)

    def test_v4_recovery_must_clear_the_live_error_message(self):
        from test_capabilities import valid_case, dom_page

        _, scenes = valid_case()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            for tail, rejected in (
                ("field('conflict').textContent = '同一时段已有班车';", True),
                ("field('conflict').textContent = '已复核，同一时段已有班车';", True),
                (
                    "field('conflict').textContent = '同一时段已有班车'; field('conflict').hidden=true;",
                    False,
                ),
                ("field('conflict').textContent = '已复核';", False),
                ("field('conflict').remove();", False),
            ):
                (root / "one.html").write_text(
                    dom_page(scenes)
                    + "<script>field('recovered').addEventListener('click',()=>{"
                    + tail
                    + "});</script>",
                    encoding="utf8",
                )
                with self.subTest(tail=tail):
                    if rejected:
                        with self.assertRaisesRegex(ValueError, "纠正后|错误提示"):
                            replay.replay(root, "one.html", scenes[:4], edition=4)
                    else:
                        replay.replay(root, "one.html", scenes[:4], edition=4)

    def test_v4_equivalent_input_selector_cannot_hide_an_echo(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            (root / "one.html").write_text('<input id="a">', encoding="utf8")
            scene = dict(
                file="echo.png",
                features=["汇总"],
                steps=[dict(action="fill", selector="#a", value="21")],
                checks=[dict(selector="input#a", value="21", feature="汇总")],
            )
            with self.assertRaisesRegex(ValueError, "回显|输入"):
                replay.replay(root, "one.html", [scene], edition=4)

    def test_fresh_context_export_and_rejection(self):
        with tempfile.TemporaryDirectory(prefix="中文 临时 ") as td:
            root = Path(td).resolve()
            entry = "启动.html"
            (root / entry).write_text(
                """<!doctype html><meta charset="utf-8">
            <input type="number" value="1"><button>存档</button><output></output>
            <a download="ledger.csv" href="data:text/csv,42">下载</a>
            <script>
            document.querySelector('button').onclick=()=>{
              localStorage.value=Number(document.querySelector('input').value)*2;
              document.querySelector('output').textContent=localStorage.value;
            };
            document.querySelector('output').textContent=localStorage.value || '空';
            </script>""",
                encoding="utf8",
            )
            scenes = [
                dict(
                    file="one.png",
                    flow="初始",
                    features=["隔离"],
                    steps=[dict(action="reload")],
                    checks=[dict(selector="output", text="空")],
                ),
                dict(
                    file="two.png",
                    flow="计数",
                    features=["倍增"],
                    steps=[
                        dict(action="fill", selector="input", value="21"),
                        dict(action="click", selector="button"),
                    ],
                    checks=[dict(selector="output", text="42")],
                ),
                dict(
                    file="three.png",
                    flow="导出",
                    features=["导出"],
                    steps=[
                        dict(action="reload"),
                        dict(
                            action="download",
                            selector="a",
                            suffix=".csv",
                            contains="42",
                        ),
                    ],
                    checks=[dict(selector="output", text="42")],
                ),
            ]
            replay.check_plan(scenes, ["隔离", "倍增", "导出"])
            case = root / "case"
            case.mkdir()
            proof = replay.replay(root, entry, scenes, case)
            self.assertEqual(len(proof["proof"]), len(replay.SIZES) * 3)
            scenes[-1]["steps"][-1]["contains"] = "wrong"
            with self.assertRaisesRegex(ValueError, "下载文件缺失"):
                replay.replay(root, entry, scenes)

    def test_both_substrings_cannot_prove_recovery(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td).resolve()
            (path / "one.html").write_text("<p>before after</p>", encoding="utf8")
            sc = dict(
                file="one.png",
                features=["保留记录"],
                steps=[dict(action="reload")],
                checks=[dict(selector="p", contains="before")],
            )
            with self.assertRaisesRegex(ValueError, "恢复前已出现"):
                replay.replay(
                    path,
                    "one.html",
                    [sc],
                    transitions=[
                        dict(
                            before="one.png",
                            field="contains",
                            selector="p",
                            value="after",
                        )
                    ],
                )

    def test_unpacked_narrow_screen_dependency(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "app.html").write_text(
                """<!doctype html><meta charset="utf-8">
                <p>Ready</p><script>if (innerWidth<1300) {
                document.write('<script src="missing-narrow.js"><'+'/script>');}</script>""",
                encoding="utf8",
            )
            scene = dict(
                file="test.png",
                features=["layout"],
                steps=[dict(action="reload")],
                checks=[dict(selector="p", text="Ready")],
            )
            with self.assertRaisesRegex(ValueError, "1280×720"):
                replay.replay(root, "app.html", [scene])

    def test_v41_reads_the_same_frame_for_late_changes_and_supporting_controls(self):
        from playwright.sync_api import sync_playwright, expect

        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            try:
                page = browser.new_page(offline=True)
                page.set_content("""<!doctype html><meta charset="utf-8">
                  <div id="trip">B32 北侧</div><div id="gate">西侧</div>
                  <input id="actual" value="110 mA" readonly>""")
                scene = dict(
                    steps=[],
                    checks=[
                        dict(selector="#trip", text="B32   北侧"),
                        dict(
                            selector="#gate",
                            text="西侧",
                            feature="更新检票口",
                            trial="changed",
                        ),
                        dict(selector="#actual", value="110 mA", feature="实际读数"),
                    ],
                )
                support = {"#trip": "preserve"}
                controls = replay._FeatureControls(page)
                replay.act(page, scene, expect, controls=controls, support=support)
                # A previously correct neighbour changed after its assertion.
                page.locator("#trip").evaluate("el=>el.innerText='B32 南侧'")
                with self.assertRaisesRegex(ValueError, "截图前"):
                    replay.visible_evidence(page, scene, support)
                page.locator("#trip").evaluate(
                    "el=>{el.innerText='B32 北侧';el.style.opacity='0'}"
                )
                with self.assertRaisesRegex(ValueError, "透明"):
                    replay.visible_evidence(page, scene, support)
                with self.assertRaisesRegex(ValueError, "同一控件"):
                    controls.independent("div#gate", "preserve")
            finally:
                browser.close()

    def test_keyboard_label_and_layout_guards(self):
        from playwright.sync_api import expect, sync_playwright

        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            try:
                page = browser.new_page()
                page.set_content("""<!DOCTYPE html><meta charset="utf-8">
                    <style>
                    #save {position:fixed; top:60px; left:40px; width:150px; height:50px}
                    #mask {position:fixed; top:60px; left:40px; width:150px; height:50px;
                           background:white; z-index:1}
                    #cut {width:26px; white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
                    </style>
                    <label for="title">方案名称</label>
                    <input id="title">
                    <button id="save" onclick="document.querySelector('output').textContent='已保存'"><span>保存</span></button>
                    <output></output>
                    <div id="cut">此处文字很长</div>
                    <div style="height:12px; overflow:hidden"><div id="inside" style="height:24px">嵌套文本</div></div>
                    <div id="mask" hidden></div>""")

                def run(checks, *keys):
                    replay.act(
                        page,
                        dict(
                            steps=[dict(action="key", value=k) for k in keys],
                            checks=checks,
                        ),
                        expect,
                    )

                run(
                    [
                        dict(selector="#title", focused=True),
                        dict(selector="#title", accessible_name="方案名称"),
                    ],
                    "Tab",
                )
                run(
                    [
                        dict(selector="#save", focused=True),
                        dict(selector="#save", unobstructed=True),
                        dict(selector="#save", unclipped=True),
                    ],
                    "Tab",
                )
                run([dict(selector="output", text="已保存")], "Enter")
                run([dict(selector="#title", focused=True)], "Shift+Tab")
                page.evaluate("document.querySelector('#mask').hidden=false")
                for sel, key, message in [
                    ("#save", "unobstructed", "遮挡"),
                    ("#cut", "unclipped", "截断"),
                    ("#inside", "unclipped", "裁切"),
                ]:
                    with (
                        self.subTest(sel=sel),
                        self.assertRaisesRegex(ValueError, message),
                    ):
                        run([{"selector": sel, key: True}])
                page.evaluate("document.querySelector('label').remove()")
                with self.assertRaises(AssertionError):
                    run([dict(selector="#title", accessible_name="方案名称")])
            finally:
                browser.close()
