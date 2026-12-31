"""Synthetic inputs are only for checking the batch engine."""

import contextlib
from argparse import Namespace
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

from PIL import Image, ImageDraw

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import batch


class PipelineTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.work = self.base / "work"

    def create(self, key="p1"):
        root = self.base / ("项目 " + key)
        root.mkdir()
        (root / "src").mkdir()
        (root / "src" / "program.foo").write_text(
            "print('单元测试 " + key + "')", encoding="utf8"
        )
        (root / "启动.exe").write_bytes(b"not an executable")
        (root / ".env").write_text("EXAMPLE=do-not-ship", encoding="utf8")
        (root / "用户.sqlite").write_bytes(b"must never be copied")
        with contextlib.redirect_stdout(io.StringIO()):
            batch.init(
                Namespace(
                    root=root,
                    work=self.work,
                    id=key,
                    name="测试项目 " + key,
                    version="V1.0",
                )
            )
        case = self.work / "cases" / key
        config = batch.load(case / "project.json")
        pic = Image.new("RGB", (800, 450), "white")
        ImageDraw.Draw(pic).rectangle((40, 40, 500, 290), fill="gray")
        pic.save(case / "images" / "01.png")
        config.update(
            entry="启动.exe", source=["src/program.foo"], selection=["src/program.foo"]
        )
        config["checks"].update(
            tested_build_sha256=batch.digest(root / "启动.exe"),
            rule_review="test",
            smoke_test="test",
            development_record="test",
        )
        config["fields"].update(
            软件分类="测试",
            编程语言="test",
            开发目的="test",
            软件的主要功能="测试数据" * 130,
            软件的技术特点="test",
        )
        config["fields"]["面向领域 / 行业"] = "test"
        config["manual"].update(
            intro="test",
            features="test",
            requirements="test",
            faq="test",
            glossary="test",
        )
        config["manual"]["chapters"][0].update(
            title="example", body="测试", evidence="src/program.foo"
        )
        batch.save(case / "project.json", config)
        return case, config

    def build(self, only=None):
        with contextlib.redirect_stdout(io.StringIO()):
            result = batch.run(
                Namespace(mode="draft", only=only, work=self.work, force=False)
            )
        return result, {
            r["project"]: r["status"] for r in batch.load(self.work / "last-run.json")
        }

    def test_invalid_case_does_not_block_next_or_retry(self):
        a, cfg = self.create()
        b, _ = self.create("p2")
        batch.save(a / "project.json", dict(cfg, entry="missing"))
        self.assertEqual(self.build(), (1, {"p1": "blocked", "p2": "built"}))
        batch.save(a / "project.json", cfg)
        self.assertEqual(self.build(), (0, {"p1": "built", "p2": "unchanged"}))
        self.assertEqual(self.build(["p2"]), (0, {"p2": "unchanged"}))
        (b / "images" / "01.png").write_bytes(b"invalid PNG")
        self.assertEqual(self.build(), (1, {"p1": "unchanged", "p2": "blocked"}))

    def test_handoff_excludes_profile_and_template(self):
        for key, bad in [
            ("manual", {"chapters": [{"body": "【截图预留 01】"}]}),
            ("fields", {"软件的主要功能": "适配 {{软件名称}}"}),
            ("checks", {"smoke_test": "在 /home/example/code/ 启动"}),
            ("handoff", r"打开 D:\Users\example\app"),
        ]:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                batch.check_handoff({key: bad})
        batch.check_handoff({"handoff": "在软件本体中双击启动，数据保存在本机"})

    def test_package_privacy_and_layout(self):
        case, cfg = self.create()
        self.assertIn(
            "src/program.foo", batch.load(case / "inventory.json")["程序候选"]
        )
        self.assertEqual(self.build()[0], 0)
        archive = self.work / "草稿包/p1.zip"
        self.assertEqual(batch.verify(archive), "测试项目 p1 V1.0")
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(len({n.split("/")[1] for n in z.namelist()}), 3)
            self.assertFalse(
                any(
                    n.endswith((".env", ".sqlite", ".zip", ".docx"))
                    for n in z.namelist()
                )
            )
            self.assertEqual(
                z.read("p1_V1.0/02_软件本体/src/program.foo"),
                (Path(cfg["root"]) / "src/program.foo").read_bytes(),
            )
            variables = json.loads(z.read("p1_V1.0/03_中间材料/权属与经办变量.json"))
            self.assertFalse(any(variables["登记字段"].values()))
            self.assertFalse(
                any(str(self.base).encode() in z.read(n) for n in z.namelist())
            )

    def test_tampered_bundle_never_overwritten(self):
        self.create()
        self.build()
        out = self.work / "草稿包/p1.zip"
        out.write_bytes(b"user edit")
        self.assertEqual(self.build()[0], 1)
        self.assertEqual(out.read_bytes(), b"user edit")

    def test_changes_require_validation(self):
        case, cfg = self.create()
        self.build()
        cfg["manual"]["intro"] = "new"
        batch.save(case / "project.json", cfg)
        self.assertEqual(self.build()[1], {"p1": "built"})
        (Path(cfg["root"]) / cfg["entry"]).write_bytes(b"other build")
        self.assertEqual(self.build()[1], {"p1": "blocked"})

    def test_path_and_sensitive_files(self):
        case, cfg = self.create()
        for candidate in [
            "../program",
            "C:/private",
            "/abs",
            "src\\escape",
            "src//file",
            ".env",
            "用户.sqlite",
            "CON.txt",
            "private.pem",
            "app.LOG",
            "credentials.json",
            "node_modules/a",
        ]:
            with self.subTest(path=candidate), self.assertRaises((ValueError, OSError)):
                batch.checked(Path(cfg["root"]), candidate)
        for bad in ["../x", "CON", "A", "..", "x/y"]:
            with self.assertRaises(ValueError):
                batch.slug(bad)

    def test_bad_candidates_and_private_fields(self):
        case, cfg = self.create()
        for change in (
            dict(runtime=[".env"]),
            dict(runtime=["src/program.foo"]),
            dict(fields={"著作权人": "demo"}),
        ):
            batch.save(case / "project.json", dict(cfg, **change))
            self.assertEqual(self.build()[0], 1)

    def test_duplicate_screens(self):
        case, cfg = self.create()
        cfg["manual"]["chapters"] *= 2
        batch.save(case / "project.json", cfg)
        self.assertEqual(self.build()[0], 1)

    def test_pagination(self):
        for n in [1, 3245, 3246, 3299, 3300, 3301, 5632]:
            lines = [str(x) for x in range(n)]
            chunks, trace = batch.select({"a": lines}, ["a"])
            self.assertEqual(trace[0]["end"], n)
            self.assertEqual(chunks[0][2], lines if n <= 3245 else lines[:1650])
            if 3245 < n < 3300:
                self.assertEqual(chunks[0][2] + chunks[1][2], lines)
                self.assertEqual(chunks[1][1], 31)
            if n >= 3300:
                self.assertEqual(chunks[1][2], lines[-1650:])
                self.assertEqual(chunks[1][1], 31)
        with self.assertRaises(ValueError):
            batch.select({"a": ["x"], "b": ["y"]}, ["a"])
        self.assertEqual(list(batch.wrap("中" * 45 + "a")), ["中" * 45, "a"])

    def test_source_entry_and_tamper_detection(self):
        case, cfg = self.create()
        cfg["entry"] = cfg["source"][0]
        cfg["checks"]["tested_build_sha256"] = batch.digest(
            Path(cfg["root"]) / cfg["entry"]
        )
        batch.save(case / "project.json", cfg)
        self.assertEqual(self.build()[0], 0)
        archive = self.work / "草稿包/p1.zip"
        with zipfile.ZipFile(archive, "a") as z:
            z.writestr("p1_V1.0/03_中间材料/injected.txt", b"not approved")
        with self.assertRaises(ValueError):
            batch.verify(archive)

    def test_plan_excludes_skill_and_workspace(self):
        self.create("demo")
        for name in (
            "skills/software-copyright-batch",
            "release/skills/software-copyright-batch",
        ):
            marker = self.base / name / "SKILL.md"
            marker.parent.mkdir(parents=True)
            marker.touch()
        self.assertEqual([r["目录"] for r in batch.plan(self.base)], ["项目 demo"])

    def test_plan_distinguishes_launcher_from_embedded_python(self):
        folder = self.base / "app"
        runtime = folder / "runtime"
        runtime.mkdir(parents=True)
        (runtime / "python.exe").touch()
        (runtime / "lib.py").write_text("package")
        (folder / "双击启动.cmd").write_text("runtime\\python.exe app.py")
        row = batch.plan(self.base)[0]
        self.assertEqual(row["程序入口候选"], ["双击启动.cmd"])
        self.assertEqual(row["源码候选数"], 1)
        self.assertEqual(
            batch.checked(folder, "runtime/python.exe"), runtime / "python.exe"
        )

    def test_plan_is_read_only(self):
        folder = self.base / "project"
        folder.mkdir()
        (folder / "brief.md").write_text("example")
        report = batch.plan(self.base)
        self.assertEqual(report[0]["源码候选数"], 0)
        self.assertEqual(len(list(folder.iterdir())), 1)


if __name__ == "__main__":
    unittest.main()
