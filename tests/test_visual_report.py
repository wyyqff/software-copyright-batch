"""Pre-development and pre-release reviews may not invent images or grades."""

import os
from pathlib import Path
import tempfile
import unittest
from urllib.parse import unquote

from test_product_flow import ready_spec, call
import test_package_runtime
import batch


class Sheets(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.base = Path(td.name).resolve()
        self.plan, _, self.spec, self.scenes = ready_spec(self.base)
        self.spec["name"] = "核对样本"
        self.spec["visual"]["options"][1]["grid"] = "主区 / 提示<img>"
        self.spec["visual"]["options"][0]["tradeoff"] = (
            "</details><script>bad()</script>"
        )
        batch.save(self.plan / "spec.json", self.spec)
        self.args = ("visual", self.base, "--id", "alpha")

    def test_planning_starts_blind_then_shows_all_three(self):
        code, message = call(*self.args, "--layout")
        self.assertEqual(code, 0, message)
        path = next(self.base.glob("布局比选-*.html"))
        text = path.read_text(encoding="utf8")
        self.assertIn("提示&lt;img&gt;", text)
        self.assertNotIn("<script", text)
        self.assertNotIn("https://", text)
        self.assertNotIn(str(self.base), text)
        self.assertNotIn("提交", text)
        self.assertEqual(text.count('class="wire"'), 3)
        self.assertGreater(
            text.index(self.spec["visual"]["reason"]), text.index("<details")
        )
        self.assertFalse((self.base / "batch").exists())
        self.assertEqual(call(*self.args, "--layout")[0], 0)
        self.assertEqual(len(list(self.base.glob("布局比选-*.html"))), 1)
        path.write_text("custom", encoding="utf8")
        self.assertNotEqual(call(*self.args, "--layout")[0], 0)
        self.assertEqual(path.read_text(encoding="utf8"), "custom")

    def test_no_plan_diagram_if_missing_probe_is_requested(self):
        self.assertNotEqual(call(*self.args)[0], 0)
        self.assertFalse(list(self.base.glob("*.html")))

    def test_real_review_rejects_recoded_identical_pages_or_dialogs_in_either_window(
        self,
    ):
        from PIL import Image, PngImagePlugin
        import product_review
        from test_quality import mini_case
        from test_visual_plan import evidence

        case = mini_case(self.base, "alpha")
        (case / "images").mkdir()
        (case / "screens").mkdir()
        self.spec["visual"]["dialogs"].append("文件信息")
        batch.save(self.plan / "spec.json", self.spec)
        kit, _ = product_review.make(case, self.spec, self.scenes, [])
        visual = evidence(self.spec["visual"])[0]["visual"]
        visual["pages"] = {"校对": "01.png", "导出": "09.png"}
        visual["dialogs"]["冲突详情"]["file"] = "03.png"
        visual["dialogs"]["文件信息"] = dict(file="09.png", return_focus="回到导出选项")
        visual["states"] = kit["visual"]["states"] | {"empty": "01.png"}
        kit["visual"] = visual
        kit["advantage"] = dict(
            observed=1, scene="01.png", result="早班", record="验证第一项"
        )
        kit["probe"] = "isolated fixture"

        def check():
            product_review.check(self.plan, case, kit, self.scenes)

        def shot(width, name, mark, note=""):
            height = 900 if width == 1440 else 576
            folder = "images/" if width == 1440 else f"screens/{width}-"
            target = case / (folder + name)
            with Image.new("RGBA" if note else "RGB", (width, height), "white") as im:
                im.putpixel((mark, 0), (1, 2, 3))
                meta = PngImagePlugin.PngInfo()
                meta.add_text("test", note)
                im.save(target, pnginfo=meta)
            return target

        for w in (1440, 1024):
            for n in (1, 3, 9):
                shot(w, f"{n:02}.png", n)
        # A page and a dialog or state can cite the same image. A pixel difference counts.
        check()
        for w, mark, label in ((1440, 1, "页面"), (1024, 1, "页面"), (1024, 3, "弹窗")):
            with self.subTest(width=w, group=label):
                changed = shot(w, "09.png", mark, "metadata changed")
                ref = changed.with_name(
                    changed.name.replace("09.png", f"{mark:02}.png")
                )
                self.assertNotEqual(changed.read_bytes(), ref.read_bytes())
                with self.assertRaisesRegex(ValueError, f"{w}.*{label}.*相同"):
                    check()
                shot(w, "09.png", 9)
        check()
        with Image.new("RGB", (1440, 900)) as wrong_size:
            wrong_size.save(case / "screens/1024-09.png")
        with self.assertRaisesRegex(ValueError, "尺寸|窗口"):
            check()

    def test_native_only_uses_real_chapter_images(self):
        temp = test_package_runtime.RuntimeDelivery(
            "test_case_inspection_has_native_branch_not_an_html_fallback"
        )
        temp.setUp()
        self.addCleanup(temp.doCleanups)
        code, message = call("visual", temp.work, "--standalone", "--id", "p1")
        self.assertEqual(code, 0, message)
        text = next(temp.work.glob("界面核对-*.html")).read_text(encoding="utf8")
        self.assertIn("cases/p1/images/录入.png", unquote(text))
        self.assertNotIn("1024", text)
        self.assertIn("全部总览", text)
        self.assertNotIn("窄窗总览", text)
        self.assertNotIn("platform.json", text)
        self.assertNotIn(str(temp.base), text)
        self.assertNotIn("样本值", text)

    @unittest.skipUnless(os.getenv("SCB_TEST_CHROME") == "1", "需 Chrome")
    def test_compact_review_shows_one_window_at_a_time_without_new_files(self):
        from unittest.mock import patch
        from PIL import Image
        from playwright.sync_api import sync_playwright
        import visual_report

        case = self.base / "batch/cases/alpha"
        (case / "images").mkdir(parents=True)
        (case / "screens").mkdir()
        rows = self.scenes[:4]
        proof = {}
        for i, row in enumerate(rows):
            for prefix, size in (
                ("images/", (1440, 900)),
                ("screens/1024-", (1024, 576)),
            ):
                name = prefix + row["file"]
                with Image.new("RGB", size, (23, 54, 88 + i)) as im:
                    im.save(case / name)
                proof[name] = batch.digest(case / name)
        with (
            patch("flow.inputs", return_value=(self.spec, None, rows, {}, "stamp")),
            patch("flow.check_probe", return_value={"proof": proof}),
        ):
            gallery = visual_report.sheet(self.base, self.plan, case, False, False)
        self.assertEqual(len(list(case.rglob("*.png"))), 8)
        with sync_playwright() as api:
            browser = api.chromium.launch(channel="chrome", headless=True)
            try:
                page = browser.new_page(offline=True)
                page.goto(gallery.as_uri())
                self.assertEqual(page.locator("img:visible").count(), 8)
                self.assertEqual(page.get_by_role("radio").count(), 3)
                for label, width in (
                    ("标准总览", 1440),
                    ("窄窗总览", 1024),
                    ("逐场对照", None),
                ):
                    page.get_by_role("radio", name=label).check(timeout=2000)
                    figures = page.locator("img:visible")
                    self.assertEqual(figures.count(), 4 if width else 8)
                    if width:
                        actual = figures.evaluate_all("""async imgs => Promise.all(
                            imgs.map(async el => {await el.decode(); return el.naturalWidth}))""")
                        self.assertEqual(actual, [width] * 4)
                    for window in (1440, 768, 320):
                        page.set_viewport_size(dict(width=window, height=720))
                        self.assertTrue(
                            page.evaluate(
                                "document.documentElement.scrollWidth<=innerWidth"
                            )
                        )
                        if window == 1440 and width:
                            self.assertEqual(
                                figures.nth(0).bounding_box()["y"],
                                figures.nth(1).bounding_box()["y"],
                            )
                page.get_by_role("radio", name="逐场对照").press("ArrowRight")
                self.assertTrue(page.get_by_role("radio", name="标准总览").is_checked())
            finally:
                browser.close()

    @unittest.skipUnless(os.getenv("SCB_TEST_CHROME") == "1", "需 Chrome")
    def test_layout_opens_offline_and_does_not_reveal_scores(self):
        from playwright.sync_api import sync_playwright

        code, message = call(*self.args, "--layout")
        self.assertEqual(code, 0, message)
        with sync_playwright() as api:
            browser = api.chromium.launch(channel="chrome", headless=True)
            try:
                page = browser.new_page(offline=True)
                page.goto(next(self.base.glob("布局比选-*.html")).as_uri())
                reason = page.get_by_text(self.spec["visual"]["reason"], exact=False)
                self.assertEqual(reason.count(), 1)
                self.assertFalse(reason.is_visible())
                page.locator("summary").first.click()
                self.assertTrue(reason.is_visible())
                for width in (320, 768, 1150, 1440):
                    page.set_viewport_size(dict(width=width, height=800))
                    self.assertTrue(
                        page.evaluate(
                            "document.documentElement.scrollWidth<=innerWidth"
                        )
                    )
                self.assertEqual(page.locator(".wire").count(), 3)
            finally:
                browser.close()
