"""Version 1 brief validation tests using unittest discovery."""

import json
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "growthbrief" / "scripts"))
import growthbrief


class InputTest(unittest.TestCase):
    def setUp(self):
        self.brief = {
            "schema_version": 1,
            "synthetic": True,
            "offer": "Printable planners",
            "icp": "Volunteer organizers",
            "price": None,
            "main_channel": "Sample shop",
            "proof": [],
        }

    def encode(self):
        return json.dumps(self.brief).encode("utf-8")

    def assert_invalid(self, raw, field, code):
        with self.assertRaises(growthbrief.BriefError) as raised:
            growthbrief.parse_brief(raw)
        self.assertEqual((raised.exception.field, raised.exception.code), (field, code))

    def test_synthetic_fixture(self):
        raw = (ROOT / "examples" / "synthetic-brief.json").read_bytes()
        self.assertIs(growthbrief.parse_brief(raw)["synthetic"], True)

    def test_unknown_price_and_empty_proof(self):
        self.assertEqual(growthbrief.parse_brief(self.encode()), self.brief)

    def test_empty_json(self):
        self.assert_invalid(b"", "$", "invalid_json")

    def test_malformed_json(self):
        self.assert_invalid(b'{"offer":}', "$", "invalid_json")

    def test_duplicate_keys_at_root_and_in_records(self):
        for raw in (b'{"id":0,"id":1}', b'{"proof":[{"id":"a","id":"b"}]}'):
            with self.subTest(raw=raw):
                self.assert_invalid(raw, "$", "duplicate_key")

    def test_unknown_keys_at_root_and_in_records(self):
        self.brief["unexpected"] = True
        self.assert_invalid(self.encode(), "$", "unknown_key")
        del self.brief["unexpected"]
        self.brief["pages"] = [{"id": "page", "unexpected": True}]
        self.assert_invalid(self.encode(), "pages[0]", "unknown_key")

    def test_version_requires_integer_one(self):
        for version in (0, 2, True, 1.0, "1"):
            with self.subTest(version=version):
                self.brief["schema_version"] = version
                self.assert_invalid(self.encode(), "schema_version", "unsupported_version")

    def test_synthetic_requires_boolean(self):
        self.brief["synthetic"] = 1
        self.assert_invalid(self.encode(), "synthetic", "expected_boolean")

    def test_wrong_root_type(self):
        self.assert_invalid(b"[]", "$", "expected_object")

    def test_required_price_cannot_be_omitted(self):
        del self.brief["price"]
        self.assert_invalid(self.encode(), "price", "missing_field")

    def test_unicode_round_trip(self):
        self.brief["offer"] = "Caf\u00e9 \U0001f4d2"
        for ensure_ascii in (True, False):
            with self.subTest(ensure_ascii=ensure_ascii):
                raw = json.dumps(self.brief, ensure_ascii=ensure_ascii).encode("utf-8")
                self.assertEqual(growthbrief.parse_brief(raw), self.brief)

    def test_blank_required_text_and_optional_page_fields(self):
        self.brief["pages"] = [{"id": "page", "title": "\u2003"}]
        self.assertEqual(growthbrief.parse_brief(self.encode()), self.brief)
        self.brief["offer"] = "\u2003"
        self.assert_invalid(self.encode(), "offer", "blank_text")

    def test_invalid_encoding_and_bom(self):
        self.assert_invalid(b"\xff", "$", "invalid_encoding")
        self.assert_invalid(b"\xef\xbb\xbf" + self.encode(), "$", "invalid_json")

    def test_unpaired_surrogate(self):
        self.brief["offer"] = "\ud800"
        self.assert_invalid(self.encode(), "offer", "invalid_unicode")

    def test_nonstandard_constants(self):
        for constant in (b"NaN", b"Infinity", b"-Infinity"):
            with self.subTest(constant=constant):
                self.assert_invalid(b'{"price":' + constant + b'}', "$", "invalid_json")

    def test_byte_size_boundary(self):
        raw = self.encode()
        padded = raw.ljust(growthbrief.MAX_BYTES)
        self.assertEqual(growthbrief.parse_brief(padded), self.brief)
        self.assert_invalid(padded + b" ", "$", "too_large")

    def test_depth_limit(self):
        limit = growthbrief.MAX_DEPTH
        for depth, code in ((limit, "expected_object"), (limit + 1, "too_deep")):
            with self.subTest(depth=depth):
                self.assert_invalid(b"[" * depth + b"]" * depth, "$", code)

    def test_text_length_boundary(self):
        self.brief["offer"] = "x" * growthbrief.MAX_TEXT
        self.assertEqual(growthbrief.parse_brief(self.encode()), self.brief)
        self.brief["offer"] += "x"
        self.assert_invalid(self.encode(), "offer", "text_too_long")

    def test_record_count_boundary(self):
        self.brief["pages"] = [{"id": f"page-{i}"} for i in range(growthbrief.MAX_RECORDS)]
        self.assertEqual(growthbrief.parse_brief(self.encode()), self.brief)
        self.brief["pages"].append({"id": "extra"})
        self.assert_invalid(self.encode(), "pages", "too_many_records")

    def test_duplicate_record_ids(self):
        self.brief["pages"] = [{"id": "page"}, {"id": "page"}]
        self.assert_invalid(self.encode(), "pages[1].id", "duplicate_id")

    def test_invalid_record_id(self):
        self.brief["pages"] = [{"id": "Page"}]
        self.assert_invalid(self.encode(), "pages[0].id", "invalid_id")

    def test_unresolved_proof_id_is_valid_input(self):
        self.brief["candidate_claims"] = [
            {"id": "draft", "text": "Draft claim", "proof_id": "missing"}
        ]
        self.assertEqual(growthbrief.parse_brief(self.encode()), self.brief)
