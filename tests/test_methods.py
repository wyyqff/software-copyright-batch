"""An installed reference may guide a decision but never proves a tool ran."""

import argparse
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import methods

SKILL = Path(__file__).resolve().parents[1] / "skills/software-copyright-batch"
SCRIPTS = SKILL / "scripts"


class MethodSelection(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="本机 方法 ")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def put(self, name, text):
        file = self.root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8-sig")
        return file

    def skill(self, name, body):
        self.put(f"{name}/SKILL.md", f'---\nname: "{name}"\n---\n{body}\n')

    def test_decision_methods_are_stage_scoped_and_have_an_offline_guide(self):
        discovery = methods.resolve("discover", roots=[])
        self.assertIn("淘汰", discovery["evidence"])
        self.assertEqual(discovery["cases"], ["求助", "同题", "同数异义", "旧故障"])
        for stage, platform, key, marker in (
            ("discover", "auto", "求助", "commands/discover.md"),
            ("discover", "windows", "同题", "issues/12088"),
            ("discover", "auto", "同数异义", "utility/compare-object"),
            ("discover", "auto", "旧故障", "issues/8483"),
            ("build", "windows", "预览", "power-rename.md"),
            ("design", "windows", "窄窗", "issues/14164"),
        ):
            with self.subTest(case=key):
                result = methods.resolve(stage, platform=platform, case=key, roots=[])
                self.assertEqual(result["local"], [])
                self.assertIn(marker, " ".join([result["source"], *result["related"]]))
                self.assertTrue((SKILL / result["fallback"]).is_file())
                self.assertTrue(result["action"] and result["evidence"])

    def test_same_total_still_requires_actual_outputs_and_a_veto(self):
        case = methods.resolve("discover", case="同数异义", roots=[])
        self.assertEqual(case["fallback"], "references/demand.md")
        for marker in ("甲3乙1", "甲1乙2", "真实输出"):
            self.assertIn(marker, case["action"])
        for marker in ("淘汰", "待查", "原帖"):
            self.assertIn(marker, case["evidence"])

    def test_case_selection_keeps_general_ux_search_separate(self):
        parser = argparse.ArgumentParser()
        methods.attach(parser.add_subparsers(dest="cmd"))
        args = parser.parse_args(
            ["methods", "design", "--platform", "windows", "--case", "窄窗", "--json"]
        )
        stream = StringIO()
        with redirect_stdout(stream):
            self.assertEqual(methods.run(args), 0)
        result = json.loads(stream.getvalue())
        self.assertIn("window-fit", result["evidence"])
        self.assertNotIn("ux", result)
        with self.assertRaises(ValueError):
            methods.resolve("design", platform="web", case="窄窗")
        with self.assertRaises(ValueError):
            methods.resolve("design", platform="windows", issue="窄窗", case="窄窗")
        with self.assertRaises(ValueError):
            methods.resolve("discover", case="预览")

    def test_standalone_reads_index_and_selects_real_section_without_workspace(self):
        self.skill("winui-app", "# WinUI App")
        folder = "winui-app/references/"
        page = "controls-layout-and-adaptive-ui.md"
        self.put(folder + "_sections.md", f"- `{page}`\n")
        self.put(folder + page, "# Layout\n\n## Adaptive Layout Guidance\nReflow")
        before = set(self.root.rglob("*"))
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "-X",
                "utf8",
                str(SCRIPTS / "methods.py"),
                "design",
                "--platform",
                "windows",
                "--json",
                "--skills-root",
                str(self.root),
            ],
            cwd=self.root,
            capture_output=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        self.assertEqual(plan["local"][0]["file"], folder + page)
        self.assertEqual(plan["local"][0]["line"], 3)
        self.assertNotIn(self.root.name, result.stdout)
        self.assertEqual(before, set(self.root.rglob("*")))

    def test_missing_or_unindexed_reference_cannot_activate_windows_advice(self):
        self.skill("winui-app", "# WinUI App")
        self.skill("playwright-cli", "## Snapshots\nA new snapshot")
        page = "accessibility-input-and-localization.md"
        self.put(f"winui-app/references/{page}", "## Review Checklist\nKeyboard")
        self.put("winui-app/references/_sections.md", f"- `../{page}`")
        windows = methods.resolve("verify", platform="windows", roots=[self.root])
        self.assertEqual(windows["local"], [])
        self.assertEqual(windows["fallback"], "references/platform-review.md")
        web = methods.resolve("verify", platform="web", roots=[self.root])
        self.assertEqual(web["local"][0]["skill"], "playwright-cli")
        self.assertEqual(web["fallback"], "references/ui-review.md")

    def test_wrong_name_or_missing_section_continues_to_usable_skill(self):
        self.put(
            "playwright-cli/SKILL.md", "---\nname: other\n---\n## Snapshots\nwrong"
        )
        self.skill("playwright", "# Core workflow")
        self.skill("webapp-testing", "## Reconnaissance-Then-Action Pattern\nInspect")
        parser = argparse.ArgumentParser()
        methods.attach(parser.add_subparsers(dest="cmd"))
        args = parser.parse_args(
            [
                "methods",
                "verify",
                "--platform",
                "service",
                "--skills-root",
                str(self.root),
                "--json",
            ]
        )
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(methods.run(args), 0)
        selected = json.loads(output.getvalue())
        self.assertEqual(selected["local"][0]["skill"], "webapp-testing")
        self.assertEqual(selected["fallback"], "references/platform-review.md")

    def test_ux_csv_matches_exact_issue_and_platform_without_running_helper(self):
        self.skill("ui-ux-pro-max", "# UI")
        marker = self.root / "unexpected"
        self.put(
            "ui-ux-pro-max/scripts/search.py",
            f"from pathlib import Path\nPath({str(marker)!r}).touch()\n",
        )
        self.put(
            "ui-ux-pro-max/data/ux-guidelines.csv",
            "No,Issue,Platform,Do,Don't,Code Example Good\n"
            "8,Focus,All,Too short,Not this,code\n"
            '9,Modal Dialog Focus,Web,"Return focus, verify it",Lose focus,raw-html\n',
        )
        options = {"roots": [self.root], "issue": "modal dialog focus"}
        row = methods.resolve("verify", platform="web", **options)["ux"]
        self.assertEqual(row["status"], "matched")
        self.assertEqual(row["do"], "Return focus, verify it")
        self.assertEqual(row["avoid"], "Lose focus")
        self.assertNotIn("raw-html", json.dumps(row))
        native = methods.resolve("verify", platform="windows", **options)["ux"]
        self.assertEqual(native["status"], "unmatched")
        self.assertFalse(marker.exists())

    def test_ambiguous_or_broken_csv_has_no_suggestion(self):
        self.skill("ui-ux-pro-max", "# UI")
        for content in [
            "No,Issue,Platform,Do,Don't\n1,Focus,All,X,Y\n2,Focus,All,A,B\n",
            "No,Issue,Platform,Do,Don't\n1,Focus,All,\x1b[2J,Y\n",
            "No,Issue,Platform,Do,Don't\n1,Focus,All,X\n",
            "No,Issue,Platform,Do,Don't\n1,Focus,All,X,Y\n" + "x" * 300000,
        ]:
            with self.subTest(size=len(content)):
                self.put("ui-ux-pro-max/data/ux-guidelines.csv", content)
                answer = methods.resolve("design", roots=[self.root], issue="Focus")
                self.assertNotIn("do", answer["ux"])
                self.assertEqual(answer["fallback"], "references/ui-playbook.md")

    def test_chinese_offline_lookup_is_scoped_and_local_advice_takes_priority(self):
        for platform, issue, number in (
            ("windows", "保存失败", "133"),
            ("windows", "窄窗", "113"),
            ("web", "输入法回车", "120"),
            ("web", "弹窗焦点", "141"),
        ):
            plan = methods.resolve("verify", platform=platform, roots=[], issue=issue)
            row = plan["ux"]
            self.assertEqual((row["origin"], row["number"]), ("bundled", number))
            self.assertIn(row["version"], row["source"])
            self.assertIn(row["check"], plan["action"])
        self.skill("ui-ux-pro-max", "# UI")
        self.put(
            "ui-ux-pro-max/data/ux-guidelines.csv",
            "No,Issue,Platform,Do,Don't\n12,Modal Dialog Focus,Web,Return to row,Lose row\n",
        )
        row = methods.resolve(
            "verify", platform="web", roots=[self.root], issue="弹窗焦点"
        )["ux"]
        self.assertEqual(
            (row["origin"], row["number"], row["do"]), ("local", "12", "Return to row")
        )

    def test_stage_without_trusted_roots_has_action_and_existing_guide(self):
        for stage in (
            "discover",
            "design",
            "build",
            "verify",
            "materials",
            "deliver",
            "maintain",
        ):
            with self.subTest(stage=stage):
                plan = methods.resolve(stage, roots=[])
                self.assertEqual(plan["local"], [])
                self.assertTrue(plan["action"] and plan["evidence"])
                self.assertTrue((SKILL / plan["fallback"]).is_file())

    def test_free_text_explains_pinned_candidates_without_claiming_an_exact_hit(self):
        issue = "高密度的中文表格行高与焦点"
        plan = methods.resolve("design", platform="web", roots=[], issue=issue)
        ux = plan["ux"]
        self.assertEqual(ux["status"], "unmatched")
        self.assertNotIn("check", ux)
        rows = ux["candidates"]
        self.assertEqual([row["number"] for row in rows], ["72", "28"])
        for row, word in zip(rows, ("行高", "焦点")):
            self.assertIn(word, "".join(row["terms"]))
            self.assertTrue(row["check"])
            self.assertIn(methods.UX_VERSION, row["source"])
            self.assertTrue(row["source"].endswith(f"#L{int(row['number']) + 1}"))
        self.assertNotIn("表格溢出", str(rows))
        self.assertNotIn(rows[0]["check"], plan["action"])

    def test_specific_phrase_outweighs_generic_focus_even_off_platform(self):
        issue = "关掉弹窗以后，焦点没回到原来的按钮"
        web = methods.resolve("verify", platform="web", roots=[], issue=issue)["ux"]
        self.assertEqual([r["number"] for r in web["candidates"]], ["141"])
        for platform in ("auto", "windows", "service"):
            for query in (issue, "弹窗焦点", "表格导出 Excel", "想做得更好看"):
                with self.subTest(platform=platform, query=query):
                    ux = methods.resolve(
                        "design", roots=[], platform=platform, issue=query
                    )["ux"]
                    self.assertEqual(ux["status"], "unmatched")
                    self.assertFalse(ux.get("candidates"))
                    self.assertIn("保存失败", ux["topics"])
                    self.assertNotIn("弹窗焦点", ux["topics"])

    def test_phrase_search_ignores_local_keywords_and_limits_results(self):
        self.skill("ui-ux-pro-max", "# UI")
        self.put(
            "ui-ux-pro-max/data/ux-guidelines.csv",
            "No,Issue,Platform,Do,Don't,Aliases,Check,Cues\n"
            "1,Other,All,Fake,A,点位,Fake,点位\n",
        )
        for issue, expected in (
            ("巡检地图上的点位都挤在一起", "128"),
            ("排班要逐条修改，怎么多选一起改", "91"),
            ("对账时一长串金额很难读", "86"),
            ("保存被拒后，刚填的内容全没了", "133"),
        ):
            ux = methods.resolve(
                "verify", platform="web", roots=[self.root], issue=issue
            )["ux"]
            self.assertEqual(ux["candidates"][0]["number"], expected)
            self.assertNotIn("Fake", str(ux))
        ux = methods.resolve(
            "design", roots=[], issue="行距、焦点、重复提交、保存失败和对比度"
        )["ux"]
        self.assertEqual(len(ux["candidates"]), 3)

    def test_question_mark_lists_only_usable_names_without_guessing_a_table_issue(self):
        for platform in ("web", "windows"):
            ux = methods.resolve("design", roots=[], platform=platform, issue="?")["ux"]
            self.assertEqual(ux["status"], "topics")
            self.assertIn("行高", ux["topics"])
            self.assertEqual("弹窗焦点" in ux["topics"], platform == "web")
            for topic in ux["topics"]:
                exact = methods.resolve(
                    "verify", roots=[], platform=platform, issue=topic
                )["ux"]
                self.assertEqual(exact["status"], "matched", topic)
        unknown = methods.resolve(
            "design", roots=[], platform="web", issue="表格导出 Excel"
        )["ux"]
        self.assertNotIn("candidates", unknown)
