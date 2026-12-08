"""
test_references.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Dec 7, 2026

Verifies run_references.py, which compares supplied traces with the provided
reference examples. Mocked process results isolate exact-output comparisons,
exit-status handling, and deterministic timing. A separate command-line
interface (CLI) test launches the actual Python program with a small trace
whose 1.56% result is calculated independently, then verifies append-only
logging and missing-file failure behavior.

The small fixtures test the comparison tool itself; they are not substitutes
for measurements from the full supplied traces.

One regression test does replay a full supplied trace: 4MB_4B at 4096 KB
(4 MB), 16 ways, and 64-byte blocks must print exactly 2.08%. The trace is too
large for Git, so the test looks for it beside the code (or in the folder named
by the CACHE_TRACE_DIR environment variable) and reports a visible skip, not a
pass, when the file is absent. When the file is found, the test prints its full
path and size so the tested copy can be confirmed.

Run with: python3 test_references.py -v
"""

import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from py34_compat import ProcessResult, read_text, run_process, write_text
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
            result = ProcessResult([], 0, "Cache miss rate: 1.56%\n", "")
            with patch.object(runner, "run_process", return_value=result) as run, \
                 patch.object(runner, "perf_counter", side_effect=[10.0, 10.6]):
                self.assertTrue(runner.check_reference("bw_mem", folder, log, io.StringIO()))
            command = run.call_args[0][0]
            self.assertEqual(command[-6:], ["--size-kb", "4096", "--ways", "16", "--block-size", "64"])
            self.assertEqual(command[2], str(Path(folder) / "bw_mem.traces.txt"))
            text = read_text(log, encoding="utf-8")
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
                result = ProcessResult([], code, stdout, stderr)
                with patch.object(runner, "run_process", return_value=result):
                    self.assertFalse(runner.check_reference("bw_mem", folder, log, io.StringIO()))
                self.assertIn("- Result: FAIL\n", read_text(log, encoding="utf-8"))

    def test_launch_error_is_logged(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "log.md"
            with patch.object(runner, "run_process", side_effect=OSError("cannot launch")):
                self.assertFalse(runner.check_reference("bw_mem", folder, log, io.StringIO()))
            self.assertIn("cannot launch", read_text(log, encoding="utf-8"))

    def test_default_checks_all_five_even_after_failure(self):
        with patch.object(runner, "check_reference", side_effect=[False, True, True, True, True]) as check, \
             patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(runner.main([]), 1)
        self.assertEqual([call[0][0] for call in check.call_args_list], list(runner.REFERENCES))

    def test_single_selection_pass_returns_zero(self):
        with patch.object(runner, "check_reference", return_value=True) as check, \
             patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(runner.main(["bw_mem"]), 0)
        self.assertEqual(check.call_count, 1)

    def test_real_cli_spaced_path_append_and_missing_file(self):
        with tempfile.TemporaryDirectory(prefix="reference folder ") as folder:
            root = Path(folder)
            log = root / "timing log.md"
            write_text(log, "Earlier history\n", encoding="utf-8")
            trace = root / "bw_mem.traces.txt"
            # 64 reads of one block give one miss: 1/64 = 1.5625%, or 1.56%.
            write_text(trace, "0x100: R 0x00\n" * 64, encoding="utf-8")
            script = Path(runner.__file__).resolve()
            command = [runner.sys.executable, str(script), "bw_mem",
                       "--trace-dir", folder, "--log", str(log)]
            result = run_process(command, cwd=folder)
            self.assertEqual(result.returncode, 0, result.stderr)
            trace.unlink()
            result = run_process(command, cwd=folder)
            self.assertEqual(result.returncode, 1, result.stderr)
            text = read_text(log, encoding="utf-8")
            self.assertTrue(text.startswith("Earlier history\n"))
            self.assertEqual(text.count("### Automated reference check"), 2)
            self.assertIn("- Result: PASS\n", text)
            self.assertIn("- Result: FAIL\n", text)
            self.assertIn("FileNotFoundError", text)

    def test_log_write_error_propagates(self):
        with tempfile.TemporaryDirectory() as folder:
            result = ProcessResult([], 0, "Cache miss rate: 1.56%\n", "")
            with patch.object(runner, "run_process", return_value=result):
                with self.assertRaises(OSError):
                    runner.check_reference("bw_mem", folder, Path(folder), io.StringIO())


def find_4mb_4b_trace():
    """
    Purpose:
        Locate the full 4MB_4B trace used by the regression test below.

    Returns:
        (trace, folder): trace is the file's path, or None when it is absent;
        folder is where the search looked (beside the code, or the folder
        named by CACHE_TRACE_DIR).
    """
    folder = Path(os.environ.get("CACHE_TRACE_DIR", str(runner.ROOT)))
    # The supplied file is named 4MB_4B; John's local copy is named 4MB_4.
    for name in ("4MB_4B", "4MB_4"):
        if (folder / name).is_file():
            return folder / name, folder
    return None, folder


class TestSuppliedTraceRegression(unittest.TestCase):
    def test_4mb_4b_trace_at_4_mb_16_ways_64_byte_blocks_is_2_08_percent(self):
        """
        The trace has 3,145,728 accesses and 65,536 misses at this geometry:
        65,536 / 3,145,728 = 1/48 = 2.0833...%, printed as 2.08%. At the
        1 MiB default the same trace gives 6.25%, so a cache-size conversion
        mistake (KB treated as bytes or MB) cannot produce the expected line.
        """
        trace, folder = find_4mb_4b_trace()
        if trace is None:
            self.skipTest("4MB_4B trace not found in {}".format(folder))
        # Show which copy is being tested. The message goes to standard
        # error, beside the test results, and starts on its own line.
        print("\n    4MB trace file tested: {} ({:,} bytes)".format(
                  os.path.abspath(str(trace)), trace.stat().st_size),
              file=sys.stderr)
        command = [sys.executable, str(runner.ROOT / "cache_sim.py"),
                   str(trace), "--size-kb", "4096", "--ways", "16",
                   "--block-size", "64"]
        result = run_process(command)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Cache miss rate: 2.08%\n")
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
