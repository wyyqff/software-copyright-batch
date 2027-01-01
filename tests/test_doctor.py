"""Environment checks must not silently promote a detected binary to a passed test."""

import contextlib
import io
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import doctor


class DoctorTest(unittest.TestCase):
    def test_default_does_not_launch_apps(self):
        with (
            patch("documents.office", return_value="1.0.151") as office,
            patch("doctor.shutil.which", return_value="global"),
            patch("documents.make_doc") as build,
            patch("replay.replay") as replay,
        ):
            result = doctor.diagnose(["draft"])
        self.assertTrue(result["ok"])
        self.assertEqual(result["capabilities"]["word"], "detected")
        self.assertEqual(result["capabilities"]["materials"], "skipped")
        office.assert_called_once_with("--version")
        build.assert_not_called()
        replay.assert_not_called()

    def test_missing_office_does_not_block_offline_package(self):
        with (
            patch("doctor.shutil.which", return_value=None),
            patch("doctor.playwright", side_effect=ImportError("X-SECRET")),
            patch("replay.replay") as replay,
        ):
            result = doctor.diagnose(["draft"], smoke=True)
        self.assertTrue(result["ok"])
        self.assertEqual(result["capabilities"]["native"], "blocked")
        self.assertEqual(result["capabilities"]["web"], "blocked")
        self.assertNotIn("X-SECRET", json.dumps(result))
        replay.assert_not_called()

    def test_pinned_version_is_exact(self):
        with (
            patch("doctor.shutil.which", return_value="global"),
            patch("documents.make_doc") as build,
        ):
            for ver in ("1.0.1510", "1.0.151-pre.1", "1.0.151.0", "1.0.152"):
                with self.subTest(ver=ver), patch("documents.office", return_value=ver):
                    self.assertFalse(doctor.diagnose(["word"])["ok"])
            build.assert_not_called()

    def test_failed_word_layout_can_still_make_word_copy(self):
        with (
            patch.object(doctor.sys, "platform", "win32"),
            patch("doctor.shutil.which", return_value="global"),
            patch("documents.make_doc") as build,
            patch("documents.office", side_effect=["1.0.151", {"pages": True}]),
        ):
            result = doctor.diagnose(["native"])
        self.assertFalse(result["ok"])
        self.assertEqual(result["capabilities"]["word"], "ready")
        self.assertEqual(result["capabilities"]["native"], "blocked")
        self.assertFalse(build.call_args.args[0].parent.exists())

    def test_json_exit_code_and_upstream_metadata_only(self):
        with (
            patch.dict(os.environ, {"SCB_MATERIALS_SKILL": ""}),
            patch("doctor.writer", return_value=doctor.check("ready", "test")),
            patch("materials_bridge.locate", side_effect=ValueError("X-SECRET")),
            patch("materials_bridge.Bridge") as adapter,
            contextlib.redirect_stdout(io.StringIO()) as output,
        ):
            code = doctor.main(["--skill", "private", "--json"])
        self.assertEqual(code, 1)
        self.assertEqual(
            json.loads(output.getvalue())["capabilities"]["materials"], "blocked"
        )
        self.assertNotIn("X-SECRET", output.getvalue())
        adapter.assert_not_called()

    def test_requires_explicit_verified_browser(self):
        with (
            patch("doctor.writer", return_value=doctor.check("blocked", "test")),
            patch("doctor.playwright", return_value=doctor.check("ready", "test")),
            patch(
                "doctor.browser", return_value=doctor.check("detected", "test")
            ) as browser,
        ):
            result = doctor.diagnose(["web"])
            self.assertFalse(result["ok"])
            browser.assert_called_once_with(True)

    def test_bundle_is_more_than_word_and_a_browser(self):
        good = doctor.check("ready", "ok")
        with (
            patch("doctor.browser", return_value=good) as browser,
            patch("doctor.playwright", return_value=good),
            patch("doctor.writer", return_value=good),
            patch("doctor.native", return_value=good),
            patch(
                "doctor.print_check", side_effect=ImportError("X-SECRET")
            ) as print_check,
        ):
            result = doctor.diagnose(["bundle"])
        self.assertFalse(result["ok"])
        self.assertNotIn("X-SECRET", json.dumps(result))
        self.assertEqual(result["capabilities"]["web"], "ready")
        self.assertEqual(result["capabilities"]["native"], "ready")
        self.assertEqual(result["capabilities"]["bundle"], "blocked")
        self.assertTrue(print_check.call_args.args[1])
        browser.assert_called_once_with(True)

    def test_delivery_without_browser_still_runs_the_entire_print_path(self):
        good = doctor.check("ready", "ok")
        with (
            patch.dict(os.environ, {"SCB_MATERIALS_SKILL": ""}),
            patch("doctor.playwright", side_effect=ImportError) as browser_lib,
            patch("doctor.browser", side_effect=FileNotFoundError) as browser,
            patch("doctor.writer", return_value=good) as writer,
            patch("doctor.native", return_value=good) as native,
            patch("doctor.print_check", return_value=good) as pdf,
            contextlib.redirect_stdout(io.StringIO()) as output,
        ):
            code = doctor.main(["--require", "delivery", "--json"])
        self.assertEqual(code, 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["required"], ["delivery"])
        for mode in ("native", "delivery"):
            self.assertEqual(result["capabilities"][mode], "ready")
        for mode in ("web", "bundle"):
            self.assertEqual(result["capabilities"][mode], "skipped")
        browser_lib.assert_not_called()
        browser.assert_not_called()
        target = writer.call_args.args[0]
        for check in (writer, native, pdf):
            check.assert_called_once_with(target, True)
        self.assertFalse(target.parent.exists())

    def test_delivery_and_web_cover_bundle_without_repeating_print_checks(self):
        good = doctor.check("ready", "ok")
        with (
            patch("doctor.playwright", return_value=good),
            patch("doctor.browser", return_value=good) as browser,
            patch("doctor.writer", return_value=good),
            patch("doctor.native", return_value=good),
            patch("doctor.print_check", return_value=good) as pdf,
        ):
            result = doctor.diagnose(["web", "delivery"])
        self.assertTrue(result["ok"])
        for mode in ("web", "delivery", "bundle"):
            self.assertEqual(result["capabilities"][mode], "ready")
        browser.assert_called_once_with(True)
        pdf.assert_called_once()
        self.assertTrue(pdf.call_args.args[1])

    def test_delivery_does_not_pass_without_pdf_even_when_pagination_succeeds(self):
        good = doctor.check("ready", "ok")
        with (
            patch("doctor.writer", return_value=good),
            patch("doctor.native", return_value=good) as native,
            patch("doctor.print_check", side_effect=ValueError("wrong text")) as pdf,
        ):
            result = doctor.diagnose(["delivery"])
            self.assertFalse(result["ok"])
            self.assertEqual(result["capabilities"]["native"], "ready")
            self.assertEqual(result["capabilities"]["delivery"], "blocked")
            native.return_value = doctor.check("blocked", "page count")
            result = doctor.diagnose(["delivery"])
            self.assertFalse(result["ok"])
            self.assertEqual(result["checks"]["pdf"]["status"], "blocked")
        pdf.assert_called_once()

    def test_bundle_does_not_attempt_pdf_before_successful_word_test(self):
        with (
            patch("doctor.browser", return_value=doctor.check("ready", "ok")),
            patch("doctor.writer", return_value=doctor.check("ready", "ok")),
            patch("doctor.native", return_value=doctor.check("blocked", "missing")),
            patch("doctor.print_check") as print_check,
        ):
            result = doctor.diagnose(["bundle"])
        self.assertFalse(result["ok"])
        self.assertEqual(result["checks"]["pdf"]["status"], "blocked")
        print_check.assert_not_called()

    @unittest.skipUnless(
        os.getenv("SCB_TEST_CHROME") == "1", "需要 Chrome 和 Playwright"
    )
    def test_real_offline_replay(self):
        self.assertEqual(doctor.browser(True)["status"], "ready")


if __name__ == "__main__":
    unittest.main()
