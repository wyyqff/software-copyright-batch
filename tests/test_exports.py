"""Regression fixtures for structured downloads, no user files or remote requests."""

import os
from pathlib import Path
import sys
import unittest

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import export_checks as ex
import replay


class ExportTest(unittest.TestCase):
    def reject(self, raw, rule, pattern):
        with self.assertRaisesRegex(ValueError, pattern):
            ex.validate(raw.encode(), rule)

    def test_csv(self):
        sample = '\ufeffID,备注\r\n1,"单价,元"\r\n2,"跨\n行"'
        rule = dict(
            format="csv",
            columns=["ID", "备注"],
            rows=2,
            cells=[dict(row=2, column="备注", value="跨\n行")],
        )
        ex.validate(sample.encode(), rule)
        self.reject(sample, dict(rule, rows=1), "行数")
        self.reject(sample, dict(rule, columns=["备注", "ID"]), "列名")
        self.reject(
            sample, dict(rule, cells=[dict(row=1, column="备注", value="元")]), "取值"
        )
        self.reject(
            sample, dict(rule, cells=[dict(row=3, column="ID", value="3")]), "指定行"
        )
        self.reject("a,a\n1,2", rule, "表头")
        self.reject("ID,备注\n1", rule, "列数")
        self.reject('ID,备注\n1,"oops', rule, "损坏")
        ex.validate(b"x\ty\n1\t2", dict(format="csv", delimiter="\t", rows=1))

    def test_json(self):
        raw = '{"r":[1,true,2.5]}'
        rule = dict(
            format="json", required=["r"], expect=[{"path": ["r", 1], "value": True}]
        )
        ex.validate(raw.encode(), rule)
        self.reject(raw, dict(rule, required=["v"]), "必需")
        self.reject(raw, dict(rule, expect=[{"path": ["r", 1], "value": 1}]), "类型")
        self.reject(raw, dict(rule, expect=[{"path": ["r", 5], "value": 3}]), "路径")
        self.reject('{"r":1,"r":2}', rule, "重名")
        self.reject("[]", dict(format="json", length=1), "记录数")
        self.reject("{", rule, "损坏")
        for value in ("NaN", "Infinity", "1e999"):
            self.reject(value, rule, "有限数")

    def test_svg(self):
        raw = '<svg xmlns="http://www.w3.org/2000/svg" width="1cm"><g><path/></g></svg>'
        rule = dict(format="svg", attributes={"width": "1cm"}, elements={"path": 1})
        ex.validate(raw.encode(), rule)
        self.reject("not XML", rule, "损坏")
        self.reject("<html/>", rule, "根元素")
        self.reject(raw, dict(rule, attributes={"width": "2cm"}), "属性")
        self.reject(raw, dict(rule, elements={"path": 2}), "数量")
        self.reject("<!DOCTYPE svg>" + raw, rule, "文档类型")

    def test_roundtrip_isolation(self):
        memory = {}
        ex.remember(memory, "first", "test.json", b"{}")
        self.assertEqual(ex.upload({"from_download": "first"}, memory)["buffer"], b"{}")
        with self.assertRaisesRegex(ValueError, "重复"):
            ex.remember(memory, "first", "new.json", b"[]")
        with self.assertRaisesRegex(ValueError, "本尺寸"):
            ex.upload({"from_download": "first"}, {})
        for step in (
            {"path": "private.txt"},
            {"name": "../x", "text": "abc"},
            {"from_download": "../x"},
        ):
            with self.assertRaises(ValueError):
                ex.upload(step, memory)
        with self.assertRaisesRegex(ValueError, "16 MiB"):
            ex.remember(memory, "big", "test.csv", b"x" * ex.LIMIT)

    @unittest.skipUnless(os.getenv("SCB_TEST_CHROME") == "1", "需要 Chrome")
    def test_real_roundtrip(self):
        from playwright.sync_api import sync_playwright, expect

        with sync_playwright() as pw:
            b = pw.chromium.launch(channel="chrome")
            try:
                page = b.new_page(offline=True)
                page.set_content("""<a href="data:text/plain,%5B42%5D" download="data.json">export</a>
                <input type=file onchange="this.files[0].text().then(x=>document.querySelector('output').textContent=x)">
                <input type=checkbox checked><input readonly id="name"><button disabled>save</button><output></output>""")
                page.set_default_timeout(2000)
                memory = {}

                def run(steps, result):
                    scene = dict(
                        file="1.png",
                        features=["demo"],
                        steps=steps,
                        checks=[
                            dict(selector="output", text=result),
                            dict(selector="#name", editable=False),
                            dict(selector="button", enabled=False),
                            dict(selector="[type=checkbox]", checked=True),
                            dict(
                                selector="a",
                                attribute=dict(name="download", value="data.json"),
                            ),
                        ],
                    )
                    replay._scene_checks(scene)
                    replay.act(page, scene, expect, memory)

                step = dict(
                    action="download",
                    selector="a",
                    suffix=".json",
                    verify=dict(format="json", length=1),
                    filename="data.json",
                    save_as="saved",
                )
                run(
                    [
                        step,
                        dict(
                            action="upload",
                            selector="[type=file]",
                            from_download="saved",
                        ),
                    ],
                    "[42]",
                )
                run(
                    [
                        dict(
                            action="upload",
                            selector="[type=file]",
                            name="bad.json",
                            text="{",
                        )
                    ],
                    "{",
                )
                with self.assertRaisesRegex(ValueError, "文件名"):
                    run([dict(step, filename="wrong.json")], "{")
            finally:
                b.close()
