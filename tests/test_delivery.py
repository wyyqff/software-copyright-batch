"""Individual ZIPs. The synthetic Office adapter here only exercises orchestration."""

import contextlib
import json
from pathlib import Path
import tempfile
from io import StringIO
import os
from unittest.mock import patch
import unittest
import zipfile

import test_portfolio as fixtures
import batch
import flow
import portfolio
import volumes as v


class LocalPreference(unittest.TestCase):
    def test_destination_only_affects_future_handoffs_without_work_or_project(self):
        def cli(*args):
            with (
                patch.object(
                    flow.sys,
                    "argv",
                    ["flow.py", "destination", "--json", *map(str, args)],
                ),
                contextlib.redirect_stdout(StringIO()) as out,
            ):
                self.assertEqual(flow.main(), 0)
            return json.loads(out.getvalue())["directory"]

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(os.environ, CODEX_HOME=tmp),
        ):
            root = Path(tmp)
            target = root / "仅供以后交付"
            settings = root / "workspaces/software-copyright-batch/交付设置.json"
            self.assertIsNone(cli())
            self.assertFalse(list(root.iterdir()))
            with self.assertRaises(ValueError):
                cli("--set", "relative")
            self.assertFalse(list(root.iterdir()))
            self.assertEqual(cli("--set", target), str(target))
            self.assertFalse(target.exists())
            batch.save(settings, dict(directory=str(target), keep="保留其他选项"))
            before = settings.read_bytes()
            self.assertEqual(cli(), str(target))
            with self.assertRaises(ValueError):
                cli("--set", settings)
            self.assertEqual(settings.read_bytes(), before)
            self.assertEqual(cli("--set", root / "另选"), str(root / "另选"))
            self.assertEqual(batch.load(settings)["keep"], "保留其他选项")
            self.assertFalse(target.exists())
            self.assertFalse((root / "另选").exists())


class Individual(unittest.TestCase):
    inspect = fixtures.Bundle.inspect

    def setUp(self):
        fixtures.Bundle.setUp(self)
        self.rows["b"] = fixtures.project(self.base, "b")
        self.output = self.base / "outputs" / "独立交付"
        self.a = self.output / "点数 a_V1.0.zip"
        self.b = self.output / "点数 b_V1.0.zip"
        for row in self.rows.values():
            batch.save(row["plan"] / "spec.json", {"features": []})
            batch.save(row["case"] / "scenes.json", row["scenes"])
            for img in ["sum", "undo"]:
                v.store(
                    row["case"], f"images/{img}.png", (row["case"].name + img).encode()
                )
        p = patch.object(flow, "inspect_project", return_value=("verified", "可用"))
        p.start()
        self.addCleanup(p.stop)

    def cli(self, *args):
        with (
            patch.object(
                flow.sys,
                "argv",
                ["flow.py", args[0], str(self.base), *map(str, args[1:])],
            ),
            contextlib.redirect_stdout(StringIO()) as out,
        ):
            code = flow.main()
            self.result = out.getvalue()
            return code

    def test_mixed_workspaces_route_by_actual_entry_without_running_it(self):
        a = self.rows["a"]
        cfg = dict(a["cfg"], entry="工具.exe")
        v.store(self.base / "apps" / "a", "工具.exe", b"inert fixture")
        batch.save(a["case"] / "project.json", cfg)
        import delivery

        with patch.object(
            delivery, "platform_row", side_effect=ValueError("平台实录缺失")
        ) as called:
            self.assertEqual(self.cli("deliver", "--only", "a", "b"), 1, self.result)
            self.assertTrue(called.called)
            self.assertIn("平台实录缺失", self.result)
        self.assertTrue(self.b.exists(), self.result)
        self.assertFalse(self.a.exists())

    def test_explicit_platform_never_overrides_html_safeguard(self):
        self.assertEqual(
            self.cli("deliver", "--only", "a", "--platform"), 1, self.result
        )
        self.assertFalse(self.a.exists())

    def test_two_separate_and_no_cross_contents(self):
        self.assertEqual(self.cli("deliver"), 0, self.result)
        self.assertEqual(set(self.output.iterdir()), {self.a, self.b})
        for key, file in zip(["a", "b"], [self.a, self.b]):
            with zipfile.ZipFile(file) as z:
                paths = set(z.namelist())
                root = f"点数 {key}_V1.0/"
                self.assertTrue(all(k.startswith(root) for k in paths))
                self.assertEqual(
                    {p[len(root) :].split("/")[0] for p in paths},
                    {v.GUIDE, v.FORM[:-1], v.APP[:-1], v.SUPPORT[:-1]},
                )
                self.assertIn(root + v.SOURCE, paths)
                self.assertIn(root + v.FORM + "03_操作手册.pdf", paths)
                self.assertIn(root + v.EDIT + "03_操作手册.docx", paths)
                self.assertIn(root + v.OWNER, paths)
                self.assertNotIn("交接台", z.read(root + v.GUIDE).decode("utf-8-sig"))
                self.assertFalse(any(p.endswith(".zip") or "复盘" in p for p in paths))
            history = (
                self.rows[key]["plan"] / "历史回执" / (batch.digest(file) + ".json")
            )
            self.assertEqual(portfolio.archive_only(file, history), 0)

    def test_handoff_uses_private_folder_without_moving_projects_or_replacing_archives(
        self,
    ):
        target = self.base / "接收 目录"
        settings = self.base / "local/workspaces/software-copyright-batch/交付设置.json"
        batch.save(settings, dict(directory=str(target)))
        with patch.dict(os.environ, CODEX_HOME=str(self.base / "local")):
            self.assertEqual(self.cli("deliver"), 0, self.result)
            self.assertFalse(target.exists())
            self.assertEqual(self.cli("handoff", "--only", "a", "b"), 0, self.result)
            a, b = target / self.a.name, target / self.b.name
            self.assertEqual(set(target.iterdir()), {a, b})
            for src, out in ((self.a, a), (self.b, b)):
                self.assertEqual(batch.digest(src), batch.digest(out))
            a.write_bytes(b"recipient-edited")
            untouched = b.stat().st_mtime_ns
            self.assertEqual(self.cli("handoff", "--only", "a", "b"), 1, self.result)
            self.assertIn("保留旧件", self.result)
            self.assertIn("已有同一成品", self.result)
            self.assertEqual(a.read_bytes(), b"recipient-edited")
            self.assertEqual(untouched, b.stat().st_mtime_ns)
            elsewhere = self.base / "另一个交付点"
            self.assertEqual(self.cli("handoff", "--only", "a", "--to", elsewhere), 0)
            self.assertEqual(set(elsewhere.iterdir()), {elsewhere / a.name})
            self.assertEqual(batch.load(settings)["directory"], str(target))
            self.assertEqual(set(target.iterdir()), {a, b})

    def test_handoff_requires_verified_bytes_and_does_not_trust_project_settings(self):
        target = self.base / "不要写入"
        batch.save(self.base / "交付设置.json", dict(directory=str(target)))
        with patch.dict(os.environ, CODEX_HOME=str(self.base / "clean")):
            self.assertEqual(self.cli("deliver", "--only", "a"), 0)
            self.assertEqual(self.cli("handoff", "--only", "a"), 0, self.result)
            self.assertIn("工作区成品", self.result)
            self.assertIn("未另存副本", self.result)
            self.assertFalse(target.exists())
            self.a.write_bytes(b"incomplete")
            self.assertEqual(self.cli("handoff", "--only", "a", "--to", target), 1)
            self.assertFalse(target.exists())

    def test_interrupted_upgrade_cannot_publish_an_older_matching_archive(self):
        self.assertEqual(self.cli("deliver", "--only", "a"), 0)
        receipt = self.rows["a"]["plan"] / "delivery.json"
        old = batch.load(receipt)
        pending = receipt.with_suffix(".pending.json")
        intent = dict(
            name=self.a.name, state=dict(old, design=True, zip_sha256="1" * 64)
        )
        batch.save(pending, intent)
        target = self.base / "不应收到旧版"
        for cmd, options in [
            ("handoff", ["--to", target]),
            ("verify-delivery", []),
            ("deliver", []),
        ]:
            self.assertEqual(self.cli(cmd, "--only", "a", *options), 1, self.result)
            self.assertIn("--design", self.result)
            self.assertEqual(batch.load(pending), intent)
        self.assertFalse(target.exists())
        self.assertEqual(batch.digest(self.a), old["zip_sha256"])
        with patch("assessment.enhanced", return_value=self.rows["a"]):
            self.assertEqual(
                self.cli("deliver", "--only", "a", "--design"), 0, self.result
            )
        self.assertFalse(pending.exists())
        self.assertTrue(batch.load(receipt)["design"])

    def test_design_is_optional_and_not_mistaken_for_user_manual(self):
        with patch("assessment.enhanced", return_value=self.rows["a"]):
            self.assertEqual(
                self.cli("deliver", "--only", "a", "--design"), 0, self.result
            )
        with zipfile.ZipFile(self.a) as z:
            names = z.namelist()
        self.assertTrue(any(p.endswith("04_软件设计说明书.pdf") for p in names))
        self.assertTrue(any(p.endswith("03_操作手册.pdf") for p in names))

    def test_one_corrupt_project_does_not_stop_siblings(self):
        (self.base / "outputs/交付/a.zip").write_bytes(b"damaged")
        self.assertEqual(self.cli("deliver", "--only", "a", "b"), 1)
        self.assertFalse(self.a.exists())
        self.assertTrue(self.b.is_file(), self.result)

    def test_unchanged_avoids_printing_and_copy_reverified(self):
        self.assertEqual(self.cli("deliver", "--only", "a"), 0, self.result)
        stamp = self.a.stat().st_mtime_ns
        self.assertEqual(self.cli("deliver", "--only", "a"), 0, self.result)
        self.assertEqual(stamp, self.a.stat().st_mtime_ns)
        self.assertEqual(self.export.call_count, 1)
        outside = self.base / "副本.zip"
        outside.write_bytes(self.a.read_bytes())
        self.assertEqual(
            self.cli("verify-delivery", "--only", "a", "--copy", outside),
            0,
            self.result,
        )
        outside.write_bytes(b"bad")
        self.assertEqual(
            self.cli("verify-delivery", "--only", "a", "--copy", outside), 1
        )
        self.a.write_bytes(b"modified by recipient")
        self.assertEqual(self.cli("deliver", "--only", "a"), 1)
        self.assertEqual(self.a.read_bytes(), b"modified by recipient")

    def test_print_must_not_replace_owner_editable_word_or_reference(self):
        for target in (
            v.OWNER,
            v.REFERENCE,
            v.EDIT + "02_源程序_全部.docx",
            v.EDIT + "03_操作手册.docx",
        ):
            with self.subTest(target=target):

                def tamper(paths):
                    original = [p.read_bytes() for p in paths]
                    (paths[0].parents[2] / target).write_bytes(b'{"holder":"wrong"}')
                    return original

                self.export.side_effect = tamper
                self.assertEqual(self.cli("deliver", "--only", "a"), 1, self.result)
                self.assertFalse(self.a.exists())

    def test_printing_requires_a_final_current_probe(self):
        with patch.object(
            flow,
            "inspect_project",
            side_effect=[("verified", "可用"), ("blocked", "验收图已变更")],
        ):
            self.assertEqual(self.cli("deliver", "--only", "a"), 1, self.result)
            self.assertIn("验收图已变更", self.result)
        self.assertFalse(self.a.exists())

    def test_file_injected_in_print_directory_stays_out(self):
        def add_other(paths):
            paths[0].with_name("私人批注.txt").write_text("private", encoding="utf8")
            return [p.read_bytes() for p in paths]

        self.export.side_effect = add_other
        self.assertEqual(self.cli("deliver", "--only", "b"), 0, self.result)
        with zipfile.ZipFile(self.b) as z:
            self.assertFalse(any("私人" in n for n in z.namelist()))

    def test_catalog_shares_only_business_profiles_after_verified_delivery(self):
        import discovery

        record = dict(object="材料", rule="按批累进", output="分组报告")
        d = self.rows["a"]["plan"] / "decision.json"
        batch.save(d, dict(edition=4, profile=record, selected="内部名不可流入历史表"))
        self.assertEqual(self.cli("deliver", "--only", "a"), 0, self.result)
        catalog = self.base / "历史.json"
        self.assertEqual(
            self.cli("catalog", "--only", "a", "--out", catalog), 0, self.result
        )
        self.assertEqual(batch.load(catalog), [record])
        self.assertTrue(discovery.duplicates(record, batch.load(catalog)[0]))
        second = self.base / "第二期.json"
        self.assertEqual(
            self.cli("catalog", "--only", "a", "--history", catalog, "--out", second),
            0,
            self.result,
        )
        self.assertEqual(batch.load(second), [record])
        with self.assertRaises((ValueError, FileExistsError)):
            self.cli("catalog", "--only", "a", "--out", catalog)
        self.assertEqual(batch.load(catalog), [record])
        self.a.write_bytes(b"broken")
        with self.assertRaisesRegex(ValueError, "历史|副本|摘要"):
            self.cli("catalog", "--only", "a")

    def test_unverified_draft_cannot_be_called_a_past_delivery(self):
        with self.assertRaisesRegex(ValueError, "交付|缺少|文件"):
            self.cli("catalog", "--only", "a")

    def test_sample_guide_names_the_distributed_file_and_how_to_load_it(self):
        import test_samples

        row = self.rows["a"]
        row["scenes"][0]["steps"] = test_samples.steps()
        case = row["case"]
        path = v.store(case, "samples/演练.json", b'{"count":31}')
        row["proof"]["samples"] = {path.name: batch.digest(path)}
        batch.save(case / "probe.json", row["proof"])
        batch.save(case / "scenes.json", row["scenes"])
        self.assertEqual(self.cli("deliver", "--only", "a"), 0, self.result)
        with zipfile.ZipFile(self.a) as z:
            guide = z.read("点数 a_V1.0/" + v.GUIDE).decode("utf-8-sig")
            self.assertIn("演练.json", guide)
            self.assertIn("选择载入，核实收到 31 件。", guide)
            self.assertEqual(
                z.read("点数 a_V1.0/" + v.EXAMPLES + "演练.json"), path.read_bytes()
            )

    def test_cannot_pass_two_ids_for_one_copy(self):
        with self.assertRaisesRegex(ValueError, "一个|一款|单项"):
            self.cli(
                "verify-delivery", "--only", "a", "b", "--copy", self.base / "copy.zip"
            )

    def test_after_publish_crash_receipt_recovers(self):
        import delivery

        original = batch.save

        def fail(path, record):
            if path.name == "delivery.json":
                raise OSError("中断")
            original(path, record)

        with patch.object(delivery, "save", fail):
            self.assertEqual(self.cli("deliver", "--only", "a"), 1)
        self.assertTrue(self.a.exists())
        self.assertEqual(self.cli("deliver", "--only", "a"), 0, self.result)
        self.assertTrue((self.rows["a"]["plan"] / "delivery.json").exists())
        self.assertEqual(self.export.call_count, 1)
