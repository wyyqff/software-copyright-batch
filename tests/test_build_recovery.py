"""Build-state and form regressions using isolated, non-executable fixtures."""

from pathlib import Path
import unittest
from unittest.mock import patch

import test_batch
import batch
import preflight


def synthetic_render(wd, title, parts, sections, strict):
    # The batch engine embeds these bytes. No desktop application runs in this test.
    source = wd / "02_源程序_全部.docx"
    manual = wd / "03_操作手册.docx"
    source.write_text("\n".join(parts[0][2]), encoding="utf8")
    manual.write_text(title, encoding="utf8")
    return [source, manual], [1], 1


class BuildRecovery(unittest.TestCase):
    def setUp(self):
        test_batch.PipelineTest.setUp(self)
        self.case, self.cfg = test_batch.PipelineTest.create(self)
        self.cfg["handoff"] = "仅测试交接范围"
        batch.save(self.case / "project.json", self.cfg)
        self.state = self.case / "native.json"
        printing = patch.object(batch, "render", synthetic_render)
        printing.start()
        self.addCleanup(printing.stop)

    def build(self, mode="native", force=False):
        return batch.one(self.case, self.work, mode, force)

    def test_failed_force_requires_fresh_build_only_for_that_case_and_mode(self):
        _, path = self.build()
        original = Path(path).read_bytes()
        self.build("draft")
        other, _ = test_batch.PipelineTest.create(self, "p2")
        batch.one(other, self.work, "native", False)
        with patch.object(batch, "render", side_effect=ValueError("核页失败")):
            with self.assertRaisesRegex(ValueError, "核页失败"):
                self.build(force=True)
            self.assertEqual(batch.load(self.state).get("status"), "blocked")
            self.assertEqual(Path(path).read_bytes(), original)
            self.assertEqual(self.build("draft")[0], "unchanged")
            self.assertEqual(
                batch.one(other, self.work, "native", False)[0], "unchanged"
            )
            with self.assertRaisesRegex(ValueError, "核页失败"):
                self.build()
        self.assertEqual(self.build()[0], "built")
        self.assertEqual(batch.load(self.state)["status"], "verified")
        self.assertEqual(self.build()[0], "unchanged")

    def test_interrupted_render_keeps_receipt_unusable_and_protects_edits(self):
        _, path = self.build()
        with patch.object(batch, "render", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.build(force=True)
        self.assertEqual(batch.load(self.state).get("status"), "pending")
        Path(path).write_bytes(b"user edit")
        with self.assertRaisesRegex(ValueError, "修改"):
            self.build()
        self.assertEqual(Path(path).read_bytes(), b"user edit")

    def interrupt_after_publish(self):
        save = batch.save

        def interrupt(path, data):
            if path == self.state and data.get("status") == "verified":
                raise OSError("中断")
            save(path, data)

        with patch.object(batch, "save", interrupt), self.assertRaises(OSError):
            self.build()

    def test_published_archive_recovers_when_final_receipt_write_was_interrupted(self):
        self.interrupt_after_publish()
        with patch.object(batch, "render", side_effect=AssertionError("重复打印")):
            self.assertEqual(self.build()[0], "unchanged")
        self.assertEqual(batch.load(self.state)["status"], "verified")
        self.assertFalse(self.state.with_suffix(".pending.json").exists())

    def test_user_edit_does_not_destroy_a_recoverable_publication_intent(self):
        _, path = self.build()
        self.cfg["fields"]["软件简称"] = "新简称"
        batch.save(self.case / "project.json", self.cfg)
        self.interrupt_after_publish()
        original = Path(path).read_bytes()
        Path(path).write_bytes(b"user edit")
        with self.assertRaisesRegex(ValueError, "修改"):
            self.build()
        self.assertTrue(self.state.with_suffix(".pending.json").exists())
        Path(path).write_bytes(original)
        self.assertEqual(self.build()[0], "unchanged")

    def test_legacy_receipt_and_contention_preserve_matching_archive(self):
        self.build()
        prior = batch.load(self.state)
        prior.pop("status", None)
        batch.save(self.state, prior)
        with batch.writer(self.case), self.assertRaisesRegex(ValueError, "正在写入"):
            self.build(force=True)
        self.assertEqual(batch.load(self.state), prior)
        self.assertEqual(self.build()[0], "unchanged")

    def test_signature_uses_original_numbered_images_and_v3_serialization(self):
        # V3-format reference with fixed script digests.
        scripts = {"batch.py": "b", "documents.py": "d"}
        with patch.object(batch, "script_digest", scripts.__getitem__):
            actual = batch.build_signature(
                {"name": "演示"}, {"main": "f"}, {"images/01.png": "p"}, "native"
            )
        self.assertEqual(
            actual, "37beb280c774317dd7480ccff12e6d56504f1c376342f67e09ec9aaab209c4ab"
        )

    def audit(self, path):
        files = {
            k: batch.digest(Path(self.cfg["root"]) / k)
            for k in [self.cfg["entry"], *self.cfg["source"]]
        }
        photos = {"images/01.png": batch.digest(self.case / "images/01.png")}
        return preflight.audit_bundle(path, self.cfg, files, "draft", photos)

    def test_deleted_optional_field_cannot_survive_in_form(self):
        for field in ("软件简称", "开发的硬件环境"):
            with self.subTest(field=field):
                self.cfg["fields"][field] = "旧资料"
                batch.save(self.case / "project.json", self.cfg)
                _, path = self.build("draft")
                self.audit(path)
                del self.cfg["fields"][field]
                with self.assertRaisesRegex(ValueError, "参考信息"):
                    self.audit(path)
                batch.save(self.case / "project.json", self.cfg)
                self.audit(self.build("draft")[1])

    def test_legacy_form_must_also_obey_short_name_rule(self):
        for alias in ("无", "测试项目　Ｐ１", 123):
            with self.subTest(alias=alias):
                self.cfg["fields"]["软件简称"] = alias
                batch.save(self.case / "project.json", self.cfg)
                # Simulate a genuine earlier build that did not check aliases.
                with patch.object(batch, "check_short_name"):
                    _, path = self.build("draft")
                with self.assertRaisesRegex(ValueError, "简称"):
                    self.audit(path)
