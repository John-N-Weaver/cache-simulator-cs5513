"""
test_experiments.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Dec 8, 2026

Tests run_experiments.py with small traces whose results are calculated before
execution. The suite verifies every cache-size, associativity, and block-size
sweep value for every replacement policy; fixed baseline parameters; fully
associative resolution; repeated baseline rows; invalid-geometry reporting;
one-pass simulation; exact counters; block and set counts; the assumed timing
model (hit time, miss penalty, average memory access time, estimated memory
time); per-configuration timing; CSV reproducibility; and isolation of
cache_sim.py's one-line stdout.

These fixtures verify experiment automation and data formatting. They do not
replace the separate ls.trace.txt and gcc.trace.txt measurement runs used for
performance findings.

Run with: python3 test_experiments.py -v
"""

import csv
from pathlib import Path
import sys
import tempfile
from datetime import datetime
import unittest

from py34_compat import read_text, run_process, write_text
import run_experiments as experiments


class TestSensitivityDesign(unittest.TestCase):
    def test_exact_size_values_hold_ways_and_blocks_at_baseline(self):
        rows = [c for c in experiments.sensitivity_configurations()
                if c.sweep == "cache_size" and c.policy == "LRU"]
        self.assertEqual([c.size_kb for c in rows],
                         [1, 4, 16, 32, 64, 256, 1024, 8192, 32768])
        self.assertTrue(all(c.ways == 8 and c.block_size == 64 for c in rows))

    def test_exact_way_values_include_resolved_fully_associative_cache(self):
        rows = [c for c in experiments.sensitivity_configurations()
                if c.sweep == "associativity" and c.policy == "LRU"]
        # At 32 KB and 64 B, 512 lines in one set is fully associative.
        self.assertEqual([c.ways for c in rows], [1, 2, 4, 8, 16, 512])
        self.assertEqual(rows[-1].associativity, "fully associative")
        self.assertTrue(all(c.size_kb == 32 and c.block_size == 64 for c in rows))

    def test_exact_block_values_hold_size_and_ways_at_baseline(self):
        rows = [c for c in experiments.sensitivity_configurations()
                if c.sweep == "block_size" and c.policy == "LRU"]
        self.assertEqual([c.block_size for c in rows], [16, 32, 64, 128, 256])
        self.assertTrue(all(c.size_kb == 32 and c.ways == 8 for c in rows))

    def test_every_policy_runs_every_sweep_with_the_same_values(self):
        """Each policy gets its own cache-size, way, and block-size sweep."""
        rows = experiments.sensitivity_configurations()
        for policy in ("LRU", "FIFO", "MRU"):
            mine = [c for c in rows if c.policy == policy]
            self.assertEqual(len(mine), 20)
            self.assertEqual(
                [c.size_kb for c in mine if c.sweep == "cache_size"],
                [1, 4, 16, 32, 64, 256, 1024, 8192, 32768])
            self.assertEqual(
                [c.ways for c in mine if c.sweep == "associativity"],
                [1, 2, 4, 8, 16, 512])
            self.assertEqual(
                [c.block_size for c in mine if c.sweep == "block_size"],
                [16, 32, 64, 128, 256])

    def test_sixty_rows_include_one_baseline_per_sweep_per_policy(self):
        rows = experiments.sensitivity_configurations()
        self.assertEqual(len(rows), 60)
        self.assertEqual({c.sweep for c in rows},
                         {"cache_size", "associativity", "block_size"})
        for policy in ("LRU", "FIFO", "MRU"):
            baseline = [c for c in rows
                        if c.size_kb == 32 and c.ways == 8
                        and c.block_size == 64 and c.policy == policy]
            self.assertEqual(sorted(c.sweep for c in baseline),
                             ["associativity", "block_size", "cache_size"])

    def test_a_policy_added_later_receives_the_same_twenty_rows(self):
        """The design follows the policy list, so MRU needs no new sweep code."""
        rows = experiments.sensitivity_configurations(("LRU", "FIFO", "MRU"))
        self.assertEqual(len(rows), 60)
        self.assertEqual(len([c for c in rows if c.policy == "MRU"]), 20)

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
            write_text(trace, "", encoding="utf-8")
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
            write_text(trace, "0x1: R 0x00\n0x2: R 0x00\n"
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
            write_text(trace, 'PC W 0x0\nPC R -0x40\nPC W -1\nPC R 0x0\n')
            rows = experiments.run_trace_batch(trace, configurations)
        self.assertEqual([(r['accesses'], r['hits'], r['misses'],
                           r['skipped_lines'], r['writebacks']) for r in rows],
                         [(2, 1, 1, 2, 0), (2, 1, 1, 2, 0)])
        self.assertEqual([r['miss_rate_percent'] for r in rows], ['50.0', '50.0'])

    def test_custom_requested_geometries_produce_valid_rows(self):
        """Each requested complete-set geometry must run, not be marked skipped."""
        configurations = [experiments.Configuration('custom', kb, ways, 64,
                          "{}-way".format(ways)) for kb, ways in ((96, 3), (48, 6),
                                                        (192, 12), (48, 8))]
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / 'geometry.trace.txt'
            write_text(trace, 'PC R 0x0\nPC R 0x0\n')
            rows = experiments.run_trace_batch(trace, configurations)
        self.assertEqual([r['status'] for r in rows], ['ok'] * 4)
        self.assertEqual([(r['accesses'], r['hits'], r['misses']) for r in rows],
                         [(2, 1, 1)] * 4)

    def test_policy_rows_record_policy_and_differ_on_reuse(self):
        # Fill 16 lines, hit 0, insert 16, then reuse 0 and 16.
        # LRU protects 0: 3 hits, 17 misses. FIFO loses 0: 2 hits,
        # 18 misses. MRU loses 0 and then 16: 1 hit, 19 misses.
        configurations = [
            experiments.Configuration("test", 1, 16, 64, "16-way", "LRU"),
            experiments.Configuration("test", 1, 16, 64, "16-way", "FIFO"),
            experiments.Configuration("test", 1, 16, 64, "16-way", "MRU"),
        ]
        blocks = list(range(16)) + [0, 16, 0, 16]
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "policy.trace.txt"
            write_text(trace, "".join("0x1: R 0x{:x}\n".format(b * 64) for b in blocks),
                             encoding="utf-8")
            rows = experiments.run_trace_batch(trace, configurations)
        self.assertEqual([row["replacement_policy"] for row in rows],
                         ["LRU", "FIFO", "MRU"])
        self.assertEqual([(row["hits"], row["misses"]) for row in rows],
                         [(3, 17), (2, 18), (1, 19)])

    def test_csv_round_trip_keeps_exact_settings_counts_and_timing_scope(self):
        configuration = experiments.Configuration("test", 1, 1, 64, "1-way")
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            write_text(trace, "0x1: R 0x00\n", encoding="utf-8")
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

    def test_one_cli_command_runs_all_sixty_rows_and_writes_csv(self):
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            output = Path(folder) / "results.csv"
            write_text(trace, "0x1: R 0x00\n0x2: R 0x00\n0x3: W 0x40\n",
                             encoding="utf-8")
            script = Path(experiments.__file__).resolve()
            result = run_process(
                [sys.executable, str(script), "--trace", str(trace),
                 "--output", str(output)])
            self.assertEqual(result.returncode, 0, result.stderr)
            with output.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 60)
        self.assertIn("Wrote 60 rows", result.stdout)
        self.assertTrue(all(row["accesses"] == "3" for row in rows))

    def test_append_keeps_earlier_rows_and_writes_one_header(self):
        """Verify a second run appends below the first under one header."""
        configuration = experiments.Configuration("test", 1, 1, 64, "1-way")
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            write_text(trace, "0x1: R 0x00\n", encoding="utf-8")
            rows = experiments.run_trace_batch(trace, [configuration])
            output = Path(folder) / "results.csv"
            first = experiments.write_csv(rows, output, "2026-12-01 09:00:00")
            second = experiments.write_csv(rows, output,
                                           "2026-12-01 10:30:00")
            text = read_text(output, encoding="utf-8")
            with output.open(newline="", encoding="utf-8") as stream:
                reader = csv.DictReader(stream)
                saved = list(reader)
                header = reader.fieldnames
        self.assertEqual((first, second), (True, False))
        self.assertEqual(text.count("run_timestamp"), 1)
        self.assertEqual([row["run_timestamp"] for row in saved],
                         ["2026-12-01 09:00:00", "2026-12-01 10:30:00"])
        # The header row itself is checked, because a row dictionary has no
        # fixed column order on Python 3.4.
        self.assertEqual(header, list(experiments.CSV_FIELDS))

    def test_one_run_shares_one_timestamp_in_excel_readable_format(self):
        """Verify every row of a run carries the same YYYY-MM-DD HH:MM:SS."""
        configurations = experiments.sensitivity_configurations()[:3]
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            write_text(trace, "0x1: R 0x00\n", encoding="utf-8")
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
            write_text(output, old_text, encoding="utf-8")
            with self.assertRaises(ValueError):
                experiments.write_csv([], output, "2026-12-01 09:00:00")
            self.assertEqual(read_text(output, encoding="utf-8"), old_text)

    def test_excel_saved_file_with_bom_and_no_final_newline_appends(self):
        """Verify a header with Excel's byte-order mark is still accepted."""
        configuration = experiments.Configuration("test", 1, 1, 64, "1-way")
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            write_text(trace, "0x1: R 0x00\n", encoding="utf-8")
            rows = experiments.run_trace_batch(trace, [configuration])
            output = Path(folder) / "results.csv"
            write_text(output, "\ufeff" + ",".join(experiments.CSV_FIELDS),
                              encoding="utf-8")
            experiments.write_csv(rows, output, "2026-12-01 09:00:00")
            with output.open(newline="", encoding="utf-8-sig") as stream:
                saved = list(csv.DictReader(stream))
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["run_timestamp"], "2026-12-01 09:00:00")
        self.assertEqual(saved[0]["misses"], "1")

    def test_cli_appends_runs_and_stops_early_on_mismatched_file(self):
        """Verify two CLI runs give 120 rows, and a mismatch exits first."""
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            output = Path(folder) / "results.csv"
            old = Path(folder) / "old.csv"
            write_text(trace, "0x1: R 0x00\n", encoding="utf-8")
            write_text(old, "trace_file,hits\nx,1\n", encoding="utf-8")
            script = Path(experiments.__file__).resolve()
            runs = [run_process(
                [sys.executable, str(script), "--trace", str(trace),
                 "--output", str(target)])
                for target in (output, output, old)]
            with output.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            old_after = read_text(old, encoding="utf-8")
        self.assertIn("Wrote 60 rows", runs[0].stdout)
        self.assertIn("Appended 60 rows", runs[1].stdout)
        self.assertEqual(len(rows), 120)
        self.assertEqual(runs[2].returncode, 1)
        self.assertNotIn("Completed", runs[2].stdout)
        self.assertIn("different columns", runs[2].stderr)
        self.assertEqual(old_after, "trace_file,hits\nx,1\n")

    def test_block_and_set_counts_are_recorded_directly(self):
        # 32 KB / 64 B = 512 blocks; 8 ways gives 64 sets.
        # 32 KB / 16 B = 2048 blocks; 8 ways gives 256 sets.
        # 1 KB / 256 B = 4 blocks, too few for 16 ways: no counts recorded.
        configurations = [
            experiments.Configuration("test", 32, 8, 64, "8-way"),
            experiments.Configuration("test", 32, 8, 16, "8-way", "FIFO"),
            experiments.Configuration("test", 1, 16, 256, "16-way"),
        ]
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            write_text(trace, "0x1: R 0x00\n", encoding="utf-8")
            rows = experiments.run_trace_batch(trace, configurations)
        self.assertEqual([(r["total_blocks"], r["num_sets"]) for r in rows],
                         [(512, 64), (2048, 256), ("", "")])

    def test_default_timing_model_gives_hand_calculated_amat_and_total(self):
        # R 0, R 0, W 0x40 with 64 B blocks = miss, hit, miss: 3 accesses,
        # 2 misses. Assumed 1 ns hit and 100 ns miss penalty:
        # AMAT = 1 + (2/3) x 100 ns; total = 3 x 1 + 2 x 100 = 203 ns.
        configuration = experiments.Configuration("test", 1, 1, 64, "1-way")
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            write_text(trace, "0x1: R 0x00\n0x2: R 0x00\n0x3: W 0x40\n",
                             encoding="utf-8")
            row = experiments.run_trace_batch(trace, [configuration])[0]
        self.assertEqual((row["hit_time_ns"], row["miss_penalty_ns"]),
                         ("1.0", "100.0"))
        self.assertEqual(row["amat_ns"], repr(1 + 2 / 3 * 100))
        self.assertEqual(float(row["estimated_memory_ms"]), 203 / 1000000)
        self.assertIn("assumed", row["timing_model_note"])
        self.assertIn("not program execution time", row["timing_model_note"])

    def test_changed_assumptions_change_estimates_but_not_counts(self):
        # Same trace with 2 ns hits and 50 ns penalty:
        # AMAT = 2 + (2/3) x 50 ns; total = 3 x 2 + 2 x 50 = 106 ns.
        configuration = experiments.Configuration("test", 1, 1, 64, "1-way")
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            write_text(trace, "0x1: R 0x00\n0x2: R 0x00\n0x3: W 0x40\n",
                             encoding="utf-8")
            row = experiments.run_trace_batch(trace, [configuration],
                                              hit_ns=2.0,
                                              miss_penalty_ns=50.0)[0]
        self.assertEqual((row["hits"], row["misses"]), (1, 2))
        self.assertEqual(row["amat_ns"], repr(2 + 2 / 3 * 50))
        self.assertEqual(float(row["estimated_memory_ms"]), 106 / 1000000)

    def test_no_accesses_leaves_timing_estimates_blank(self):
        """An empty trace has no average access time to report."""
        configuration = experiments.Configuration("test", 1, 1, 64, "1-way")
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "empty.trace.txt"
            write_text(trace, "", encoding="utf-8")
            row = experiments.run_trace_batch(trace, [configuration])[0]
        self.assertEqual((row["amat_ns"], row["estimated_memory_ms"]),
                         ("", ""))

    def test_each_valid_configuration_has_its_own_measured_seconds(self):
        invalid = experiments.Configuration("custom", 1, 16, 256, "16-way")
        valid = experiments.Configuration("custom", 1, 1, 64, "1-way")
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            write_text(trace, "0x1: R 0x00\n" * 200, encoding="utf-8")
            rows = experiments.run_trace_batch(trace, [invalid, valid])
        self.assertEqual((rows[0]["config_seconds"],
                          rows[0]["config_timing_scope"]), ("", ""))
        self.assertGreater(float(rows[1]["config_seconds"]), 0)
        self.assertLessEqual(float(rows[1]["config_seconds"]),
                             float(rows[1]["run_seconds"]))
        self.assertIn("this configuration only",
                      rows[1]["config_timing_scope"])

    def test_chunked_replay_matches_hand_counts_across_chunk_boundaries(self):
        """Timing each cache per chunk must not change any policy's result."""
        # Same reuse pattern as the policy test: LRU 3 hits/17 misses,
        # FIFO 2 hits/18 misses, MRU 1 hit/19 misses, split into chunks of 2.
        configurations = [
            experiments.Configuration("test", 1, 16, 64, "16-way", "LRU"),
            experiments.Configuration("test", 1, 16, 64, "16-way", "FIFO"),
            experiments.Configuration("test", 1, 16, 64, "16-way", "MRU"),
        ]
        blocks = list(range(16)) + [0, 16, 0, 16]
        original = experiments.CHUNK_ACCESSES
        experiments.CHUNK_ACCESSES = 2
        try:
            with tempfile.TemporaryDirectory() as folder:
                trace = Path(folder) / "policy.trace.txt"
                write_text(trace, 
                    "".join("0x1: R 0x{:x}\n".format(b * 64) for b in blocks),
                    encoding="utf-8")
                rows = experiments.run_trace_batch(trace, configurations)
        finally:
            experiments.CHUNK_ACCESSES = original
        self.assertEqual([(row["hits"], row["misses"]) for row in rows],
                         [(3, 17), (2, 18), (1, 19)])

    def test_cli_assumption_options_reach_every_row_and_reject_negatives(self):
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            output = Path(folder) / "results.csv"
            write_text(trace, "0x1: R 0x00\n", encoding="utf-8")
            script = Path(experiments.__file__).resolve()
            base = [sys.executable, str(script), "--trace", str(trace),
                    "--output", str(output)]
            good = run_process(
                base + ["--hit-ns", "2", "--miss-penalty-ns", "40"])
            bad = run_process(base + ["--miss-penalty-ns", "-5"])
            with output.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertIn("assumed, not measured", good.stdout)
        self.assertEqual({(r["hit_time_ns"], r["miss_penalty_ns"])
                          for r in rows}, {("2.0", "40.0")})
        # One read is one miss: AMAT = 2 + 1 x 40 = 42 ns in all 60 rows.
        self.assertEqual({r["amat_ns"] for r in rows}, {"42.0"})
        self.assertEqual(bad.returncode, 2)
        self.assertEqual(len(rows), 60)

    def test_default_simulator_stdout_is_still_exactly_one_line(self):
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "short.trace.txt"
            write_text(trace, "0x1: R 0x00\n0x2: R 0x00\n0x3: W 0x40\n",
                             encoding="utf-8")
            script = Path(experiments.__file__).resolve().with_name("cache_sim.py")
            result = run_process([sys.executable, str(script), str(trace)])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Cache miss rate: 66.67%\n")
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
