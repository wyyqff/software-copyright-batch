"""One synthetic batch, including the tie and the first strict saving."""

from pathlib import Path
import tempfile
import unittest

from test_discovery import case_brief
from test_capabilities import valid_case
import batch
import discovery
import flow


class Adoption(unittest.TestCase):
    def test_setup_can_reverse_a_per_item_win(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            plan, brief = case_brief(work)
            spec, scenes = valid_case()
            spec.update(topic="调班", method="4.1")
            brief["topics"][0].update(name="调班", opportunity="临时调班后检票口未同步")
            trial = brief["trials"].pop("转写")
            trial.update(
                task=spec["benchmarks"][0]["action"],
                sample=spec["benchmarks"][0]["initial"],
                object="发车班次",
                rule="检票口随班次更新",
                output="检票安排",
                evidence="同一排班表逐笔修改与联动调整的操作对照",
                after=4,
                gain=1,
            )
            brief["trials"]["调班"] = trial
            for uses, old, new, choice in (
                (2, 12, 16, "编校"),
                (4, 24, 24, "编校"),
                (5, 30, 28, "调班"),
            ):
                trial["switching"] = dict(
                    uses=uses,
                    before_setup=0,
                    after_setup=8,
                    basis=f"交接单内 {uses} 份共用同一列映射，逐项映射八次",
                )
                batch.save(plan / "brief.json", brief)
                report = flow.rank(work, plan, preview=True, explain=True)
                self.assertEqual(report["recommended"], choice)
                item = report["candidates"][0]
                estimate = item["switching"]
                self.assertEqual(estimate["before_total"], old)
                self.assertEqual(estimate["after_total"], new)
                self.assertEqual(estimate["net_saved"], old - new)
                self.assertEqual(estimate["first_saving_use"], 5)
                self.assertEqual(estimate["max_after_setup"], 2 * uses - 1)
                self.assertNotIn("交接单", str(report))
                self.assertNotIn("switching", report["candidates"][1])
                self.assertEqual(flow.rank(work, plan), choice)
                self.assertEqual(flow.current(plan), choice)

            locked = batch.load(plan / "decision.json")["agreement"]
            self.assertEqual(locked["switching"], trial["switching"])
            self.assertEqual(discovery.step_target(locked), 4)
            row = dict(
                scene="04.png", observed=4, result="早班", record="按已映射样本复走"
            )
            projected = discovery.verify_result(brief, spec, {"advantage": row}, scenes)
            self.assertEqual(projected, estimate)
            # Five steps still meet the one-step goal, but lose three over this batch.
            row["observed"] = 5
            scenes[0]["steps"].append(dict(action="click", selector="#confirm"))
            with self.assertRaisesRegex(ValueError, "实测.*预计.*30.*33"):
                discovery.verify_result(brief, spec, {"advantage": row}, scenes)
            batch.save(plan / "spec.json", spec)
            trial["switching"]["uses"] = 50
            batch.save(plan / "brief.json", brief)
            with self.assertRaisesRegex(ValueError, "约定|基线"):
                flow.rank(work, plan)
            trial["switching"]["basis"] = "待核实"
            with self.assertRaisesRegex(ValueError, "依据"):
                discovery.measured(trial, 4)
