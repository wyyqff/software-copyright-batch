"""Test only declarations. Matching a string never grants permission to use a work."""

import sys
from pathlib import Path
import unittest

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import scope_review as sr


def record(**changes):
    fields = dict(
        audience="requester",
        include_source=True,
        basis="受托仅交回本地运行副本及其源码",
        third_party=[],
    )
    fields.update(changes)
    return fields


def check(row, assets=None, history="未使用外部代码、素材。"):
    sr.distribution({"license_review": history}, {"runtime": assets or []}, row)


class Licensing(unittest.TestCase):
    def test_scope_requires_authorized_source(self):
        check(record())
        for changes in (
            dict(audience="public"),
            dict(audience="authorized_recipient"),
            dict(include_source=False),
            dict(include_source=1),
            dict(basis="禁止提供源代码"),
            dict(basis="待核实"),
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                check(record(**changes))
        check(record(audience="authorized_recipient", scope="set-n1"))
        with self.assertRaises(ValueError):
            check(record(audience="authorized_recipient", scope="private/address"))

    def test_unresolved_license_not_saved_by_passing_evidence(self):
        asset = {
            "file": "chart.js",
            "license": "MIT",
            "evidence": "附授权原文与署名，已核版本和文件摘要。",
        }
        check(record(third_party=[asset]), ["chart.js"])
        for bad in (
            "无授权",
            "未授权",
            "未知",
            "待核实",
            "仅供研究，不得再分发",
            "待确认",
            "暂无许可证",
            "unknown",
            "Unlicensed",
            "禁止交付源码",
            "NOASSERTION",
            "未获授权的原文件已移除",
            "no redistribution",
            "MIT，授权范围未明",
        ):
            for key in ("license", "evidence"):
                with (
                    self.subTest(bad=bad, key=key),
                    self.assertRaisesRegex(ValueError, "第三方"),
                ):
                    check(record(third_party=[dict(asset, **{key: bad})]), ["chart.js"])

    def test_past_removal_does_not_authorize_a_second_asset(self):
        for note in (
            "未获授权的原文件已移除，剩余均为本团队开发。",
            "已删除未获许可的图标，程序不使用外部图像。",
        ):
            check(record(), history=note)
            with self.assertRaisesRegex(ValueError, "许可"):
                check(record(), history=note + "另有一项未获得授权。")
        with self.assertRaisesRegex(ValueError, "许可"):
            check(record(), history="未获许可的图标与未授权的源码均已移除但仍在分发。")

    def test_runtime_program_files_require_inventory(self):
        for name in (
            "chart.js",
            "cache.min.JS",
            "sample.wasm",
            "core.mjs",
            "engine.cjs",
            "assets/reset.css",
            "copy.html",
        ):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "程序"):
                check(record(), [name])
        with self.assertRaisesRegex(ValueError, "第三方"):
            check(
                record(
                    third_party=[
                        {"file": "other", "license": "MIT", "evidence": "附许可书"}
                    ]
                ),
                ["poster.png"],
            )

    def test_reuse_decision_matches_evidence(self):
        row = {
            "group": "选题",
            "finding": "R08 许可不明",
            "resolution": "已清除并复测",
            "reuse": "removed",
        }
        notes = {"选题": [row["finding"]]}
        sr.disposition(notes, [row])
        for bad in ("待核实", "版权未知", "仅供学习，不得传播", "无授权"):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "复用许可"):
                sr.disposition(notes, [dict(row, resolution=bad, reuse="licensed")])

    def test_same_delivery_means_same_audience(self):
        base = dict(
            title="登记样例",
            screens=set(),
            modules=set(),
            body=set(),
            audience=("requester", None),
        )
        other = dict(base, title="验收样例")
        sr.distinct([base, other])
        for left, right in (
            (("requester", None), ("authorized_recipient", "trial")),
            (("authorized_recipient", "east"), ("authorized_recipient", "west")),
            (("requester", "beta"), ("requester", "alpha")),
        ):
            with (
                self.subTest(left=left, right=right),
                self.assertRaisesRegex(ValueError, "接收范围"),
            ):
                sr.distinct([dict(base, audience=left), dict(other, audience=right)])
