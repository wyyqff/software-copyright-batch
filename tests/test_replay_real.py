"""Opt in to a real offline Chrome session with SCB_TEST_CHROME=1."""

from pathlib import Path
import os
import sys
import tempfile
import unittest

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import replay


@unittest.skipUnless(os.getenv("SCB_TEST_CHROME") == "1", "需要 Playwright 与 Chrome")
class RealReplay(unittest.TestCase):
    def test_fresh_context_export_and_rejection(self):
        with tempfile.TemporaryDirectory(prefix="中文 临时 ") as td:
            root = Path(td).resolve()
            entry = "启动.html"
            (root / entry).write_text(
                """<!doctype html><meta charset="utf-8">
            <input type="number" value="1"><button>存档</button><output></output>
            <a download="ledger.csv" href="data:text/csv,42">下载</a>
            <script>
            document.querySelector('button').onclick=()=>{
              localStorage.value=Number(document.querySelector('input').value)*2;
              document.querySelector('output').textContent=localStorage.value;
            };
            document.querySelector('output').textContent=localStorage.value || '空';
            </script>""",
                encoding="utf8",
            )
            scenes = [
                dict(
                    file="one.png",
                    flow="初始",
                    features=["隔离"],
                    steps=[dict(action="reload")],
                    checks=[dict(selector="output", text="空")],
                ),
                dict(
                    file="two.png",
                    flow="计数",
                    features=["倍增"],
                    steps=[
                        dict(action="fill", selector="input", value="21"),
                        dict(action="click", selector="button"),
                    ],
                    checks=[dict(selector="output", text="42")],
                ),
                dict(
                    file="three.png",
                    flow="导出",
                    features=["导出"],
                    steps=[
                        dict(action="reload"),
                        dict(
                            action="download",
                            selector="a",
                            suffix=".csv",
                            contains="42",
                        ),
                    ],
                    checks=[dict(selector="output", text="42")],
                ),
            ]
            replay.check_plan(scenes, ["隔离", "倍增", "导出"])
            case = root / "case"
            case.mkdir()
            proof = replay.replay(root, entry, scenes, case)
            self.assertEqual(len(proof["proof"]), len(replay.SIZES) * 3)
            scenes[-1]["steps"][-1]["contains"] = "wrong"
            with self.assertRaisesRegex(ValueError, "下载文件缺失"):
                replay.replay(root, entry, scenes)
