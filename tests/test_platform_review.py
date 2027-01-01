"""Native-run evidence fixtures only. The placeholder .exe is never launched."""

import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
import batch
from test_capabilities import valid_case
from test_visual_plan import evidence, plan


class PlatformReview(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.base = Path(td.name).resolve()
        self.case = self.base / "记录"
        self.root = self.base / "假 文件"
        self.root.mkdir()
        (self.case / "images").mkdir(parents=True)
        for name in ["入口.exe", "辅助.dll", "规则.foo"]:
            (self.root / name).write_text("not executable " + name, encoding="utf8")
        self.cfg = {
            "root": str(self.root),
            "name": "占位样本",
            "version": "V1.0",
            "entry": "入口.exe",
            "source": ["规则.foo"],
            "runtime": ["辅助.dll"],
            "checks": {
                "tested_build_sha256": batch.digest(self.root / "入口.exe"),
                "smoke_test": "无真实运行，仅测记录",
                "rule_review": "回读样本",
            },
            "manual": {"chapters": []},
        }
        for i in range(4):
            image = Image.new("RGB", (600, 300), "white")
            ImageDraw.Draw(image).rectangle((10, 20, 50 + i, 60), fill="gray")
            image.save(self.case / "images" / f"{i}.png")
            self.cfg["manual"]["chapters"].append(
                {
                    "title": f"测试{i}",
                    "body": "合成记录",
                    "image": f"{i}.png",
                    "evidence": "规则.foo",
                }
            )
        batch.save(self.case / "project.json", self.cfg)
        self.record = self.case / "platform.json"

    def template(self, spec=None):
        import platform_review

        previous = self.record.read_bytes() if self.record.exists() else None
        data = platform_review.template(self.case, spec)
        self.assertFalse(data["environment"])
        self.assertEqual(
            previous, self.record.read_bytes() if self.record.exists() else None
        )
        self.assertFalse(any(t["observed"] for t in data["results"].values()))
        data.update(
            kind="desktop",
            environment="Windows 11 x64 125%，标准用户",
            runtime="已核对离线依赖",
            launch="从中文带空格目录打开",
            restart={"before": "样本甲", "after": "样本甲", "method": "退出进程后重开"},
            failure={
                "invalid": "输入负数",
                "message": "不能为负",
                "feature": "测试3",
                "corrected": "3",
            },
        )
        for i, item in enumerate(data["results"].values()):
            item.update(observed=str(i), control="测试字段")
        return data

    def check(self, data, spec=None, copy=None):
        import platform_review

        batch.save(self.record, data)
        return platform_review.review(self.case, spec, copy)

    def modern(self, metric=None):
        spec, _ = valid_case()
        spec.update(
            edition=4, visual=plan(), name=self.cfg["name"], version=self.cfg["version"]
        )
        file = self.base / "spec.json"
        if metric is not None:
            spec["topic"] = "验收对照"
            first = spec["benchmarks"][0]
            trial = {
                "sample": first["initial"],
                "task": first["action"],
                "metric": metric,
                "before": 4 if metric == "steps" else 1,
                "gain": 2 if metric == "steps" else 1,
            }
            batch.save(self.base / "brief.json", {"trials": {spec["topic"]: trial}})
        batch.save(file, spec)
        data = self.template(file)
        data.update(
            visual=evidence(spec["visual"])[0]["visual"],
            workspace={"demo": "试改", "reset": "演示值"},
            transition={
                "linked_feature": "更新检票口",
                "before": {"main": "午班", "linked": "北侧"},
                "after": {"main": "晚班", "linked": "西侧"},
                "error": {"main": "晚班", "linked": "西侧"},
                "recovered": {"main": "早班", "linked": "东侧"},
            },
        )
        if metric:
            data["advantage"].update(image="3.png", workspace="formal")
        for group in spec["capabilities"]["outcomes"].values():
            for name, result in group.items():
                data["results"][name].update(
                    image="3.png", observed=result, control="字段" + name
                )
        data["failure"].update(feature="安排班次", corrected="早班")
        return file, data

    def test_transitions_have_no_inferred_observations(self):
        path, _ = self.modern("steps")
        import platform_review

        summary = platform_review.template(self.case, path)
        for stage in ("before", "after", "error", "recovered"):
            self.assertEqual(summary["transition"][stage], {"main": "", "linked": ""})
        self.assertFalse(summary["transition"]["linked_feature"])
        self.assertFalse(summary["advantage"]["image"])
        self.assertFalse(summary["advantage"]["workspace"])
        self.assertEqual(
            summary["service"]["verdicts"],
            dict.fromkeys(("ready", "conflict", "stop"), ""),
        )
        self.assertIn("reuse", summary)
        self.assertNotIn("transition", platform_review.template(self.case))

    def test_rejected_input_preserves_both_values(self):
        path, data = self.modern()
        for field, value in (("main", "被清空"), ("linked", "东侧")):
            part = data["transition"]["error"]
            prior = part[field]
            part[field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "拒绝"):
                self.check(data, path)
            part[field] = prior

    def test_rule_change_and_recovery_both_have_observable_effects(self):
        path, data = self.modern()
        trial = data["transition"]
        trial["before"]["linked"] = "西侧"
        with self.assertRaisesRegex(ValueError, "联动"):
            self.check(data, path)
        trial["before"]["linked"] = "北侧"
        trial["recovered"]["linked"] = "南侧"
        with self.assertRaisesRegex(ValueError, "恢复"):
            self.check(data, path)
        trial["recovered"]["linked"] = "东侧"
        data["results"]["更新检票口"]["image"] = "1.png"
        with self.assertRaisesRegex(ValueError, "恢复"):
            self.check(data, path)
        data["results"]["更新检票口"]["image"] = "3.png"
        trial["before"]["main"] = "早班"
        # A later timestamp, price or assignment can depend on other inputs.
        # The true final value is independently bound to the declared output.
        result = self.check(data, path)
        self.assertTrue(result["transition_checked"])
        self.assertFalse(result["executed"])

    def test_linked_field_must_be_separate_and_in_the_same_workflow(self):
        path, data = self.modern()
        for other in ("安排班次", "核对值班表", "未列的能力"):
            data["transition"]["linked_feature"] = other
            with (
                self.subTest(other=other),
                self.assertRaisesRegex(ValueError, "同一流程"),
            ):
                self.check(data, path)

    def test_v41_native_recovery_uses_the_same_declared_factor_as_the_browser(self):
        import platform_review

        path, data = self.modern()
        spec = batch.load(path)
        spec["method"] = "4.1"
        spec["features"].append("分配站台")
        spec["capabilities"]["outcomes"]["调整发车"]["分配站台"] = "二号"
        batch.save(path, spec)
        data["stamp"] = platform_review.template(self.case, path)["stamp"]
        data["results"]["分配站台"] = dict(
            image="3.png", control="站台", observed="二号"
        )
        trial = data["transition"]
        trial["before"]["main"] = "早班"
        with self.assertRaisesRegex(ValueError, "下游结果未还原"):
            self.check(data, path)

        spec["benchmarks"][0].update(
            factor="分配站台", rule="早班一号站台走北侧，二号走东侧，晚班走西侧"
        )
        batch.save(path, spec)
        fresh = platform_review.template(self.case, path)
        self.assertEqual(fresh["transition"]["recovered"]["factor"], "")
        data["stamp"] = fresh["stamp"]
        for stage in ("before", "after", "error", "recovered"):
            trial[stage]["factor"] = "二号" if stage == "recovered" else "一号"
        self.assertTrue(self.check(data, path)["transition_checked"])
        data["results"]["确定交接人"]["image"] = "2.png"
        with self.assertRaisesRegex(ValueError, "下游结果"):
            self.check(data, path)

    def test_v41_success_may_precede_the_separate_failure_recovery(self):
        import platform_review

        path, data = self.modern("steps")
        spec = batch.load(path)
        spec["method"] = "4.1"
        spec["capabilities"]["outcomes"]["调整发车"].update(
            安排班次="晚班", 更新检票口="西侧"
        )
        batch.save(path, spec)
        data["stamp"] = platform_review.template(self.case, path)["stamp"]
        data["results"]["安排班次"].update(observed="晚班", image="1.png")
        data["results"]["更新检票口"].update(observed="西侧", image="1.png")
        data["advantage"].update(
            image="1.png",
            observed=2,
            actions=["选班", "保存"],
            record="改为晚班并复核检票口",
        )
        self.assertTrue(self.check(data, path)["comparison_checked"])
        data["failure"]["corrected"] = "晚班"
        with self.assertRaisesRegex(ValueError, "纠正"):
            self.check(data, path)
        data["failure"]["corrected"] = "早班"
        data["results"]["更新检票口"]["image"] = "3.png"
        with self.assertRaisesRegex(ValueError, "同一成功画面"):
            self.check(data, path)

    def test_v41_protected_object_is_not_a_new_result(self):
        import platform_review

        path, data = self.modern()
        spec = batch.load(path)
        spec["method"] = "4.1"
        spec["benchmarks"][0].update(
            preserve="B32 北侧", factor=dict(before="一号", recovered="二号")
        )
        batch.save(path, spec)
        fresh = platform_review.template(self.case, path)
        self.assertEqual(fresh["transition"]["before"]["preserve"], "")
        data["transition"]["before"]["main"] = "早班"
        self.assertEqual(len(fresh["results"]), 40)
        data["stamp"] = fresh["stamp"]
        for stage in ("before", "after", "error", "recovered"):
            data["transition"][stage].update(
                preserve="B32 北侧", factor="二号" if stage == "recovered" else "一号"
            )
        self.assertTrue(self.check(data, path)["transition_checked"])
        data["transition"]["error"]["preserve"] = "B33 北侧"
        with self.assertRaisesRegex(ValueError, "preserve"):
            self.check(data, path)

    def test_failed_trial_cannot_reuse_an_earlier_picture(self):
        path, data = self.modern()
        data["visual"]["states"]["error"] = "0.png"
        with self.assertRaisesRegex(ValueError, "顺序"):
            self.check(data, path)

    def test_demo_pictures_are_optional_but_must_exist_if_used(self):
        path, data = self.modern("blocked")
        data["advantage"].update(observed=0, record="从正式区副本完成同一任务")
        data["workspace"]["demo_image"] = "不存在.png"
        with self.assertRaisesRegex(ValueError, "演示"):
            self.check(data, path)

    def test_transition_rejects_success_toasts_and_padded_values(self):
        path, data = self.modern()
        for main in ("保存成功", " 晚班 "):
            data["transition"]["before"]["main"] = main
            with self.subTest(main=main), self.assertRaisesRegex(ValueError, "联动"):
                self.check(data, path)

    def test_service_uses_same_small_sample_for_rejection(self):
        path, data = self.modern("errors")
        data.update(
            kind="service",
            service=dict(
                ready="表格已载入",
                conflict="端口冲突可改",
                stop="退出并关闭端口",
                verdicts={"ready": "pass", "conflict": "pass", "stop": "pass"},
            ),
        )
        data["advantage"].update(observed=0, record="核对同一条排班记录")
        self.assertTrue(self.check(data, path)["transition_checked"])
        data["transition"]["error"]["linked"] = "旧检票口"
        with self.assertRaisesRegex(ValueError, "拒绝"):
            self.check(data, path)

    def test_v4_service_cannot_pass_a_reported_failure_or_blocked_check(self):
        path, data = self.modern()
        data.update(kind="service")
        service = data["service"]
        service.update(
            ready="业务页读回样本", conflict="占用时提示用户", stop="只停止新建实例"
        )
        verdicts = dict.fromkeys(("ready", "conflict", "stop"), "pass")
        for key, failure in (
            ("ready", "接口不可用"),
            ("conflict", "误连既有实例"),
            ("stop", "进程未退出"),
        ):
            note = service[key]
            service[key] = failure
            for outcome in ("fail", "blocked", "", True):
                service["verdicts"] = verdicts | {key: outcome}
                with (
                    self.subTest(key=key, outcome=outcome),
                    self.assertRaisesRegex(ValueError, "服务"),
                ):
                    self.check(data, path)
            service[key] = note
        service.pop("verdicts")
        with self.assertRaisesRegex(ValueError, "服务"):
            self.check(data, path)
        service["verdicts"] = verdicts
        self.assertEqual(self.check(data, path)["kind"], "service")

    def test_v4_restart_requires_different_business_values_not_text_formatting(self):
        path, data = self.modern()
        for formal, demo, reset in (
            ("保存成功", "演示修改", "演示原值"),
            ("50元", " 50元", "演示原值"),
            ("50元", " ５0元", "演示原值"),
            ("50元", "修改 A", "修改   A"),
            ("50元", "修改 A", "保存成功"),
            ("保 存成功！", "修改 A", "修改 B"),
            ("50元", "5　0元", "演示原值"),
            ("50元", "修改 A", "安排班次"),
        ):
            data["restart"].update(before=formal, after=formal)
            data["workspace"].update(demo=demo, reset=reset)
            with (
                self.subTest(values=(formal, demo, reset)),
                self.assertRaisesRegex(ValueError, "演示|重启"),
            ):
                self.check(data, path)
        data["workspace"].update(demo="-50元", reset="5.0元")
        self.assertTrue(self.check(data, path)["workspace_checked"])
        data["restart"]["after"] = "５０元"
        with self.assertRaisesRegex(ValueError, "重启"):
            self.check(data, path)

    def test_same_task_may_not_use_wrong_image_demo_or_reset(self):
        path, data = self.modern("errors")
        row = data["advantage"]
        row.update(observed=0, record="在独立副本核对同一任务")
        for field, value in (
            ("image", "2.png"),
            ("image", "0.png"),
            ("workspace", "demo"),
            ("workspace", "reset"),
        ):
            prior = row[field]
            row[field] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "同题"):
                self.check(data, path)
            row[field] = prior
        data["workspace"]["reset_image"] = "3.png"
        with self.assertRaisesRegex(ValueError, "演示"):
            self.check(data, path)

    def test_missing_transition_in_modern_data_is_actionable(self):
        path, data = self.modern()
        data.pop("transition")
        with self.assertRaisesRegex(ValueError, "联动"):
            self.check(data, path)

    def test_same_task_needs_measured_result_on_first_core(self):
        path, data = self.modern("steps")
        self.assertIn("advantage", data)
        row = data["advantage"]
        self.assertIsNone(row["observed"])
        row.update(
            observed=2, record="以原样本调整班次", actions=["选择班次", "保存调整"]
        )
        self.assertTrue(self.check(data, path)["comparison_checked"])
        row["feature"] = "更新检票口"
        with self.assertRaisesRegex(ValueError, "核心"):
            self.check(data, path)
        row["feature"] = "安排班次"
        row["observed"] = 1
        with self.assertRaisesRegex(ValueError, "步骤"):
            self.check(data, path)
        row.update(observed=3, actions=["选择班次", "保存调整", "再次确认"])
        with self.assertRaisesRegex(ValueError, "优势"):
            self.check(data, path)

    def test_same_task_checks_brief_without_forcing_steps_on_other_metrics(self):
        for metric in ("errors", "blocked"):
            with self.subTest(metric=metric):
                path, data = self.modern(metric)
                self.assertIn("advantage", data)
                row = data["advantage"]
                row.update(observed=0, record="重试相同班次没有冲突")
                self.assertTrue(self.check(data, path)["comparison_checked"])
                row["metric"] = "steps"
                with self.assertRaisesRegex(ValueError, "指标"):
                    self.check(data, path)
                row["metric"] = metric
                row["observed"] = False
                with self.assertRaisesRegex(ValueError, "整数"):
                    self.check(data, path)
                row["observed"] = 0
                brief_file = self.base / "brief.json"
                brief = batch.load(brief_file)
                trial = brief["trials"]["验收对照"]
                trial["gain"] = 2
                batch.save(brief_file, brief)
                with self.assertRaisesRegex(ValueError, "变化"):
                    self.check(data, path)
                trial["task"] = "换了一个任务"
                batch.save(brief_file, brief)
                with self.assertRaisesRegex(ValueError, "同题"):
                    self.check(data, path)

    def test_old_spec_only_checks_real_features(self):
        p = self.base / "spec.json"
        batch.save(
            p, {"name": self.cfg["name"], "version": "V1.0", "features": ["旧模块"]}
        )
        data = self.template(p)
        data["failure"].update(feature="旧模块", corrected="0")
        data["results"]["旧模块"]["image"] = "1.png"
        result = self.check(data, p)
        self.assertEqual(result["scope"], "features")
        self.assertEqual(result["tasks"], 1)
        batch.save(
            p, {"name": self.cfg["name"], "version": "V1.1", "features": ["旧模块"]}
        )
        with self.assertRaisesRegex(ValueError, "规格"):
            self.check(data, p)

    def test_legacy_chapter_scope_is_explicit_and_read_only(self):
        import platform_review

        data = self.template()
        result = self.check(data)
        self.assertEqual(result["scope"], "chapters")
        self.assertFalse(result["executed"])
        self.assertFalse(result["copy_checked"])
        self.assertEqual(result["tasks"], 4)
        files = {p: batch.digest(p) for p in self.base.rglob("*") if p.is_file()}
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(platform_review.main([str(self.case), "--json"]), 0)
        self.assertEqual(json.loads(out.getvalue()), result)
        self.assertNotIn("样本甲", out.getvalue())
        self.assertEqual(
            files, {p: batch.digest(p) for p in self.base.rglob("*") if p.is_file()}
        )

    def test_entry_hash_alone_misses_changed_library_source_and_capture(self):
        data = self.template()
        for path in (
            self.root / "辅助.dll",
            self.root / "规则.foo",
            self.case / "images/0.png",
        ):
            raw = path.read_bytes()
            path.write_bytes(raw + b"changed")
            with (
                self.subTest(path=path),
                self.assertRaisesRegex(ValueError, "变化|重测"),
            ):
                self.check(data)
            path.write_bytes(raw)
        (self.root / "入口.exe").write_bytes(b"different build")
        with self.assertRaisesRegex(ValueError, "入口"):
            self.check(data)

    def test_copy_must_match_and_be_standalone(self):
        data = self.template()
        copy = self.base / "解压 02_软件本体"
        shutil.copytree(self.root, copy)
        self.assertTrue(self.check(data, copy=copy)["copy_checked"])
        with self.assertRaises(ValueError):
            self.check(data, copy=self.root)
        (copy / "旧库.db").write_bytes(b"private")
        with self.assertRaisesRegex(ValueError, "范围|额外"):
            self.check(data, copy=copy)
        (copy / "旧库.db").unlink()
        (copy / "辅助.dll").write_bytes(b"another file")
        with self.assertRaisesRegex(ValueError, "副本"):
            self.check(data, copy=copy)
        (copy / "辅助.dll").unlink()
        with self.assertRaisesRegex(ValueError, "缺|副本"):
            self.check(data, copy=copy)

    def packaged(self, *, service=False):
        import delivery

        spec, data = self.modern("steps")
        data["advantage"].update(
            observed=2, record="两次操作后读回记录", actions=["改动班次", "确认操作"]
        )
        if service:
            data.update(
                kind="service",
                service={
                    "ready": "已读回样本",
                    "conflict": "冲突时选择另一个端口",
                    "stop": "测试端口已释放",
                    "verdicts": dict.fromkeys(["ready", "conflict", "stop"], "pass"),
                },
            )
        self.check(data, spec)
        copy = self.base / "独立 解压" / "02_软件本体"
        shutil.copytree(self.root, copy)
        receipt = {
            "status": "verified",
            "ids": [self.case.name],
            "design": False,
            "zip_sha256": "a" * 64,
            "stamp": delivery.input_token(
                spec.parent, self.case, platform=True, design=False
            ),
            "files": {
                "02_软件本体/" + p.name: batch.digest(p) for p in self.root.iterdir()
            },
        }
        batch.save(self.case / "delivery.json", receipt)
        return spec, copy, receipt

    def test_post_unpack_is_blank_before_launch_and_bound_to_exact_software(self):
        import platform_review as p

        spec, copy, record = self.packaged()
        receipt = self.case / "delivery.json"
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(
                p.main(
                    [
                        str(self.case),
                        "--spec",
                        str(spec),
                        "--copy",
                        str(copy),
                        "--receipt",
                        str(receipt),
                    ]
                ),
                0,
            )
        data = json.loads(out.getvalue())
        self.assertEqual(data["feature"], "安排班次")
        self.assertEqual(data["zip_sha256"], record["zip_sha256"])
        self.assertTrue(
            all(data[k] == "" for k in ("launch", "observed", "stop", "verdict"))
        )
        self.assertNotIn("早班", out.getvalue())
        self.assertNotIn(str(self.base), out.getvalue())
        log = self.case / "unpacked.json"
        self.assertFalse(log.exists())
        with self.assertRaisesRegex(ValueError, "解压复测"):
            p.check_unpacked(self.case, spec, record)
        data.update(
            launch="用新目录的入口启动",
            observed="早班",
            stop="本次进程已退出",
            verdict="pass",
        )
        batch.save(log, data)
        prior = log.read_bytes()
        self.assertTrue(p.check_unpacked(self.case, spec, record))
        self.assertEqual(prior, log.read_bytes())
        for update in (
            {"observed": "晚班"},
            {"feature": "更新检票口"},
            {"verdict": "fail"},
            {"verdict": "blocked"},
            {"launch": ""},
            {"stop": ""},
            {"stamp": "旧版本"},
            {"launch": "pass", "stop": "pass"},
            {"stop": "保存成功"},
        ):
            with (
                self.subTest(update=update),
                self.assertRaisesRegex(ValueError, "解压复测"),
            ):
                batch.save(log, data | update)
                p.check_unpacked(self.case, spec, record)
        batch.save(log, data)
        with self.assertRaisesRegex(ValueError, "解压复测"):
            p.check_unpacked(self.case, spec, record | {"zip_sha256": "b" * 64})
        batch.save(receipt, record | {"zip_sha256": "b" * 64})
        with self.assertRaisesRegex(ValueError, "解压复测"):
            p.check_unpacked(self.case, spec, record)
        batch.save(receipt, record)
        (copy / "辅助.dll").write_bytes(b"not the same")
        with self.assertRaisesRegex(ValueError, "副本"):
            p.unpacked_template(self.case, spec, copy, receipt)

    def test_copy_must_belong_to_the_named_service_release(self):
        import platform_review as p

        spec, copy, record = self.packaged(service=True)
        receipt = self.case / "delivery.json"
        data = p.unpacked_template(self.case, spec, copy, receipt)
        self.assertEqual(data["kind"], "service")
        data.update(
            launch="从解压副本启动后读回样本",
            observed="早班",
            stop="本次服务退出",
            verdict="pass",
        )
        batch.save(self.case / "unpacked.json", data)
        self.assertTrue(p.check_unpacked(self.case, spec, record))
        for changed in (
            {"ids": ["other"]},
            {"status": "failed"},
            {"files": {}},
            {"zip_sha256": "old"},
            {"stamp": "b" * 64},
        ):
            with (
                self.subTest(changed=changed),
                self.assertRaisesRegex(ValueError, "回执|清单"),
            ):
                batch.save(receipt, record | changed)
                p.unpacked_template(self.case, spec, copy, receipt)
        self.assertFalse(p.check_unpacked(self.case, None, record))
        batch.save(spec, {"features": ["旧能力"]})
        self.assertFalse(p.check_unpacked(self.case, spec, record))

    def test_unsupported_static_html_and_runtime_traversal(self):
        import platform_review

        for overrides in [
            {"entry": "index.html"},
            {"runtime": ["../未授权.dll"]},
            {"runtime": ["入口.exe"]},
        ]:
            batch.save(self.case / "project.json", self.cfg | overrides)
            with self.subTest(data=overrides), self.assertRaises(ValueError):
                platform_review.template(self.case)

    def test_service_needs_local_readiness_conflict_and_stop(self):
        data = self.template()
        data.update(
            kind="service",
            service={"ready": "可读写测试表", "conflict": "端口被占时提示"},
        )
        with self.assertRaisesRegex(ValueError, "服务"):
            self.check(data)
        data["service"]["stop"] = "关闭后测试端口已释放"
        self.assertEqual(self.check(data)["kind"], "service")

    def test_modern_evidence_covers_all_outputs_and_visual_states(self):
        path, data = self.modern()
        self.assertEqual(self.check(data, path)["tasks"], 40)
        with self.assertRaises(ValueError):
            self.check(data)
        data["visual"]["states"]["error"] = "未交付.png"
        with self.assertRaises(ValueError):
            self.check(data, path)
        data["visual"]["states"]["error"] = "2.png"
        data["results"]["核对值班表"]["observed"] = "其他"
        with self.assertRaisesRegex(ValueError, "预期"):
            self.check(data, path)
        data["results"].pop("核对值班表")
        with self.assertRaisesRegex(ValueError, "能力"):
            self.check(data, path)

    def test_do_not_count_the_same_control_or_restore_by_label(self):
        path, data = self.modern()
        data["results"]["安排班次"]["control"] = data["results"]["核对值班表"][
            "control"
        ]
        with self.assertRaisesRegex(ValueError, "控件"):
            self.check(data, path)
        data["results"]["安排班次"]["control"] = "结果框"
        data["failure"]["corrected"] = "保存成功"
        with self.assertRaisesRegex(ValueError, "纠正"):
            self.check(data, path)

    def test_result_diagnostics_follow_template_order_without_disclosing_data(self):
        path, data = self.modern()
        features = list(data["results"])
        # Reordered records must still identify the original template row.
        data["results"] = dict(reversed(list(data["results"].items())))
        row = data["results"][features[1]]
        row["observed"] = "内部业务读数不可披露"
        with self.assertRaisesRegex(ValueError, "模板第 2 项.*预期") as err:
            self.check(data, path)
        self.assertNotIn(features[1], str(err.exception))
        self.assertNotIn(row["observed"], str(err.exception))
        row["control"] = ""
        with self.assertRaisesRegex(ValueError, "模板第 2 项.*control"):
            self.check(data, path)
        data["results"]["不应输出的附加记录"] = data["results"].pop(features[1])
        with self.assertRaisesRegex(ValueError, "缺少第 2 项.*多出 1 项") as err:
            self.check(data, path)
        self.assertNotIn("附加记录", str(err.exception))
        self.assertNotIn(features[1], str(err.exception))

    def test_workspace_restart_and_reset(self):
        path, data = self.modern()
        for bad in [
            None,
            {},
            {"demo": "样本甲", "reset": "演示值"},
            {"demo": "演示值", "reset": "演示值"},
        ]:
            with (
                self.subTest(workspace=bad),
                self.assertRaisesRegex(ValueError, "演示"),
            ):
                self.check(data | {"workspace": bad}, path)
        data["restart"]["after"] = "已被覆盖"
        with self.assertRaisesRegex(ValueError, "重启"):
            self.check(data, path)

    def test_bad_record_only_reports_safe_failure(self):
        import platform_review

        out, err = StringIO(), StringIO()
        self.record.write_text("private-text", encoding="utf8")
        with redirect_stdout(out), redirect_stderr(err):
            self.assertNotEqual(platform_review.main([str(self.case), "--json"]), 0)
        self.assertNotIn("private-text", out.getvalue() + err.getvalue())
        self.assertNotIn(str(self.base), out.getvalue() + err.getvalue())

    def test_malformed_absolute_entry_does_not_expose_the_account(self):
        import platform_review

        batch.save(
            self.case / "project.json",
            self.cfg | {"entry": r"C:\Users\PrivateAccount\entry.exe"},
        )
        err = StringIO()
        with redirect_stderr(err):
            self.assertEqual(
                platform_review.main([str(self.case), "--template", "--json"]), 1
            )
        self.assertNotIn("PrivateAccount", err.getvalue())

    def test_recovery_observation_must_match_the_recovery_capture(self):
        path, data = self.modern()
        data["results"]["安排班次"]["image"] = "2.png"
        with self.assertRaisesRegex(ValueError, "恢复"):
            self.check(data, path)

    def test_copy_rejects_hard_link_to_project_file(self):
        data = self.template()
        copy = self.base / "解压副本"
        shutil.copytree(self.root, copy)
        target = copy / "入口.exe"
        target.unlink()
        try:
            target.hardlink_to(self.root / "入口.exe")
        except OSError:
            self.skipTest("此文件系统无法创建硬链接")
        with self.assertRaisesRegex(ValueError, "独立"):
            self.check(data, copy=copy)
