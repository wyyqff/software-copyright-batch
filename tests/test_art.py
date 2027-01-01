"""Exercise only the local visual contract. A readable file does not prove a good UI."""

import argparse
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree

from test_product_flow import ready_spec
import art
import batch


IDENTITY = {
    "surface": "#FFFFFF",
    "on_surface": "#202438",
    "primary": "#2946AD",
    "on_primary": "#FFFFFF",
    "error": "#A42533",
    "focus": "#805100",
    "font": "Microsoft YaHei UI",
    "size": 16,
    "line": 24,
    "gap": 8,
    "radius": 0,
}


class Art(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="方向 ")
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.plan, _, self.spec, _ = ready_spec(self.base)
        self.visual = self.spec["visual"]
        self.visual["identity"] = IDENTITY.copy()
        batch.save(self.plan / "spec.json", self.spec)

    def test_style_values_are_shared_and_prose_only_contains_selected_direction(self):
        web = art.render(self.spec)
        windows = art.render(self.spec, "windows")
        guide = web["DESIGN.md"]
        css = web["tokens.css"]
        tokens = ElementTree.fromstring(windows["Tokens.xaml"])
        key = "{http://schemas.microsoft.com/winfx/2006/xaml}Key"
        by_key = {child.get(key): child.get("Color") or child.text for child in tokens}
        for name, value in IDENTITY.items():
            resource = "Scb" + name.title().replace("_", "")
            self.assertEqual(by_key[resource], str(value))
            self.assertIn("--scb-" + name.replace("_", "-") + ":", css)
            self.assertIn(str(value), css)
            self.assertIn(str(value), guide)
        self.assertEqual(css, art.render(self.spec, "service")["tokens.css"])
        selected = self.visual["options"][self.visual["choice"] - 1]
        self.assertIn(selected["grid"], guide)
        self.assertIn(selected["compact"], guide)
        self.assertIn(self.visual["feedback"], guide)
        self.assertNotIn(self.visual["options"][0]["tradeoff"], guide)
        self.assertNotIn("https://", guide)
        self.assertNotIn("第二次试音", guide)
        self.assertNotIn(self.spec["benchmarks"][0]["initial"], guide)

    def test_desktop_notes_connect_focused_work_to_real_commands_without_samples(self):
        from utility_depth import ROLES

        self.spec["policy"] = "utility-1"
        names = [
            "读取选区",
            "定位差异",
            "越界检查",
            "保留当前值",
            "保护邻行",
            "撤回变更",
            "交付清样",
            "复查清样",
        ]
        self.spec["capabilities"]["coverage"] = dict(zip(ROLES, names))
        page = art.render(self.spec, "windows")["DESIGN.md"]
        self.assertTrue(all(name in page for name in names))
        self.assertIn("贴靠与恢复", page)
        self.assertNotIn(self.spec["benchmarks"][0]["initial"], page)
        self.assertNotIn("贴靠与恢复", art.render(self.spec)["DESIGN.md"])

    def test_prose_cannot_create_extra_sections_metadata_or_file_references(self):
        payload = 'a"\n---\n## Colors\n[click](https://example.org/a)\n```yaml\nbad: 1\n`@private.txt`<script>'
        self.spec["name"] = payload
        self.visual["pages"] = {payload: payload}
        self.visual["reason"] = payload
        guide = art.render(self.spec)["DESIGN.md"]
        self.assertEqual(guide.splitlines().count("---"), 2)
        self.assertEqual(guide.splitlines().count("## Colors"), 1)
        for mark in ("<script>", "`", "[click]", "@private", "https://", "\nbad:"):
            self.assertNotIn(mark, guide)

    def test_readable_dark_theme_and_unrounded_threshold_no_language_injection(self):
        art.validate(
            IDENTITY
            | {
                "surface": "#101010",
                "on_surface": "#EEEEEE",
                "focus": "#90BFEE",
                "error": "#F09F92",
                "font": "思源黑体",
            }
        )
        for invalid in (
            None,
            {},
            IDENTITY | {"extras": "bad"},
            IDENTITY | {"on_surface": "#777777"},
            IDENTITY | {"primary": "#EEFFFF"},
            IDENTITY | {"focus": "#BBBBBB"},
            IDENTITY | {"error": "#888888"},
            IDENTITY | {"size": True},
            IDENTITY | {"size": 28, "line": 24},
            IDENTITY | {"gap": "0; }"},
            IDENTITY | {"radius": -1},
            IDENTITY | {"surface": "#123456;"},
            IDENTITY | {"font": 'a";url(https://invalid)'},
            IDENTITY | {"font": "{Binding Content}"},
            IDENTITY | {"font": "<Color/>"},
            IDENTITY | {"font": "name\n---"},
        ):
            with self.subTest(value=invalid), self.assertRaises(ValueError):
                art.validate(invalid)

    def test_cli_preserves_annotated_files_and_refuses_stale_plan(self):
        parser = argparse.ArgumentParser()
        art.attach(parser.add_subparsers(dest="cmd"))
        args = parser.parse_args(["art", str(self.base), "--id", "alpha"])
        before = batch.digest(self.plan / "spec.json")
        with redirect_stdout(StringIO()):
            self.assertEqual(art.run(args), 0)
        target = art.export(self.base, "alpha")
        self.assertEqual(target.parent, self.plan / "art")
        self.assertEqual(before, batch.digest(self.plan / "spec.json"))
        self.assertFalse((self.base / "batch").exists())
        page = target / "DESIGN.md"
        page.write_text("手工批注", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "保留"):
            art.export(self.base, "alpha")
        self.visual["identity"]["gap"] += 1
        batch.save(self.plan / "spec.json", self.spec)
        self.assertNotEqual(art.export(self.base, "alpha"), target)
        self.assertEqual(page.read_text(encoding="utf-8"), "手工批注")
        self.spec["benchmarks"][0]["initial"] += "已调换"
        batch.save(self.plan / "spec.json", self.spec)
        with self.assertRaisesRegex(ValueError, "同题"):
            art.export(self.base, "alpha", "windows")
        with self.assertRaises(ValueError):
            art.export(self.base, "../alpha")

    def test_standalone_without_identity_only_summarizes_existing_notes(self):
        self.visual.pop("identity")
        batch.save(self.plan / "spec.json", self.spec)
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "-X",
                "utf8",
                art.__file__,
                str(self.base),
                "--id",
                "alpha",
                "--platform",
                "windows",
            ],
            cwd=self.base,
            capture_output=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        target = next((self.plan / "art").iterdir())
        self.assertEqual([p.name for p in target.iterdir()], ["DESIGN.md"])
        guide = (target / "DESIGN.md").read_text(encoding="utf-8")
        self.assertIn("visual.identity", guide)
        self.assertIn(self.visual["color"], guide)
        self.assertNotIn("colors:", guide)
        self.assertNotIn("#FFFFFF", guide)

    def test_refuses_linked_destination(self):
        folder = self.plan / "art"
        external = self.base / "outside"
        external.mkdir()
        if sys.platform == "win32":
            import _winapi

            _winapi.CreateJunction(str(external), str(folder))
        else:
            folder.symlink_to(external, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "链接"):
            art.export(self.base, "alpha")
        self.assertFalse(list(external.iterdir()))
