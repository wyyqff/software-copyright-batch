"""Interface tests. Run the real upstream preflight with SCB_TEST_MATERIALS set."""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import materials_bridge as mb


class BridgeTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        base = Path(work.name).resolve()
        self.root = base / "单元 项目"
        self.case = base / "批次/cases/tool"
        self.root.mkdir()
        self.case.mkdir(parents=True)
        (self.root / "button.js").write_text(
            "function count(items){return items.length}", encoding="utf8"
        )
        self.cfg = {
            "root": str(self.root),
            "name": "计数单元测试软件",
            "version": "V1.0",
            "source": ["button.js"],
            "fields": {
                "开发目的": "单元测试",
                "面向领域 / 行业": "测试",
                "软件的主要功能": "仅用于校验业务理解脚本长度限制的合成文字。" * 30,
                "软件的技术特点": "按列表元素数量计数",
                "软件分类": "应用软件",
            },
            "manual": {
                "intro": "测试用计数器",
                "chapters": [
                    {
                        "title": "计数",
                        "evidence": "button.js",
                        "body": "对列表中的元素计数。",
                        "image": "01.png",
                    }
                ],
            },
        }
        self.extra = {
            "target_users": ["开发人员"],
            "core_value": "验证条目数量",
            "operation_flow": ["输入列表", "查看数量"],
            "system_requirements": [
                {"item": "浏览器", "minimum": "支持脚本", "recommended": "当前版本"}
            ],
            "faq": [{"question": "不输入时显示什么？", "answer": "计数为零。"}],
            "glossary": [{"term": "条目", "definition": "列表中的一项。"}],
            "modules": {
                "计数": {
                    "purpose": "计数",
                    "usage": "核对清单",
                    "entry": "清单",
                    "visible_elements": ["清单"],
                    "operation_steps": ["输入条目"],
                    "validation_rules": [],
                    "feedback": ["显示数量"],
                }
            },
        }
        mb.save(self.case / "project.json", self.cfg)
        mb.save(self.case / "business.json", self.extra)

    def test_model_reuses_verified_chapter_and_rejects_extra(self):
        data = mb.model_context(self.cfg, self.extra)
        self.assertEqual(data["manual_modules"][0]["evidence"], ["button.js"])
        self.assertNotIn("user_confirmed", data)
        self.extra["modules"]["其他"] = {}
        with self.assertRaises(ValueError):
            mb.model_context(self.cfg, self.extra)

    def test_wrong_skill_version_before_execution(self):
        skill = self.case / "SKILL.md"
        skill.write_text(
            '---\nname: software-copyright-materials\nmetadata:\n  version: "2.7"\n---',
            encoding="utf8",
        )
        with self.assertRaisesRegex(ValueError, "2.5"):
            mb.locate(skill)

    def test_stop_code_prevents_next_subprocess(self):
        result = subprocess.CompletedProcess(
            [], 0, stdout="STOP_FOR_USER\nNEXT_ACTION: Test\n"
        )
        with (
            patch.object(mb, "locate", return_value=self.root),
            patch.object(mb.subprocess, "run", return_value=result) as call,
            contextlib.redirect_stdout(io.StringIO()) as log,
        ):
            rc = mb.main(["collect", str(self.case)])
        self.assertEqual(rc, 3)
        self.assertEqual(log.getvalue(), result.stdout)
        self.assertEqual(call.call_count, 1)
        self.assertEqual(call.call_args.kwargs["cwd"], self.case)

    def test_confirmation_cannot_be_a_flag(self):
        p = self.case / "gate.json"
        mb.save(
            p,
            {
                "user_confirmed": True,
                "confirmed_at": "2026-01-01",
                "confirmed_content_sha256": "stale",
            },
        )
        self.assertFalse(mb.confirmed(p, "user_confirmed"))

    @unittest.skipUnless(
        os.getenv("SCB_TEST_MATERIALS"), "需显式选择本机上游 2.5 和 OfficeCLI 1.0.151"
    )
    def test_real_bridge_reaches_review_then_stops(self):
        cli = [str(self.case), "--skill", os.environ["SCB_TEST_MATERIALS"]]
        with contextlib.redirect_stdout(io.StringIO()) as log:
            self.assertEqual(mb.main(["collect", *cli]), 0, log.getvalue())
            self.assertEqual(mb.main(["business", *cli]), 3, log.getvalue())
            self.assertEqual(mb.main(["resume", *cli]), 3, log.getvalue())
        self.assertIn("STOP_FOR_USER", log.getvalue())
        draft = self.case / mb.OUTPUT / "草稿"
        self.assertFalse(mb.load(draft / "业务理解.json")["user_confirmed"])
        self.assertFalse((draft / "代码文件选择.json").exists())
        self.assertFalse((self.case / mb.OUTPUT / "正式资料").exists())
        (self.root / "button.js").write_text("changed", encoding="utf8")
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(mb.main(["resume", *cli]), 1)
        self.assertIn("变更", err.getvalue())


if __name__ == "__main__":
    unittest.main()
