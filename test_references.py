"""
test_references.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Nov 29, 2026

Verifies run_references.py, which compares supplied traces with the provided
reference examples. Mocked process results isolate exact-output comparisons,
exit-status handling, and deterministic timing. A separate command-line
interface (CLI) test launches the actual Python program with a small trace
whose 1.56% result is calculated independently, then verifies append-only
logging and missing-file failure behavior.

The small fixtures test the comparison tool itself; they are not substitutes
for measurements from the full supplied traces.

Run with: python3 test_references.py -v
"""

import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import run_references as runner


class TestReferenceRunner(unittest.TestCase):
    def test_exact_remaining_reference_configurations(self):
        self.assertEqual(runner.REFERENCES, {
            "bw_mem": ("bw_mem.traces.txt", 4096, "1.56"),
            "naive_dgemm": ("naive_dgemm.trace.txt", 256, "50.25"),
            "naive_dgemm_full": ("naive_dgemm_full.trace.txt", 256, "49.37"),
            "openblas_dgemm": ("openblas_dgemm.trace.txt", 256, "8.30"),
            "openblas_dgemm_full": ("openblas_dgemm_full.trace.txt", 256, "7.50"),
        })

    def test_exact_match_passes_and_logs_measured_seconds(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "log.md"
            result = subprocess.CompletedProcess([], 0, "Cache miss rate: 1.56%\n", "")
            with patch.object(runner.subprocess, "run", return_value=result) as run, \
                 patch.object(runner, "perf_counter", side_effect=[10.0, 10.6]):
                self.assertTrue(runner.check_reference("bw_mem", folder, log, io.StringIO()))
            command = run.call_args.args[0]
            self.assertEqual(command[-6:], ["--size-kb", "4096", "--ways", "16", "--block-size", "64"])
            self.assertEqual(command[2], str(Path(folder) / "bw_mem.traces.txt"))
            text = log.read_text(encoding="utf-8")
            self.assertIn("- Result: PASS\n", text)
            self.assertIn("- Tests run: 1 reference trace check", text)
            self.assertIn("- Elapsed wall-clock seconds: 0.600\n", text)

    def test_mismatch_bad_format_stderr_and_nonzero_exit_fail(self):
        results = [(0, "Cache miss rate: 1.57%\n", ""),
                   (0, "Cache miss rate: 1.560%\n", ""),
                   (0, "Cache miss rate: 1.56%\nextra\n", ""),
                   (1, "Cache miss rate: 1.56%\n", ""),
                   (0, "Cache miss rate: 1.56%\n", "warning")]
        for code, stdout, stderr in results:
            with self.subTest(code=code, stdout=stdout, stderr=stderr), \
                 tempfile.TemporaryDirectory() as folder:
                log = Path(folder) / "log.md"
                result = subprocess.CompletedProcess([], code, stdout, stderr)
                with patch.object(runner.subprocess, "run", return_value=result):
                    self.assertFalse(runner.check_reference("bw_mem", folder, log, io.StringIO()))
                self.assertIn("- Result: FAIL\n", log.read_text(encoding="utf-8"))

    def test_launch_error_is_logged(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "log.md"
            with patch.object(runner.subprocess, "run", side_effect=OSError("cannot launch")):
                self.assertFalse(runner.check_reference("bw_mem", folder, log, io.StringIO()))
            self.assertIn("cannot launch", log.read_text(encoding="utf-8"))

    def test_default_checks_all_five_even_after_failure(self):
        with patch.object(runner, "check_reference", side_effect=[False, True, True, True, True]) as check, \
             patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(runner.main([]), 1)
        self.assertEqual([call.args[0] for call in check.call_args_list], list(runner.REFERENCES))

    def test_single_selection_pass_returns_zero(self):
        with patch.object(runner, "check_reference", return_value=True) as check, \
             patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(runner.main(["bw_mem"]), 0)
        self.assertEqual(check.call_count, 1)

    def test_real_cli_spaced_path_append_and_missing_file(self):
        with tempfile.TemporaryDirectory(prefix="reference folder ") as folder:
            root = Path(folder)
            log = root / "timing log.md"
            log.write_text("Earlier history\n", encoding="utf-8")
            trace = root / "bw_mem.traces.txt"
            # 64 reads of one block give one miss: 1/64 = 1.5625%, or 1.56%.
            trace.write_text("0x100: R 0x00\n" * 64, encoding="utf-8")
            script = Path(runner.__file__).resolve()
            command = [runner.sys.executable, str(script), "bw_mem",
                       "--trace-dir", folder, "--log", str(log)]
            result = subprocess.run(command, cwd=folder, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            trace.unlink()
            result = subprocess.run(command, cwd=folder, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            text = log.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("Earlier history\n"))
            self.assertEqual(text.count("### Automated reference check"), 2)
            self.assertIn("- Result: PASS\n", text)
            self.assertIn("- Result: FAIL\n", text)
            self.assertIn("FileNotFoundError", text)

    def test_log_write_error_propagates(self):
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.CompletedProcess([], 0, "Cache miss rate: 1.56%\n", "")
            with patch.object(runner.subprocess, "run", return_value=result):
                with self.assertRaises(OSError):
                    runner.check_reference("bw_mem", folder, Path(folder), io.StringIO())


if __name__ == "__main__":
    unittest.main()
