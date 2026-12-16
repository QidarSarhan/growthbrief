"""Workspace path and transactional output tests using synthetic data."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "growthbrief" / "scripts"))
import growthbrief


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.sandbox = Path(temporary.name).resolve()
        self.workspace = self.sandbox / "workspace"
        self.workspace.mkdir()
        previous = Path.cwd()
        os.chdir(self.workspace)
        self.addCleanup(os.chdir, previous)

    def assert_error(self, field, code, operation, *args):
        with self.assertRaises(growthbrief.BriefError) as raised:
            operation(*args)
        self.assertEqual((raised.exception.field, raised.exception.code), (field, code))

    def symlink(self, target, name, *, directory=False):
        try:
            (self.workspace / name).symlink_to(target, target_is_directory=directory)
        except (OSError, NotImplementedError) as error:
            self.skipTest(f"Symlinks unavailable ({type(error).__name__})")

    def test_nested_unicode_brief_with_supported_separators(self):
        folder = self.workspace / "caf\u00e9"
        folder.mkdir()
        (folder / "sample.json").write_bytes(b"{}")
        for separator in {"/", os.sep}:
            with self.subTest(separator=separator):
                self.assertEqual(growthbrief.read_brief(f"caf\u00e9{separator}sample.json"), b"{}")

    def test_brief_rejects_hard_link(self):
        outside = self.sandbox / "outside.json"
        outside.write_bytes(b"{}")
        try:
            os.link(outside, self.workspace / "brief.json")
        except (OSError, NotImplementedError) as error:
            self.skipTest(f"Hard links unavailable ({type(error).__name__})")
        self.assert_error("brief", "invalid_path", growthbrief.read_brief, "brief.json")

    def test_traversal_rooted_and_empty_components(self):
        paths = ("", ".", "..", "../brief.json", "in/../brief.json", "in\\..\\brief.json",
                 "/brief.json", "\\brief.json", "in//brief.json", "./brief.json", "in/")
        for path in paths:
            with self.subTest(path=path):
                self.assert_error("brief", "invalid_path", growthbrief.read_brief, path)
                self.assert_error("output", "invalid_path", growthbrief.publish_artifacts,
                                  path, {"report.md": "test"})

    def test_windows_path_variants_are_rejected_on_all_platforms(self):
        paths = (r"C:brief.json", r"C:\brief.json", r"\\host\share\brief.json",
                 r"\\?\C:\brief.json", r"\\.\NUL", "brief.json:stream", "con.txt",
                 "NUL .json", "LPT\u00b9.log", "CONOUT$", "dir./brief.json", "brief.json ",
                 "brief\x00.json", "brief?.json")
        for path in paths:
            with self.subTest(path=path):
                self.assert_error("brief", "invalid_path", growthbrief.read_brief, path)
                self.assert_error("output", "invalid_path", growthbrief.publish_artifacts,
                                  path, {"report.md": "test"})

    def test_windows_short_name_patterns_are_rejected_on_all_platforms(self):
        for path in ("BRIEF~1.JSO", "PARENT~12/brief.json", r"nested\report~3.md"):
            with self.subTest(path=path):
                self.assert_error("brief", "invalid_path", growthbrief.read_brief, path)
                self.assert_error("output", "invalid_path", growthbrief.publish_artifacts,
                                  path, {"report.md": "test"})

    def test_brief_read_is_bounded(self):
        Path("brief.json").write_bytes(b"x" * (growthbrief.MAX_BYTES + 100))
        self.assertEqual(len(growthbrief.read_brief("brief.json")), growthbrief.MAX_BYTES + 1)

    def test_in_place_change_during_brief_read(self):
        path = Path("brief.json")
        path.write_bytes(b"{}")
        original = growthbrief.entry_stat
        checks = []

        def change(parent, parent_fd, name):
            checks.append(name)
            if len(checks) == 3:
                path.write_bytes(b"changed")
            return original(parent, parent_fd, name)

        with patch.object(growthbrief, "entry_stat", side_effect=change):
            self.assert_error("brief", "path_changed", growthbrief.read_brief, str(path))

    def test_directory_is_not_a_brief(self):
        Path("brief.json").mkdir()
        self.assert_error("brief", "invalid_path", growthbrief.read_brief, "brief.json")

    @unittest.skipUnless(sys.platform == "linux", "Requires a FIFO")
    def test_fifo_is_rejected(self):
        os.mkfifo("brief.json")
        self.assert_error("brief", "invalid_path", growthbrief.read_brief, "brief.json")

    def test_input_symlink_is_rejected(self):
        target = self.sandbox / "outside.json"
        target.write_bytes(b"outside")
        self.symlink(target, "brief.json")
        self.assert_error("brief", "invalid_path", growthbrief.read_brief, "brief.json")

    def test_link_parent_is_rejected_for_input_and_output(self):
        (self.sandbox / "brief.json").write_bytes(b"outside")
        self.symlink(self.sandbox, "linked", directory=True)
        self.assert_error("brief", "invalid_path", growthbrief.read_brief, "linked/brief.json")
        self.assert_error("output", "invalid_path", growthbrief.publish_artifacts,
                          "linked/reports", {"report.md": "test"})
        self.assertFalse((self.sandbox / "reports").exists())

    @unittest.skipUnless(sys.platform == "win32", "Requires Windows junctions")
    def test_real_junction_is_rejected_for_input_and_output(self):
        (self.sandbox / "brief.json").write_bytes(b"outside")
        junction = self.workspace / "linked"
        try:
            result = subprocess.run(
                ["cmd.exe", "/d", "/c", "mklink", "/J", "linked", ".."],
                cwd=self.workspace, capture_output=True, timeout=10,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            self.skipTest(f"Junction creation unavailable ({type(error).__name__})")
        if result.returncode:
            self.skipTest(f"mklink /J unavailable (exit {result.returncode})")
        self.addCleanup(junction.rmdir)
        self.assert_error("brief", "invalid_path", growthbrief.read_brief, "linked/brief.json")
        self.assert_error("output", "invalid_path", growthbrief.publish_artifacts,
                          "linked/reports", {"report.md": "test"})
        self.assertFalse((self.sandbox / "reports").exists())

    def test_reparse_flag_is_rejected_even_when_mode_is_directory(self):
        from types import SimpleNamespace

        info = SimpleNamespace(st_mode=stat.S_IFDIR,
                               st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
        self.assert_error("output", "invalid_path", growthbrief.check_type,
                          info, stat.S_ISDIR, "output")

    @unittest.skipUnless(sys.platform == "linux", "Windows handles pin the entry")
    def test_brief_identity_change_between_check_and_open(self):
        Path("brief.json").write_bytes(b"original")
        Path("replacement.json").write_bytes(b"replacement")
        open_brief = growthbrief.open_brief

        def swap(stack, parent, parent_fd, name, expected):
            os.replace("replacement.json", "brief.json")
            return open_brief(stack, parent, parent_fd, name, expected)

        with patch.object(growthbrief, "open_brief", side_effect=swap):
            self.assert_error("brief", "path_changed", growthbrief.read_brief, "brief.json")

    def test_cli_read_failure_does_not_echo_path(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            result = growthbrief.main(["validate", "missing-private-label.json", "--format", "json"])
        self.assertEqual(result, 2)
        self.assertEqual(json.loads(stdout.getvalue()), {
            "schema_version": 1, "status": "error", "artifacts": [],
            "diagnostics": [{"field": "brief", "code": "read_failed"}],
        })

    def test_publish_complete_utf8_set_to_existing_parent(self):
        Path("runs").mkdir()
        artifacts = {"report.md": "Caf\u00e9\n", "scorecard.csv": "week,actual\n1,\n"}
        paths = growthbrief.publish_artifacts(os.path.join("runs", "reports"), artifacts)
        self.assertEqual(paths, ["runs/reports/report.md", "runs/reports/scorecard.csv"])
        for path, content in zip(paths, artifacts.values()):
            self.assertEqual(Path(path).read_bytes(), content.encode("utf-8"))
        self.assertEqual(list(Path("runs").iterdir()), [Path("runs/reports")])

    def test_publish_refuses_existing_file_and_empty_directory(self):
        Path("file").write_bytes(b"unchanged")
        Path("directory").mkdir()
        for path in ("file", "directory"):
            with self.subTest(path=path):
                self.assert_error("output", "output_exists", growthbrief.publish_artifacts,
                                  path, {"report.md": "test"})
        self.assertEqual(Path("file").read_bytes(), b"unchanged")
        self.assertEqual(list(Path("directory").iterdir()), [])

    def test_publish_requires_existing_parent(self):
        self.assert_error("output", "write_failed", growthbrief.publish_artifacts,
                          "missing/reports", {"report.md": "test"})
        self.assertEqual(list(self.workspace.iterdir()), [])

    def test_publish_rejects_nonflat_or_colliding_artifact_names(self):
        for artifacts in ({}, {"nested/report.md": "test"}, {"A.md": "a", "a.md": "b"}):
            with self.subTest(artifacts=artifacts):
                self.assert_error("output", "invalid_artifacts", growthbrief.publish_artifacts,
                                  "reports", artifacts)
        self.assertEqual(list(self.workspace.iterdir()), [])

    @unittest.skipUnless(sys.platform == "linux", "Requires POSIX permission bits")
    def test_publish_rejects_group_writable_parent(self):
        Path("shared").mkdir()
        Path("shared").chmod(0o770)
        self.assert_error("output", "untrusted_directory", growthbrief.publish_artifacts,
                          "shared/reports", {"report.md": "test"})
        self.assertEqual(list(Path("shared").iterdir()), [])

    def test_staged_write_failure_cleans_up_and_allows_retry(self):
        artifacts = {"first.md": "first", "second.md": "second"}
        open_artifact = growthbrief.open_artifact

        def fail_second(stage, stage_fd, name):
            if name == "second.md":
                raise OSError("synthetic write failure")
            return open_artifact(stage, stage_fd, name)

        with patch.object(growthbrief, "open_artifact", side_effect=fail_second):
            self.assert_error("output", "write_failed", growthbrief.publish_artifacts,
                              "reports", artifacts)
        self.assertEqual(list(self.workspace.iterdir()), [])
        growthbrief.publish_artifacts("reports", artifacts)
        self.assertEqual({path.name for path in Path("reports").iterdir()}, set(artifacts))

    def test_cleanup_failure_reports_original_diagnostic_first(self):
        brief = ROOT / "examples" / "synthetic-brief.json"
        Path("brief.json").write_bytes(brief.read_bytes())
        cases = (
            (OSError("synthetic write failure"), "write_failed", "json"),
            (growthbrief.BriefError("output", "path_changed"), "path_changed", "text"),
        )
        for failure, code, output_format in cases:
            with self.subTest(code=code):
                stdout = io.StringIO()
                with patch.object(growthbrief, "open_artifact", side_effect=failure), \
                        patch.object(os, "rmdir", side_effect=OSError("synthetic cleanup failure")), \
                        redirect_stdout(stdout):
                    result = growthbrief.main(
                        ["plan", "brief.json", "-o", "reports", "--format", output_format]
                    )
                self.assertEqual(result, 2)
                self.assertFalse(Path("reports").exists())
                if output_format == "json":
                    payload = json.loads(stdout.getvalue())
                    self.assertEqual(payload["artifacts"], [])
                    self.assertEqual(payload["diagnostics"], [
                        {"field": "output", "code": code},
                        {"field": "output", "code": "cleanup_failed"},
                    ])
                else:
                    self.assertEqual(stdout.getvalue().splitlines(),
                                     [f"output: {code}", "output: cleanup_failed"])

    def test_empty_destination_created_during_staging_is_preserved(self):
        rename = growthbrief.rename_exclusive

        def create_destination(parent, parent_fd, source, destination):
            (parent / destination).mkdir()
            return rename(parent, parent_fd, source, destination)

        with patch.object(growthbrief, "rename_exclusive", side_effect=create_destination):
            self.assert_error("output", "output_exists", growthbrief.publish_artifacts,
                              "reports", {"report.md": "test"})
        self.assertEqual(list(self.workspace.iterdir()), [self.workspace / "reports"])
        self.assertEqual(list(Path("reports").iterdir()), [])

    @unittest.skipUnless(sys.platform == "linux", "Windows handles pin the parent")
    def test_parent_swap_before_publication_cleans_original_stage(self):
        Path("parent").mkdir()
        open_artifact = growthbrief.open_artifact

        def swap(stage, stage_fd, name):
            Path("parent").rename("moved")
            Path("parent").mkdir()
            return open_artifact(stage, stage_fd, name)

        with patch.object(growthbrief, "open_artifact", side_effect=swap):
            self.assert_error("output", "path_changed", growthbrief.publish_artifacts,
                              "parent/reports", {"report.md": "test"})
        self.assertEqual(list(Path("moved").iterdir()), [])
        self.assertEqual(list(Path("parent").iterdir()), [])

    def test_competing_writers_leave_one_complete_result_and_no_stage(self):
        rendezvous = threading.Barrier(2, timeout=10)
        rename = growthbrief.rename_exclusive

        def race(parent, parent_fd, source, destination):
            self.assertFalse(Path("reports").exists())
            rendezvous.wait()
            return rename(parent, parent_fd, source, destination)

        def publish(label):
            try:
                growthbrief.publish_artifacts("reports", {"first.md": label, "second.md": label})
            except growthbrief.BriefError as error:
                return error.code
            return label

        with patch.object(growthbrief, "rename_exclusive", side_effect=race):
            with ThreadPoolExecutor(max_workers=2) as executor:
                results = list(executor.map(publish, ("writer-a", "writer-b")))
        self.assertEqual(results.count("output_exists"), 1)
        winner = next(result for result in results if result != "output_exists")
        self.assertEqual(list(self.workspace.iterdir()), [self.workspace / "reports"])
        self.assertEqual({p.name: p.read_text(encoding="utf-8") for p in Path("reports").iterdir()},
                         {"first.md": winner, "second.md": winner})
