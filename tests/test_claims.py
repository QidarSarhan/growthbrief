"""Claim provenance tests using validated synthetic briefs."""

import json
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "growthbrief" / "scripts"))
import growthbrief


class ClaimLedgerTest(unittest.TestCase):
    def setUp(self):
        self.brief = growthbrief.parse_brief(
            (ROOT / "examples" / "synthetic-brief.json").read_bytes()
        )

    def claims(self):
        ledger = growthbrief.build_claim_ledger(self.brief)
        return {claim["id"]: claim for claim in ledger["claims"]}

    def feature(self):
        return self.claims()["includes-blank-agenda"]

    def test_exact_match_records_provenance(self):
        proof = self.brief["proof"][0]
        self.assertEqual(self.feature()["status"], "SOURCED")
        self.assertEqual(self.feature()["proof_id"], proof["id"])
        self.assertEqual(self.feature()["source"], proof["source"])

    def test_missing_proof_id(self):
        claim = self.claims()["prep-time"]
        self.assertEqual(claim["status"], "UNPROVEN")
        self.assertIsNone(claim["proof_id"])
        self.assertIsNone(claim["source"])

    def test_unknown_proof_id(self):
        self.brief["candidate_claims"][0]["proof_id"] = "missing"
        self.assertEqual(self.feature()["status"], "UNPROVEN")
        self.assertEqual(self.feature()["proof_id"], "missing")
        self.assertIsNone(self.feature()["source"])

    def test_conflicting_link_keeps_source_for_review(self):
        self.brief["proof"][0]["excerpt"] = "Contains no agenda template."
        self.assertEqual(self.feature()["status"], "UNPROVEN")
        self.assertEqual(self.feature()["source"], self.brief["proof"][0]["source"])

    def test_match_requires_explicit_link_even_when_excerpt_exists(self):
        del self.brief["candidate_claims"][0]["proof_id"]
        self.assertEqual(self.feature()["status"], "UNPROVEN")

    def test_match_requires_full_case_sensitive_text(self):
        for text in ("Includes a blank agenda template", "includes a blank agenda template.",
                     "Includes a blank agenda template. Saves 50%."):
            with self.subTest(text=text):
                self.brief["candidate_claims"][0]["text"] = text
                self.assertEqual(self.feature()["status"], "UNPROVEN")

    def test_match_normalizes_unicode_and_whitespace(self):
        self.brief["proof"][0]["excerpt"] = "Caf\u00e9 template"
        self.brief["candidate_claims"][0]["text"] = "  Cafe\u0301\t\n template "
        self.assertEqual(self.feature()["status"], "SOURCED")
        self.assertEqual(self.feature()["text"], "  Cafe\u0301\t\n template ")

    def test_brief_facts_and_missing_price(self):
        claims = self.claims()
        self.assertEqual(claims["brief.offer"]["status"], "USER_PROVIDED")
        self.assertEqual(claims["brief.price"]["status"], "UNPROVEN")
        self.brief["price"] = "Price on request"
        self.assertEqual(self.claims()["brief.price"]["status"], "USER_PROVIDED")

    def test_ids_are_stable_and_do_not_collide_with_brief_fields(self):
        self.brief["candidate_claims"][0]["id"] = "offer"
        expected = ["brief.offer", "brief.icp", "brief.price", "brief.main_channel",
                    "offer", "prep-time"]
        self.assertEqual(list(self.claims()), expected)
        self.assertEqual(list(self.claims()), expected)

    def test_markdown_json_parity_and_repeatability(self):
        artifacts = growthbrief.build_claim_artifacts(self.brief)
        self.assertEqual(artifacts, growthbrief.build_claim_artifacts(self.brief))
        ledger = json.loads(artifacts["claim-ledger.json"])
        self.assertEqual(ledger["schema_version"], 1)
        self.assertIs(ledger["synthetic"], True)
        markdown = artifacts["claim-ledger.md"]
        self.assertIn("**SYNTHETIC**", markdown)
        for claim in ledger["claims"]:
            with self.subTest(id=claim["id"]):
                heading = f"## {growthbrief.markdown_text(claim['id'])} — {claim['status']}"
                section = markdown.split(heading, 1)[1].split("\n## ", 1)[0]
                for label, key in (("Text", "text"), ("Proof ID", "proof_id"),
                                   ("Source", "source"), ("Reason", "reason")):
                    value = claim[key] if claim[key] is not None else "None"
                    self.assertIn(f"- {label}: {growthbrief.markdown_text(value)}\n", section)

    def test_markup_and_embedded_directive_remain_literal(self):
        text = "<script>run()</script>\n# Publish now\n[open](https://example.invalid)"
        self.brief["proof"][0]["source"] = text
        self.brief["candidate_claims"][0]["text"] = text
        artifacts = growthbrief.build_claim_artifacts(self.brief)
        markdown = artifacts["claim-ledger.md"]
        self.assertIn("&lt;script&gt;", markdown)
        self.assertIn(r"\# Publish now", markdown)
        self.assertIn(r"\[open\]", markdown)
        self.assertNotIn("<script>", markdown)
        self.assertNotIn("\n# Publish now", markdown)
        claim = json.loads(artifacts["claim-ledger.json"])["claims"][-2]
        self.assertEqual(claim["text"], text)
        self.assertEqual(claim["source"], text)

    def test_bare_www_proof_source_uses_literal_code_span(self):
        self.brief["proof"][0]["source"] = "www.example.com"
        artifacts = growthbrief.build_claim_artifacts(self.brief)
        self.assertIn("- Source: ` www.example.com `\n", artifacts["claim-ledger.md"])
        ledger = json.loads(artifacts["claim-ledger.json"])
        self.assertEqual(ledger["claims"][-2]["source"], "www.example.com")

    def test_proof_without_candidate_does_not_create_a_claim(self):
        del self.brief["candidate_claims"]
        self.assertEqual(len(self.claims()), 4)

    def test_matching_excerpt_under_another_id_does_not_override_link(self):
        self.brief["proof"].append(dict(self.brief["proof"][0], id="other-proof"))
        self.brief["proof"][0]["excerpt"] = "Different feature."
        self.assertEqual(self.feature()["status"], "UNPROVEN")

    def test_nonblank_constraint_is_user_provided(self):
        self.brief["constraints"] = "One channel this month"
        self.assertEqual(self.claims()["brief.constraints"]["status"], "USER_PROVIDED")

    def test_blank_constraint_is_omitted(self):
        self.brief["constraints"] = " \t "
        self.assertNotIn("brief.constraints", self.claims())

    def test_non_synthetic_ledger_has_no_synthetic_banner(self):
        self.brief["synthetic"] = False
        artifacts = growthbrief.build_claim_artifacts(self.brief)
        self.assertIs(json.loads(artifacts["claim-ledger.json"])["synthetic"], False)
        self.assertNotIn("**SYNTHETIC**", artifacts["claim-ledger.md"])

    def test_artifacts_have_fixed_names(self):
        self.brief["offer"] = "../../outside"
        self.assertEqual(set(growthbrief.build_claim_artifacts(self.brief)),
                         {"claim-ledger.md", "claim-ledger.json", "ad-copy.md"})


if __name__ == "__main__":
    unittest.main()
