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
                    with patch.object(build.Path, "cwd", return_value=ROOT), \
                            patch.object(build, "read_source", side_effect=self.sources.__getitem__), \
                            redirect_stderr(stderr), redirect_stdout(stdout):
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
        with patch.object(build.Path, "cwd", return_value=ROOT), \
                patch.object(build, "read_source", side_effect=self.sources.__getitem__), \
                redirect_stderr(stderr), redirect_stdout(io.StringIO()):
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

    def test_generate_and_check_both_readmes(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(build, "ROOT", Path(tmp).resolve()):
            build.sync_readmes(self.sources, generate=True)
            build.sync_readmes(self.sources, generate=False)
            english = build.read_source("README.md")
            arabic = build.read_source("README.ar.md")
            self.assertIn("العربية", english)
            self.assertIn("موجز", arabic)
            commands = [line for line in english.splitlines() if line.startswith("python3 -I skills/")]
            self.assertEqual(len(commands), 3)
            for token in commands + ["py -3 -I", "3.11", "3.13", "--format json",
                                     "UNPROVEN", "dist/growthbrief-skill.zip", "v0.1.0",
                                     "رمز الخروج 0", "رمز الخروج 2"]:
                self.assertIn(token, arabic)
            for name in growthbrief.build_artifacts(growthbrief.parse_brief(
                    self.sources[build.FIXTURE].encode("utf-8"))):
                self.assertIn(name, arabic)
            (build.ROOT / "README.ar.md").write_bytes(b"stale")
            with self.assertRaisesRegex(build.BuildError, "README.ar.md"):
                build.sync_readmes(self.sources, generate=False)

    def test_readme_replace_failure_preserves_previous_file(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(build, "ROOT", Path(tmp).resolve()):
            old = build.ROOT / "README.md"
            old.write_bytes(b"previous")
            with patch.object(os, "replace", side_effect=OSError), self.assertRaises(OSError):
                build.sync_readmes(self.sources, generate=True)
            self.assertEqual(old.read_bytes(), b"previous")
            self.assertEqual(list(build.ROOT.iterdir()), [old])

    def test_readme_generation_refuses_link_outside_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve() / "checkout"
            root.mkdir()
            outside = root.parent / "private"
            outside.write_bytes(b"unchanged")
            link = root / "README.md"
            try:
                link.symlink_to(outside)
            except (OSError, NotImplementedError):
                self.skipTest("Symlinks unavailable")
            with patch.object(build, "ROOT", root), self.assertRaises(build.BuildError):
                build.sync_readmes(self.sources, generate=True)
            self.assertTrue(link.is_symlink())
            self.assertEqual(outside.read_bytes(), b"unchanged")

    def test_release_source_changed_during_read(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(build, "ROOT", Path(tmp).resolve()):
            source = build.ROOT / "product.json"
            source.write_bytes(b"{}")
            original = os.fstat
            calls = []

            def change(fd):
                calls.append(fd)
                if len(calls) == 2:
                    source.write_bytes(b"changed")
                return original(fd)

            with patch.object(os, "fstat", side_effect=change):
                with self.assertRaisesRegex(build.BuildError, "invalid release path"):
                    build.read_source("product.json")

    def test_security_identifies_workspace_trust_boundary(self):
        security = " ".join(self.sources["SECURITY.md"].split())
        self.assertIn("resolved working directory", security)
        self.assertIn("route used to enter it", security)

    def test_linux_output_parent_requirements(self):
        english = " ".join(self.sources["docs/README.md.in"].split())
        self.assertIn("effective user must own the workspace and every output parent", english)
        self.assertIn("Group or other write permission", english)
        for name in build.READMES:
            self.assertIn("untrusted_directory", self.sources[f"docs/{name}.in"])

    def test_linux_runtime_prerequisites(self):
        for source in ("docs/README.md.in", "docs/README.ar.md.in", "skills/growthbrief/SKILL.md"):
            for term in ("O_PATH", "/proc/self/fd", "renameat2", "RENAME_NOREPLACE"):
                self.assertIn(term, self.sources[source])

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
