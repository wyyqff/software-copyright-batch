"""A few representative comparisons. No software build, customer data or application runs."""

import base64
import copy
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unittest

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)

import art
import screenshot_compare
import studio_ui
import visual_plan
import visual_report


def read_sample(name):
    return json.loads(studio_ui.asset(name + ".json"))


class ReviewStudio(unittest.TestCase):
    def test_blind_comparison_ignores_author_preference_and_style(self):
        plan = read_sample("changes")
        first, _ = visual_report.layout_page(plan, modern=True, blind=True)
        edited = copy.deepcopy(plan)
        edited.pop("identity")
        edited["specimen"]["locator"] = ""
        edited.update(choice=None, reason="")
        edited["options"][0]["tradeoff"] = "不要显示这句"
        other, hidden = visual_report.layout_page(edited, modern=True, blind=False)
        self.assertTrue(hidden)
        self.assertEqual(first, other)
        self.assertNotIn("<details", first)
        self.assertNotIn("<script", first)
        self.assertNotIn(plan["identity"]["primary"], first)
        self.assertIn("<del>6</del>", first)
        self.assertIn('class="meter"', first)

    def test_path_links_coordinates_without_inventing_edges(self):
        plan = read_sample("changes")
        spec = plan["specimen"]
        spec["panels"]["主区"] = [
            ["点号", "横", "纵", "分组"],
            ["E-04", "0", "0", "甲"],
            ["L-12", "4", "4", "甲"],
            ["V-17", "4", "4", "乙"],
            ["P-08", "0", "8", "甲"],
        ]
        spec["views"]["主区"] = {"kind": "path"}
        spec["change"] = {
            "labels": ["原始", "移点"],
            "cells": [["主区", "L-12", "横", "20"]],
        }
        page, _ = visual_report.layout_page(plan, modern=True, blind=True)
        paths = re.findall(r'<path d="([^"]+)" vector-effect=', page)
        first, second = paths[:2]
        # The first stroke is diagonal. Its two x/y changes must have equal length.
        self.assertEqual(re.findall("[ML]", first), ["M", "L", "M", "M"])
        x, y, a, b, *_ = map(float, re.findall(r"[\d.]+", first))
        self.assertAlmostEqual(a - x, y - b)
        self.assertEqual(first.split("L")[0], second.split("L")[0])
        self.assertIn('class="path-point begins" style=', page)
        self.assertIn('class="path-key hit" for="track-1"', page)
        self.assertIn('class="data raw-data"', page)
        spec["change"]["cells"][0][-1] = "NaN"
        with self.assertRaisesRegex(ValueError, "坐标"):
            visual_plan.validate_layout(plan, modern=True)

    def test_change_preserves_keys_shared_scale_and_the_original_specimen(self):
        plan = read_sample("changes")
        original = copy.deepcopy(plan)
        page, _ = visual_report.layout_page(plan, modern=True, blind=True)
        self.assertEqual(plan, original)
        self.assertIn("扣除 2 米门洞", page)
        self.assertIn("+450", page)
        self.assertEqual(len(set(re.findall(r"--zero:([0-9.]+%)", page))), 1)
        spec = plan["specimen"]
        spec["change"]["cells"] = [["主区", "E-04", "编号", "E-05"]]
        with self.assertRaisesRegex(ValueError, "首列标识"):
            visual_plan.validate_layout(plan, modern=True)
        spec["change"]["cells"] = [["差额", "E-04", "金额变化", "约 450 元"]]
        with self.assertRaisesRegex(ValueError, "原始数值"):
            visual_plan.validate_layout(plan, modern=True)

    def test_layout_width_comes_from_each_span_and_the_same_geometry(self):
        from xml.etree import ElementTree

        visual = read_sample("changes")
        spec = {"topic": "展陈修订", "visual": visual}
        web = art.render(spec)
        css = web["tokens.css"]
        self.assertIn("735px", css)
        self.assertIn("1236px", css)
        self.assertIn(".scb-zone-2 { grid-area: 1 / 2 / 2 / 4; }", css)
        self.assertNotIn("E-04", css)
        native = art.render(spec, "windows")
        resources = {
            next(iter(elem.attrib.values())): elem.text
            for elem in ElementTree.fromstring(native["Tokens.xaml"])
        }
        self.assertEqual(resources["ScbWideFrom"], "1236")
        self.assertEqual(resources["ScbCompactFrom"], "735")
        visual["options"][2]["compact"] = visual["options"][2]["grid"]
        self.assertNotIn("ScbCompactFrom", art.render(spec, "windows")["Tokens.xaml"])
        visual["fit"]["minimum"]["主区"] = False
        with self.assertRaisesRegex(ValueError, "最小宽度"):
            art.render(spec)

    def test_local_tour_follows_live_routes_without_a_project(self):
        from urllib.parse import unquote
        import route
        import tour

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            guide = tour.render(folder, False)
            page = guide.read_text("utf-8")
            self.assertEqual(set(tour.PROMPTS), set(route.GOALS) | {"product"})
            self.assertIn("第 9 笔", page)
            self.assertIn("相差 900 元", page)
            self.assertIn("两次结果相同", page)
            links = {
                folder / unquote(link)
                for link in re.findall(r'<a class="example" href="([^"]+)"', page)
            }
            self.assertEqual(len(links), 3)
            self.assertIn("用改稿明细试排", page)
            self.assertEqual(sum('class="pr-panel"' in p.read_text("utf-8") for p in links), 1)
            self.assertTrue(
                any('class="path-range"' in p.read_text("utf-8") for p in links)
            )
            self.assertEqual(set(folder.iterdir()), links | {guide})
            self.assertTrue(all(p.suffix == ".html" and p.is_file() for p in links))

    def test_same_structure_is_fair_for_existing_designs_only(self):
        plan = read_sample("captions")
        plan["options"][1]["grid"] = plan["options"][0]["grid"]
        with self.assertRaisesRegex(ValueError, "结构重复"):
            visual_plan.validate_layout(plan, modern=True)
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "草稿.json"
            source.write_text(json.dumps({"visual": plan}), encoding="utf-8")
            out = Path(tmp) / "out"
            html = visual_report.preview(out, None, True, source=source).read_text(
                "utf-8"
            )
            self.assertIn("<mark>埕</mark>", html)
            self.assertNotIn(str(source), html)
            self.assertFalse((out / "plans").exists())
        track = plan["specimen"]["views"]["音轨"]
        del track["peaks"]
        self.assertNotIn(
            'class="wave"',
            visual_report.layout_page(plan, modern=True, blind=True, existing=True)[0],
        )
        track["start"] = "01:00"
        with self.assertRaisesRegex(ValueError, "起点"):
            visual_plan.validate_layout(plan, modern=True, distinct=False)

    def test_design_document_preserves_relationships_without_embedded_examples(self):
        visual = read_sample("captions")
        visual["options"][0]["compact"] = "主区 / 音轨"
        spec = {"name": "布局试样", "topic": "试读", "visual": visual}
        guide = art.render(spec)["DESIGN.md"]
        self.assertIn("同一标尺", guide)
        self.assertIn("窄窗返回", guide)
        self.assertNotIn("银沙", guide)
        self.assertNotIn("peaks", guide)

    def test_stills_do_not_copy_file_names_or_metadata_into_review(self):
        from PIL import Image, PngImagePlugin

        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / f"private-file-{i}.png" for i in range(3)]
            metadata = PngImagePlugin.PngInfo()
            metadata.add_text("Comment", "private-note")
            for path, w, color in zip(paths, (9, 9, 12), ("red", "green", "blue")):
                Image.new("RGB", (w, 8), color).save(path, pnginfo=metadata)
            text = screenshot_compare.build(paths, "对照 <script>文字", True)
            self.assertIn("&lt;script&gt;文字", text)
            self.assertNotIn("private-file", text)
            self.assertNotIn(str(paths[0].parent), text)
            self.assertIn('value="AB"', text)
            self.assertNotIn('value="AC"', text)
            for blob in re.findall(r'src="data:image/png;base64,([^"]+)"', text):
                with Image.open(BytesIO(base64.b64decode(blob))) as restored:
                    self.assertNotIn("Comment", restored.info)
            js = text.split("<script>", 1)[1].split("</script>", 1)[0]
            trusted = base64.b64encode(sha256(js.encode()).digest()).decode("ascii")
            self.assertIn("script-src 'sha256-" + trusted + "'", text)
            mismatch = screenshot_compare.build(paths[1:], None, True)
            self.assertNotIn("<script>", mismatch)

    @unittest.skipUnless(os.getenv("SCB_TEST_CHROME") == "1", "需 Chrome")
    def test_stacked_path_has_a_real_plane_and_project_ink_survives_dark_shell(self):
        from playwright.sync_api import sync_playwright

        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as api:
            folder = Path(tmp)
            with api.chromium.launch(channel="chrome", headless=True) as browser:
                page = browser.new_page(
                    offline=True,
                    java_script_enabled=False,
                    reduced_motion="reduce",
                    viewport={"width": 390, "height": 810},
                )
                page.set_default_timeout(2500)
                page.goto(visual_report.preview(folder, "path", True).as_uri())
                page.locator("#narrow").check()
                plane = page.locator(".compact .path-plane:visible").first
                bounds = plane.bounding_box()
                self.assertIsNotNone(bounds)
                self.assertGreater(bounds["width"], 150)
                self.assertAlmostEqual(
                    bounds["width"] / bounds["height"], 5 / 3, places=2
                )
                points = plane.locator(".path-point").evaluate_all(
                    "els => els.map(e => e.getBoundingClientRect().x)"
                )
                self.assertGreater(len(set(points)), 1)

                page.set_viewport_size(dict(width=1280, height=800))
                page.goto(visual_report.preview(folder, "changes", False).as_uri())
                page.locator("#night").check()
                self.assertTrue(page.locator("#identity").is_checked())
                ink = read_sample("changes")["identity"]["on_surface"]
                rgb = [int(ink[i : i + 2], 16) for i in (1, 3, 5)]
                number = page.locator(".grid .bar-line strong:visible").first
                self.assertEqual(
                    number.evaluate("e => getComputedStyle(e).color"),
                    f"rgb({rgb[0]}, {rgb[1]}, {rgb[2]})",
                )

    @unittest.skipUnless(os.getenv("SCB_TEST_CHROME") == "1", "需 Chrome")
    def test_selection_survives_a_change_of_layout_viewport_and_representation(self):
        from playwright.sync_api import sync_playwright

        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as api:
            page_file = visual_report.preview(Path(tmp), "captions", True)
            with api.chromium.launch(channel="chrome", headless=True) as browser:
                page = browser.new_page(
                    offline=True,
                    java_script_enabled=False,
                    viewport={"width": 1440, "height": 910},
                    reduced_motion="reduce",
                )
                page.set_default_timeout(2500)
                page.goto(page_file.as_uri())
                self.assertEqual(page.locator("table:visible").count(), 0)
                page.locator(".grid .cue").nth(3).click()
                page.locator("#two").check()
                page.locator("#narrow").check()
                self.assertIn("00:18", page.locator(".datum:visible").inner_text())
                page.locator("#raw").check()
                self.assertEqual(page.locator("table:visible").count(), 3)
                page.locator(".primary tbody:visible tr").first.locator("label").click()
                page.locator("#raw").uncheck()
                self.assertIn("银沙埕", page.locator(".datum:visible").text_content())
                page.locator("#all").check()
                self.assertEqual(page.locator(".map-plan:visible").count(), 3)
                page.set_viewport_size(dict(width=390, height=810))
                self.assertTrue(
                    page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                )
