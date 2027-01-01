"""Small, synthetic pairs. No users' products or public code in the corpus."""

import contextlib
import io
import json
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
import reuse_review as rr

RULE = """function quota(weight, max, groups) {
  const cap = Math.floor(max / weight);
  let total = 0;
  for (const item of groups) {
    if (item.size > cap) continue;
    total += item.size * weight;
  }
  return total;
}"""
PYTHON = """def compute(quantity, costs):
    total = 0
    for row in costs:
        if row["qty"] < quantity:
            continue
        total += row["rate"] * quantity
    return total
"""
MANUAL = (
    "选中目标清单，点击右上角的复核数量。列表按当前选择显示每组份额及汇总金额。\n"
    "超出可用余额时会显示差额，请调小每份单价后重新计算。"
)
NOTE = "确认后关闭窗口。"


class ReuseReview(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()

    def case(self, name, sources, *chapters):
        case, root = self.base / name, self.base / ("产品-" + name)
        case.mkdir()
        root.mkdir()
        for path, text in sources.items():
            target = root / path
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_text(text, encoding="utf-8")
        self.write(
            case,
            {
                "source": list(sources),
                "root": str(root),
                "manual": {"chapters": [{"body": b} for b in chapters or [NOTE]]},
            },
        )
        return case

    def write(self, case, cfg):
        (case / "project.json").write_text(json.dumps(cfg), encoding="utf-8")

    def config(self, case):
        return json.loads((case / "project.json").read_text(encoding="utf-8"))

    def findings(self, case, **peers):
        result = rr.analyze(case, peers)
        self.assertTrue(result["complete"], result["skipped"])
        found = result["findings"]
        self.assertEqual(len(found), len({f["id"] for f in found}))
        return found

    def test_local_pair_is_non_overlapping_and_ignores_comments(self):
        case = self.case("one", {"logic.js": RULE + "\n// note\n" + RULE})
        (hit,) = self.findings(case)
        self.assertEqual(hit["kind"], "exact")
        self.assertEqual(hit["left"]["from"], 1)
        self.assertEqual(hit["right"]["from"], 11)
        self.assertLess(hit["left"]["through"], hit["right"]["at"])
        self.assertEqual(hit["review"], "业务候选")

    def test_rename_across_embedded_and_standalone_scripts(self):
        case = self.case("one", {"业务.html": "<script>\n" + RULE + "\n</script>"})
        peer = self.case(
            "two", {"rule.ts": RULE.replace("cap", "limit").replace("weight", "mass")}
        )
        (hit,) = self.findings(case, old=peer)
        self.assertEqual(hit["kind"], "renamed")
        self.assertEqual(hit["left"]["project"], "self")
        self.assertEqual(hit["left"]["from"], 2)
        self.assertEqual(hit["right"]["project"], "old")

    def test_single_extra_guard_with_same_trailing_statement(self):
        changed = RULE.replace("total +=", "if (!item.active) continue;\n    total +=")
        case = self.case("one", {"a.js": RULE, "b.js": changed})
        (hit,) = self.findings(case)
        self.assertEqual(hit["kind"], "near")
        self.assertEqual(hit["right"]["to"], 10)
        reverse = self.case("two", {"a.js": changed, "b.js": RULE})
        (other,) = self.findings(reverse)
        self.assertEqual(other["kind"], "near")

    def test_python_bindings_and_physical_lines(self):
        case = self.case(
            "one",
            {"a.py": PYTHON, "b.py": "# 中文\n" + PYTHON.replace("quantity", "need")},
        )
        (hit,) = self.findings(case)
        self.assertEqual(hit["kind"], "renamed")
        self.assertEqual(hit["left"]["to"], len(PYTHON.splitlines()))
        self.assertEqual(hit["right"]["to"], len(PYTHON.splitlines()) + 1)

    def test_shared_component_is_visible_for_license_review(self):
        case = self.case("one", {"components/tree.js": RULE, "block.js": RULE})
        (hit,) = self.findings(case)
        self.assertEqual(hit["review"], "基础实现")
        self.assertIn("许可", hit["advice"])

    def test_identical_return_pipeline_is_visible_without_arithmetic(self):
        method = (
            "function assemble(trips, team) { return trips.filter(available)"
            ".map(normalize).filter(validate).sort(byTime)"
            ".map(row => groupByHub(team,row)).map(addWeight).map(adjustFare)"
            ".map(addTax).map(addPriority).map(createTicket).join(''); }"
        )
        subject = self.case("one", {"a.js": method})
        prior = self.case("two", {"b.ts": method})
        (hit,) = self.findings(subject, prior=prior)
        self.assertEqual((hit["kind"], hit["review"]), ("exact", "业务候选"))
        # A passive return of a data declaration is not a pipeline.
        label = "function labels(){return [" + ("'a', 'b', 'c'," * 10) + "];}"
        constants = self.case("three", {"a.js": label, "b.js": label})
        self.assertEqual(self.findings(constants), [])
        trivial = "".join(f"function label{i}(){{return {i};}}" for i in range(6))
        getters = self.case("getters", {"a.js": trivial, "b.js": trivial})
        self.assertEqual(self.findings(getters), [])

    def test_comment_is_not_an_embedded_program_or_shifted_position(self):
        fake = "<!-- obsolete\n<script>" + RULE + "</script>\n-->\n"
        peer = self.case("old", {"b.js": RULE})
        disabled = self.case("disabled", {"old.html": fake})
        self.assertEqual(self.findings(disabled, old=peer), [])
        live = '<script>\nconst line="<!--";\n' + RULE + "\n</script>"
        mixed = self.case("mixed", {"x.vue": fake + live})
        (hit,) = self.findings(mixed, old=peer)
        self.assertEqual(hit["left"]["from"], fake.count("\n") + 3)
        damaged = self.case("bad", {"bad.html": "<!-- <script>" + RULE + "</script>"})
        self.assertFalse(rr.analyze(damaged, {})["complete"])

    def test_form_constants_do_not_exhaust_the_budget_before_business_code(self):
        labels = "".join(f'{{key:"{i}", title:"x", value:{i}}},' for i in range(170))
        subject = self.case("one", {"a.js": RULE + "\nconst columns=[" + labels + "];"})
        peer = self.case("two", {"b.js": RULE})
        (hit,) = self.findings(subject, prior=peer)
        self.assertEqual(hit["kind"], "exact")
        self.assertEqual(hit["right"]["project"], "prior")

    def test_skipped_source_is_bound_to_its_actual_bytes(self):
        subject = self.case("one", {"main.js": RULE})
        prior = self.case("two", {"rules.sql": "SELECT price FROM items"})
        first = rr.analyze(subject, {"prior": prior})
        self.assertFalse(first["complete"])
        self.assertTrue(first["bound"])
        path = Path(self.config(prior)["root"]) / "rules.sql"
        path.write_text("SELECT total FROM items", encoding="utf8")
        second = rr.analyze(subject, {"prior": prior})
        self.assertNotEqual(second["stamp"], first["stamp"])
        self.assertTrue(second["bound"])
        path.unlink()
        self.assertFalse(rr.analyze(subject, {"prior": prior})["bound"])

    def test_fingerprint_only_fallback_obeys_the_same_total_budget(self):
        subject = self.case("one", {"large.js": RULE * 12})
        path = Path(self.config(subject)["root"]) / "large.js"
        with patch.object(rr, "MAX_FILE", 1024):
            first = rr.analyze(subject, {})
            self.assertFalse(first["complete"])
            self.assertTrue(first["bound"])
            self.assertEqual(first["counts"]["source"], 0)
            path.write_text(RULE.replace("weight", "height") * 12, encoding="utf8")
            self.assertNotEqual(first["stamp"], rr.analyze(subject, {})["stamp"])
            with patch.object(rr, "MAX_BYTES", 1300):
                truncated = rr.analyze(subject, {})
                self.assertFalse(truncated["complete"])
                self.assertFalse(truncated["bound"])

    def test_skipped_syntax_has_digest_and_limits_remain_visible(self):
        subject = self.case("one", {"main.py": "x=(\n"})
        result = rr.analyze(subject, {})
        self.assertFalse(result["complete"])
        self.assertTrue(result["bound"])
        path = Path(self.config(subject)["root"]) / "main.py"
        path.write_bytes("库存 = 3".encode("gbk"))
        legacy = rr.analyze(subject, {})
        self.assertFalse(legacy["complete"])
        self.assertTrue(legacy["bound"])
        self.assertNotEqual(result["stamp"], legacy["stamp"])
        with patch.object(rr, "MAX_BYTES", 1):
            result = rr.analyze(subject, {})
            self.assertFalse(result["complete"])
            self.assertFalse(result["bound"])

    def test_many_small_peers_still_compare_to_the_same_index(self):
        subject = self.case("one", {"main.js": RULE})
        peers = {
            f"p{i:02}": self.case(f"p{i:02}", {"rule.js": RULE}) for i in range(13)
        }
        result = rr.analyze(subject, peers)
        self.assertTrue(result["complete"], result["skipped"])
        self.assertTrue(result["bound"])
        self.assertEqual(result["counts"]["source"], 14)
        self.assertEqual(
            {f["right"]["project"] for f in result["findings"]}, set(peers)
        )
        self.assertEqual(len(result["findings"]), 13)
        with patch.object(rr, "MAX_ITEMS", 8):
            limited = rr.analyze(subject, peers)
            self.assertFalse(limited["complete"])
            self.assertFalse(limited["bound"])
            self.assertLess(limited["counts"]["source"], 14)
        with patch.object(rr, "MAX_PEERS", 2):
            rejected = rr.analyze(subject, peers)
            self.assertFalse(rejected["complete"])
            self.assertFalse(rejected["bound"])

    def test_markup_and_script_have_distinct_coordinates(self):
        style = ".packing {display:grid;border:1px solid green;line-height:1.6;"
        style += "grid-template-columns:1fr 2fr auto;}"
        source = f"<style>{style * 3}</style>\n<script>\n{RULE}\n</script>"
        case = self.case("one", {"a.html": source, "b.html": source})
        hits = self.findings(case)
        self.assertEqual({f["kind"] for f in hits}, {"surface-exact", "exact"})
        self.assertTrue(
            all(f["review"] == "基础实现" for f in hits if f["kind"] == "surface-exact")
        )

    def test_ignore_form_constants_comments_and_wording_too_short_to_compare(self):
        fields = "".join(f'{{key:"{i}", title:"x", value:{i}}},' for i in range(8))
        setup = f"const fields=[{fields}]; /* {RULE} */\nconst txt={json.dumps(RULE)};"
        case = self.case("one", {"a.js": setup, "b.js": setup}, NOTE, NOTE)
        self.assertEqual(self.findings(case), [])

    def test_adjacent_repetitions_collapse_into_one_region(self):
        snippet = (
            "function f{}(rows) {{return rows.map(r=>r.name || r.alias).join(',')}}"
        )
        series = "\n".join(snippet.format(n) for n in range(12))
        case = self.case("one", {"a.js": series})
        (hit,) = self.findings(case)
        self.assertEqual(hit["left"]["from"], 1)
        self.assertEqual(hit["right"]["to"], 12)

    def test_csharp_verbatim_keeps_quotes_comments_and_line_positions(self):
        path = r'@"relative\folder\"'
        block = '@"/* data */ ""quoted""\n// still inside"'
        text = (
            '// @"ignored\nvar dst = ' + path + '; /* @"ignored */\n'
            "var note = " + block + ";\nreturn dst;"
        )
        rows = list(rr.rows(text, ".cs"))
        self.assertEqual(
            [(word, n) for word, kind, n in rows if kind == rr.LITERAL],
            [(path, 2), (block, 3)],
        )
        self.assertIn(("return", "return", 5), rows)
        self.assertEqual(sum(word == ";" for word, *_ in rows), 3)
        with self.assertRaises(ValueError):
            list(rr.rows(path, ".js"))

    def test_csharp_verbatim_interpolation_preserves_one_literal(self):
        for prefix in ("$@", "@$"):
            literal = prefix + r'"{{x}} {Format("}", /* } */ @"\")} \"'
            self.assertEqual(
                list(rr.rows(literal + ";", ".cs")),
                [(literal, rr.LITERAL, 1), (";", ";", 1)],
            )

    def test_csharp_unclosed_verbatim_or_expression_stays_incomplete(self):
        case = self.case("one", {"example.cs": r'var root = @"base\";'})
        self.assertTrue(rr.analyze(case, {})["complete"])
        source = Path(self.config(case)["root"]) / "example.cs"
        for bad in (
            '@"open',
            '@"pair""',
            '@"ok" /* open',
            '$@"{unfinished"',
            '@$"extra }"',
        ):
            with self.subTest(bad=bad):
                source.write_text(bad, encoding="utf-8")
                result = rr.analyze(case, {})
                self.assertFalse(result["complete"])
                self.assertTrue(result["bound"])

    def test_unclosed_js_is_not_a_pass_and_regexp_does_not_hide_following_code(self):
        source = """function clean(v) { return v.replace(/["']/g, "") }\n""" + RULE
        case = self.case("one", {"a.js": source, "b.js": RULE})
        (hit,) = self.findings(case)
        self.assertEqual(hit["kind"], "exact")
        self.assertEqual(hit["left"]["from"], 2)
        for bad in ("/* unfinished", 'const s="unfinished'):
            (Path(self.config(case)["root"]) / "a.js").write_text(bad, encoding="utf-8")
            self.assertFalse(rr.analyze(case, {})["complete"])

    def test_manual_same_words_and_local_edits_without_punctuation_noise(self):
        case = self.case(
            "one", {"a.js": "const x=0"}, MANUAL, MANUAL.replace("。", "！ ")
        )
        peer = self.case("two", {"b.js": "let y=1"}, MANUAL.replace("份额", "数量"))
        hits = self.findings(case, prior=peer)
        self.assertEqual(
            [h["kind"] for h in hits], ["manual-exact", "manual-near", "manual-near"]
        )
        self.assertEqual({h["right"]["to"] for h in hits}, {2})
        self.assertEqual({h["left"]["chapter"] for h in hits}, {1, 2})

    def test_authorized_source_only_never_compares_peers_with_each_other(self):
        case = self.case("one", {"a.js": "const x = 0"})
        peer = self.case("two", {"same.js": RULE}, MANUAL)
        another = self.case("three", {"same.js": RULE}, MANUAL)
        hidden = Path(self.config(case)["root"]) / "runtime.js"
        hidden.write_text(RULE, encoding="utf-8")
        cfg = self.config(case)
        cfg["runtime"] = [hidden.name]
        self.write(case, cfg)
        with patch.object(Path, "rglob", side_effect=AssertionError("no scans")):
            self.assertEqual(self.findings(case, prior=peer, other=another), [])

    def test_ids_do_not_depend_on_peer_order_or_private_fields(self):
        case = self.case("one", {"a.js": RULE})
        a = self.case("two", {"b.js": RULE})
        b = self.case("three", {"c.js": RULE})
        first = rr.analyze(case, {"a": a, "b": b})
        self.assertEqual(first, rr.analyze(case, {"b": b, "a": a}))
        cfg = self.config(a)
        cfg["fields"] = {"未核事项": "空白"}
        self.write(a, cfg)
        second = rr.analyze(case, {"a": a, "b": b})
        self.assertNotEqual(first["stamp"], second["stamp"])
        self.assertEqual(first["findings"], second["findings"])
        (Path(cfg["root"]) / "b.js").write_text(
            RULE.replace("weight", "units"), encoding="utf-8"
        )
        changed = rr.analyze(case, {"a": a, "b": b})
        self.assertNotEqual(second["stamp"], changed["stamp"])
        self.assertNotEqual(second["findings"][0]["id"], changed["findings"][0]["id"])

    def test_missing_inputs_invalid_python_and_empty_chapter_are_incomplete(self):
        case = self.case("one", {"bad.py": "total = (\n", "a.js": RULE}, "")
        cfg = self.config(case)
        cfg["source"].extend(["absent.js", "../b.js", ".env", "a.js"])
        self.write(case, cfg)
        result = rr.analyze(case, {"self": case})
        self.assertFalse(result["complete"])
        self.assertEqual(result["counts"]["source"], 1)
        self.assertEqual(len(result["skipped"]), 7)
        self.assertFalse(rr.analyze(self.base / "absent", {})["complete"])

    def test_explicit_caps_and_links_report_incompleteness(self):
        case = self.case("one", {"a.js": RULE, "b.js": RULE})
        for limit in (
            "MAX_TOKENS",
            "MAX_WORK",
            "MAX_FILE",
            "MAX_FINDINGS",
            "MAX_BYTES",
        ):
            with self.subTest(limit=limit), patch.object(rr, limit, 0):
                self.assertFalse(rr.analyze(case, {})["complete"])
        with patch.object(rr, "link", return_value=True):
            self.assertFalse(rr.analyze(case, {})["complete"])
        self.assertFalse(rr.analyze(case, {"duplicate": case})["complete"])

    def test_cli_prints_coordinates_but_writes_nothing(self):
        case = self.case("one", {"a.js": RULE, "b.js": RULE})
        before = {p: p.read_bytes() for p in self.base.rglob("*") if p.is_file()}
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            rc = rr.main([str(case)])
        self.assertEqual(rc, 0)
        self.assertIn("源码第2项", stream.getvalue())
        self.assertNotIn("quota", stream.getvalue())
        self.assertEqual(
            before, {p: p.read_bytes() for p in self.base.rglob("*") if p.is_file()}
        )

    def test_cli_masks_paths_names_values_and_invalid_id(self):
        case = self.case("私有目录", {"核心规则.js": RULE}, MANUAL)
        prior = self.case(
            "旧程序", {"用量.js": RULE, "自定.xyz": "unsupported"}, MANUAL
        )
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            rc = rr.main([str(case), "--peer", "prior=" + str(prior), "--json"])
        self.assertEqual(rc, 1)
        result = json.loads(stream.getvalue())
        self.assertFalse(result["complete"])
        self.assertEqual(len(result["findings"]), 2)
        for private in (
            str(self.base),
            "私有目录",
            "用量",
            "核心规则",
            "quota",
            "每组",
            "自定",
        ):
            self.assertNotIn(private, json.dumps(result, ensure_ascii=False))
        bad = rr.analyze(case, {"真实姓名": prior})
        self.assertFalse(bad["complete"])
        self.assertNotIn("真实姓名", json.dumps(bad, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
