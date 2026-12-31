"""Recovery must reproduce the exported business result for the same backup."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import recovery
import replay
import scope_review


def scenario():
    backup = {
        "action": "download",
        "selector": "#save",
        "suffix": ".json",
        "save_as": "boxes",
        "verify": {"format": "json", "expect": [{"path": ["qty"], "value": 6}]},
        "sample": {"name": "六箱.json", "instruction": "导入六箱，核对共 12 件。"},
    }
    scenes = [
        {
            "file": "save.png",
            "flow": "计算",
            "features": ["输入箱数", "计算件数", "导出备份"],
            "steps": [
                {"action": "reload"},
                {"action": "fill", "selector": "#qty", "value": "6"},
                backup,
            ],
            "checks": [{"selector": "#result", "text": "12 件"}],
        },
        {
            "file": "change.png",
            "flow": "校验",
            "features": ["修改箱数", "禁止负数", "错误反馈"],
            "steps": [{"action": "fill", "selector": "#qty", "value": "-1"}],
            "checks": [
                {"selector": "#result", "contains": "请输入非负数"},
                {"selector": "#status", "text": "等待导入"},
            ],
        },
        {
            "file": "restore.png",
            "flow": "备份",
            "features": ["重新导入", "核对件数"],
            "steps": [
                {"action": "upload", "selector": "#file", "from_download": "boxes"}
            ],
            "checks": [
                {"selector": "#result", "contains": "12 件"},
                {"selector": "#status", "text": "导入完成"},
            ],
        },
    ]
    cases = [
        {
            "scene": "save.png",
            "kind": "复算",
            "observe": "12 件",
            "why": "6 箱，每箱 2 件。",
        },
        {
            "scene": "change.png",
            "kind": "异常",
            "observe": "请输入非负数",
            "why": "拒绝负数。",
        },
        {
            "scene": "restore.png",
            "kind": "恢复",
            "observe": "12 件",
            "why": "核对原件数。",
        },
    ]
    return scenes, {"cover": "save.png", "cases": cases}


def transitions(scenes, facts):
    replay.check_plan(scenes, [f for s in scenes for f in s["features"]])
    return scope_review.workflows(scenes, facts)["transitions"]


class RecoveryEvidence(unittest.TestCase):
    def test_retyping_before_or_after_upload_is_not_a_restore(self):
        for position in (0, 1):
            scenes, facts = scenario()
            scenes[-1]["steps"].insert(
                position, {"action": "fill", "selector": "#qty", "value": "6"}
            )
            with (
                self.subTest(position=position),
                self.assertRaisesRegex(ValueError, "独立回读"),
            ):
                transitions(scenes, facts)

    def test_another_slot_cannot_cover_the_distributed_sample(self):
        scenes, facts = scenario()
        backup = scenes[0]["steps"][-1]
        other = dict(backup, save_as="other")
        del other["sample"]
        scenes[0]["steps"].append(other)
        scenes.insert(
            2,
            {
                "file": "ignored.png",
                "flow": "备份",
                "features": ["重新导入"],
                "steps": [
                    {
                        "action": "upload",
                        "selector": "#unused",
                        "from_download": "boxes",
                    }
                ],
                "checks": [{"selector": "#result", "contains": "请输入非负数"}],
            },
        )
        scenes[-1]["steps"][0]["from_download"] = "other"
        self.assertEqual(set(replay.samples(scenes)), {"boxes"})
        with self.assertRaisesRegex(ValueError, "交接样例"):
            transitions(scenes, facts)
        other["sample"] = backup.pop("sample")
        self.assertEqual(set(replay.samples(scenes)), {"other"})
        self.assertEqual([t["slot"] for t in transitions(scenes, facts)], ["other"])

    def test_import_message_is_not_the_exported_result(self):
        scenes, facts = scenario()
        facts["cases"][-1]["observe"] = "导入完成"
        monitor = recovery.Monitor(transitions(scenes, facts))
        page = Mock()
        status = page.locator.return_value
        status.count.return_value = 1
        status.inner_text.return_value = "等待导入"
        with self.assertRaisesRegex(ValueError, "导出前业务结果不一致"):
            monitor.snapshot(page, "boxes")
        page.locator.assert_called_with("#status")

    def test_upload_must_start_from_the_changed_result(self):
        scenes, facts = scenario()
        monitor = recovery.Monitor(transitions(scenes, facts))
        page = Mock()
        field = page.locator.return_value
        field.count.return_value = 1
        field.inner_text.return_value = "12 件"
        monitor.snapshot(page, "boxes")
        field.inner_text.return_value = "请输入非负数"
        monitor.observe(page, scenes[1])
        field.inner_text.return_value = "12 件"
        with self.assertRaisesRegex(ValueError, "上传前已复原"):
            monitor.before_upload(page, scenes[2], "boxes")
        with self.assertRaisesRegex(ValueError, "未执行全部恢复核对"):
            monitor.finish()

    def test_full_result_must_match_even_when_substring_is_present(self):
        scenes, facts = scenario()
        page = Mock()
        field = page.locator.return_value
        field.count.return_value = 1
        for result in ("12 件", "112 件"):
            with self.subTest(result=result):
                monitor = recovery.Monitor(transitions(scenes, facts))
                field.inner_text.return_value = "12 件"
                monitor.snapshot(page, "boxes")
                field.inner_text.return_value = "请输入非负数"
                monitor.observe(page, scenes[1])
                monitor.before_upload(page, scenes[2], "boxes")
                field.inner_text.return_value = result
                if result == "12 件":
                    monitor.observe(page, scenes[2])
                    monitor.finish()
                else:
                    with self.assertRaisesRegex(ValueError, "未复原"):
                        monitor.observe(page, scenes[2])


PAGE = """<!doctype html><meta charset="utf-8">
<input id="qty" type="number"><input id="file" type="file">
<button id="save">导出</button><button id="undo">还原六箱</button>
<p id="result"></p><p id="status">等待导入</p>
<script>
const mode = "__MODE__";
const qty = document.querySelector("#qty");
function calculate() {
  document.querySelector("#result").textContent =
    qty.value < 0 ? "请输入非负数" : 2 * Number(qty.value) + " 件";
}
qty.oninput = calculate;
document.querySelector("#undo").onclick = () => { qty.value = 6; calculate(); };
document.querySelector("#save").onclick = () => {
  const a = document.createElement("a");
  a.download = "backup.json";
  const data = JSON.stringify({qty: Number(qty.value)});
  a.href = "data:application/json," + encodeURIComponent(data);
  a.click();
};
document.querySelector("#file").onchange = async event => {
  const saved = JSON.parse(await event.target.files[0].text());
  if (mode === "ok" || mode === "wrong") {
    qty.value = saved.qty + (mode === "wrong" ? 50 : 0);
    calculate();
  }
  document.querySelector("#status").textContent = "导入完成";
};
</script>"""


@unittest.skipUnless(os.getenv("SCB_TEST_CHROME") == "1", "需要 Playwright 与 Chrome")
class RecoveryBrowser(unittest.TestCase):
    def test_offline_download_change_and_read_back(self):
        for mode, reason in (
            ("ok", None),
            ("wrong", "未复原"),
            ("message", "导出前业务结果不一致"),
            ("undo", "上传前已复原"),
        ):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as td:
                root = Path(td).resolve()
                entry = root / "启动.html"
                entry.write_text(PAGE.replace("__MODE__", mode), encoding="utf8")
                scenes, facts = scenario()
                last = scenes[-1]
                if mode == "wrong":
                    last["checks"].append({"selector": "#result", "text": "112 件"})
                elif mode == "message":
                    facts["cases"][-1]["observe"] = "导入完成"
                    last["checks"][0] = {"selector": "#result", "text": "请输入非负数"}
                elif mode == "undo":
                    last["steps"].insert(0, {"action": "click", "selector": "#undo"})
                changes = transitions(scenes, facts)
                with patch.object(replay, "SIZES", [(1440, 900, 1)]):
                    # The ordinary replay accepts every fixture, including each fault.
                    result = replay.replay(root, entry.name, scenes)
                    self.assertEqual(len(result["replay"]), 3)
                    if reason:
                        with self.assertRaisesRegex(ValueError, reason):
                            replay.replay(root, entry.name, scenes, transitions=changes)
                    else:
                        result = replay.replay(
                            root, entry.name, scenes, transitions=changes
                        )
                        self.assertEqual(len(result["replay"]), 3)
