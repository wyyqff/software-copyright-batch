"""Exercise local bundle publication with synthetic single-project archives."""

import os
import stat
import sys
import tempfile
import unittest
import zipfile
from argparse import Namespace
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from copy import deepcopy
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
from unittest.mock import patch

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import assessment
import batch
import design_report
import portfolio
import print_review
import registration
import replay
import volumes as v


def project(base, key):
    """A native receipt, source snapshot, and two entries in the illustrated guide."""
    case = base / "batch" / "cases" / key
    plan = base / "plans" / key
    name, entry = "点数 " + key, "启动 #1.html"
    code = f"<title>{name} V1.0</title>"
    app = v.store(base / "apps" / key, entry, code)
    shots = {"images/" + k + ".png": (key + k).encode() for k in ("sum", "undo")}
    chapters = [{"title": k, "image": k + ".png", "body": k} for k in ("sum", "undo")]
    cfg = {
        "name": name,
        "version": "V1.0",
        "root": str(app.parent),
        "entry": entry,
        "source": [entry],
        "selection": [entry],
        "runtime": [],
        "fields": {},
        "handoff": "双击启动。",
        "checks": {"development_record": "测试", "rule_review": "测试"},
        "manual": {
            "chapters": chapters,
            "intro": "甲",
            "features": "乙",
            "requirements": "丙",
            "faq": "丁",
            "glossary": "戊",
        },
    }
    batch.save(case / "project.json", cfg)
    proof = {
        "files": {entry: batch.digest(app)},
        "proof": {k: sha256(raw).hexdigest() for k, raw in shots.items()},
        "replay": [{"checks": 1}, {"checks": 2}],
    }
    batch.save(case / "probe.json", proof)
    native = base / "outputs" / "交付" / (key + ".zip")
    native.parent.mkdir(parents=True, exist_ok=True)
    prefix = name + "_V1.0/"
    with zipfile.ZipFile(native, "x") as z:
        z.writestr(prefix + v.REFERENCE, name)
        z.writestr(prefix + v.OWNER, '{"授权":["",{"姓名":""}]}')
        z.writestr(prefix + v.FORM + "02_源程序_全部.docx", code)
        z.writestr(prefix + v.FORM + "03_操作手册.docx", "手册")
        z.writestr(prefix + v.APP + entry, code)
        for path, raw in shots.items():
            z.writestr(prefix + v.SUPPORT + path, raw)
    receipt = {
        "file": native.name,
        "zip_sha256": batch.digest(native),
        "audit": {"pages": [1], "manual_pages": 3},
    }
    batch.save(plan / "release-native.json", receipt)
    return {
        "plan": plan,
        "case": case,
        "cfg": cfg,
        "receipt": receipt,
        "proof": proof,
        "scenes": [{"steps": []}, {"steps": []}],
        "code": {entry: [code]},
        "statement": "内部核对",
        "notice": "待核对",
        "registration": registration.evaluate(),
        "identity": {
            "title": name,
            "screens": set(proof["proof"].values()),
            "modules": {code},
            "body": {name},
        },
        "summary": {"flows": 1, "arithmetic": 1, "downloads": [], "transitions": []},
        "facts": {
            "summary": name,
            "edition": {"kind": "new"},
            "cover": "sum.png",
            "limits": ["仅测试"],
            "resolutions": [],
            "cases": [
                {"scene": "sum.png", "kind": "复算", "observe": "2", "why": "合计两项"},
                {
                    "scene": "undo.png",
                    "kind": "恢复",
                    "observe": "2",
                    "why": "重新读回",
                },
            ],
        },
        "refs": [{"title": "计算", "page": 1, "line": 1, "source": entry}],
        "design_pages": [
            [design_report.Line("book", "设计说明书")],
            [design_report.Line("heading", "一、计算")],
        ],
    }


class Bundle(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.base = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.rows = {"a": project(self.base, "a")}
        self.dest, self.receipt = portfolio.paths(self.base, ["a"])
        self.pending = self.receipt.with_suffix(".pending.json")
        stack.enter_context(redirect_stdout(StringIO()))

        def stub(obj, name, **options):
            return stack.enter_context(patch.object(obj, name, **options))

        # All filesystem, lock, receipt, packaging, HTML and link checks are real.
        # Supply the completed native inspection and replace Office/PDF and Chrome.
        stub(assessment, "inspect", side_effect=self.inspect)
        stub(
            v,
            "design_file",
            side_effect=lambda root, row: v.store(
                root, v.EDIT + "01_软件设计说明书.docx", "设计"
            ),
        )
        self.export = stub(
            print_review,
            "export",
            side_effect=lambda paths: [p.read_bytes() for p in paths],
        )
        stub(print_review, "combine", side_effect=lambda parts, *_: b"".join(parts))
        self.source = stub(
            print_review, "audit_source", return_value={"rows": [1], "short": [1]}
        )
        stub(print_review, "audit_manual", return_value={"pages": 3, "images": [1, 3]})
        stub(design_report, "audit", return_value={"rows": [30, 30]})
        self.replay = stub(
            replay,
            "replay",
            return_value={"replay": self.rows["a"]["proof"]["replay"]},
        )

    def inspect(self, base, key, mode):
        row = deepcopy(self.rows[key])
        status = {
            "id": key,
            "technical": "verified",
            "supplement": "checked",
            "stage": "bundle",
            "detail": "",
            "upstream": "not_started",
            "registration": row["registration"],
        }
        return status, row

    def invoke(self, cmd="bundle", keys=("a",), copy=None, replay=False):
        args = Namespace(cmd=cmd, copy=copy, replay=replay, readings=None, minimum=0)
        self.assertEqual(portfolio.run(self.base, list(keys), args), 0)

    def history(self):
        return self.receipt.parent / "历史回执" / (batch.digest(self.dest) + ".json")

    def test_real_manifest_links_reuse_and_copy_without_original(self):
        self.invoke()
        record = batch.load(self.receipt)
        self.assertEqual(record["zip_sha256"], batch.digest(self.dest))
        with zipfile.ZipFile(self.dest) as z:
            manifest = {
                k.removeprefix(portfolio.ROOT): sha256(z.read(k)).hexdigest()
                for k in z.namelist()
            }
            self.assertEqual(record["files"], manifest)
            detail = z.read(
                portfolio.ROOT + v.label(self.rows["a"], 1) + "/" + v.DETAIL
            ).decode()
            for fragment in ("#page=1", "#page=2", "#page=3", "%231.html"):
                self.assertIn(fragment, detail)
        history = self.history()
        self.assertEqual(batch.load(history)["files"], manifest)
        self.invoke()
        self.export.assert_called_once()
        self.replay.assert_called_once()
        copy = self.dest.rename(self.base / "另存副本.zip")
        self.invoke("verify-bundle", copy=copy)
        self.assertFalse(self.dest.exists())
        self.replay.assert_called_once()
        self.invoke("verify-bundle", copy=copy, replay=True)
        self.assertEqual(self.replay.call_count, 2)
        self.assertEqual(portfolio.archive_only(copy, history), 0)
        self.assertEqual(self.replay.call_count, 2)

    def test_post_rename_interruption_recovers_both_receipts(self):
        # Only fail the final receipt write, after the actual os.replace.
        def interrupt(path, data):
            if path == self.receipt:
                raise OSError("interrupted")
            batch.save(path, data)

        with (
            patch.object(portfolio, "save", interrupt),
            self.assertRaisesRegex(OSError, "interrupted"),
        ):
            self.invoke()
        self.assertTrue(self.dest.is_file())
        self.assertFalse(self.receipt.exists())
        staged = batch.load(self.pending)["state"]
        self.invoke("verify-bundle")
        self.assertEqual(batch.load(self.receipt), staged)
        self.assertFalse(self.pending.exists())
        self.assertEqual(portfolio.archive_only(self.dest, self.history()), 0)
        self.export.assert_called_once()

    def test_interruption_before_replace_keeps_previous_receipt_and_allows_retry(self):
        self.invoke()
        old = batch.load(self.receipt)
        history = self.history()
        copy = self.base / "旧版.zip"
        copy.write_bytes(self.dest.read_bytes())
        self.rows["a"]["statement"] = "已更新核对稿"
        batch.save(self.rows["a"]["case"] / "review.json", {"revision": 2})
        replace = os.replace

        def busy(src, dest):
            if Path(dest) == self.dest:
                raise PermissionError("busy")
            return replace(src, dest)

        with (
            patch.object(os, "replace", busy),
            self.assertRaisesRegex(PermissionError, "busy"),
        ):
            self.invoke()
        self.assertEqual(batch.load(self.receipt), old)
        self.assertEqual(portfolio.previous(self.dest, self.receipt), old)
        self.assertEqual(batch.digest(self.dest), old["zip_sha256"])
        self.invoke()
        self.assertFalse(self.pending.exists())
        self.assertNotEqual(batch.digest(self.dest), old["zip_sha256"])
        self.assertEqual(portfolio.archive_only(copy, history), 0)
        with self.assertRaises(ValueError):
            self.invoke("verify-bundle", copy=copy)

    def test_pending_for_different_bytes_never_adopts_user_file(self):
        self.invoke()
        record = batch.load(self.receipt)
        batch.save(self.pending, {"name": self.dest.name, "state": record})
        self.receipt.unlink()
        self.dest.write_bytes(b"local edit")
        for cmd in ("verify-bundle", "bundle"):
            with self.subTest(cmd=cmd), self.assertRaises(ValueError):
                self.invoke(cmd)
        self.assertEqual(self.dest.read_bytes(), b"local edit")
        self.assertFalse(self.receipt.exists())
        self.assertTrue(self.pending.exists())
        self.export.assert_called_once()

    def test_unauthorized_destination_and_wrong_folder_are_preserved(self):
        self.dest.parent.mkdir(parents=True)
        self.dest.write_bytes(b"mine")
        with self.assertRaises(ValueError):
            self.invoke()
        self.assertEqual(self.dest.read_bytes(), b"mine")
        self.dest.unlink()
        self.dest.mkdir()
        with self.assertRaises(ValueError):
            self.invoke()
        self.assertTrue(self.dest.is_dir())
        self.export.assert_not_called()

    def test_invalid_history_directory_or_conflict_stops_before_publish(self):
        directory = v.store(self.dest.parent, "历史回执", b"mine")
        with self.assertRaises(ValueError):
            self.invoke()
        self.assertEqual(directory.read_bytes(), b"mine")
        self.assertFalse(self.dest.exists())
        directory.unlink()
        build = portfolio.build

        def conflict(*args, **kwargs):
            result = build(*args, **kwargs)
            # Use the actual staged digest, independent of ZIP timestamps.
            batch.save(directory / (result["zip_sha256"] + ".json"), {"old": True})
            return result

        with patch.object(portfolio, "build", conflict), self.assertRaises(ValueError):
            self.invoke()
        self.assertEqual(
            [batch.load(p) for p in directory.glob("*.json")], [{"old": True}]
        )
        for path in (self.dest, self.receipt, self.pending):
            self.assertFalse(path.exists())

    def test_new_evidence_during_replay_does_not_replace_last_good_bundle(self):
        self.invoke()
        before = self.dest.read_bytes(), self.receipt.read_bytes()
        review = self.rows["a"]["case"] / "review.json"
        batch.save(review, {"revision": 1})
        with self.assertRaises(ValueError):
            self.invoke("verify-bundle")

        def change(*args, **kwargs):
            batch.save(review, {"revision": 2})
            return self.replay.return_value

        self.replay.side_effect = change
        with self.assertRaisesRegex(ValueError, "变化"):
            self.invoke()
        self.assertEqual(batch.load(review)["revision"], 2)
        self.assertEqual((self.dest.read_bytes(), self.receipt.read_bytes()), before)
        self.assertFalse(self.pending.exists())
        self.replay.side_effect = None
        self.invoke()
        self.assertEqual(
            batch.load(self.receipt)["stamp"],
            portfolio.state(self.base, ["a"], None, 0),
        )

    def test_previous_batch_or_nonverified_receipt_cannot_authorize_overwrite(self):
        self.invoke()
        record = batch.load(self.receipt)
        original = self.dest.read_bytes()
        for change in ({"ids": ["b"]}, {"status": "blocked"}, {"files": {}}):
            changed = dict(record, **change)
            batch.save(self.receipt, changed)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.invoke()
            self.assertEqual(self.dest.read_bytes(), original)
            self.assertEqual(batch.load(self.receipt), changed)
        self.export.assert_called_once()

    def test_changed_destination_during_build_is_not_replaced(self):
        def user_edit(*args, **kwargs):
            self.dest.write_bytes(b"new file")
            return self.replay.return_value

        self.replay.side_effect = user_edit
        with self.assertRaisesRegex(ValueError, "目标文件"):
            self.invoke()
        self.assertEqual(self.dest.read_bytes(), b"new file")
        self.assertFalse(self.receipt.exists())

    def test_recomputed_manifest_cannot_authorize_stale_pages_or_modified_content(self):
        self.invoke()
        row = self.rows["a"]
        prefix = v.label(row, 1) + "/"
        record = batch.load(self.receipt)
        with zipfile.ZipFile(self.dest) as z:
            original = {k: z.read(portfolio.ROOT + k) for k in record["files"]}
        copy = self.base / "另存.zip"
        for path, reason in (
            (v.COVER, "交接页"),
            (prefix + v.APP + row["cfg"]["entry"], "单项文件"),
            (prefix + v.GUIDE, "阅读提示"),
            (prefix + "额外附件.txt", "多余文件"),
            ("外部项目/记录.txt", "未授权附件"),
        ):
            with self.subTest(path=path):
                files = dict(original)
                files[path] = b"revision"
                with zipfile.ZipFile(copy, "w") as z:
                    for k, raw in files.items():
                        z.writestr(portfolio.ROOT + k, raw)
                record["files"] = {k: sha256(b).hexdigest() for k, b in files.items()}
                record["zip_sha256"] = batch.digest(copy)
                with self.assertRaisesRegex(ValueError, reason):
                    portfolio.verify(self.base, copy, [deepcopy(row)], None, record)

    def test_reordered_batches_and_subsets_are_isolated(self):
        self.rows["b"] = project(self.base, "b")
        outputs = {}
        for keys in (["a"], ["a", "b"], ["b", "a"]):
            self.invoke(keys=keys)
            dest, receipt = portfolio.paths(self.base, keys)
            record = batch.load(receipt)
            self.assertEqual(record["ids"], keys)
            self.assertEqual(set(record["projects"]), set(keys))
            for i, key in enumerate(keys, 1):
                self.assertIn(
                    v.label(self.rows[key], i) + "/" + v.DETAIL, record["files"]
                )
            outputs[dest] = batch.digest(dest)
        self.assertEqual(len(outputs), 3)
        batch.save(self.rows["b"]["case"] / "review.json", {"edited": True})
        self.invoke("verify-bundle")
        with self.assertRaises(ValueError):
            self.invoke("verify-bundle", keys=["b", "a"])
        for path, digest in outputs.items():
            self.assertEqual(batch.digest(path), digest)

    def test_incomplete_or_conflicting_selection_never_falls_back_to_subset(self):
        keys = ["a", "b"]
        dest, receipt = portfolio.paths(self.base, keys)
        with self.assertRaisesRegex(ValueError, "建立项目"):
            self.invoke(keys=keys)
        self.rows["b"] = project(self.base, "b")
        self.rows["b"]["identity"]["modules"] = self.rows["a"]["identity"]["modules"]
        with (
            redirect_stderr(StringIO()) as errors,
            self.assertRaisesRegex(ValueError, "缺项"),
        ):
            self.invoke(keys=keys)
        self.assertIn("主要实现文件", errors.getvalue())
        self.export.assert_not_called()
        for path in (dest, receipt, self.dest, self.receipt):
            self.assertFalse(path.exists())

    def test_history_is_read_only_and_does_not_require_current_evidence(self):
        self.invoke()
        history = self.history()
        record = batch.load(history)
        self.receipt.unlink()
        self.rows["a"]["plan"].joinpath("release-native.json").unlink()
        with patch.object(assessment, "collect", side_effect=AssertionError):
            self.assertEqual(portfolio.archive_only(self.dest, history), 0)
        for change in (
            {"files": {}},
            {"status": "pending"},
            {"zip_sha256": "0" * 64},
        ):
            batch.save(history, dict(record, **change))
            with self.subTest(change=change), self.assertRaises(ValueError):
                portfolio.archive_only(self.dest, history)
        with self.assertRaises(ValueError):
            portfolio.receipt_copy(self.receipt.parent, record)
        self.assertEqual(batch.load(history)["zip_sha256"], "0" * 64)
        self.replay.assert_called_once()

    def test_page_counts_and_incomplete_replay_block_publication(self):
        self.source.return_value = {"rows": [1, 1], "short": [1, 2]}
        with self.assertRaisesRegex(ValueError, "物理分页"):
            self.invoke()
        self.replay.assert_not_called()
        self.source.return_value = {"rows": [1], "short": [1]}
        self.replay.return_value = {"replay": []}
        with self.assertRaisesRegex(ValueError, "场景"):
            self.invoke()
        for path in (self.dest, self.receipt, self.pending):
            self.assertFalse(path.exists())

    def test_replay_receives_only_approved_app_and_exact_sample_bytes(self):
        row = self.rows["a"]
        name, data = "两件.json", b'{"count": 2}\n'
        sample = v.store(row["case"], "samples/" + name, b'{"count":2}')
        row["proof"]["samples"] = {name: sha256(data).hexdigest()}
        batch.save(row["case"] / "probe.json", row["proof"])
        row["scenes"][0]["steps"] = [
            {
                "action": "download",
                "save_as": "saved",
                "suffix": ".json",
                "sample": {"name": name, "instruction": "导入并核对两件。"},
                "verify": {
                    "format": "json",
                    "expect": [{"path": ["count"], "value": 2}],
                },
            }
        ]
        row["scenes"][1]["steps"] = [{"action": "upload", "from_download": "saved"}]
        row["summary"]["transitions"] = [{"slot": "saved"}]
        # The numeric value matches, but the bytes differ from the probe.
        with self.assertRaisesRegex(ValueError, "样例已变化"):
            self.invoke()
        self.replay.assert_not_called()
        sample.write_bytes(data)

        def check(root, entry, scenes, *, supplied, transitions):
            self.assertEqual(supplied, {"saved": data})
            self.assertEqual(transitions, row["summary"]["transitions"])
            self.assertEqual(scenes, row["scenes"])
            self.assertEqual(list(root.iterdir()), [root / entry])
            self.assertEqual(batch.digest(root / entry), row["proof"]["files"][entry])
            return self.replay.return_value

        self.replay.side_effect = check
        self.invoke()
        self.replay.assert_called_once()
        with zipfile.ZipFile(self.dest) as z:
            path = portfolio.ROOT + v.label(row, 1) + "/" + v.EXAMPLES + name
            self.assertEqual(z.read(path), data)


class OfflineChecks(unittest.TestCase):
    def test_archive_rejects_other_roots_unsafe_names_duplicates_and_links(self):
        root = portfolio.ROOT
        symlink = zipfile.ZipInfo(root + "link")
        symlink.create_system = 3
        symlink.external_attr = (stat.S_IFLNK | 0o777) << 16
        for other in (
            "other/file",
            root + "../outside",
            root + "old.ZIP",
            root + "ITEM",
            symlink,
        ):
            with self.subTest(other=other), BytesIO() as buf:
                with zipfile.ZipFile(buf, "w") as z:
                    z.writestr(root + "item", b"one")
                    z.writestr(other, b"two")
                with zipfile.ZipFile(buf) as z, self.assertRaises(ValueError):
                    portfolio.scan(z)

    def test_offline_references_must_resolve_to_existing_pages_or_anchors(self):
        pdf = "文档/程序 #1.pdf"
        files = {v.COVER, v.LIBRARY, pdf}
        page = "文档/程序%20%231.pdf#page="
        library = b'<a id="ref" href="https://example.org/doc">ok</a>'
        pages = {
            v.COVER: f'<a href="{v.LIBRARY}#ref"></a><a href="{page}2"></a>'.encode(),
            v.LIBRARY: library,
        }
        portfolio.references(files, pages, {pdf: 2})
        for bad in (
            page + "0",
            page + "3",
            page + "x",
            v.LIBRARY + "#wrong",
            "missing",
            "%2Fabs",
            "..%5Cout",
            "https://example.org/doc",
            "//example.org/doc",
        ):
            pages[v.COVER] = f'<a href="{bad}"></a>'.encode()
            with self.subTest(href=bad), self.assertRaises(ValueError):
                portfolio.references(files, pages, {pdf: 2})
        for raw in (
            b'<img src="https://example.org/img">',
            b'<b id="x"></b><i id="x"></i>',
        ):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                portfolio.references(files, {v.LIBRARY: raw}, {})
