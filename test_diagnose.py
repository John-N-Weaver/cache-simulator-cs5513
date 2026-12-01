"""
test_diagnose.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Nov 29, 2026

Tests diagnose_trace.py, the standalone diagnostic utility that explains the
measurements behind a miss rate. The diagnostic report must reproduce the same
valid-access, hit, miss, skipped-line, and write-back counts as the simulator
while leaving cache_sim.py's one-line standard output unchanged.

Expected results are calculated independently from a five-line fixture before
running the code. Three valid accesses to a one-line cache produce miss, hit,
and write miss. Two malformed records must be counted as skips rather than
accesses. Additional tests inspect unrounded and alternative-denominator rates,
neighboring miss counts, reference rounding boundaries, command-line reporting,
missing-file propagation, and exact simulator stdout.

Run with: python3 test_diagnose.py -v
"""

import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import diagnose_trace

# Three valid accesses: miss, hit, then a write miss to a second block.
# Two malformed lines must be skipped, not counted as accesses.
TRACE = ("0x100: R 0x00\n"
         "0x104: R 0x00\n"
         "0x108: W 0x40\n"
         "not a trace\n"
         "0x10c: Z 0x00\n")


class TestDiagnoseTrace(unittest.TestCase):
    def write_trace(self, folder):
        trace = Path(folder) / "hand trace.txt"
        trace.write_text(TRACE, encoding="utf-8")
        return trace

    def test_counts_and_rates_match_hand_calculation(self):
        with tempfile.TemporaryDirectory() as folder:
            trace = self.write_trace(folder)
            summary = diagnose_trace.summarize(trace, 1, 1, 64)
        self.assertEqual(summary["hits"], 1)
        self.assertEqual(summary["misses"], 2)
        self.assertEqual(summary["valid"], 3)
        self.assertEqual(summary["skipped"], 2)
        self.assertAlmostEqual(summary["rate"], 200 / 3, places=9)
        # With the two skipped lines counted, 2 of 5 accesses miss.
        self.assertAlmostEqual(summary["rate_with_skipped"], 40.0, places=9)

    def test_report_shows_unrounded_value_and_neighbours(self):
        with tempfile.TemporaryDirectory() as folder:
            trace = self.write_trace(folder)
            summary = diagnose_trace.summarize(trace, 1, 1, 64)
            report = diagnose_trace.build_report(summary, 1, 1, 64)
        self.assertIn("Valid accesses: 3 (hits 1, misses 2)", report)
        self.assertIn("Skipped lines: 2", report)
        self.assertIn("Unrounded miss rate: 66.66666667%", report)
        self.assertIn("Simulator rendering: Cache miss rate: 66.67%", report)
        self.assertIn("renders 40.00%", report)
        self.assertIn("One fewer miss: 33.33%   One more miss: 100.00%", report)

    def test_expected_value_reports_match_or_differs(self):
        with tempfile.TemporaryDirectory() as folder:
            trace = self.write_trace(folder)
            summary = diagnose_trace.summarize(trace, 1, 1, 64)
            match = diagnose_trace.build_report(summary, 1, 1, 64, "66.67")
            differs = diagnose_trace.build_report(summary, 1, 1, 64, "50.24")
        self.assertIn("Expected: 66.67%", match)
        self.assertIn("Rounding boundary 66.675%: 2.000 misses of 3 accesses",
                      match)
        self.assertIn("Result: MATCH", match)
        self.assertIn("Result: DIFFERS", differs)

    def test_missing_trace_stops_loudly(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(FileNotFoundError):
                diagnose_trace.summarize(Path(folder) / "absent.txt", 1, 1, 64)

    def test_main_prints_report_and_returns_zero(self):
        with tempfile.TemporaryDirectory() as folder:
            trace = self.write_trace(folder)
            with patch("sys.stdout", new_callable=io.StringIO) as out:
                status = diagnose_trace.main(
                    [str(trace), "--size-kb", "1", "--ways", "1",
                     "--block-size", "64", "--expected", "66.67"])
        self.assertEqual(status, 0)
        text = out.getvalue()
        self.assertIn(f"Trace: {trace}", text)
        self.assertIn("Configuration: 1 KB, 1 ways, 64-byte blocks", text)
        self.assertIn("Result: MATCH", text)

    def test_real_cli_output_stays_one_line(self):
        """The diagnostic must not change the simulator's user-facing stdout."""
        with tempfile.TemporaryDirectory() as folder:
            trace = self.write_trace(folder)
            result = subprocess.run(
                [sys.executable, str(Path(diagnose_trace.__file__).parent
                                     / "cache_sim.py"), str(trace),
                 "--size-kb", "1", "--ways", "1", "--block-size", "64"],
                capture_output=True, text=True)
        self.assertEqual(result.stdout, "Cache miss rate: 66.67%\n")
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
