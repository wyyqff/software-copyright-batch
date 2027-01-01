"""One offline layout, one export and a strict separation of the two Windows targets."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

import art
import visual_report
from test_art import IDENTITY
from test_art_actions import example


class Proofroom(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.folder = Path(sandbox.name).resolve()

    def test_windows_resources_follow_the_target_control_api(self):
        spec = {
            "name": "样式",
            "topic": "核对修订",
            "visual": {"identity": IDENTITY, "interaction": example()},
        }
        wpf, win = [art.render(spec, p)["Tokens.xaml"] for p in ("wpf", "windows")]
        for xml in (wpf, win):
            ElementTree.fromstring(xml)
            self.assertIn("ScbAction1", xml)
            self.assertIn("ScbCommandPrimary", xml)
        self.assertIn("<sys:Double", wpf)
        self.assertIn("<sys:String", wpf)
        self.assertIn("ScbRadius", wpf)
        self.assertNotIn('Property="CornerRadius"', wpf)
        self.assertIn('Property="CornerRadius"', win)
        self.assertNotIn("clr-namespace:System", win)

    def test_tuning_never_leaks_into_blind_or_static_review(self):
        with self.assertRaisesRegex(ValueError, "试排"):
            visual_report.preview(self.folder, "changes", True, tune=True)
        regular = visual_report.preview(self.folder, "changes", False).read_text("utf-8")
        self.assertNotIn("<script", regular)
        tuned = visual_report.preview(self.folder, "changes", False, tune=True).read_text("utf-8")
        self.assertIn('class="pr-panel"', tuned)
        self.assertIn("原始项目用色与排版", tuned)
        self.assertIn("sha256-", tuned)
        self.assertNotIn("data-sample=", tuned)
        patch = self.folder / "样式.json"
        for data in (
            {"identity": IDENTITY, "private": "不属于样式"},
            {"identity": dict(IDENTITY, primary=IDENTITY["on_primary"])},
            {"identity": dict(IDENTITY, line=5)},
        ):
            patch.write_text(json.dumps(data), "utf-8")
            with self.assertRaises(ValueError):
                art.resource(patch, "wpf")

    @unittest.skipUnless(os.getenv("SCB_TEST_CHROME") == "1", "需 Chrome")
    def test_tune_to_windows_without_ui_automation_of_the_desktop(self):
        from playwright.sync_api import sync_playwright

        sheet = visual_report.preview(self.folder, "changes", False, tune=True)
        with (
            sync_playwright() as api,
            api.chromium.launch(channel="chrome", headless=True) as browser,
        ):
            page = browser.new_page(offline=True, viewport={"width": 1440, "height": 920})
            page.goto(sheet.as_uri())

            def activate(selector):
                page.locator(selector).evaluate("e => e.click()")

            def change(selector, value):
                page.locator(selector).evaluate(
                    "(e,v)=>{e.value=v;e.dispatchEvent(new Event('input'))}", value
                )

            activate(".pr-panel>details>summary")
            self.assertTrue(
                page.evaluate(
                    "document.querySelector('.wire').getBoundingClientRect().right <= document.querySelector('.pr-editor').getBoundingClientRect().left"
                )
            )
            change("[data-ink=on_primary]", page.locator("[data-ink=primary]").input_value())
            self.assertTrue(page.locator("[data-save]").is_disabled())
            activate("[data-restore]")
            change("[data-value=size]", "19")
            self.assertEqual(
                page.locator(".wire:visible").first.evaluate(
                    "el => getComputedStyle(el).getPropertyValue('--scb-size')"
                ),
                "19px",
            )
            with page.expect_download(timeout=4000) as downloaded:
                activate("[data-save]")
            target = self.folder / "参数.json"
            downloaded.value.save_as(target)
        patch = json.loads(target.read_text("utf-8"))
        self.assertEqual(set(patch), {"identity"})
        self.assertEqual(set(patch["identity"]), set(IDENTITY))
        self.assertIn('x:Key="ScbSize">19</sys:Double>', art.resource(target, "wpf"))
        self.assertIn("--scb-size: 19px", art.resource(target, "web"))
