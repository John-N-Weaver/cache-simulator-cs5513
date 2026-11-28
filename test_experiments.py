"""Focused REQ-028/029 tests using tiny hand-counted traces.

The real ls/gcc measurements remain separate experiment runs. These tests prove
the exact sweep values, baseline holding, invalid-row handling, one-pass cache
counting, CSV reproducibility and isolation of the graded one-line output.
"""

import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import run_experiments as experiments


class TestSensitivityDesign(unittest.TestCase):
    def test_exact_size_values_hold_ways_and_blocks_at_baseline(self):
        rows = [c for c in experiments.sensitivity_configurations()
                if c.sweep == "cache_size"]
        self.assertEqual([c.size_kb for c in rows],
                         [1, 4, 16, 32, 64, 256, 1024, 8192, 32768])
        self.assertTrue(all(c.ways == 8 and c.block_size == 64 for c in rows))

    def test_exact_way_values_include_resolved_fully_associative_cache(self):
        rows = [c for c in experiments.sensitivity_configurations()
                if c.sweep == "associativity"]
        # At 32 KB and 64 B, 512 lines in one set is fully associative.
        self.assertEqual([c.ways for c in rows], [1, 2, 4, 8, 16, 512])
        self.assertEqual(rows[-1].associativity, "fully associative")
        self.assertTrue(all(c.size_kb == 32 and c.block_size == 64 for c in rows))

    def test_exact_block_values_hold_size_and_ways_at_baseline(self):
        rows = [c for c in experiments.sensitivity_configurations()
                if c.sweep == "block_size"]
        self.assertEqual([c.block_size for c in rows], [16, 32, 64, 128, 256])
        self.assertTrue(all(c.size_kb == 32 and c.ways == 8 for c in rows))

    def test_twenty_rows_include_one_baseline_per_sweep(self):
        rows = experiments.sensitivity_configurations()
        self.assertEqual(len(rows), 20)
        baseline = [c for c in rows
                    if c.size_kb == 32 and c.ways == 8 and c.block_size == 64]
        self.assertEqual(len(baseline), 3)
        self.assertEqual({c.sweep for c in baseline},
                         {"cache_size", "associativity", "block_size"})

    def test_default_selection_is_two_real_partial_traces(self):
        self.assertEqual([path.name for path in experiments.DEFAULT_TRACES],
                         ["ls.trace.txt", "gcc.trace.txt"])
        self.assertEqual(experiments.DEFAULT_OUTPUT.name,
                         "experiment_results.csv")


class TestExperimentExecution(unittest.TestCase):
    def test_impossible_geometry_is_recorded_as_a_skipped_row(self):
        # 1 KB with 256 B blocks has four lines, so a 16-way cache is invalid.
        invalid = experiments.Configuration("custom", 1, 16, 256, "16-way")
        valid = experiments.Configuration("custom", 1, 1, 64, "1-way")
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "empty.trace.txt"
            trace.write_text("", encoding="utf-8")
            rows = experiments.run_trace_batch(trace, [invalid, valid])
        self.assertEqual(rows[0]["status"], "skipped_invalid")
        self.assertEqual(rows[0]["accesses"], "")
        self.assertIn("don't fit together", rows[0]["skip_reason"])
        self.assertEqual(rows[1]["status"], "ok")
        self.assertEqual(rows[1]["accesses"], 0)

    def test_one_trace_batch_preserves_exact_hand_counted_results(self):
        # With 64 B blocks: R 0, R 0, W 0x40 = miss/hit/miss.
        # With 128 B blocks, all three addresses share one block = miss/hit/hit.
        configurations = [
            experiments.Configuration("test", 1, 1, 64, "1-way"),
            experiments.Configuration("test", 1, 1, 128, "1-way"),
        ]
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            trace.write_text("0x1: R 0x00\n0x2: R 0x00\n"
                             "0x3: W 0x40\nmalformed\n", encoding="utf-8")
            rows = experiments.run_trace_batch(trace, configurations)
        self.assertEqual((rows[0]["accesses"], rows[0]["hits"], rows[0]["misses"]),
                         (3, 1, 2))
        self.assertEqual((rows[1]["accesses"], rows[1]["hits"], rows[1]["misses"]),
                         (3, 2, 1))
        self.assertEqual([row["skipped_lines"] for row in rows], [1, 1])
        self.assertEqual(rows[0]["miss_rate_percent"], repr(2 / 3 * 100))
        self.assertEqual(rows[1]["miss_rate_percent"], repr(1 / 3 * 100))

    def test_csv_round_trip_keeps_exact_settings_counts_and_timing_scope(self):
        configuration = experiments.Configuration("test", 1, 1, 64, "1-way")
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            trace.write_text("0x1: R 0x00\n", encoding="utf-8")
            rows = experiments.run_trace_batch(trace, [configuration])
            output = Path(folder) / "results.csv"
            experiments.write_csv(rows, output)
            with output.open(newline="", encoding="utf-8") as stream:
                saved = list(csv.DictReader(stream))
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["cache_size_kb"], "1")
        self.assertEqual(saved[0]["ways"], "1")
        self.assertEqual(saved[0]["block_size_bytes"], "64")
        self.assertEqual(saved[0]["accesses"], "1")
        self.assertEqual(saved[0]["misses"], "1")
        self.assertEqual(saved[0]["timing_scope"],
                         "one trace across 1 configurations")

    def test_one_cli_command_runs_all_twenty_rows_and_writes_csv(self):
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            output = Path(folder) / "results.csv"
            trace.write_text("0x1: R 0x00\n0x2: R 0x00\n0x3: W 0x40\n",
                             encoding="utf-8")
            script = Path(experiments.__file__).resolve()
            result = subprocess.run(
                [sys.executable, str(script), "--trace", str(trace),
                 "--output", str(output)],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            with output.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 20)
        self.assertIn("Wrote 20 rows", result.stdout)
        self.assertTrue(all(row["accesses"] == "3" for row in rows))

    def test_graded_simulator_stdout_is_still_exactly_one_line(self):
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            trace.write_text("0x1: R 0x00\n0x2: R 0x00\n0x3: W 0x40\n",
                             encoding="utf-8")
            script = Path(experiments.__file__).resolve().with_name("cache_sim.py")
            result = subprocess.run([sys.executable, str(script), str(trace)],
                                    capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Cache miss rate: 66.67%\n")
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
