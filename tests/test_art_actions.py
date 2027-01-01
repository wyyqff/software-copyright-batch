"""Design choices and command specimens. No browser, keyboard or desktop access."""

import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree

from test_art import IDENTITY
from test_product_flow import call, ready_spec

import action_design
import art
import batch


def example():
    # Exercise the same field names and example readers are actually given.
    notes = Path(art.__file__).parents[1] / "references" / "art.md"
    text = notes.read_text(encoding="utf-8-sig")
    block = text.split("## 在排位置之前先比操作", 1)[1].split("```json\n", 1)[1]
    return json.loads(block.split("```", 1)[0])


class ArtActions(unittest.TestCase):
    def setUp(self):
        self.data = example()
        self.visual = {"identity": IDENTITY.copy(), "interaction": self.data}
        self.spec = {"topic": "内部试排", "visual": self.visual}

    def test_six_mechanisms_work_without_a_plan_and_reject_empty_exports(self):
        for shape, study in action_design.STUDIES.items():
            with self.subTest(shape=shape):
                code, text = call("art", "--study", shape)
                self.assertEqual(code, 0)
                self.assertIn(study.test, text)
                self.assertEqual(len(study.options), 2)
                for option in study.options.values():
                    self.assertIn(option.compact, text)
        import json

        code, body = call("art", "--study", "queue", "--json")
        self.assertEqual(code, 0)
        patch = json.loads(body)["visual_patch"]
        self.assertEqual(patch["identity"]["font"], "")
        self.assertEqual(patch["interaction"]["winner"], "")
        self.assertEqual(set(patch["interaction"]["trials"]), {"inline", "exceptions"})
        self.assertEqual(call("art")[0], 1)
        self.assertEqual(call("art", "--study", "compare", "--id", "alpha")[0], 1)

    def test_notes_stay_private_and_same_effect_collapses_to_highest_priority(self):
        self.data["commands"].insert(
            0, {"label": "确认使用新值", "effect": "apply-selection", "role": "secondary"}
        )
        files = art.render(self.spec, "windows", require_actions=True)
        guide = files["DESIGN.md"]
        self.assertIn("双列同步对照", guide)
        self.assertIn("重复入口已合并 1 处", guide)
        self.assertIn("窄窗直接保留采用所选修订、撤销修订。更多菜单依次放入查看依据、另存副本、清空草稿", guide)
        for text in files.values():
            for raw in self.data["trials"].values():
                self.assertNotIn(raw, text)
            self.assertNotIn("确认使用新值", text)
        root = ElementTree.fromstring(files["Tokens.xaml"])
        resources = {item.get("{http://schemas.microsoft.com/winfx/2006/xaml}Key"): item for item in root}
        self.assertEqual(resources["ScbAction1"].text, "采用所选修订")
        self.assertEqual(resources["ScbCommandPrimary"].get("TargetType"), "Button")
        self.assertEqual(resources["ScbCommandDone"].text, self.data["messages"]["done"])
        html = files["Commands.html"]
        self.assertIn("default-src 'none'", html)
        self.assertIn("<details>", html)
        self.assertNotIn("<script", html)
        self.assertEqual(html.count('name="phase"'), 5)
        self.data["winner"] = "delta"
        site = art.render(self.spec)
        self.assertIn("差异逐处审阅", site["DESIGN.md"])
        self.assertNotIn("双列同步对照", site["DESIGN.md"])
        self.assertIn(".scb-command:focus-visible", site["tokens.css"])

    def test_rejects_conflicting_decisions_and_invalid_public_copy(self):
        for new in (
            {"shape": "unknown"},
            {"winner": "other"},
            {"trials": {"delta": "只有一个候选"}},
            {"trials": dict.fromkeys(self.data["trials"], "同份无法判断的文字")},
            {"messages": self.data["messages"] | {"done": "<script>alert(0)</script>"}},
            {"commands": []},
            {"commands": self.data["commands"][1:]},
        ):
            with self.subTest(new=new), self.assertRaises(ValueError):
                action_design.resolve({"interaction": self.data | new})
        for command in (
            {"label": "另一个主操作", "role": "primary", "effect": "different"},
            {"label": "采用所选修订", "role": "more", "effect": "other"},
            {"label": "删除结果", "role": "danger", "effect": "apply-selection"},
            {"label": "查看依据", "role": "more", "effect": "broken/intent"},
            {"label": "确定", "role": "more", "effect": "other"},
        ):
            with self.subTest(command=command), self.assertRaises(ValueError):
                action_design.resolve({"interaction": self.data | {"commands": [*self.data["commands"], command]}})

    def test_legacy_plan_is_opt_in_and_strict_mode_does_not_create_partial_export(self):
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            plan, _, spec, _ = ready_spec(work)
            args = ("art", work, "--id", "alpha", "--platform", "windows")
            self.assertEqual(call(*args, "--require-actions")[0], 1)
            self.assertFalse((plan / "art").exists())
            self.assertNotIn("Commands.html", art.render(spec))
            spec["visual"].update(self.visual)
            batch.save(plan / "spec.json", spec)
            code, output = call(*args, "--require-actions")
            self.assertEqual(code, 0, output)
            self.assertIn("Commands.html", output)
            target = art.export(work, "alpha", "windows")
            self.assertEqual({p.name for p in target.iterdir()}, {"DESIGN.md", "Tokens.xaml", "Commands.html"})
            (target / "Commands.html").write_text("本地批注", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "保留"):
                art.export(work, "alpha", "windows", require_actions=True)
