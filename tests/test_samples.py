"""Only deliberate, synthetic, structurally verified round trips may accompany the app."""

from pathlib import Path
import copy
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
import batch
import scope_review


def steps():
    return [
        dict(
            action="download",
            selector="a",
            suffix=".json",
            save_as="demo",
            sample={"name": "演练.json", "instruction": "选择载入，核实收到 31 件。"},
            verify={"format": "json", "expect": [{"path": ["count"], "value": 31}]},
        ),
        dict(action="fill", selector="#count", value="88"),
        dict(action="upload", selector="#in", from_download="demo"),
    ]


class Examples(unittest.TestCase):
    def test_release_sample_requires_real_upload(self):
        data = steps()
        self.assertEqual(set(replay.samples([dict(steps=data)])), {"demo"})
        for bad in (data[:-1], data[::-1], data + data):
            with self.assertRaises(ValueError):
                replay.samples([dict(steps=bad)])

    def test_no_arbitrary_file_or_user_data(self):
        extra = steps()[0]
        for tweak in (
            dict(sample={"name": "../x.json", "instruction": "载入"}),
            dict(verify={"format": "json", "required": ["count"]}),
            dict(sample={"name": "a.csv", "instruction": "导入"}),
            dict(save_as="wrong"),
            dict(sample={}),
            dict(sample={"name": "x.json", "instruction": ""}),
        ):
            with self.subTest(change=tweak), self.assertRaises(ValueError):
                replay.samples([dict(steps=[{**extra, **tweak}, *steps()[1:]])])
        for text in (
            b'{"count":31, "path":"C:/Users/someone/dev"}',
            b'{"count":31, "password":"oops"}',
            b'{"count":31, "inner":{"phone":"13900000000"}}',
            b'{"count":32}',
        ):
            with self.subTest(case=text), self.assertRaises(ValueError):
                replay.sample_bytes(text, extra)

    def test_identity_checks_exact_visible_version(self):
        cfg = {"name": "盘点与出入库软件", "version": "V2.0"}
        for head in (
            "<title>盘点与出入库软件 V2.0</title>",
            "<title>盘点与出入库软件　V2.0</title>",
        ):
            scope_review.entry_title(head, cfg)
        for bad in (
            "<title>盘点与出入库软件 V1.0</title>",
            "<title>盘点与出入库软件 V2.01</title>",
            "<title>盘点软件 V2.0</title>",
            "<!-- <title>盘点与出入库软件 V2.0</title> -->",
        ):
            with self.assertRaisesRegex(ValueError, "标题"):
                scope_review.entry_title(bad, cfg)

    def test_package_fallback_not_release_evidence(self):
        pkg = {"name": "", "path": "", "version": "V1.0"}
        notice = scope_review.check_package(pkg, "V2.0")
        self.assertIn("默认", notice)
        self.assertEqual(
            scope_review.check_package(
                dict(pkg, path="package.json", name="inventory", version="2.0"), "V2.0"
            ),
            "",
        )
        with self.assertRaisesRegex(ValueError, "版本"):
            scope_review.check_package(dict(pkg, path="package.json"), "V2.0")

    @unittest.skipUnless(os.getenv("SCB_TEST_CHROME") == "1", "需要 Chrome")
    def test_bundle_uses_the_distributed_file(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as td:
            base = Path(td).resolve()
            app = base / "app"
            case = base / "case"
            app.mkdir()
            case.mkdir()
            (app / "启动.html").write_text(
                """<!doctype html><meta charset=utf-8>
              <a download="item.json" href="data:application/json,%7B%22count%22%3A31%7D">导出</a>
              <input id="count" value="31"><input type="file" id="in" onchange="this.files[0].text().then(t=>document.getElementById('count').value=JSON.parse(t).count)">
              <output id="loaded"></output><script>
              document.getElementById('in').addEventListener('change', event=>{
                document.getElementById('loaded').textContent=event.target.files[0].name;
              });</script>
              """,
                encoding="utf8",
            )
            scene = dict(
                file="1.png",
                flow="往返",
                steps=steps(),
                features=["导回"],
                checks=[{"selector": "#count", "value": "31"}],
            )
            with patch.object(replay, "SIZES", [(1440, 900, 1)]):
                report = replay.replay(app, "启动.html", [scene], case)
                sample = case / "samples" / "演练.json"
                self.assertEqual(report["samples"], {"演练.json": batch.digest(sample)})
                supplied = {"demo": sample.read_bytes()}
                scene["checks"].append(dict(selector="#loaded", text="演练.json"))
                replay.replay(app, "启动.html", [scene], supplied=supplied)
                with self.assertRaises(ValueError):
                    replay.replay(
                        app, "启动.html", [scene], supplied={"demo": b'{"count":91}'}
                    )
                bad = copy.deepcopy(scene)
                bad["steps"][0]["sample"]["name"] = "CON.json"
                with self.assertRaises(ValueError):
                    replay.replay(app, "启动.html", [bad], case)
