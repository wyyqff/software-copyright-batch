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
