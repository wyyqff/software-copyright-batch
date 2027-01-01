"""V4 native handoff, using inert bytes and synthetic figures, never an executable."""

from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import tempfile
import unittest
import zipfile
from PIL import Image

from test_product_flow import ready_spec, call
from test_visual_plan import evidence
import test_batch
import batch
import platform_review


class NativeArchive(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.base = Path(td.name).resolve()
        self.work = self.base / "batch"
        self.plan, _, spec, _ = ready_spec(self.base)
        self.file = self.plan / "spec.json"
        case, cfg = test_batch.PipelineTest.create(self, key="alpha")
        self.case = case
        cfg.update(name=spec["name"], handoff="内部模拟交接，不启动文件。")
        chapters = cfg["manual"]["chapters"]
        chapters.clear()
        for i, color in enumerate(("#363849", "#7295a1", "#ad4e29", "#4e6720")):
            fig = Image.new("RGB", (800, 450), "white")
            fig.paste(color, (48, 60, 370, 405))
            fig.save(case / "images" / f"{i}.png")
            chapters.append(
                dict(
                    title=f"内部记录{i}",
                    body=f"只核对合成状态{i}，不执行程序。",
                    image=f"{i}.png",
                    evidence="src/program.foo",
                )
            )
        batch.save(case / "project.json", cfg)
        data = platform_review.template(case, self.file)
        data.update(
            kind="desktop",
            environment="无真实平台，内部字节夹具",
            runtime="仅测试回执",
            launch="占位记录，没有启动应用",
            restart=dict(before="示例班组", after="示例班组", method="合成重开记录"),
            failure=dict(
                invalid="时段重复",
                message="该时段占用",
                feature="安排班次",
                corrected="早班",
            ),
            visual=evidence(spec["visual"])[0]["visual"],
            workspace={"demo": "试改", "reset": "演示值"},
            transition=dict(
                linked_feature="更新检票口",
                before=dict(main="午班", linked="北侧"),
                after=dict(main="晚班", linked="西侧"),
                error=dict(main="晚班", linked="西侧"),
                recovered=dict(main="早班", linked="东侧"),
            ),
        )
        data["advantage"].update(
            image="3.png",
            workspace="formal",
            observed=2,
            record="合成同题记录",
            actions=["选择班次", "保存调整"],
        )
        for group in spec["capabilities"]["outcomes"].values():
            for name, value in group.items():
                data["results"][name].update(
                    image="3.png", observed=value, control="字段" + name
                )
        data["reuse"]["supplement"] = "未支持的合成扩展名仅用于测试"
        for key in data["reuse"]["decisions"]:
            data["reuse"]["decisions"][key] = "只核对合成记录"
        batch.save(self.case / "platform.json", data)
        self.archive = (
            self.base
            / "outputs/独立交付"
            / (cfg["name"] + "_" + cfg["version"] + ".zip")
        )

    def invoke(self, operation, *extra, expected=0):
        code, output = call(operation, self.base, "--only", "alpha", *extra)
        self.assertEqual(code, expected, output)
        return output

    def test_native_records_do_not_claim_a_finished_archive(self):
        self.assertIn("build", self.invoke("next", "--require-ready", expected=1))
        self.assertFalse(self.archive.exists())

    @unittest.skipUnless(
        os.getenv("SCB_TEST_PRINT") == "1", "需 Word、OfficeCLI 和 PDF 依赖"
    )
    def test_packaged_copy_requires_its_own_observations(self):
        with redirect_stdout(StringIO()):
            batch.one(self.case, self.work, "native", False)
        result = self.invoke("deliver")
        self.assertIn("解压复测", result)
        self.assertTrue(self.archive.exists())
        self.assertIn(
            "platform-copy", self.invoke("next", "--require-ready", expected=1)
        )
        self.assertIn("解压复测", self.invoke("verify-delivery", expected=1))
        target = self.base / "交付"
        self.assertIn("解压复测", self.invoke("handoff", "--to", target, expected=1))
        self.assertFalse(target.exists())
        # flow.main is called in-process here. Only the command-line wrapper
        # converts a rejected catalog request into an exit code.
        history = self.base / "历史.json"
        with self.assertRaisesRegex(ValueError, "解压复测.*unpacked"):
            self.invoke("catalog", "--out", history)
        self.assertFalse(history.exists())
        with zipfile.ZipFile(self.archive) as z:
            self.assertFalse(
                any(
                    p.endswith(("platform.json", "unpacked.json")) for p in z.namelist()
                )
            )
            copy = self.base / "试验 解压"
            for name in z.namelist():
                if "/02_软件本体/" in name:
                    dest = copy / name.split("/02_软件本体/", 1)[-1]
                    dest.parent.mkdir(exist_ok=True, parents=True)
                    dest.write_bytes(z.read(name))
        template = platform_review.unpacked_template(
            self.case, self.file, copy, self.case / "delivery.json"
        )
        self.assertEqual(template["observed"], "")
        self.assertEqual(template["verdict"], "")
        template.update(
            launch="合成记录，没有执行占位程序",
            observed="早班",
            stop="测试模拟退出",
            verdict="pass",
        )
        batch.save(self.case / "unpacked.json", template)
        self.invoke("verify-delivery")
        self.invoke("catalog", "--out", history)
        self.assertEqual(
            batch.load(history), [batch.load(self.plan / "decision.json")["profile"]]
        )
        self.assertIn("已核包", self.invoke("next", "--require-ready"))
        template["zip_sha256"] = "f" * 64
        batch.save(self.case / "unpacked.json", template)
        self.assertIn("解压复测", self.invoke("verify-delivery", expected=1))
        self.assertIn("platform-copy", self.invoke("next", expected=1))
