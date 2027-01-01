"""Local browser fixtures for the advisory design review. No real project files."""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import ui_review

# Each key is an individually reported risk. Keys are never injected into selectors.
CASES = {
    "U01": '<div style="color:#aaa;background:white">低反差</div>',
    "U02": '<button style="padding:0;width:12px;height:12px"></button><button style="padding:0;width:12px;height:12px"></button>',
    "U03": '<div style="width:450px">横移</div>',
    "U04": '<div style="font:16px/1 sans-serif;overflow:hidden;height:26px">大字</div>',
    "U05": '<div style="font:16px/1 sans-serif;overflow:hidden;height:20px">间距</div>',
    "U06": '<style>@keyframes scroll{to{transform:translateY(10px)}}</style><div style="animation:scroll 8s infinite">动态</div>',
    "U07": '<meta name="viewport" content="width=device-width,user-scalable=no">',
    "U08": '<p style="width:200px;line-height:1.05">'
    + "一二三四五六七八九十" * 8
    + "</p>",
    "U09": "<h1>一级</h1><h3>三级</h3>",
    "U10": '<img width="20" height="20" src="data:image/svg+xml,%3Csvg%20xmlns=%22http://www.w3.org/2000/svg%22/%3E">',
    "U11": '<label for="missing">字段</label>',
    "U12": '<a href="#gone">失效</a>',
    "U13": '<input placeholder="提示">',
    "U14": '<input aria-invalid="true">',
    "U15": '<label><input type="radio" name="reply">是</label><label><input type="radio" name="reply">否</label>',
    "U16": "<table><tr><td>1</td></tr><tr><td>2</td></tr></table>",
    "U17": '<div aria-hidden="true"><button>隐藏</button></div>',
    "U18": '<div role="button">模拟按钮</div>',
    "U19": '<div role="tablist"><button role="tab">未选中</button></div>',
    "U20": "<dialog open>没有退出按钮</dialog>",
    "U21": '<button style="overflow:hidden;width:48px;white-space:nowrap">重新计算全部已选明细</button>',
    "U22": '<div role="dialog" aria-modal="true"><button>回到原位</button></div>',
    "U23": '<button style="position:fixed;left:4px;top:-16px;height:32px">重新检查</button>'
    "<script>document.currentScript.previousElementSibling.focus()</script>"
    '<div style="position:fixed;inset:0 auto auto 0;width:210px;height:80px;background:white;z-index:100"></div>',
    "U24": '<button><svg width="24" height="24" aria-hidden="true"></svg></button>',
    "U25": '<input role="combobox" aria-activedescendant="missing-option">'
    '<input role="combobox" aria-activedescendant="old-option">'
    '<div inert><div id="old-option" role="option">旧项</div></div>',
    "U26": '<div role="dialog" aria-modal="true" style="position:fixed;right:8px;top:18px;z-index:120">'
    '<button style="width:80px;height:36px">提交</button>'
    '<div style="position:absolute;inset:0;opacity:0"></div></div>',
}
SAFE = """<meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{background:white;color:black} button{min-height:30px;min-width:60px}</style>
<h1>主标题</h1><h2>说明</h2><p>正文</p>
<fieldset><legend>是否确认</legend><label><input type="radio" name="a">是</label>　
<label><input type="radio" name="a">否</label></fieldset>
<p><label for="n">数量</label><input id="n" placeholder="10" aria-invalid="true" aria-describedby="message">
<span id="message">请输入正数</span></p>
<a href="#n">数量</a>
<table><tr><th>数量</th></tr><tr><td>3</td></tr></table>
<section role="tablist"><button role="tab" aria-selected="true">单页</button></section>
<div inert aria-hidden="true"><button>不可操作</button></div>
<div role="button" tabindex="0">操作</div>
<div hidden><div role="button">隐藏</div></div>
<div style="color:#888;background:linear-gradient(white,black)">背景待人工复核</div>
<span style="font-size:24px;color:#888;background:white">大字</span>
<button aria-label="打印预览"><svg width="16" height="16" aria-hidden="true"></svg></button>
<button><img alt="查看详情" width="24" height="24" src="data:image/svg+xml,%3Csvg%20xmlns=%22http://www.w3.org/2000/svg%22/%3E"></button>
<div role="listbox" aria-activedescendant="current"><div id="current" role="option">当前记录</div></div>
<dialog open><button>退出</button></dialog>"""


class Interface(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(set(CASES), set(ui_review.RULES))
        self.assertEqual(len(CASES), 26)

    def test_entry_must_be_trusted_and_local(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = ["--root", tmp, "--entry", "../private.html", "--json"]
            with (
                contextlib.redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit),
            ):
                ui_review.main(args)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(ui_review.main(args + ["--trusted"]), 1)
            self.assertFalse(json.loads(output.getvalue())["complete"])
            self.assertNotIn("private.html", output.getvalue())


@unittest.skipUnless(os.getenv("SCB_TEST_CHROME") == "1", "需要 Playwright 与 Chrome")
class Browser(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="界面 核对 ")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.entry = self.root / "入口.html"

    def run_ui(self, html, scenes=None):
        self.entry.write_text(
            '<!doctype html><meta charset="utf-8">' + html, encoding="utf8"
        )
        args = [
            "--root",
            str(self.root),
            "--entry",
            self.entry.name,
            "--trusted",
            "--json",
        ]
        if scenes:
            data = self.root / "scenes.json"
            data.write_text(json.dumps(scenes), encoding="utf8")
            args.extend(["--scenes", str(data)])
        original = {p.name: p.read_bytes() for p in self.root.iterdir()}
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = ui_review.main(args)
        self.assertEqual(
            original, {p.name: p.read_bytes() for p in self.root.iterdir()}
        )
        result = json.loads(output.getvalue())
        self.assertEqual(status, int(not result["complete"]))
        return result

    def test_all_rules_in_one_visit(self):
        result = self.run_ui("".join(CASES.values()))
        self.assertTrue(result["complete"], result["errors"])
        detected = {r["id"] for r in result["findings"]}
        self.assertGreaterEqual(sum(r["id"] == "U25" for r in result["findings"]), 2)
        self.assertTrue(
            any("固定层" in r["metric"] for r in result["findings"] if r["id"] == "U23")
        )
        for key in CASES:
            with self.subTest(rule=key):
                self.assertIn(key, detected)
        for item in result["findings"]:
            self.assertTrue(item["states"] and item["fix"] and item["location"])

    def test_healthy_and_exempt(self):
        result = self.run_ui(SAFE)
        self.assertTrue(result["complete"], result["errors"])
        self.assertFalse(result["findings"], result["findings"])

    def test_narrow_transparent_cover_is_localised_without_private_values(self):
        result = self.run_ui("""
            <style>
              button,.veil {position:fixed;top:20px;left:10px;width:100px;height:40px}
              .veil {top:70px;opacity:0}
              @media(max-width:340px){.veil{top:20px}}
            </style>
            <button id="customer-name">客户信息</button>
            <div class="veil">正在处理</div>
            <button style="left:140px"><span>保存</span></button>
            <div class="veil" style="left:140px;pointer-events:none"></div>
            <button style="top:150px" id="ok">继续</button>
            <label for="ok" style="position:fixed;top:150px;left:10px;width:100px;height:40px">继续</label>
        """)
        self.assertTrue(result["complete"], result["errors"])
        (item,) = [r for r in result["findings"] if r["id"] == "U26"]
        self.assertEqual(item["states"], ["窄屏"])
        self.assertIn("(60, 40)", item["metric"])
        self.assertIn("固定层 html", item["metric"])
        self.assertNotIn(item["location"], item["metric"])
        for secret in ("customer-name", "客户信息", "正在处理", "veil"):
            self.assertNotIn(secret, str(result))

    def test_states_and_privacy(self):
        result = self.run_ui(
            """<button onclick="document.querySelector('dialog').showModal()">弹出</button>
            <dialog id="private-id">secret-body</dialog>""",
            [
                {
                    "file": "private.png",
                    "features": ["open"],
                    "steps": [{"action": "click", "selector": "button"}],
                    "checks": [{"selector": "dialog", "text": "secret-body"}],
                }
            ],
        )
        self.assertTrue(result["complete"], result["errors"])
        self.assertEqual(
            [f["states"] for f in result["findings"] if f["id"] == "U20"], [["场景 1"]]
        )
        self.assertNotIn("secret-body", str(result))
        self.assertNotIn("private", str(result))

    def test_export_return_across_scenes(self):
        result = self.run_ui(
            """<a href="data:text/csv,139" download="sample.csv">导出</a>
         <input type="file" onchange="this.files[0].text().then(t=>document.querySelector('output').textContent=t)">
         <output>空</output>""",
            [
                {
                    "features": ["导出"],
                    "steps": [
                        {
                            "action": "download",
                            "selector": "a",
                            "suffix": ".csv",
                            "save_as": "sample",
                        }
                    ],
                    "checks": [{"selector": "output", "text": "空"}],
                },
                {
                    "features": ["复核"],
                    "steps": [
                        {
                            "action": "upload",
                            "selector": "input",
                            "from_download": "sample",
                        }
                    ],
                    "checks": [{"selector": "output", "text": "139"}],
                },
            ],
        )
        self.assertTrue(result["complete"], result["errors"])
        self.assertIn("场景 2", result["inspected"])

    def test_individual_rules_and_restore(self):
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            try:
                page = browser.new_page(
                    offline=True,
                    viewport={"width": 1440, "height": 900},
                    reduced_motion="reduce",
                )
                for key, markup in CASES.items():
                    with self.subTest(rule=key):
                        mode = {"U03": "narrow", "U04": "stress", "U05": "stress"}.get(
                            key, "main"
                        )
                        page.set_viewport_size(
                            {"width": 320 if mode == "narrow" else 1440, "height": 900}
                        )
                        page.set_content("<!doctype html>" + markup)
                        before = page.content()
                        rows = page.evaluate(ui_review.SCAN, mode)
                        self.assertIn(key, {row["id"] for row in rows})
                        for row in rows:
                            self.assertEqual(page.locator(row["location"]).count(), 1)
                        self.assertEqual(before, page.content())
            finally:
                browser.close()

    def test_no_network(self):
        result = self.run_ui('<img alt="" src="https://example.invalid/secret-path">')
        self.assertFalse(result["complete"])
        self.assertIn("已阻止项目外请求", result["errors"])
        self.assertNotIn("secret-path", str(result))


if __name__ == "__main__":
    unittest.main()
