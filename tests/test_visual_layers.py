"""Rendering contracts for a local design handover. No applications or browser sessions."""

import re
import sys
import unittest
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)

import art
import representations as views
import visual_report
from test_art import IDENTITY


class Roles(unittest.TestCase):
    def setUp(self):
        self.visual = {
            "identity": IDENTITY.copy(),
            "pages": {"核价工作台": "看本次复核费用", "导出核验": "确认项目和接收方"},
            "roles": {
                "type": {"metric": {"size": 26, "line": 34, "weight": 600}},
                "states": {
                    "warning": {
                        "ink": "#804408",
                        "fill": "#FFF3DB",
                        "label": "需要核对",
                    }
                },
                "pages": {
                    "导出核验": {
                        "type": {"metric": {"size": 20, "line": 28}},
                        "states": {"warning": {"label": "复核明细", "fill": "#FFF9E9"}},
                    },
                },
            },
        }

    def test_page_inherits_weight_and_ink_across_platforms(self):
        original = deepcopy(self.visual)
        spec = {"topic": "展陈费用", "visual": self.visual}
        web = art.render(spec)
        self.assertEqual(web["tokens.css"], art.render(spec, "service")["tokens.css"])
        override = web["tokens.css"].split(".scb-page-2 {")[1].split("}")[0]
        self.assertIn("--scb-metric-size: 20px;", override)
        self.assertIn("--scb-metric-weight: 600;", override)
        self.assertIn("--scb-warning-ink: #804408;", override)
        self.assertIn("page-2-warning-fill:", web["DESIGN.md"])
        self.assertIn("复核明细", web["DESIGN.md"])
        self.assertIn("fontWeight: 600", web["DESIGN.md"])
        native = art.render(spec, "windows")
        ns = "{http://schemas.microsoft.com/winfx/2006/xaml}Key"
        root = ElementTree.fromstring(native["Tokens.xaml"])
        tokens = {child.attrib[ns]: child for child in root}
        self.assertEqual(len(root), len(tokens))
        self.assertEqual(tokens["ScbPage2WarningLabel"].text, "! 复核明细")
        self.assertEqual(tokens["ScbPage2WarningInk"].get("Color"), "#804408")
        style = {s.get("Property"): s.get("Value") for s in tokens["ScbPage2Metric"]}
        self.assertEqual((style["FontWeight"], style["LineHeight"]), ("SemiBold", "28"))
        self.assertEqual(self.visual, original)

    def test_roles_are_opt_in_and_merged_values_are_validated(self):
        self.assertEqual(art.role_preview({"identity": IDENTITY}), "")
        for entry in [
            {"type": {"metric": {"size": 38}}},
            {"type": {"metric": {"weight": True}}},
            {"type": {"metric": {"line": "34; color:red"}}},
            {"type": {"heading": {"weight": 700}}},
            {"states": {"warning": {"ink": "#FAFAFA"}}},
            {"states": {"warning": {"label": "<script>bad</script>"}}},
        ]:
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                self.visual["roles"]["pages"]["导出核验"] = entry
                art.role_preview(self.visual)

    def test_preview_escapes_page_names_and_displays_local_status(self):
        self.visual["pages"] = {"<img src=x>": "说明", "导出核验": "阅读"}
        self.visual["roles"]["type"]["title"] = {"size": 24, "line": 32, "weight": 700}
        preview = art.role_preview(self.visual)
        self.assertIn("&lt;img src=x&gt;", preview)
        self.assertNotIn("<img", preview)
        self.assertIn("! 复核明细", preview)
        self.assertNotIn("<style>", preview)


class PathLayers(unittest.TestCase):
    def setUp(self):
        self.view = {
            "kind": "path",
            "unit": "mm",
            "ranges": [{"center": ["12", "10"], "radius": "2", "label": "孔位"}],
            "links": [{"from": "A2", "to": "B1", "label": "跨段<补线>", "when": 2}],
        }
        self.data = {
            "panels": {
                "主区": [
                    ["点号", "水平", "垂直", "笔画"],
                    ["A1", "0", "0", "一"],
                    ["A2", "12", "6", "一"],
                    ["B1", "12", "14", "二"],
                    ["B2", "5", "9", "二"],
                ],
                "接续": [["点号", "动作"], ["A2", "抬笔移动"]],
            },
            "views": {"主区": self.view},
            "change": {
                "labels": ["分开", "接续"],
                "cells": [["接续", "A2", "动作", "落笔"]],
            },
        }

    def test_change_in_other_panel_adds_only_a_hypothetical_edge(self):
        before = deepcopy(self.data)
        views.validate(self.data)
        ctx = views.context(self.data, "")
        html = views.panel(ctx, "主区", None)
        mini = visual_report.miniature(ctx, "主区", 96, 64, "path")
        for output in (html, mini):
            first, second = output.split('class="scenario-second"')
            self.assertNotIn("path-assumption", first)
            self.assertIn('class="path-assumption"', second)
            self.assertEqual(output.count('class="path-range"'), 2)
            paths = re.findall(r'<path d="([^"]+)"', output)
            self.assertEqual(paths[0], paths[1])
            self.assertEqual(paths[0].count("M"), 2)
        self.assertIn("跨段&lt;补线&gt;", html)
        self.assertNotIn("跨段", mini)
        self.assertEqual(self.data, before)

    def test_circle_moves_with_point_without_changing_crop(self):
        self.view["ranges"] = [{"center": "B1", "radius": "3.5", "label": "边界"}]
        self.data["change"]["cells"] = [["主区", "B1", "水平", "22"]]
        views.validate(self.data)
        ctx = views.context(self.data, "")
        self.assertEqual(ctx.extent("主区"), (0, 0, Decimal("25.5"), Decimal("17.5")))
        html = views.panel(ctx, "主区", None)
        rings = re.findall(r'cx="([\d.]+)" cy="([\d.]+)" r="([\d.]+)"', html)
        self.assertEqual(len(rings), 2)
        self.assertEqual(rings[0][1:], rings[1][1:])
        for cx, cy, radius in rings:
            self.assertGreaterEqual(float(cy) - float(radius), 15.999)
            self.assertLessEqual(float(cx) + float(radius), 584.001)

    def test_layers_cannot_invent_points_or_inject_markup(self):
        for mapping, value in (
            ("links", {"to": "Z"}),
            ("links", {"from": "B1"}),
            ("links", {"when": True}),
            ("links", {"stroke": "bad"}),
            ("ranges", {"radius": "0"}),
            ("ranges", {"center": ["7", "NaN"]}),
            ("ranges", {"center": "未提供的圆心"}),
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                invalid = deepcopy(self.data)
                invalid["views"]["主区"][mapping][0].update(value)
                views.validate(invalid)
        self.view.pop("unit")
        with self.assertRaisesRegex(ValueError, "单位"):
            views.validate(self.data)
