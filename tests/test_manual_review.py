"""Each finding needs both a triggering example and a valid counterexample."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import manual_review as mr


class ManualReview(unittest.TestCase):
    def setUp(self):
        self.chapter = {
            "title": "估算材料用量",
            "body": "输入 12，单击「测算」。结果显示 24 件。",
            "image": "a.png",
        }
        self.manual = {
            "intro": "本软件 V1.0 处理配料计划。",
            "requirements": "Windows 桌面双击启动.html 即可使用。",
            "features": "按订单计算材料。",
            "chapters": [self.chapter],
            "faq": "数量不合适时调整用量。",
            "glossary": "用量指本次所需材料数量。",
        }
        self.fields = {
            "软件简称": "小料",
            "编程语言": "HTML、JavaScript",
            "该软件的运行平台 / 操作系统": "Windows 11",
            "开发目的": "核算原材料需求",
            "软件的主要功能": "按份数汇总材料",
            "软件的技术特点": "按份数和系数相乘",
        }
        self.cfg = {
            "name": "小料测算软件",
            "version": "V1.0",
            "entry": "启动.html",
            "source": ["启动.html", "main.js"],
            "fields": self.fields,
            "manual": self.manual,
        }
        self.scene = {
            "file": "a.png",
            "steps": [{"action": "fill", "value": "12"}],
            "checks": [{"selector": "output", "text": "24 件"}],
        }

    def codes(self):
        return [item["code"] for item in mr.review(self.cfg, [self.scene])["findings"]]

    def test_M01_version(self):
        self.manual["intro"] = "本软件版本号为 V1.1。"
        self.assertIn("M01", self.codes())
        self.manual["intro"] = "小料 V1.0 基于引擎 V2.0。"
        self.assertNotIn("M01", self.codes())

    def test_M02_entry(self):
        self.manual["requirements"] = "双击旧版.html"
        self.assertIn("M02", self.codes())
        self.manual["intro"] = "解压后打开启动.html。"
        self.assertNotIn("M02", self.codes())

    def test_M03_platform(self):
        key = "该软件的运行平台 / 操作系统"
        self.fields[key] = "Linux"
        self.assertIn("M03", self.codes())
        self.fields[key] = "Ubuntu 和 Win11"
        self.assertNotIn("M03", self.codes())

    def test_M04_languages(self):
        self.cfg["source"].append("Calc.java")
        self.assertIn("M04", self.codes())
        self.fields["编程语言"] = "HTML、JS、Java"
        self.assertNotIn("M04", self.codes())

    def test_M05_distinct_fields(self):
        self.fields["开发目的"] = "按份数，汇总材料。"
        self.assertIn("M05", self.codes())
        self.fields["开发目的"] = "减少备料误差"
        self.assertNotIn("M05", self.codes())

    def test_M06_claim_scope(self):
        self.fields["软件的主要功能"] = "支持批量打印"
        self.assertIn("M06", self.codes())
        self.fields["软件的主要功能"] = "汇总用量，不支持批量打印"
        self.assertNotIn("M06", self.codes())

    def test_M07_heading(self):
        self.chapter["title"] = "第二章 操作说明"
        self.assertIn("M07", self.codes())
        self.chapter["title"] = "第二章 计算需用量"
        self.assertNotIn("M07", self.codes())

    def test_M08_reused_paragraph(self):
        text = "在桌面上打开应用后，向材料清单录入明细，点击测算并记录结果，总共12份。"
        self.chapter["body"] = text
        other = {
            "title": "生成报价",
            "body": text.replace("12", "25"),
            "image": "b.png",
        }
        self.manual["chapters"].append(other)
        self.assertIn("M08", self.codes())
        other["body"] = "选择批号，单击报价，页面显示各项明细及总金额。"
        self.assertNotIn("M08", self.codes())

    def test_M09_action(self):
        self.chapter["body"] = "此处显示测算结果。"
        self.assertIn("M09", self.codes())
        self.chapter["body"] = "填写数量后，结果显示在表格下方。"
        self.assertNotIn("M09", self.codes())

    def test_M10_result(self):
        self.chapter["body"] = "单击「测算」。"
        self.assertIn("M10", self.codes())
        self.chapter["body"] += "出现材料清单。"
        self.assertNotIn("M10", self.codes())

    def test_M11_sensory(self):
        self.chapter["body"] = "点击绿色按钮。"
        self.assertIn("M11", self.codes())
        self.chapter["body"] = "点击绿色的「测算」按钮。"
        self.assertNotIn("M11", self.codes())

    def test_M12_destructive(self):
        self.chapter["body"] = "点击清空数据，之后无法恢复。"
        self.assertIn("M12", self.codes())
        self.chapter["body"] = "请先备份。" + self.chapter["body"]
        self.assertNotIn("M12", self.codes())

    def test_M13_storage(self):
        self.manual["features"] = "当前浏览器可保存记录。"
        self.assertIn("M13", self.codes())
        self.manual["faq"] = "清理浏览器数据会丢失记录。"
        self.assertNotIn("M13", self.codes())

    def test_M14_crossref(self):
        self.manual["intro"] = "参阅第 ３ 章。"
        self.assertIn("M14", self.codes())
        self.manual["intro"] = "见第 1 章。"
        self.assertNotIn("M14", self.codes())

    def test_M15_online(self):
        self.cfg["handoff"] = "无需联网即可运行。"
        self.manual["requirements"] = "必须联网"
        self.assertIn("M15", self.codes())
        self.manual["requirements"] = "可离线运行"
        self.assertNotIn("M15", self.codes())

    def test_M16_inputs(self):
        self.scene["steps"][0]["value"] = "1200"
        self.assertIn("M16", self.codes())
        self.chapter["body"] = "输入 1,200.0 毫升。"
        self.assertNotIn("M16", self.codes())

    def test_M17_outputs(self):
        self.scene["checks"][0]["text"] = "¥ 71.40"
        self.assertIn("M17", self.codes())
        self.chapter["body"] = "显示 71.4 元。"
        self.assertNotIn("M17", self.codes())

    def test_M17_an_input_or_another_quantity_cannot_mask_a_wrong_amount(self):
        self.scene["checks"] = [{"text": "12"}, {"text": "24 件，−1,200.50 元"}]
        self.chapter["body"] = "输入 12，显示 24 件，1,200.50 元。"
        item = next(
            f
            for f in mr.review(self.cfg, [self.scene])["findings"]
            if f["code"] == "M17"
        )
        self.assertEqual(item["location"], "操作章节 1 · 检查 2")
        self.chapter["body"] = "输入 12，显示 24 件，-1200.5 元。"
        self.assertNotIn("M17", self.codes())
        self.chapter["body"] = "输入 12，显示 42 件，-1200.5 元。"
        self.assertIn("M17", self.codes())

    def test_native_checks_same_build_redacted_and_read_only(self):
        import batch
        from test_platform_review import PlatformReview

        fixture = PlatformReview()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture.cfg["fields"] = self.fields
        chapters = fixture.cfg["manual"]["chapters"]
        chapters[0]["body"] = "提交后显示西区改派成功。"
        chapters[1]["body"] = "纠正后显示东区派车成功。"
        chapters[2]["body"] = "输入 12，显示 42 件。"
        batch.save(fixture.case / "project.json", fixture.cfg)
        data = fixture.template()
        for n, value in enumerate(("东区派车成功", "西区改派成功", "24 件")):
            data["results"][f"测试{n}"]["observed"] = value
        batch.save(fixture.record, data)
        # A leftover web replay cannot override the explicit native evidence.
        (fixture.case / "scenes.json").write_text("not web", encoding="utf8")

        def files():
            return {p: p.read_bytes() for p in fixture.base.rglob("*") if p.is_file()}

        before = files()
        args = [str(fixture.case), "--platform", "--json"]
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(mr.main(args), 0)
        result = json.loads(output.getvalue())
        self.assertEqual(files(), before)
        self.assertEqual(result["matched"], 0)
        self.assertEqual(result["platform"]["matched"], 4)
        self.assertEqual(result["platform"]["comparable"], 1)
        findings = {f["code"]: f["location"] for f in result["findings"]}
        self.assertEqual(findings["M21"], "操作章节 3 · 实测模板 3")
        self.assertEqual(findings["M22"], "操作章节 1 与 2")
        for value in ("东区", "西区", "24 件", str(fixture.case)):
            self.assertNotIn(value, output.getvalue())
        (fixture.root / "辅助.dll").write_bytes(b"stale")
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(mr.main(args), 2)
        self.assertEqual(set(json.loads(output.getvalue())), {"error"})
        self.assertNotIn(str(fixture.case), output.getvalue())

    def test_native_one_way_reference_and_shared_reading_are_not_a_swap(self):
        self.chapter["body"] = "调整前显示待确认清单。"
        self.manual["chapters"].append(
            {"title": "重开清单", "image": "b.png", "body": "打开后仍显示待确认清单。"}
        )
        rows = {
            "one": {"image": "a.png", "observed": "待确认清单"},
            "two": {"image": "b.png", "observed": "待确认清单"},
        }
        for value in ("待确认清单", "变更后清单"):
            rows["one"]["observed"] = value
            result = mr._platform_review(self.cfg, {"results": rows}, rows)
            self.assertIn("M21", result["skipped"])
            self.assertFalse({"M21", "M22"} & {r["code"] for r in result["findings"]})

    def test_M18_formats(self):
        self.scene["steps"].append({"action": "download", "suffix": ".csv"})
        self.assertIn("M18", self.codes())
        self.chapter["body"] += "导出 CSV 清单。"
        self.assertNotIn("M18", self.codes())

    def test_M19_recovery(self):
        self.scene["checks"].append({"selector": "#ok", "enabled": False})
        self.assertIn("M19", self.codes())
        self.chapter["body"] += "无效时请修改份数后重试。"
        self.assertNotIn("M19", self.codes())

    def test_M20_shortcut(self):
        self.scene["steps"].append({"action": "key", "value": "Control+S"})
        self.assertIn("M20", self.codes())
        self.chapter["body"] += "按 Ctrl + S 保存。"
        self.assertNotIn("M20", self.codes())

    def test_skipped_when_no_scene(self):
        result = mr.review(self.cfg)
        self.assertEqual(result["matched"], 0)
        self.assertEqual(len(result["skipped"]), 5)
        self.assertEqual(len(result["checked"]), 15)
        unmatched = mr.review(self.cfg, [dict(self.scene, file="else.png")])
        self.assertEqual(unmatched, result)

    def test_read_only_cli(self):
        with tempfile.TemporaryDirectory(prefix="核对 文件") as temp:
            base = Path(temp)
            (base / "project.json").write_text(
                json.dumps(self.cfg), encoding="utf-8-sig"
            )
            (base / "scenes.json").write_text(json.dumps([self.scene]), encoding="utf8")
            before = {p.name: p.read_bytes() for p in base.iterdir()}
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                self.assertEqual(mr.main([temp, "--json"]), 0)
            data = json.loads(buffer.getvalue())
            self.assertEqual(len(data["checked"]), 20)
            self.assertEqual(data["matched"], 1)
            self.assertEqual(data["findings"], [])
            self.assertEqual(before, {p.name: p.read_bytes() for p in base.iterdir()})
            (base / "scenes.json").write_text("not-json", encoding="utf8")
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(mr.main([temp, "--json"]), 2)
            self.assertIn("error", json.loads(output.getvalue()))
            self.assertNotIn(temp, output.getvalue())

    def test_findings_not_legal_gate(self):
        self.chapter["body"] = "点击绿色按钮。"
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "project.json").write_text(
                json.dumps(self.cfg), encoding="utf8"
            )
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(mr.main([temp]), 0)
            self.assertIn("M11", output.getvalue())
            self.assertIn("跳过", output.getvalue())


if __name__ == "__main__":
    unittest.main()
