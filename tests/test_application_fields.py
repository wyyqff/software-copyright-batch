"""Temporary application records only. Never write a confirmation or run an installer."""

import contextlib
import tempfile
import unittest
from io import StringIO
from pathlib import Path

import test_batch as fixtures

# The shared fixture adds the local scripts directory to sys.path.
# isort: split
import batch
import materials_bridge as bridge


class ApplicationFields(unittest.TestCase):
    def test_draft_distinguishes_empty_short_name_from_duplicate_or_literal_none(self):
        fixture = fixtures.PipelineTest()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        case, cfg = fixture.create()
        for alias in ("无", cfg["name"], "测试项目　Ｐ１"):
            with self.subTest(alias=alias), self.assertRaisesRegex(ValueError, "简称"):
                cfg["fields"]["软件简称"] = alias
                batch.save(case / "project.json", cfg)
                batch.one(case, fixture.work, "draft", False)
        for alias in ("", "测项"):
            cfg["fields"]["软件简称"] = alias
            batch.save(case / "project.json", cfg)
            self.assertEqual(fixture.build()[0], 0)

    def test_block_override_before_binding_or_generating(self):
        for key, value in (
            ("软件简称", "甲 乙"),
            ("软件简称", "无"),
            ("源程序量", "3000"),
            ("页数", 60),
            ("页数", " "),
        ):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                bridge.check_application_input({"软件全称": "甲乙", key: value})
        bridge.check_application_input({"软件全称": "甲乙", "页数": "", "源程序量": ""})

    def test_publication_conflict_stops_without_echoing_values(self):
        for status, date in (
            ("未发表", "2025-09-01"),
            ("未发表", "2025-09-01（待用户确认）"),
            ("已发表", ""),
            ("已发表", "待用户确认"),
        ):
            log = StringIO()
            with (
                self.subTest(status=status, date=date),
                contextlib.redirect_stdout(log),
                self.assertRaises(bridge.ReviewRequired),
            ):
                bridge.check_application_input(
                    {"软件全称": "甲乙", "发表状态": status, "首次发表日期": date}
                )
            self.assertIn("STOP_FOR_USER", log.getvalue())
            self.assertIn("首次发表日期", log.getvalue())
            self.assertNotIn("2025-09-01", log.getvalue())
        for status, date in (
            ("未发表", ""),
            ("未发表", "待用户确认（YYYY-MM-DD，未发表则留空）"),
            ("已发表", "2025-09-01"),
        ):
            bridge.check_application_input(
                {"软件全称": "甲乙", "发表状态": status, "首次发表日期": date}
            )

    def test_legacy_answers_can_only_retain_the_actual_totals(self):
        data = {"source": {"line_count": 225}}
        full = {"mode": "all", "total_pages": 5, "source_line_count": 200}
        split = {"mode": "front30_back30", "total_pages": 81}
        bridge.check_totals({"页数": "5", "源程序量": "225"}, data, full)
        bridge.check_totals({"页数": "60"}, data, split)
        bridge.check_totals({}, data, full)
        for fields in ({"页数": "81"}, {"源程序量": "200"}):
            with self.assertRaisesRegex(ValueError, "页数|源程序量"):
                bridge.check_totals(fields, data, split)

    def test_form_rechecks_calculated_fields_and_preserves_consistent_legacy_inputs(
        self,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            form = Path(tmp) / "申请表信息.md"
            expected = {
                "软件全称": "测试原稿",
                "软件简称": "原稿",
                "版本号": "1.0",
                "发表状态": "未发表",
                "首次发表日期": "",
                "源程序量": "8200",
                "页数": "60",
            }
            analysis = {"source": {"total_line_count": 8200}}
            code = {
                "source_line_count": 3300,
                "total_pages": 129,
                "submitted_page_count": 60,
            }
            original = "\n".join(f"➤{k}：{v}" for k, v in expected.items())
            form.write_text(original, encoding="utf8")
            unchanged = form.read_bytes()
            bridge.check_application_input(expected, bound=True)
            bridge.check_application_form(form, expected, analysis, code)
            self.assertEqual(form.read_bytes(), unchanged)
            for key, changed in (
                ("源程序量", "3300"),
                ("页数", "129"),
                ("页数", ""),
                ("软件简称", "无"),
            ):
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                    form.write_text(
                        original.replace(
                            f"➤{key}：{expected[key]}", f"➤{key}：{changed}"
                        ),
                        encoding="utf8",
                    )
                    bridge.check_application_form(form, expected, analysis, code)
            form.write_text(original + "\n➤页数：129", encoding="utf8")
            with self.assertRaisesRegex(ValueError, "页数"):
                bridge.check_application_form(form, expected, analysis, code)
