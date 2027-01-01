"""Inspect exact origin, runtime and images for a standalone non-browser handoff."""

from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import test_batch
from test_product_flow import call
import batch
import platform_review
import volumes as v


class RuntimeDelivery(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.base = Path(td.name).resolve()
        self.work = self.base / "batch"
        self.case, self.cfg = test_batch.PipelineTest.create(self)
        self.cfg["handoff"] = "仅测试交接文件，入口为非可执行的占位字节。"
        self.cfg["manual"]["chapters"][0]["image"] = "录入.png"
        (self.case / "images/01.png").rename(self.case / "images/录入.png")
        batch.save(self.case / "project.json", self.cfg)
        self.log = platform_review.template(self.case)
        self.log.update(
            environment="虚拟平台",
            kind="desktop",
            launch="模拟启动记录",
            runtime="虚构的依赖情况",
            results={
                "example": dict(image="录入.png", control="首列", observed="样本值")
            },
            restart=dict(before="值甲", after="值甲", method="模拟重启"),
            failure=dict(
                feature="example",
                invalid="负数",
                message="不能小于零",
                corrected="样本值",
            ),
        )
        batch.save(self.case / "platform.json", self.log)

    def test_case_inspection_has_native_branch_not_an_html_fallback(self):
        code, message = call("deliver", self.base, "--only", "p1", "--platform")
        self.assertEqual(code, 1)
        self.assertIn("native", message)
        self.assertFalse((self.base / "outputs").exists())
        self.assertFalse((self.base / "plans").exists())

    def test_standalone_route_finds_its_cases(self):
        code, message = call("deliver", self.work, "--standalone", "--only", "p1")
        self.assertEqual(code, 1)
        self.assertIn("native", message)
        self.assertFalse((self.work / "batch").exists())

    def test_legacy_spec_does_not_assume_a_ranked_plan(self):
        plan = self.base / "plans" / "p1"
        batch.save(
            plan / "spec.json",
            dict(name=self.cfg["name"], version=self.cfg["version"], features=["备课"]),
        )
        code, message = call("checklist", self.base, "--platform", "--id", "p1")
        self.assertEqual(code, 0, message)
        self.assertIn("备课", message)
        batch.save(plan / "edition.json", 4)
        self.assertEqual(call("checklist", self.base, "--platform", "--id", "p1")[0], 1)

    def test_read_back_named_image_when_archive_renumbered_it(self):
        row = dict(
            case=self.case,
            cfg=self.cfg,
            scenes=[],
            proof=dict(
                files={},
                proof={"images/录入.png": batch.digest(self.case / "images/录入.png")},
            ),
        )
        dest = self.base / "copy"
        archive = self.base / "input.zip"
        root = self.cfg["name"] + "_V1.0/"
        with zipfile.ZipFile(archive, "x") as z:
            z.writestr(root + v.FORM + "02_源程序_全部.docx", b"x")
            z.writestr(root + v.FORM + "03_操作手册.docx", b"x")
            z.writestr(root + v.REFERENCE, b"text")
            z.writestr(root + v.OWNER, b'{"empty":""}')
            z.write(self.case / "images/录入.png", root + v.SUPPORT + "images/01.png")
        row["receipt"] = dict(zip_sha256=batch.digest(archive), audit=dict(pages=[1]))
        v.unpack(archive, row, dest)
        self.assertEqual(
            (dest / v.SUPPORT / "images/录入.png").read_bytes(),
            (self.case / "images/录入.png").read_bytes(),
        )

    @unittest.skipUnless(os.getenv("SCB_TEST_PRINT") == "1", "需 Word 和 OfficeCLI")
    def test_printed_non_executable_fixture_without_chrome(self):
        with redirect_stdout(StringIO()):
            batch.one(self.case, self.work, "native", False)
        with patch("replay.replay", side_effect=AssertionError("不应启动 Chrome")):
            code, message = call("deliver", self.base, "--only", "p1", "--platform")
            self.assertEqual(code, 0, message)
            code, message = call(
                "verify-delivery", self.base, "--only", "p1", "--platform"
            )
            self.assertEqual(code, 0, message)
            with patch.object(batch, "writer", side_effect=AssertionError("只读")):
                code, status = call("next", self.base, "--require-ready")
                self.assertEqual(code, 0, status)
                self.assertIn("已核包", status)
        package = self.base / "outputs/独立交付/测试项目 p1_V1.0.zip"
        with zipfile.ZipFile(package) as z:
            names = z.namelist()
            self.assertTrue(any(p.endswith(v.APP + "启动.exe") for p in names))
            self.assertTrue(any(p.endswith("/images/录入.png") for p in names))
            self.assertFalse(
                any(p.endswith((".env", ".sqlite", "platform.json")) for p in names)
            )
        self.assertEqual(len(list((self.base / "outputs/独立交付").iterdir())), 1)
        (Path(self.cfg["root"]) / "src/program.foo").write_text(
            "changed", encoding="utf8"
        )
        self.assertEqual(
            call("verify-delivery", self.base, "--only", "p1", "--platform")[0], 1
        )
        code, status = call("next", self.base)
        self.assertEqual(code, 1, status)
        self.assertIn("platform.json", status)
