"""
test_experiments.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Dec 1, 2026

Tests run_experiments.py with small traces whose results are calculated before
execution. The suite verifies every cache-size, associativity, block-size, and
replacement-policy sweep value; fixed baseline parameters; fully associative resolution; repeated
baseline rows; invalid-geometry reporting; one-pass simulation; exact counters;
CSV reproducibility; and isolation of cache_sim.py's one-line stdout.

These fixtures verify experiment automation and data formatting. They do not
replace the separate ls.trace.txt and gcc.trace.txt measurement runs used for
performance findings.

Run with: python3 test_experiments.py -v
"""

import csv
from pathlib import Path
import subprocess
import sys
import tempfile
from datetime import datetime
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

    def test_policy_sweep_pairs_lru_and_fifo_at_every_associativity(self):
        rows = [c for c in experiments.sensitivity_configurations()
                if c.sweep == "replacement_policy"]
        self.assertEqual([(c.ways, c.policy) for c in rows],
                         [(1, "LRU"), (1, "FIFO"), (2, "LRU"), (2, "FIFO"),
                          (4, "LRU"), (4, "FIFO"), (8, "LRU"), (8, "FIFO"),
                          (16, "LRU"), (16, "FIFO"), (512, "LRU"), (512, "FIFO")])
        self.assertTrue(all(c.size_kb == 32 and c.block_size == 64 for c in rows))

    def test_other_sweeps_use_lru(self):
        rows = [c for c in experiments.sensitivity_configurations()
                if c.sweep != "replacement_policy"]
        self.assertEqual(len(rows), 20)
        self.assertTrue(all(c.policy == "LRU" for c in rows))

    def test_thirty_two_rows_include_one_baseline_per_sweep(self):
        rows = experiments.sensitivity_configurations()
        self.assertEqual(len(rows), 32)
        baseline = [c for c in rows
                    if c.size_kb == 32 and c.ways == 8 and c.block_size == 64
                    and c.policy == "LRU"]
        self.assertEqual(len(baseline), 4)
        self.assertEqual({c.sweep for c in baseline},
                         {"cache_size", "associativity", "block_size",
                          "replacement_policy"})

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

    def test_negative_addresses_are_skipped_in_every_policy_row(self):
        """The batch and simulator must agree on accesses and malformed lines."""
        configurations = [experiments.Configuration('custom', 1, 16, 64,
                          '16-way', policy) for policy in ('LRU', 'FIFO')]
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / 'negative.trace.txt'
            trace.write_text('PC W 0x0\nPC R -0x40\nPC W -1\nPC R 0x0\n')
            rows = experiments.run_trace_batch(trace, configurations)
        self.assertEqual([(r['accesses'], r['hits'], r['misses'],
                           r['skipped_lines'], r['writebacks']) for r in rows],
                         [(2, 1, 1, 2, 0), (2, 1, 1, 2, 0)])
        self.assertEqual([r['miss_rate_percent'] for r in rows], ['50.0', '50.0'])

    def test_custom_requested_geometries_produce_valid_rows(self):
        """Each requested complete-set geometry must run, not be marked skipped."""
        configurations = [experiments.Configuration('custom', kb, ways, 64,
                          f'{ways}-way') for kb, ways in ((96, 3), (48, 6),
                                                        (192, 12), (48, 8))]
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / 'geometry.trace.txt'
            trace.write_text('PC R 0x0\nPC R 0x0\n')
            rows = experiments.run_trace_batch(trace, configurations)
        self.assertEqual([r['status'] for r in rows], ['ok'] * 4)
        self.assertEqual([(r['accesses'], r['hits'], r['misses']) for r in rows],
                         [(2, 1, 1)] * 4)

    def test_policy_rows_record_policy_and_differ_on_reuse(self):
        # 1 KB, 16-way, 64 B blocks: one set with 16 lines. Blocks 0-15 fill
        # it, block 0 hits, block 16 misses, and block 0 is read again.
        # LRU: the hit protects block 0, block 16 evicts block 1, and the
        # final read hits (2 hits, 17 misses).
        # FIFO: block 16 evicts block 0, so the final read misses
        # (1 hit, 18 misses).
        configurations = [
            experiments.Configuration("test", 1, 16, 64, "16-way", "LRU"),
            experiments.Configuration("test", 1, 16, 64, "16-way", "FIFO"),
        ]
        blocks = [*range(16), 0, 16, 0]
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "policy.trace.txt"
            trace.write_text("".join(f"0x1: R 0x{b * 64:x}\n" for b in blocks),
                             encoding="utf-8")
            rows = experiments.run_trace_batch(trace, configurations)
        self.assertEqual([row["replacement_policy"] for row in rows],
                         ["LRU", "FIFO"])
        self.assertEqual([(row["hits"], row["misses"]) for row in rows],
                         [(2, 17), (1, 18)])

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

    def test_one_cli_command_runs_all_thirty_two_rows_and_writes_csv(self):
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
        self.assertEqual(len(rows), 32)
        self.assertIn("Wrote 32 rows", result.stdout)
        self.assertTrue(all(row["accesses"] == "3" for row in rows))

    def test_append_keeps_earlier_rows_and_writes_one_header(self):
        """Verify a second run appends below the first under one header."""
        configuration = experiments.Configuration("test", 1, 1, 64, "1-way")
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            trace.write_text("0x1: R 0x00\n", encoding="utf-8")
            rows = experiments.run_trace_batch(trace, [configuration])
            output = Path(folder) / "results.csv"
            first = experiments.write_csv(rows, output, "2026-12-01 09:00:00")
            second = experiments.write_csv(rows, output,
                                           "2026-12-01 10:30:00")
            text = output.read_text(encoding="utf-8")
            with output.open(newline="", encoding="utf-8") as stream:
                saved = list(csv.DictReader(stream))
        self.assertEqual((first, second), (True, False))
        self.assertEqual(text.count("run_timestamp"), 1)
        self.assertEqual([row["run_timestamp"] for row in saved],
                         ["2026-12-01 09:00:00", "2026-12-01 10:30:00"])
        self.assertEqual(list(saved[0]), list(experiments.CSV_FIELDS))

    def test_one_run_shares_one_timestamp_in_excel_readable_format(self):
        """Verify every row of a run carries the same YYYY-MM-DD HH:MM:SS."""
        configurations = experiments.sensitivity_configurations()[:3]
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            trace.write_text("0x1: R 0x00\n", encoding="utf-8")
            rows = experiments.run_trace_batch(trace, configurations)
            output = Path(folder) / "results.csv"
            experiments.write_csv(rows, output)
            with output.open(newline="", encoding="utf-8") as stream:
                stamps = [row["run_timestamp"]
                          for row in csv.DictReader(stream)]
        self.assertEqual(len(set(stamps)), 1)
        datetime.strptime(stamps[0], "%Y-%m-%d %H:%M:%S")

    def test_mismatched_header_is_rejected_and_file_left_unchanged(self):
        """Verify rows never append under an older or different header."""
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "old.csv"
            old_text = "trace_file,sweep,hits\nls.trace.txt,test,5\n"
            output.write_text(old_text, encoding="utf-8")
            with self.assertRaises(ValueError):
                experiments.write_csv([], output, "2026-12-01 09:00:00")
            self.assertEqual(output.read_text(encoding="utf-8"), old_text)

    def test_excel_saved_file_with_bom_and_no_final_newline_appends(self):
        """Verify a header with Excel's byte-order mark is still accepted."""
        configuration = experiments.Configuration("test", 1, 1, 64, "1-way")
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            trace.write_text("0x1: R 0x00\n", encoding="utf-8")
            rows = experiments.run_trace_batch(trace, [configuration])
            output = Path(folder) / "results.csv"
            output.write_text("\ufeff" + ",".join(experiments.CSV_FIELDS),
                              encoding="utf-8")
            experiments.write_csv(rows, output, "2026-12-01 09:00:00")
            with output.open(newline="", encoding="utf-8-sig") as stream:
                saved = list(csv.DictReader(stream))
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["run_timestamp"], "2026-12-01 09:00:00")
        self.assertEqual(saved[0]["misses"], "1")

    def test_cli_appends_runs_and_stops_early_on_mismatched_file(self):
        """Verify two CLI runs give 64 rows, and a mismatch exits first."""
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            output = Path(folder) / "results.csv"
            old = Path(folder) / "old.csv"
            trace.write_text("0x1: R 0x00\n", encoding="utf-8")
            old.write_text("trace_file,hits\nx,1\n", encoding="utf-8")
            script = Path(experiments.__file__).resolve()
            runs = [subprocess.run(
                [sys.executable, str(script), "--trace", str(trace),
                 "--output", str(target)],
                capture_output=True, text=True)
                for target in (output, output, old)]
            with output.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            old_after = old.read_text(encoding="utf-8")
        self.assertIn("Wrote 32 rows", runs[0].stdout)
        self.assertIn("Appended 32 rows", runs[1].stdout)
        self.assertEqual(len(rows), 64)
        self.assertEqual(runs[2].returncode, 1)
        self.assertNotIn("Completed", runs[2].stdout)
        self.assertIn("different columns", runs[2].stderr)
        self.assertEqual(old_after, "trace_file,hits\nx,1\n")

    def test_default_simulator_stdout_is_still_exactly_one_line(self):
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
