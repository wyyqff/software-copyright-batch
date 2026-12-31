"""Synthetic, de-identified checks. No account or network is needed."""

import json
import sys
import unittest
from copy import deepcopy
from datetime import date
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "skills/software-copyright-batch/scripts"
    ),
)
from registration import evaluate

HUMAN = dict.fromkeys(("code", "docs", "form"), "human")
UPGRADE = {
    "kind": "upgrade",
    "previous": "V1.0",
    "changes": ["增设跨期核销"],
    "compatibility": "旧账只读",
    "scene": "06.png",
}
TODAY = date(2026, 12, 31)


def example(**changes):
    data = {
        "origin": HUMAN.copy(),
        "edition": {"kind": "new"},
        "page": "no_ai",
        "rights": "independent",
        "proof": True,
        "agent": False,
        "completed": "2026-10-03",
        "publication": "unpublished",
    }
    data.update(changes)
    return data


class Registration(unittest.TestCase):
    def check(self, status, record=None, **facts):
        result = evaluate(record, today=TODAY, **facts)
        self.assertEqual(
            set(result),
            {
                "status",
                "route",
                "warnings",
                "missing",
                "next",
                "never_submit",
                "origin",
            },
        )
        self.assertEqual(result["status"], status, result)
        self.assertIs(result["never_submit"], True)
        self.assertEqual(set(result["origin"]), set(HUMAN))
        self.assertEqual(json.loads(json.dumps(result)), result)
        self.assertTrue(result["route"] and result["next"])
        return result

    def test_no_record_or_projected_work_is_not_history(self):
        self.assertTrue(self.check("unknown")["missing"])
        projected = self.check("conflict", {"planned": True})
        self.assertEqual(set(projected["origin"].values()), {"unknown"})
        self.assertIn("预计", "".join(projected["warnings"]))

    def test_actual_generation_survives_replacement_and_skipping_fields(self):
        for key in HUMAN:
            actual = dict(HUMAN, **{key: "generated"})
            for page in ("no_ai", "other", None):
                data = example(page=page)
                before = deepcopy(data)
                result = self.check("conflict", data, origin=actual)
                self.assertEqual(result["origin"], actual)
                self.assertEqual(data, before)
                self.assertIn("AI", "".join(result["warnings"]))
                if page is None:
                    self.assertIn("签章页", "".join(result["missing"]))
                    self.assertIn("未核", "".join(result["warnings"]))
                if page != "no_ai":
                    self.assertIn("协会", "".join(result["warnings"]))
                    self.assertIn("不判定", "".join(result["warnings"]))
                else:
                    self.assertIn("当次", "".join(result["warnings"]))

    def test_inconsistent_history_requires_reconciliation(self):
        data = example(origin=dict(HUMAN, docs="generated"))
        result = self.check("conflict", data, origin=HUMAN)
        self.assertIn("记录", "".join(result["warnings"]))
        self.assertEqual(result["origin"], HUMAN)
        self.check("conflict", example(edition={"kind": "new", "previous": "V1.0"}))
        self.check(
            "conflict", example(origin=dict(HUMAN, code="assisted")), origin=HUMAN
        )

    def test_other_procedures_do_not_inherit_r11_promises(self):
        actual = dict(HUMAN, code="generated")
        for action in (
            "correction",
            "withdraw",
            "cancel",
            "revoke",
            "transfer",
            "license",
            "prefix",
            "rename",
            "publish",
            "other",
        ):
            for detail in ({"origin": actual}, {"planned": True}):
                data = {"action": action, **detail}
                result = self.check("unknown", data)
                self.assertNotIn("AI", "".join(result["warnings"]))
                self.assertEqual(
                    result["origin"]["code"],
                    "generated" if "origin" in detail else "unknown",
                )
        # The underlying history still cannot be contradicted by a replacement.
        data = {"action": "correction", "origin": actual}
        self.assertIn(
            "记录", "".join(self.check("conflict", data, origin=HUMAN)["warnings"])
        )

    def test_unresolved_assistance_and_page(self):
        self.check("review", example())
        self.check("unknown", example(page=None))
        for state in ("assisted", "unknown", [], False, "guess"):
            result = self.check("unknown", example(), origin=dict(HUMAN, code=state))
            self.assertNotEqual(result["origin"]["code"], "human")
        self.check("unknown", example(), origin={})

    def test_proof_and_appointment_are_distinct(self):
        self.check("conflict", example(rights="disputed"))
        for rights in ("employment", "commission", "joint", "task", "independent"):
            self.check("unknown", example(rights=rights, proof=False))
            self.check("review", example(rights=rights))
        for invalid in (None, 1, "true", False):
            self.check("unknown", example(agent=True, authorization=invalid))
        self.check("review", example(agent=True, authorization=True))

    def test_release_is_separate_from_completion(self):
        self.check("unknown", example(completed="2026-02-29"))
        self.check("conflict", example(completed="2027-01-01"))
        self.check("unknown", example(publication="2026-10-03"))
        self.check("review", example(publication="2026-10-03", place_checked=True))
        self.check("conflict", example(publication="2026-10-02", place_checked=True))
        self.check("conflict", example(publication="2027-01-01", place_checked=True))

    def test_actual_upgrade_cannot_be_hidden_by_a_new_label(self):
        result = self.check("conflict", example(), edition=UPGRADE)
        self.assertIn("修改", result["route"])
        data = example(edition=UPGRADE, registered=True, third_party=False)
        self.check("unknown", data)
        self.check("review", dict(data, certificate=True))
        self.check("unknown", dict(data, registered=False, third_party=True))
        self.check(
            "review", dict(data, registered=False, third_party=True, permission=True)
        )
        self.check(
            "unknown", dict(data, registered=False, edition=dict(UPGRADE, changes=[]))
        )

    def test_only_exact_prefix_change_for_unchanged_software(self):
        data = {
            "action": "prefix",
            "previous": "1.0",
            "version": "V1.0",
            "registered": True,
            "same_software": True,
            "certificate": True,
        }
        for old, new in (("1.0", "V1.0"), ("V1.0", "1.0")):
            self.assertIn(
                "R41",
                self.check("review", dict(data, previous=old, version=new))["route"],
            )
        for new in ("1.0", "V1.00", "V2.0", "v1.0"):
            self.check("conflict", dict(data, version=new))
        self.check("conflict", dict(data, same_software=False))
        result = self.check("conflict", data, edition=UPGRADE)
        self.assertIn("修改", result["route"])
        self.check("conflict", dict(data, rights="transfer"))
        self.check("conflict", dict(data, registered=False))
        self.check("unknown", dict(data, registered=None))
        self.check("unknown", dict(data, agent=True))
        # An upgrade can itself already be the registered version.
        self.check("review", dict(data, edition_registered=True), edition=UPGRADE)
        self.check(
            "conflict",
            dict(data, edition_registered=True, same_software=False),
            edition=UPGRADE,
        )

    def test_change_of_name_and_later_publication_are_not_upgrades(self):
        unchanged = {"registered": True, "same_software": True, "certificate": True}
        rename = dict(unchanged, action="rename", field="software")
        self.assertIn("R41", self.check("review", rename)["route"])
        self.check("unknown", dict(rename, field="holder"))
        self.check("review", dict(rename, field="holder", proof=True))
        self.check("conflict", dict(rename, same_software=False))
        self.check("conflict", dict(rename, rights="succession"))
        self.check("unknown", dict(rename, field="bad"))
        publish = dict(
            unchanged,
            action="publish",
            previously_unpublished=True,
            publication="2026-10-03",
            place_checked=True,
        )
        self.assertIn("补充", self.check("review", publish)["route"])
        self.check("conflict", dict(publish, previously_unpublished=False))
        self.check("conflict", dict(publish, publication="unpublished"))
        self.check("conflict", dict(publish, publication="2027-01-01"))
        self.check("unknown", dict(publish, place_checked=None))
        self.check("unknown", dict(publish, previously_unpublished=None))
        self.check("unknown", dict(publish, publication=None))

    def test_transfer_contract_and_registration_are_separate(self):
        result = self.check("unknown", {"action": "transfer"})
        self.assertIn("R21", result["route"])
        self.assertIn("R11", result["route"])
        self.check("unknown", {"action": "transfer", "proof": True})
        self.check(
            "conflict", {"action": "transfer", "proof": True, "rights": "disputed"}
        )
        self.check(
            "unknown", example(rights="transfer", registered=True, party="transferee")
        )
        self.check("unknown", example(rights="transfer", registered=False))
        self.check(
            "review", example(rights="transfer", registered=False, party="transferee")
        )

    def test_r11_and_r21_have_different_applicants_and_proofs(self):
        data = example(
            action="transfer",
            business="R11",
            rights="transfer",
            party="transferee",
            registered=False,
        )
        self.assertIn("R11", self.check("review", data)["route"])
        self.check("conflict", dict(data, party="transferor"))
        self.check("unknown", dict(data, party=None))
        self.check("conflict", dict(data, rights="commission"))
        actual = dict(HUMAN, docs="generated")
        self.check("conflict", data, origin=actual)
        for party in ("transferor", "transferee"):
            contract = dict(data, business="R21", party=party, origin=actual)
            result = self.check("review", contract)
            self.assertIn("R21", result["route"])
            self.assertNotIn("R11", result["route"])
            self.check("unknown", dict(contract, registered=None))
            self.check("unknown", dict(contract, registered=True))
            self.check("review", dict(contract, registered=True, certificate=True))
            self.check("unknown", dict(contract, party=None))
            self.check("unknown", dict(contract, proof=False))
        for rights in ("succession", "transfer"):
            inherited = example(
                rights=rights, registered=True, certificate=True, party="transferee"
            )
            self.assertIn("寄回", "".join(self.check("review", inherited)["warnings"]))

    def test_only_exclusive_licences_use_the_licence_contract_route(self):
        data = {
            "action": "license",
            "exclusive": True,
            "proof": True,
            "agent": False,
            "party": "licensor",
            "registered": False,
        }
        self.assertIn("R21", self.check("review", data)["route"])
        self.check("review", dict(data, party="licensee"))
        self.check("unknown", dict(data, exclusive=None))
        self.check("unknown", dict(data, party="other"))
        self.check("conflict", dict(data, exclusive=False))
        self.check("conflict", dict(data, business="R11"))
        self.check("conflict", {"action": "transfer", "business": "R41"})
        self.check("conflict", example(business="R21"))

    def test_supplement_uses_dispatch_date_not_download_date(self):
        self.check("unknown", {"action": "correction"})
        self.check("conflict", {"action": "correction", "notice": "2027-01-01"})
        for notice, point in (
            ("2026-12-01", "2026-12-31"),
            ("2026-12-02", "2027-01-01"),
            ("2026-11-30", "2026-12-30"),
        ):
            result = self.check(
                "review",
                {"action": "correction", "notice": notice},
                origin=dict(HUMAN, code="generated"),
            )
            warnings = "".join(result["warnings"])
            self.assertIn(point, warnings)
            self.assertIn("节假日", warnings)
            self.assertNotIn("已撤回", warnings)
            self.assertNotIn("R41", result["route"])
            self.assertIn("勿自行认定", result["next"])

    def test_date_range_and_strict_iso_input(self):
        last = evaluate(
            {"action": "correction", "notice": "9999-12-31"}, today=date.max
        )
        self.assertEqual(last["status"], "unknown")
        self.assertEqual(evaluate(example(), today="2026-12-31")["status"], "review")
        self.check("unknown", example(completed="20261001"))
        with self.assertRaisesRegex(ValueError, "核对日"):
            evaluate(today="2026-02-29")

    def test_withdraw_before_approval_and_revocation_after_registration(self):
        self.check("unknown", {"action": "withdraw"})
        self.check("conflict", {"action": "withdraw", "approved": True})
        self.check("unknown", {"action": "withdraw", "approved": False})
        withdraw = {
            "action": "withdraw",
            "approved": False,
            "original_applicant": True,
            "business": "R11",
            "shared": False,
        }
        result = self.check("review", withdraw)
        self.assertIn("流水号", "".join(result["warnings"]))
        for business in ("R11", "R21", "R41"):
            self.check("review", dict(withdraw, business=business))
        self.check("conflict", dict(withdraw, business="R42"))
        self.check("unknown", dict(withdraw, business=None))
        self.check("conflict", dict(withdraw, original_applicant=False))
        self.check("unknown", dict(withdraw, shared=True))
        self.check("review", dict(withdraw, shared=True, co_signed=True))
        self.assertIn("R42", self.check("unknown", {"action": "revoke"})["route"])
        self.check("unknown", {"action": "revoke", "decision": True})
        self.assertIn(
            "R44", self.check("unknown", {"action": "cancel", "holder": True})["route"]
        )

    def test_registration_must_exist_for_revoke_or_cancel(self):
        for action in ("revoke", "cancel"):
            data = {
                "action": action,
                "registered": True,
                "business": "R11",
                "holder": True,
                "decision": True,
                "shared": False,
                "certificate_type": "paper",
            }
            self.check("review", data)
            self.check("review", dict(data, business="R21"))
            self.check("unknown", dict(data, registered=None))
            self.check("conflict", dict(data, registered=False))
            self.check("conflict", dict(data, business="R41"))
            self.check("unknown", dict(data, business=["invalid"]))
            self.check("unknown", dict(data, business=None))
        self.check(
            "unknown", {"action": "revoke", "registered": True, "business": "R11"}
        )

    def test_cancel_requires_shared_consent_and_distinguishes_originals(self):
        data = {
            "action": "cancel",
            "registered": True,
            "business": "R11",
            "holder": True,
            "shared": True,
            "co_signed": True,
            "rights": "disputed",
        }
        self.check("unknown", data)
        paper = dict(data, certificate_type="paper")
        self.assertIn("寄回", self.check("review", paper)["next"])
        self.check("unknown", dict(paper, co_signed=False))
        self.check("unknown", dict(paper, shared=None))
        electronic = dict(data, certificate_type="electronic")
        self.assertIn("无需邮寄", self.check("review", electronic)["next"])
        lost = dict(data, certificate_type="lost_paper")
        self.check("unknown", lost)
        self.check("review", dict(lost, loss_statement=True))

    def test_out_of_scope_and_invalid_values_do_not_leak(self):
        for action in ("other", ["bad"], "unrecognized"):
            result = self.check(
                "unknown", {"action": action, "identifier": "SENSITIVE"}
            )
            self.assertNotIn("SENSITIVE", json.dumps(result))
            self.assertNotIn("R11", result["route"])
        self.check("unknown", example(origin="invalid"))
        self.check("unknown", example(edition=[]))
        self.check("unknown", example(proof="SENSITIVE"))
        self.check("unknown", ["SENSITIVE"])
        for action in (
            "register",
            "transfer",
            "license",
            "prefix",
            "rename",
            "publish",
            "withdraw",
            "cancel",
            "revoke",
            "correction",
        ):
            data = {
                k: ["SENSITIVE"]
                for k in (
                    "field",
                    "business",
                    "party",
                    "origin",
                    "rights",
                    "proof",
                    "registered",
                    "certificate_type",
                    "notice",
                    "previous",
                )
            }
            result = self.check("unknown", dict(data, action=action))
            self.assertNotIn("SENSITIVE", json.dumps(result))
