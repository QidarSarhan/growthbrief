"""Page-field report tests using fictional supplied values."""

from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "growthbrief" / "scripts"))
import growthbrief


class SeoAuditTest(unittest.TestCase):
    def setUp(self):
        self.brief = growthbrief.parse_brief(
            (ROOT / "examples" / "synthetic-brief.json").read_bytes()
        )

    def audit(self):
        return growthbrief.build_review_artifacts(self.brief)["seo-audit.md"]

    def test_fixture_flags_missing_description(self):
        self.assertIn("- Description: **UNPROVEN** — Missing field.", self.audit())

    def test_blank_fields_are_distinct_from_omitted_fields(self):
        self.brief["pages"] = [{"id": "sample", "title": " \t", "h1": "\u2003"}]
        audit = self.audit()
        for field in ("Title", "H1"):
            self.assertIn(f"- {field}: **UNPROVEN** — Blank field.", audit)
        self.assertIn("- Description: **UNPROVEN** — Missing field.", audit)

    def test_empty_page_list_reports_missing_input(self):
        self.brief["pages"] = []
        self.assertIn("Missing input: no pages supplied.", self.audit())

    def test_omitted_page_list_reports_missing_input(self):
        del self.brief["pages"]
        self.assertIn("Missing input: no pages supplied.", self.audit())

    def test_duplicate_titles_use_unicode_case_and_whitespace_normalization(self):
        self.brief["pages"] = [
            {"id": "alpha", "title": " Café   Guide "},
            {"id": "beta", "title": "CAFE\u0301 GUIDE"},
        ]
        audit = self.audit()
        for peer in ("alpha", "beta"):
            self.assertIn(f"Duplicate supplied title also appears on: {peer}.", audit)

    def test_blank_titles_do_not_count_as_duplicates(self):
        self.brief["pages"] = [
            {"id": "alpha", "title": ""},
            {"id": "beta", "title": "  "},
        ]
        self.assertNotIn("Duplicate supplied title", self.audit())

    def test_supplied_unicode_fields_are_displayed(self):
        self.brief["pages"] = [
            {"id": "sample", "title": "Café", "description": "ورشة", "h1": "手帳"}
        ]
        audit = self.audit()
        self.assertIn("- Supplied Title: Café", audit)
        self.assertIn("- Supplied Description: ورشة", audit)
        self.assertIn("- Supplied H1: 手帳", audit)

    def test_hostile_markup_is_displayed_inline(self):
        self.brief["pages"][0]["title"] = "<img src=x>\n## Injected [link](example)"
        audit = self.audit()
        self.assertIn(r"&lt;img src\=x&gt; \#\# Injected \[link\]\(example\)", audit)
        self.assertNotIn("\n## Injected", audit)

    def test_scope_is_limited_to_supplied_page_fields(self):
        self.brief["offer"] = "Offer outside the audit scope"
        audit = self.audit()
        self.assertIn("Scope: supplied page fields. Search performance is UNPROVEN.", audit)
        self.assertNotIn(self.brief["offer"], audit)

    def test_record_order_and_synthetic_label(self):
        self.brief["pages"].append({"id": "alpha"})
        audit = self.audit()
        self.assertIn("**SYNTHETIC**", audit)
        self.assertLess(audit.index("## Page alpha"), audit.index(r"## Page workshop\-planner"))
        self.brief["pages"].reverse()
        self.assertEqual(audit, self.audit())
        self.brief["synthetic"] = False
        self.assertNotIn("SYNTHETIC", self.audit())
