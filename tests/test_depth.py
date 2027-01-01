"""Read-only advice using tiny anonymous action and observation sequences."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
from capabilities import depth_review


def advice(scenes=None, **rule):
    spec = {"edition": 4, "capabilities": {}, "benchmarks": [{"flow": "备货", **rule}]}
    return " ".join(depth_review(spec, scenes))


def scene(n, steps, **checks):
    return {
        "file": f"{n}.png",
        "flow": "备货",
        "steps": steps,
        "checks": [{"selector": "#" + k, "text": v} for k, v in checks.items()],
    }


def fill(control, value):
    return {"action": "fill", "selector": "#" + control, "value": value}


class DepthHints(unittest.TestCase):
    def test_joint_echo_and_masked_result(self):
        items = [
            scene(
                1,
                [fill("amount", "217"), fill("limit", "125")],
                quantity="订货 217 件",
                limitInfo="上限 125.0 件",
            )
        ]
        copy = deepcopy(items)
        hint = advice(items)
        self.assertIn("回显", hint)
        self.assertNotIn("217", hint)
        self.assertNotIn("amount", hint)
        self.assertEqual(items, copy)
        items[0]["checks"].append({"selector": "#stock", "text": "余 92 件"})
        self.assertIn("掩盖", advice(items))
        self.assertIn("翻转", advice(failure_ref="private"))

    def test_isolate_one_input_and_demand_a_consequence(self):
        rule = {
            "base": "1.png",
            "changed": "2.png",
            "input": "#limit",
            "result": "#stock",
        }
        items = [
            scene(1, [fill("limit", "12")], stock="余 15 件"),
            scene(2, [fill("limit", "13")], stock="余 14 件"),
        ]
        self.assertFalse(advice(items, contrast=rule))
        items[1]["checks"][0]["text"] = "余 15 件"
        self.assertIn("下游", advice(items, contrast=rule))
        items[0]["checks"][0]["text"] = "限 12 件"
        items[1]["checks"][0]["text"] = "限 13 件"
        self.assertIn("回显", advice(items, contrast=rule))
        items[1]["checks"][0]["text"] = "余 14 件"
        items[1]["steps"].append(fill("qty", "27"))
        self.assertIn("固定", advice(items, contrast=rule))

    def test_old_file_and_non_file_decisions(self):
        rule = {
            "base": "2.png",
            "changed": "3.png",
            "rejected": "4.png",
            "result": "#active",
            "verdict": "#status",
        }
        compare = {"action": "upload", "selector": "#compare", "from_download": "saved"}
        items = [
            scene(
                1,
                [
                    {
                        "action": "download",
                        "selector": "#export",
                        "save_as": "saved",
                        "verify": {"format": "json", "required": ["items"]},
                    }
                ],
                active="原单",
            ),
            scene(2, [compare], active="原单", status="可接收"),
            scene(3, [{"action": "click", "selector": "#revise"}], active="新单"),
            scene(4, [compare], active="新单", status="批次不符"),
        ]
        self.assertIn("重读旧件", advice(items[:3]))
        self.assertFalse(advice(items, contrast=rule))
        items[-1]["steps"] = [dict(compare, from_download="other")]
        self.assertIn("同一份", advice(items, contrast=rule))
        for i in (1, 3):
            items[i]["steps"] = [{"action": "click", "selector": "#submit"}]
        self.assertFalse(advice(items, contrast=rule))
        items[3]["checks"][1]["text"] = "可接收"
        self.assertIn("不同结论", advice(items, contrast=rule))
        items[3]["checks"][0]["text"] = "原单"
        self.assertIn("仍保持", advice(items, contrast=rule))
