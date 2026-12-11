"""Release metadata, synthetic excerpt, and skill ZIP checks."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "skills" / "growthbrief" / "scripts"))
import build
import growthbrief


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.release = {name: build.read_source(name) for name in build.RELEASE_FILES}

    def setUp(self):
        self.sources = self.release.copy()

    def test_frontmatter(self):
        path = "skills/growthbrief/SKILL.md"
        self.assertEqual(build.skill_identity(self.sources[path]),
                         ("growthbrief", "Apache-2.0", "0.1.0"))
        with self.assertRaisesRegex(build.BuildError, "frontmatter"):
            build.skill_identity(self.sources[path].replace("metadata:", "meta:"))

    def test_metadata_alignment(self):
        self.assertEqual(build.check_metadata(self.sources), "0.1.0")
        self.sources["CHANGELOG.md"] = "# Changelog\n\n## 0.2.0\n"
        with self.assertRaisesRegex(build.BuildError, "changelog"):
            build.check_metadata(self.sources)

    def test_explicit_invocation(self):
        product = json.loads(self.sources["product.json"])
        product["allow_implicit_invocation"] = True
        self.sources["product.json"] = json.dumps(product)
        with self.assertRaisesRegex(build.BuildError, "explicit"):
            build.check_metadata(self.sources)
        product["allow_implicit_invocation"] = False
        self.sources["product.json"] = json.dumps(product)
        path = "skills/growthbrief/agents/openai.yaml"
        self.sources[path] = self.sources[path].replace(": false", ": true")
        with self.assertRaisesRegex(build.BuildError, "descriptor"):
            build.check_metadata(self.sources)

    def test_invalid_metadata_strings_exit_cleanly(self):
        original = json.loads(self.sources["product.json"])
        for key in ("display_name", "short_description", "default_prompt"):
            for value in (None, 17, False, [], {}):
                with self.subTest(key=key, value=value):
                    self.sources["product.json"] = json.dumps({**original, key: value})
                    stderr = io.StringIO()
                    stdout = io.StringIO()
                    with (patch.object(build.Path, "cwd", return_value=ROOT),
                          patch.object(build, "read_source", side_effect=self.sources.__getitem__),
                          redirect_stderr(stderr), redirect_stdout(stdout)):
                        self.assertEqual(build.main(["--check"]), 2)
                    self.assertEqual(stdout.getvalue(), "")
                    self.assertEqual(stderr.getvalue(), f"build: {key} must be a string\n")

    def test_release_rejects_hard_link(self):
        with tempfile.TemporaryDirectory() as temporary:
            parent = Path(temporary).resolve()
            checkout = parent / "checkout"
            checkout.mkdir()
            outside = parent / "outside.json"
            outside.write_text("{}", encoding="utf-8")
            try:
                os.link(outside, checkout / "product.json")
            except (OSError, NotImplementedError) as error:
                self.skipTest(f"Hard links unavailable ({type(error).__name__})")
            with patch.object(build, "ROOT", checkout):
                with self.assertRaisesRegex(build.BuildError, "invalid release path"):
                    build.read_source("product.json")

    def assert_check_failure(self, message, argv=None):
        stderr = io.StringIO()
        with (patch.object(build.Path, "cwd", return_value=ROOT),
              patch.object(build, "read_source", side_effect=self.sources.__getitem__),
              redirect_stderr(stderr), redirect_stdout(io.StringIO())):
            self.assertEqual(build.main(["--check"] if argv is None else argv), 2)
        allowed = (message,) if isinstance(message, str) else tuple(message)
        self.assertIn(stderr.getvalue(), tuple(f"build: {m}\n" for m in allowed))

    def test_demo_check_uses_snapshot(self):
        self.sources[build.SCRIPT] += (
            "\noriginal = build_artifacts\n"
            "def build_artifacts(brief):\n"
            "    reports = original(brief)\n"
            "    reports['ad-copy.md'] += 'snapshot drift'\n"
            "    return reports\n"
        )
        with patch.dict(sys.modules, {"growthbrief": growthbrief}):
            self.assert_check_failure(f"synthetic demo drift: {build.DEMO}")

    def test_deep_metadata_returns_build_diagnostic(self):
        self.sources["product.json"] = "[" * 10_000 + "]" * 10_000
        # Whether json.loads raises RecursionError depends on the Python version; both are clean diagnostics.
        self.assert_check_failure(("invalid or unreadable release input", "product metadata must be an object"))

    def test_renderer_syntax_error_returns_build_diagnostic(self):
        self.sources[build.SCRIPT] = "def broken(\n"
        self.assert_check_failure("invalid or unreadable release input")

    def test_incomplete_renderer_returns_build_diagnostic(self):
        for source in ("", self.sources[build.SCRIPT] + "\ndel build_artifacts\n"):
            self.sources[build.SCRIPT] = source
            for argv in (["--check"], ["--dist", "--expect-tag", "v0.1.0"]):
                with self.subTest(empty=not source, mode=argv[0]):
                    self.assert_check_failure("incomplete release renderer", argv)

    def test_demo_drift(self):
        build.check_demo(self.sources, growthbrief)
        self.sources["docs/demo/growthbrief-output.txt"] += "stale line\n"
        with self.assertRaisesRegex(build.BuildError, "demo drift"):
            build.check_demo(self.sources, growthbrief)

    def test_tag_mismatch(self):
        build.check_tag("v0.1.0", "0.1.0")
        with self.assertRaisesRegex(build.BuildError, "tag"):
            build.check_tag("v0.2.0", "0.1.0")

    def test_deterministic_zip(self):
        first = build.make_zip(self.sources)
        reversed_sources = dict(reversed(list(self.sources.items())))
        self.assertEqual(first, build.make_zip(reversed_sources))
        with zipfile.ZipFile(io.BytesIO(first)) as archive:
            self.assertTrue(all(info.date_time == (1980, 1, 1, 0, 0, 0)
                                for info in archive.infolist()))

    def test_exact_zip_payload(self):
        expected = [
            "growthbrief/LICENSE",
            "growthbrief/SKILL.md",
            "growthbrief/agents/openai.yaml",
            "growthbrief/references/input-format.md",
            "growthbrief/references/limits.md",
            "growthbrief/scripts/growthbrief.py",
        ]
        with zipfile.ZipFile(io.BytesIO(build.make_zip(self.sources))) as archive:
            self.assertEqual(archive.namelist(), expected)
            for entry in expected:
                source = "LICENSE" if entry.endswith("/LICENSE") else f"skills/{entry}"
                self.assertEqual(archive.read(entry), self.sources[source].encode("utf-8"))
                info = archive.getinfo(entry)
                self.assertEqual(info.create_system, 3)
                mode = 0o755 if entry == "growthbrief/scripts/growthbrief.py" else 0o644
                self.assertEqual(info.external_attr >> 16, stat.S_IFREG | mode)

    def test_checkout_fixture_excluded_from_zip(self):
        self.assertIn("examples/synthetic-brief.json", self.sources)
        original = build.make_zip(self.sources)
        self.sources["examples/synthetic-brief.json"] = "a different fixture"
        self.assertEqual(build.make_zip(self.sources), original)
