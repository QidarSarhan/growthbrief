"""Competitor report tests using fictional supplied excerpts."""

from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "growthbrief" / "scripts"))
import growthbrief


def record(record_id, name, source, excerpt):
    return {"id": record_id, "name": name, "source": source, "excerpt": excerpt}


class CompetitorBriefTest(unittest.TestCase):
    def setUp(self):
        self.brief = growthbrief.parse_brief(
            (ROOT / "examples" / "synthetic-brief.json").read_bytes()
        )

    def report(self):
        return growthbrief.build_review_artifacts(self.brief)["competitor-brief.md"]

    def test_fixture_keeps_excerpt_with_attribution(self):
        self.assertIn(
            "- Supplied source: Fictional Paper Grove sample catalog\n"
            "- Supplied excerpt: Printable checklists for community workshops.",
            self.report(),
        )

    def test_omitted_competitor_list_reports_missing_input(self):
        del self.brief["competitors"]
        self.assertIn("Missing input: no competitor records supplied.", self.report())

    def test_empty_competitor_list_reports_missing_input(self):
        self.brief["competitors"] = []
        self.assertIn("Missing input: no competitor records supplied.", self.report())

    def test_omitted_and_blank_excerpts_report_missing_input(self):
        entry = self.brief["competitors"][0]
        del entry["excerpt"]
        self.assertIn("**UNPROVEN** — Missing input: no excerpt supplied.", self.report())
        entry["excerpt"] = "\t \u2003"
        self.assertIn("**UNPROVEN** — Missing input: no excerpt supplied.", self.report())

    def test_differing_sources_are_preserved_without_resolving_disagreement(self):
        self.brief["competitors"] = [
            record("alpha", "Café Press", "Sample catalog", "Digital downloads only."),
            record("beta", "CAFE\u0301  PRESS", "Sample flyer", "Print products only."),
        ]
        report = self.report()
        self.assertIn(
            "- Supplied source: Sample catalog\n- Supplied excerpt: Digital downloads only.",
            report,
        )
        self.assertIn(
            "- Supplied source: Sample flyer\n- Supplied excerpt: Print products only.",
            report,
        )
        self.assertEqual(report.count("**UNPROVEN** — Supplied excerpts differ"), 2)

    def test_duplicate_names_keep_separate_records_for_matching_excerpts(self):
        self.brief["competitors"] = [
            record("alpha", "Sample Press", "Catalog", "Workshop planners."),
            record("beta", "Sample Press", "Flyer", " Workshop   planners. "),
        ]
        report = self.report()
        self.assertIn("## Record alpha", report)
        self.assertIn("## Record beta", report)
        self.assertEqual(report.count("- Supplied name: Sample Press"), 2)
        self.assertNotIn("Supplied excerpts differ", report)

    def test_distinct_names_do_not_trigger_excerpt_disagreement(self):
        self.brief["competitors"] = [
            record("alpha", "Sample Press", "Catalog", "Digital downloads only."),
            record("beta", "Sample Shop", "Flyer", "Print products only."),
        ]
        self.assertNotIn("Supplied excerpts differ", self.report())

    def test_name_source_and_excerpt_are_literal_text(self):
        self.brief["competitors"] = [
            record("alpha", "<b>Press</b>", "[Docs](sample)", "Line one\n## Injected")
        ]
        report = self.report()
        self.assertIn(r"&lt;b&gt;Press&lt;\/b&gt;", report)
        self.assertIn(r"\[Docs\]\(sample\)", report)
        self.assertIn(r"Line one \#\# Injected", report)
        self.assertNotIn("\n## Injected", report)

    def test_scheme_less_source_labels_use_literal_code_spans(self):
        for label in ("www.example.com", "Catalog at example.com/docs", "`www.example.com`"):
            with self.subTest(label=label):
                self.brief["competitors"] = [record("alpha", "Press", label, "Excerpt")]
                fence = "``" if label.startswith("`") else "`"
                self.assertIn(f"- Supplied source: {fence} {label} {fence}\n", self.report())

    def test_report_does_not_import_price_or_comparison_from_other_brief_fields(self):
        self.brief["price"] = "$49"
        self.brief["offer"] = "Outperforms competitor products."
        report = self.report()
        self.assertIn("Statements in excerpts are UNPROVEN.", report)
        self.assertNotIn(self.brief["price"], report)
        self.assertNotIn(self.brief["offer"], report)

    def test_record_order_and_synthetic_label(self):
        self.brief["competitors"].append(record("alpha", "Sample Press", "Flyer", ""))
        report = self.report()
        self.assertIn("**SYNTHETIC**", report)
        self.assertLess(report.index("## Record alpha"), report.index(r"## Record paper\-grove"))
        self.brief["competitors"].reverse()
        self.assertEqual(report, self.report())
        self.brief["synthetic"] = False
        self.assertNotIn("SYNTHETIC", self.report())
