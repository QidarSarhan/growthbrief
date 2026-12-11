"""Ad draft tests using the product's synthetic fixture."""

from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "growthbrief" / "scripts"))
import growthbrief


class AdCopyTest(unittest.TestCase):
    def setUp(self):
        self.brief = growthbrief.parse_brief(
            (ROOT / "examples" / "synthetic-brief.json").read_bytes()
        )

    def ad(self):
        return growthbrief.build_claim_artifacts(self.brief)["ad-copy.md"]

    def test_fixture_includes_supported_feature(self):
        self.assertIn("Includes a blank agenda template.", self.ad())

    def test_fixture_excludes_unproven_prep_time_claim(self):
        self.assertNotIn("cuts preparation time in half", self.ad())

    def test_mismatched_excerpt_excludes_feature(self):
        self.brief["proof"][0]["excerpt"] = "Includes an instruction sheet."
        self.assertNotIn("Includes a blank agenda template.", self.ad())

    def test_evidence_free_draft_has_review_label_and_fixed_copy(self):
        self.brief["proof"] = []
        self.brief.pop("candidate_claims")
        ad = self.ad()
        self.assertIn("Human review required before publication.", ad)
        self.assertIn("See the offer details.", ad)
        self.assertNotIn("blank agenda template", ad)

    def test_unknown_price_is_omitted(self):
        self.assertIsNone(self.brief["price"])
        self.assertNotIn("price", self.ad().casefold())

    def test_declared_fields_cannot_bypass_claim_gate(self):
        self.brief["offer"] = "cuts preparation time in half"
        self.brief["price"] = "Best price worldwide"
        ad = self.ad()
        self.assertNotIn(self.brief["offer"], ad)
        self.assertNotIn(self.brief["price"], ad)

    def test_matching_outcome_guarantee_or_markup_is_omitted(self):
        for value in ("Guaranteed to double sales.", "<img src=x onerror=run()>"):
            with self.subTest(value=value):
                self.brief["candidate_claims"][0]["text"] = value
                self.brief["proof"][0]["excerpt"] = value
                self.assertNotIn(value, self.ad())
                self.assertNotIn("blank agenda template", self.ad())

    def test_normalized_feature_appears_once(self):
        feature = dict(self.brief["candidate_claims"][0], id="second-feature")
        feature["text"] = " Includes\t a blank agenda template. "
        self.brief["candidate_claims"][0]["text"] = feature["text"]
        self.brief["candidate_claims"].append(feature)
        self.assertEqual(self.ad().count("Includes a blank agenda template."), 1)

    def test_synthetic_label_follows_brief(self):
        self.assertIn("**SYNTHETIC**", self.ad())
        self.brief["synthetic"] = False
        self.assertNotIn("SYNTHETIC", self.ad())

    def test_proof_source_is_omitted_from_draft(self):
        self.brief["proof"][0]["source"] = "Internal product notes"
        self.assertNotIn("Internal product notes", self.ad())

    def test_unresolved_proof_id_excludes_feature(self):
        self.brief["candidate_claims"][0]["proof_id"] = "missing"
        self.assertNotIn("Includes a blank agenda template.", self.ad())


if __name__ == "__main__":
    unittest.main()
