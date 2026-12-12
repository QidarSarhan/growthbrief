"""Planning and scorecard tests using the synthetic checkout brief."""

import csv
import io
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "growthbrief" / "scripts"))
import growthbrief


class PlanningTest(unittest.TestCase):
    def setUp(self):
        self.brief = growthbrief.parse_brief(
            (ROOT / "examples" / "synthetic-brief.json").read_bytes()
        )

    def action_ids(self):
        return [action.id for action in growthbrief.rank_actions(self.brief)]

    def plan(self):
        return growthbrief.render_plan(self.brief, growthbrief.rank_actions(self.brief))

    def scorecard(self):
        scorecard = growthbrief.render_scorecard(
            self.brief, growthbrief.rank_actions(self.brief)
        )
        return csv.DictReader(io.StringIO(scorecard, newline=""))

    def test_fixture_ranks_page_fix_first_by_stable_tiebreak(self):
        actions = growthbrief.rank_actions(self.brief)
        self.assertEqual(self.action_ids(), ["fix-page-fields", "measure-baseline", "review-offer"])
        self.assertEqual([action.score for action in actions], [4, 4, 3])

    def test_sparse_brief_has_three_distinct_manual_actions(self):
        for field in ("pages", "competitors", "candidate_claims"):
            del self.brief[field]
        self.brief["proof"] = []
        self.assertEqual(self.action_ids(), ["measure-baseline", "review-offer", "review-evidence"])

    def test_blank_page_fields_are_actionable(self):
        self.brief["pages"][0]["description"] = " \t"
        self.assertIn("fix-page-fields", self.action_ids())

    def test_complete_page_fields_do_not_trigger_missing_field_action(self):
        self.brief["pages"][0]["description"] = "Sample planner description"
        self.assertNotIn("fix-page-fields", self.action_ids())

    def test_constraints_require_manual_confirmation_before_acting(self):
        self.brief["constraints"] = "No paid placements. One hour per week."
        plan = self.plan()
        self.assertIn("No paid placements. One hour per week.", plan)
        self.assertIn("Confirm capacity, budget, and channel restrictions before acting", plan)

    def test_plan_names_main_channel_and_defers_secondary_acquisition(self):
        self.assertIn("Main channel: Sample shop site", self.plan())
        self.assertIn("Deferred channel: a new paid acquisition channel", self.plan())

    def test_plan_covers_four_reviews_through_day_thirty(self):
        plan = self.plan()
        self.assertEqual(plan.count("- [ ] Week "), 4)
        self.assertIn("Week 4 (days 22–30)", plan)

    def test_scorecard_header_matches_contract(self):
        self.assertEqual(
            self.scorecard().fieldnames,
            ["week", "action_id", "metric", "baseline", "target", "actual", "source",
             "next_decision"],
        )

    def test_scorecard_tracks_each_ranked_action_each_week(self):
        actual = [(row["week"], row["action_id"]) for row in self.scorecard()]
        expected = [(str(week), action_id) for week in range(1, 5)
                    for action_id in self.action_ids()]
        self.assertEqual(actual, expected)

    def test_scorecard_leaves_unknown_measurements_blank(self):
        for row in self.scorecard():
            self.assertEqual([row[field] for field in ("baseline", "target", "actual", "source")],
                             ["", "", "", ""])
            self.assertTrue(row["next_decision"])

    def test_scorecard_does_not_interpolate_formula_like_brief_text(self):
        self.brief["main_channel"] = ' \t=1+1'
        self.brief["constraints"] = '+1+2'
        rows = list(self.scorecard())
        self.assertEqual(len(rows), 4 * len(self.action_ids()))
        for row in rows:
            self.assertTrue(all(not cell.lstrip().startswith(("=", "+", "-", "@"))
                                for cell in row.values()))

    def test_growthbrief_escapes_inline_text_and_marks_price_absent(self):
        self.brief["offer"] = "<img src=x>\n## Injected"
        report = growthbrief.render_growthbrief(self.brief)
        self.assertIn(r"&lt;img src\=x&gt; \#\# Injected", report)
        self.assertIn("Price: No value supplied.", report)
        self.assertIn("Source: Fictional Fable Fold workshop planner product specification", report)

    def test_growthbrief_uses_literal_code_span_for_bare_www_proof_source(self):
        self.brief["proof"][0]["source"] = "www.example.com"
        report = growthbrief.render_growthbrief(self.brief)
        self.assertIn("  - Source: ` www.example.com `\n", report)

    def test_synthetic_markers_follow_brief(self):
        for synthetic in (True, False):
            with self.subTest(synthetic=synthetic):
                self.brief["synthetic"] = synthetic
                self.assertEqual("**SYNTHETIC**" in self.plan(), synthetic)
                self.assertEqual("**SYNTHETIC**" in growthbrief.render_growthbrief(self.brief),
                                 synthetic)
                rows = list(self.scorecard())
                self.assertEqual(len(rows), 4 * len(self.action_ids()))
                for row in rows:
                    self.assertEqual(row["metric"].startswith("[SYNTHETIC] "), synthetic)

    def test_planning_artifacts_are_repeatable(self):
        self.assertEqual(growthbrief.build_artifacts(self.brief),
                         growthbrief.build_artifacts(self.brief))
