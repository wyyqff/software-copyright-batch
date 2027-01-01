"""The same shell gets attention only with independent signs of repeated design."""

from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from test_product_flow import ready_spec, call
import batch
import research_review


class Family(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.base = Path(td.name).resolve()
        plan, _, spec, _ = ready_spec(self.base)
        self.plan, self.spec = plan, spec
        self.peer = self.base / "plans/different/spec.json"
        self.prior = deepcopy(spec["visual"])
        self.prior["options"][1]["grid"] = "按钮 按钮 / 主区 主区"

    def flags(self, prior=None):
        batch.save(
            self.peer, dict(edition=4, data="独立任务", visual=prior or self.prior)
        )
        rows = research_review.review(self.base, "alpha")
        return [x for x in rows["findings"] if x["code"] == "R23"]

    def test_recolored_mirrored_workspace_with_matching_controls(self):
        self.prior["color"] = "完全改变了强调色和背景"
        flags = self.flags()
        self.assertEqual(len(flags), 1)
        self.assertEqual(flags[0]["where"], "different")
        self.assertNotIn(self.prior["feedback"], str(flags))
        self.assertIn("R23", call("design", self.base, "--id", "alpha")[1])

    def test_repeated_page_value_despite_renaming_and_color_change(self):
        self.prior["feedback"] = "回车打开分组"
        self.prior["type"] = "新的字号"
        self.prior["pages"] = dict(
            zip(("新页面一", "新页面二"), self.prior["pages"].values())
        )
        self.assertEqual(len(self.flags()), 1)

    def test_conventional_layout_or_shared_font_alone_is_not_suspicious(self):
        self.prior.update(
            pages={"核价": "合计金额与结算明细"}, feedback="核价后列出异常订单"
        )
        self.assertEqual(self.flags(), [])
        other = deepcopy(self.spec["visual"])
        other["choice"] = 1
        self.assertEqual(self.flags(other), [])

    def test_legacy_and_incomplete_sibling_do_not_stop_design(self):
        self.prior["choice"] = 0
        self.assertEqual(self.flags(), [])
        self.assertEqual(call("design", self.base, "--id", "alpha")[0], 0)
        self.assertEqual(self.flags({"pages": {}}), [])
