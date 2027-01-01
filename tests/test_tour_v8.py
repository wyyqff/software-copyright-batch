"""The local review uses only shipped examples. Real user input is never driven."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts")
)

import design_library as library
import tour
from test_product_flow import call


class ReviewDesk(unittest.TestCase):
    def test_reading_list_distinguishes_periodicals_and_guidelines(self):
        rows = library.entries()
        self.assertEqual(set(library.TOPICS), {row[0] for row in rows})
        self.assertEqual(set(library.ORIGINS), {row[1] for row in rows})
        self.assertGreaterEqual(sum(r[1] in library.ARTICLES for r in rows), 300)
        code, data = call("library", "按钮", "--limit", "4", "--json")
        self.assertEqual(code, 0, data)
        records = json.loads(data)
        self.assertIn("按钮与命令", records["topics"])
        self.assertEqual(len({r[1] for r in records["matches"]}), 4)
        self.assertEqual(library.find("xyz000-no-such-component"), [])

    @unittest.skipUnless(os.getenv("SCB_TEST_CHROME") == "1", "需 Chrome")
    def test_local_decision_reject_recover_and_catalog(self):
        from playwright.sync_api import sync_playwright

        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as api:
            home = tour.render(Path(tmp), False)
            with api.chromium.launch(channel="chrome", headless=True) as browser:
                page = browser.new_page(offline=True, reduced_motion="reduce")
                errors = []
                page.on("pageerror", lambda err: errors.append(str(err)))
                page.goto(home.as_uri())

                def show(pane):
                    page.evaluate("(id) => {location.hash=id}", pane)
                    page.locator("#" + pane + ".current").wait_for(timeout=1800)

                def press(item):
                    page.locator("#" + item).evaluate("(button) => button.click()")

                def fill(item, value):
                    page.locator("#" + item).evaluate(
                        "(el, v) => {el.value=v; el.dispatchEvent(new Event('input'))}",
                        value,
                    )

                self.assertTrue(page.locator("#atlas").is_visible())
                page.locator('.at-case:visible .at-change').evaluate("el => el.click()")
                self.assertIn("间隔 1 秒", page.locator(".at-case:visible").inner_text())
                show("pilot")
                diff = page.locator(".jp-case:visible strong")
                self.assertEqual(diff.inner_text(), "多 1 步")
                press("jp-read")
                self.assertEqual(diff.inner_text(), "省 3 步")
                press("jp-write")
                self.assertEqual(diff.inner_text(), "省 6 步")
                show("review")
                total = page.locator(".total:visible b")
                self.assertEqual(total.inner_text(), "+1,110 元")
                press("deduct")
                self.assertIn("进场运输", page.locator(".ledger:visible h2").inner_text())
                self.assertEqual(total.inner_text(), "+210 元")
                press("old")
                press("revised")
                self.assertEqual(total.inner_text(), "+210 元")
                show("controls")
                current = page.locator("#sum")
                fill("meters", "10")
                press("apply-width")
                self.assertEqual(current.inner_text(), "+1,110 元")
                self.assertEqual(
                    page.locator("#meters").get_attribute("aria-invalid"), "true"
                )
                fill("meters", "2")
                press("apply-width")
                self.assertEqual(current.inner_text(), "+210 元")
                press("undo-width")
                self.assertEqual(current.inner_text(), "+1,110 元")
                self.assertTrue(page.locator("#undo-width").is_disabled())
                show("sources")
                press("next")
                fill("subject", "按钮与命令")
                fill("publication", "优设")
                self.assertIn("第 1 /", page.locator("#matches").inner_text())
                links = page.locator("#papers a").evaluate_all(
                    "(rows) => rows.map(x => x.href)"
                )
                self.assertTrue(
                    links and all(x.startswith("https://www.uisdc.com/") for x in links)
                )
                page.set_viewport_size({"width": 390, "height": 820})
                for tab in ["sources", "domestic", "controls", "guide", "pilot", "atlas", "review"]:
                    show(tab)
                    self.assertTrue(
                        page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
                        tab,
                    )
                self.assertEqual(errors, [])
