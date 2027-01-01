"""Optional real toolchain round trip with disposable DOM controls only."""

import os
from pathlib import Path
import tempfile
import unittest
import zipfile

from test_capabilities import valid_case, dom_page
from test_discovery import case_brief
from test_product_flow import call
from test_visual_plan import plan
import batch


@unittest.skipUnless(os.environ.get("SCB_TEST_CHROME") == "1", "需 Chrome")
class LiveProduct(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="核对 夹具 ")
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()
        self.fixture = self.work / "模拟控件"
        self.fixture.mkdir()
        self.plan, self.brief = case_brief(self.work)
        self.case = self.work / "batch/cases/alpha"

    def invoke(self, operation, *rest, batch_op=False):
        code, output = call(
            operation,
            self.work,
            *(["--only"] if batch_op else ["--id"]),
            "alpha",
            *rest,
        )
        self.assertEqual(code, 0, output)
        return output

    def test_real_browser_to_disposable_archive(self):
        spec, scenes = valid_case()
        first = spec["benchmarks"][0]
        spec["capabilities"]["outcomes"][first["flow"]].update(
            {"安排班次": "晚班", "更新检票口": "西侧"}
        )
        doc = self.brief
        doc["topics"][1].update(name="班次模拟", reason="模拟检票口联动，观察同题验收")
        trial = doc["trials"].pop("编校")
        trial.update(
            sample=first["initial"],
            task=first["action"],
            object="班次",
            rule="门位关联",
            output="安排结果",
            peer="虚构同行",
            evidence="虚构交互对照",
        )
        doc["trials"]["班次模拟"] = trial
        batch.save(self.plan / "brief.json", doc)
        self.invoke("rank")
        tasks = batch.load(self.plan / "spec.json")
        visual = plan()
        visual.update(pages={"面板": "观察模拟状态"}, dialogs=[])
        tasks.update(
            benchmarks=spec["benchmarks"],
            capabilities=spec["capabilities"],
            name="批处理验收夹具",
            version="V1.0",
            users="测试人员",
            data="合成状态",
            design="观察状态",
            layout="合成页面",
            architecture="临时离线 HTML",
            difference="仅作测试",
            license_review="自行编写的测试控件",
            visual=visual,
        )
        batch.save(self.plan / "spec.json", tasks)
        self.invoke("design")
        entry = "控件.html"
        (self.fixture / entry).write_text(dom_page(scenes), encoding="utf8")
        self.invoke("prepare", "--root", self.fixture)
        config = batch.load(self.case / "project.json")
        config.update(
            entry=entry,
            runtime=[],
            source=[entry],
            selection=[entry],
            handoff="合成数据，仅检验交接命令，不应对外使用。",
        )
        config["checks"].update(
            tested_build_sha256=batch.digest(self.fixture / entry),
            rule_review="未做登记判断",
            smoke_test="测试夹具回放",
            development_record="只验证脚本分支，不是实际项目",
        )
        config["fields"].update(
            软件分类="测试",
            编程语言="HTML",
            开发目的="验证命令",
            软件的主要功能="虚构的回归测试输入" * 64,
            软件的技术特点="本地临时控件",
        )
        config["fields"]["面向领域 / 行业"] = "测试"
        config["manual"].update(
            intro="本手册仅用于工具测试。",
            features="演示临时输入。",
            requirements="本机浏览器。",
            faq="出现错误请核对临时样本。",
            glossary="样本仅用于测试。",
            chapters=[
                dict(
                    title=f"观察控件{i}",
                    image=s["file"],
                    evidence=entry,
                    body=f"读取第{i}条虚构观测项，核对{s['flow']}的可见状态。",
                )
                for i, s in enumerate(scenes, 1)
            ],
        )
        batch.save(self.case / "project.json", config)
        batch.save(self.case / "scenes.json", scenes)
        self.invoke("probe")
        proof = batch.load(self.case / "probe.json")
        self.assertEqual(len(proof["proof"]), 18)
        self.assertIn("diagnose", self.invoke("next", batch_op=True))
        self.invoke("visual")
        gallery = next(self.work.glob("界面核对-*.html"))
        self.assertNotIn("晚班", gallery.read_text(encoding="utf8"))
        code, message = call("checklist", self.work, "--id", "alpha", "--init")
        self.assertNotEqual(code, 0, message)
        self.assertIn("diagnose", message)
        self.assertFalse((self.case / "review.json").exists())
        self.invoke("diagnose", "--trusted")
        self.assertIn("checklist", self.invoke("next", batch_op=True))
        self.invoke("checklist", "--init")
        record = batch.load(self.case / "review.json")
        self.assertEqual(record["vision"], [])
        for k in (
            "first_pass",
            "second_pass",
            "regression",
            "manual_review",
            "privacy",
            "policy_limit",
        ):
            record[k] = "合成评测项，不作实际项目判断"
        for row in record["resolutions"]:
            row["resolution"] = "合成夹具用于验证处置记录的回读"
            if "reuse" in row:
                row["reuse"] = "not_used"
        record["vision"] = [24, 19, 14, 14, 9, 5, 9]
        record["visual"].update(
            pages={"面板": "02.png"},
            compact="虚构窄屏观察",
            keyboard="模拟焦点轨迹",
            critique=dict(
                mode="self",
                reason="仅验证读写",
                observation="测试占位结果",
                action="保持虚构输入",
                recheck="验证回读路径",
            ),
        )
        record["visual"]["states"]["empty"] = "01.png"
        record["advantage"].update(
            scene="02.png", observed=2, result="晚班", record="两次触发控件"
        )
        for key in record["reuse"]["decisions"]:
            record["reuse"]["decisions"][key] = "重复仅来自本轮虚构测试所需的控件"
        if record["reuse"]["supplement"] is None:
            self.fail("未完整读取合成重复测试")
        batch.save(self.case / "review.json", record)
        mode = "native" if os.environ.get("SCB_TEST_PRINT") == "1" else "draft"
        self.invoke("run", "--mode", mode, batch_op=True)
        self.invoke(
            "status", "--mode", mode, "--require-ready", "--report", batch_op=True
        )
        from playwright.sync_api import sync_playwright

        with sync_playwright() as api:
            browser = api.chromium.launch(channel="chrome", headless=True)
            try:
                page = browser.new_page(offline=True)
                page.goto(gallery.as_uri())
                self.assertEqual(page.locator(".pair").count(), 9)
                self.assertEqual(page.locator("img").count(), 18)
                page.locator("img").evaluate_all(
                    "(imgs)=>Promise.all(imgs.map(i=>{i.loading='eager';return i.decode()}))"
                )
                self.assertTrue(
                    page.locator("img").evaluate_all(
                        "(imgs)=>imgs.every((img,i)=>img.naturalWidth===(i%2===0?1440:1024))"
                    )
                )
                page.goto((self.work / ("验收工作台-" + mode + ".html")).as_uri())
                page.get_by_text("逐项验收依据", exact=False).click()
                self.assertEqual(page.locator(".trace li").count(), 40)
                self.assertTrue(page.locator(".trace li").first.is_visible())
                self.assertTrue(
                    page.locator("img").evaluate_all(
                        "(imgs)=>imgs.length===9 && imgs.every(i=>i.naturalWidth)"
                    )
                )
                for width in (320, 1024, 1440):
                    page.set_viewport_size(dict(width=width, height=900))
                    self.assertTrue(
                        page.evaluate(
                            "document.documentElement.scrollWidth<=innerWidth"
                        )
                    )
            finally:
                browser.close()
        if mode == "native":
            self.assertIn("deliver", self.invoke("next", batch_op=True))
            self.invoke("deliver", batch_op=True)
            self.invoke("verify-delivery", batch_op=True)
            with unittest.mock.patch.object(
                batch, "writer", side_effect=AssertionError("只读")
            ):
                self.assertIn(
                    "已核包", self.invoke("next", "--require-ready", batch_op=True)
                )
            history = self.work / "本轮特征.json"
            self.invoke("catalog", "--out", history, batch_op=True)
            self.assertEqual(
                batch.load(history),
                [{"object": "班次", "rule": "门位关联", "output": "安排结果"}],
            )
            archive = self.work / "outputs/独立交付/批处理验收夹具_V1.0.zip"
            with zipfile.ZipFile(archive) as z:
                names = z.namelist()
                self.assertEqual(sum(n.endswith(".pdf") for n in names), 2)
                self.assertEqual(sum(n.endswith(".png") for n in names), 9)
                self.assertEqual(sum(n.endswith(".docx") for n in names), 2)
        # No stale UI evidence may be silently reused.
        (self.case / "images/02.png").write_bytes(b"not the capture")
        code, message = call(
            "status", self.work, "--only", "alpha", "--mode", mode, "--require-ready"
        )
        self.assertNotEqual(code, 0, message)
        self.assertIn("验收图", message)
        code, message = call("next", self.work, "--only", "alpha")
        self.assertNotEqual(code, 0)
        self.assertIn("probe", message)
        self.assertNotEqual(call("visual", self.work, "--id", "alpha")[0], 0)
        self.assertEqual(len(list(self.work.glob("界面核对-*.html"))), 1)
