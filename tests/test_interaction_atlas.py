"""Keep the offline diagrams and interactive choices aligned with art --study."""

import re
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

SKILL = Path(__file__).resolve().parents[1] / "skills" / "software-copyright-batch"
sys.path.insert(0, str(SKILL / "scripts"))
import interaction_atlas as atlas


class Markup(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.tags = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class AtlasTests(unittest.TestCase):
    def test_every_choice_exposes_both_art_methods_and_a_local_change(self):
        page = atlas.render()
        css = (SKILL / "assets" / "interaction-atlas.css").read_text(encoding="utf-8")
        controls = [a for _, a in Markup(page).tags if a.get("name") == "at-task"]
        self.assertEqual({a["value"] for a in controls}, set(atlas.STUDIES))
        self.assertEqual(sum("checked" in a for a in controls), 1)
        for key, study in atlas.STUDIES.items():
            with self.subTest(study=key):
                body = atlas._case(key)
                self.assertIn(body, page)
                self.assertIn(f"[value={key}]:checked) [data-study={key}]", css)
                self.assertIn(f'aria-controls="at-pair-{key}"', body)
                self.assertEqual(page.count(f'id="at-pair-{key}"'), 1)
                methods = re.findall(r'<figure data-method="(\w+)">(.*?)</figure>', body, re.S)
                self.assertEqual([name for name, _ in methods], list(study.options))
                for name, sample in methods:
                    self.assertIn(study.options[name].compact, sample)
                    self.assertIn('class="at-before"', sample)
                    self.assertIn('class="at-after"', sample)

    def test_offline_without_inline_script_and_named_drawings(self):
        page = atlas.render()
        for tag, attrs in Markup(page).tags:
            self.assertNotIn(tag, ("script", "iframe", "object", "embed"))
            for attr in attrs:
                self.assertNotIn(attr, ("src", "href", "xlink:href"))
                self.assertFalse(attr.startswith("on"))
        drawings = re.findall(r"<svg\b.*?</svg>", page, re.S)
        self.assertTrue(drawings)
        for drawing in drawings:
            root = ElementTree.fromstring(drawing)
            self.assertTrue(root.get("aria-label"))
            self.assertTrue(root.get("viewBox"))
