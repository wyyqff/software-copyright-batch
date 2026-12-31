"""Ensure the improvement inventory keeps its test references and relative links."""

import ast
from pathlib import Path
import re
import unittest
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]


class ReleaseDocumentation(unittest.TestCase):
    def test_catalog_has_independent_entries(self):
        names = {
            node.name
            for file in (ROOT / "tests").glob("test*.py")
            for node in ast.walk(ast.parse(file.read_text(encoding="utf-8-sig")))
            if isinstance(node, ast.FunctionDef)
        }
        for group, name in zip(
            "RUDMWB", ("research", "ui", "data", "manual", "word", "delivery")
        ):
            page = (ROOT / "docs" / f"changes-{name}.md").read_text(
                encoding="utf-8-sig"
            )
            rows = re.findall(r"^\| ([A-Z]\d\d) \| (.+)$", page, re.M)
            self.assertEqual(
                [key for key, _ in rows], [f"{group}{i:02}" for i in range(1, 21)]
            )
            self.assertEqual(len({text.split(" | ")[0] for _, text in rows}), 20)
            for key, row in rows:
                self.assertEqual(len(row.rstrip(" |").split(" | ")), 3, key)
            refs = set(re.findall(r"\x60(test_\w+)\x60", page))
            self.assertFalse(refs - names, (group, refs - names))

    def test_local_guides_have_targets(self):
        for path in [
            ROOT / "README.md",
            *(ROOT / "docs").glob("*.md"),
            *(ROOT / "skills").rglob("*.md"),
        ]:
            for ref in re.findall(
                r"\]\(([^)\n]+)\)", path.read_text(encoding="utf-8-sig")
            ):
                if "://" in ref or ref.startswith("#"):
                    continue
                target = (path.parent / unquote(ref.split("#")[0])).resolve()
                self.assertTrue(
                    target.is_relative_to(ROOT) and target.is_file(), (path.name, ref)
                )
