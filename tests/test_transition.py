"""Small synthetic counterexamples. No application, display or submitted evidence."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts")
)
import transition
import window_fit


class Transition(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.paths = []
        for i, amount in enumerate(["14", "21", "21", "26"]):
            out = Path(td.name) / f"private-{i}.txt"
            out.write_text(
                "WPF offscreen | 900x480 | 144 dpi\n"
                "x,y,w,h\tType\tId\tText\tValue\tEnabled\n"
                f"10,10,60,35\tText\tchanged\t{amount}\t\tTrue\n"
                "10,50,80,32\tText\tfixed\tsecret message\t\tTrue\n"
                f"10,100,60,35\tEdit\tedit\tlabel{i}\tuntouched\tTrue\n"
                "10,150,60,35\tButton\tbutton\tRun\t\tTrue\n",
                "utf8",
            )
            self.paths.append(out)

    def test_direct_comparison_rejects_labels_and_strips_private_values(self):
        result = transition.trace(
            self.paths, ["changed", "edit", "button"], ["fixed"], offscreen=True
        )
        fields = result["fields"]
        self.assertEqual([f["pattern"] for f in fields], ["ABBC", "AAAA", "", "AAAA"])
        self.assertEqual(fields[0]["issues"], [])
        self.assertIn("no_change", fields[1]["issues"])
        self.assertIn("action_only", fields[2]["issues"])
        for term in ("secret message", "untouched", "private-0", "changed", "button", "label3"):
            self.assertNotIn(term, json.dumps(result))

    def test_accessible_row_names_only_identify_items(self):
        from native_index import _rows

        for p in self.paths:
            with p.open("a", encoding="utf8") as log:
                log.write("10,200,70,40\tListItemName\trowA\tHidden name\t\tTrue\n")
            self.assertNotIn("Hidden name", str(list(_rows(p))))
        result = transition.trace(self.paths, ["rowA"], [], offscreen=True)
        self.assertIn("row_name", result["fields"][0]["issues"])

    def test_missing_neighbor_and_lost_value(self):
        p = self.paths[2]
        p.write_text(
            p.read_text("utf8")
            .replace("\t21\t", "\t16\t")
            .replace("secret message", "changed value"),
            "utf8",
        )
        result = transition.trace(self.paths, ["changed"], ["fixed", "absent"], offscreen=True)
        self.assertEqual(
            [f["issues"] for f in result["fields"]],
            [["lost_on_error"], ["protected_changed"], ["missing"]],
        )
        with self.assertRaises(window_fit.FitError):
            transition.trace([p] * 4, ["changed"], [], offscreen=True)
        with self.assertRaises(window_fit.FitError):
            transition.trace(self.paths, ["changed"], ["changed"], offscreen=True)
        with self.assertRaises(window_fit.FitError):
            transition.trace(self.paths, ["changed"], [])
