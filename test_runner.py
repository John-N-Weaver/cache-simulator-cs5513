"""
test_runner.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Dec 1, 2026

Verifies run_tests.py without invoking or modifying cache_sim.py or run_sim.sh.
The tests use small synthetic unittest suites and isolated temporary logs to
check measured intervals, actual test counts, append-only history, failure and
error statuses, visible skips, empty-suite rejection, and log-write failures.
One subprocess check also exercises the command-line interface (CLI), the
text-based mechanism for selecting test modules and a log path.

Run with: python3 run_tests.py test_runner
"""

import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import run_tests


def sample_suite(kind="pass"):
    """Return a fresh suite because unittest consumes suites during a run."""
    def check():
        if kind == "fail":
            raise AssertionError("deliberate test failure")
        if kind == "error":
            raise RuntimeError("deliberate test error")
        if kind == "skip":
            raise unittest.SkipTest("deliberate skip")
    return unittest.TestSuite([unittest.FunctionTestCase(check)])


class TestTimedRunner(unittest.TestCase):
    """Concrete counts, elapsed intervals, repeated runs and failure outcomes."""

    def test_measures_elapsed_interval_and_actual_count(self):
        """Use deterministic clock readings, not a flaky speed threshold."""
        with patch.object(run_tests.unittest.defaultTestLoader,
                          "loadTestsFromNames", return_value=sample_suite()), \
             patch.object(run_tests, "perf_counter", side_effect=[10.0, 10.6]), \
             patch.object(run_tests, "append_run") as save:
            code = run_tests.run_tests(["chosen_test"], stream=io.StringIO())
        self.assertEqual(code, 0)
        groups, result, elapsed = save.call_args.args[1:]
        self.assertEqual(groups, ["chosen_test"])
        self.assertEqual(result.testsRun, 1)
        self.assertAlmostEqual(elapsed, 0.600)

    def test_repeated_runs_append_without_erasing_history(self):
        """Each invocation needs its own measurement, including reruns."""
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "change_log.md"
            log.write_text("Earlier changes\n", encoding="utf-8")
            for elapsed in (0.600, 1.250):
                result = unittest.TextTestRunner(stream=io.StringIO()).run(sample_suite())
                run_tests.append_run(log, ["sample"], result, elapsed)
            text = log.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("Earlier changes\n"))
        self.assertEqual(text.count("- Tests run: 1\n"), 2)
        self.assertIn("- Elapsed wall-clock seconds: 0.600\n", text)
        self.assertIn("- Elapsed wall-clock seconds: 1.250\n", text)

    def test_failures_and_errors_are_logged_and_exit_nonzero(self):
        """A failing suite must not look like a passing test run."""
        for kind in ("fail", "error"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as folder:
                log = Path(folder) / "log.md"
                with patch.object(run_tests.unittest.defaultTestLoader,
                                  "loadTestsFromNames", return_value=sample_suite(kind)):
                    code = run_tests.run_tests(["sample"], log, io.StringIO())
                self.assertEqual(code, 1)
                text = log.read_text(encoding="utf-8")
                self.assertIn("- Tests run: 1\n", text)
                self.assertIn("- Result: FAIL\n", text)
                self.assertIn("failures: 0" if kind == "error" else "Failures: 1",
                              text if kind == "fail" else text.lower())

    def test_skips_are_not_hidden(self):
        """Record a skipped test distinctly from complete verification.

        The wrapper suite requires the Bash executable identified by
        shutil.which("bash"). When that executable is unavailable, its tests
        are skipped. The timed runner must preserve that distinction rather
        than reporting the same unqualified result as a fully executed suite.
        """
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "log.md"
            with patch.object(run_tests.unittest.defaultTestLoader,
                              "loadTestsFromNames", return_value=sample_suite("skip")):
                code = run_tests.run_tests(["sample"], log, io.StringIO())
            self.assertEqual(code, 0)
            text = log.read_text(encoding="utf-8")
            self.assertIn("- Result: PASS WITH SKIPS\n", text)
            self.assertIn("skipped: 1", text)

    def test_empty_suite_is_not_successful_verification(self):
        """Running zero tests must not report a successful check."""
        with patch.object(run_tests.unittest.defaultTestLoader,
                          "loadTestsFromNames", return_value=unittest.TestSuite()), \
             patch.object(run_tests, "append_run") as save:
            self.assertEqual(run_tests.run_tests(["empty"], stream=io.StringIO()), 1)
        self.assertEqual(save.call_args.args[2].testsRun, 0)

    def test_log_write_errors_remain_visible(self):
        """An unwritable log cannot silently discard a measured result."""
        with patch.object(run_tests.unittest.defaultTestLoader,
                          "loadTestsFromNames", return_value=sample_suite()), \
             patch.object(run_tests, "append_run", side_effect=OSError("cannot save")):
            with self.assertRaises(OSError):
                run_tests.run_tests(["sample"], stream=io.StringIO())

    def test_cli_runs_real_parser_tests_from_another_folder(self):
        """Exercise the command-line interface from a different directory.

        The subprocess selects test_parser by name and supplies a log path
        containing spaces. This verifies argument parsing, module loading,
        path handling, execution, and persistence through the actual CLI.
        """
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "timing log.md"
            script = Path(__file__).resolve().with_name("run_tests.py")
            result = subprocess.run(
                [sys.executable, str(script), "test_parser", "--log", str(log)],
                cwd=folder, capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            text = log.read_text(encoding="utf-8")
            self.assertIn("- Tests run: 6\n", text)
            self.assertIn("- Result: PASS\n", text)


if __name__ == "__main__":
    unittest.main()