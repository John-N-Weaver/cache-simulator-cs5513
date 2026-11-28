"""
test_sim.py - unit tests for the trace-processing loop in cache_sim.py.

Protects REQ-004, REQ-007, REQ-013, REQ-016, REQ-017, REQ-018, REQ-019,
REQ-022, and REQ-023:
  * valid lines reach the cache in order while malformed lines are skipped;
  * each valid entry causes exactly one access and one hit or miss;
  * the skipped-line count is returned for debugging but is not an access;
  * ValueError and IndexError are skipped, while unexpected errors still
    stop the simulator so programming bugs are not hidden.
  * miss rate uses valid accesses only, excludes write-backs and skipped
    lines, and preserves the existing zero-access convention.
  * all three required corner configurations process real text trace files
    with exact hand-checked address and hit/miss sequences.

Run with:  python3 test_sim.py -v
"""

import io
from contextlib import redirect_stderr, redirect_stdout
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from cache import Cache
from cache_sim import main, run_trace


class TestRunTrace(unittest.TestCase):
    """Line-by-line processing, skip counting, and error boundaries."""

    def test_week_13_lru_example_through_text_trace(self):
        """REQ-017: verify the lecture example through parsing and the trace loop."""
        class RecordingCache(Cache):
            """Observe actual hits and recency without changing replacement logic."""

            def __init__(self):
                super().__init__(256, 4, 64)
                self.observed = []
                self.orders = []

            def access(self, address, op="R"):
                hit = super().access(address, op)
                self.observed.append((address, hit))
                # Copy the order now, so later accesses cannot rewrite history.
                self.orders.append(list(self.sets[0]))
                return hit

        # A/B/C/D fill one four-way set. E evicts A; B's hit promotes it,
        # so F must evict C rather than B. Different PCs guard against using
        # the first field instead of the actual memory address.
        text = (
            "0x1000: R 0x000\n"       # A
            "0x1004: R 0x040\n"       # B
            "0x1008: R 0x080\n"       # C
            "0x100c: R 0x0c0\n"       # D
            "0x1010: R 0x100\n"       # E
            "0x1014: R 0x040\n"       # B again
            "0x1018: R 0x140\n"       # F
        )
        cache = RecordingCache()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "week13.trace.txt"
            path.write_text(text, encoding="utf-8")
            with path.open(encoding="utf-8") as stream:
                skipped = run_trace(stream, cache)

        self.assertEqual(skipped, 0)
        self.assertEqual(cache.observed, [
            (0x000, False), (0x040, False), (0x080, False), (0x0C0, False),
            (0x100, False), (0x040, True), (0x140, False),
        ])
        self.assertEqual(cache.orders, [
            [0], [0, 1], [0, 1, 2], [0, 1, 2, 3],
            [1, 2, 3, 4], [2, 3, 4, 1], [3, 4, 1, 5],
        ])
        # Tags 3/4/1/5 mean D/E/B/F, least to most recent. The lecture
        # states the reverse (F/B/E/D). Both identify C as the final victim.
        self.assertEqual(list(cache.sets[0]), [3, 4, 1, 5])
        self.assertEqual(cache.num_sets, 1)
        self.assertEqual((cache.hits, cache.misses, cache.writebacks), (1, 6, 0))

    def test_each_valid_entry_runs_once_in_trace_order(self):
        """REQ-013: record real accesses, not just the final miss rate."""
        class RecordingCache(Cache):
            """Keep an observation log while using the actual cache logic."""

            def __init__(self):
                super().__init__(128, 2, 64)
                self.observed = []

            def access(self, address, op="R"):
                hit = super().access(address, op)
                self.observed.append((address, op, hit))
                return hit

        # One two-way set holds A and B. Reusing A makes B least recent;
        # C then evicts dirty B, so the final B access must miss.
        # Byte offsets 0x01 and 0x3f both identify A. Different PCs must
        # not affect placement. Bad entries must neither access nor age it.
        trace = io.StringIO(
            "0x1000: R 0x01\n"       # A: miss
            "broken\n"
            "0x2000: W 0x40\n"       # B: miss, dirty
            "0x3000: R 0x3f\n"       # A: hit, now most recent
            "0x4000: X 0xc0\n"
            "0x5000: R 0x80\n"       # C: miss, evicts B
            "0x6000: R 0x40\n"       # B: miss, evicts A
        )
        cache = RecordingCache()

        skipped = run_trace(trace, cache)

        # Exact records catch dropped, duplicated, reordered, or misparsed
        # accesses even if a faulty implementation has the same total rate.
        self.assertEqual(cache.observed, [
            (0x01, "R", False),
            (0x40, "W", False),
            (0x3f, "R", True),
            (0x80, "R", False),
            (0x40, "R", False),
        ])
        self.assertEqual(skipped, 2)
        self.assertEqual(cache.hits, 1)
        self.assertEqual(cache.misses, 4)
        self.assertEqual(cache.hits + cache.misses, 5)
        self.assertEqual(cache.writebacks, 1)
        self.assertEqual(list(cache.sets[0]), [2, 1])

    def test_counts_valid_accesses_and_skipped_lines(self):
        # Two valid lines access the same block: one miss, then one hit.
        # Three malformed lines must increase only the skipped-line count.
        trace = io.StringIO(
            "0x10: R 0x40\n"
            "garbage\n"
            "0x11: W 0x40\n"
            "0x12: X 0x80\n"
            "#eof\n"
        )
        cache = Cache(1024, 16)

        skipped = run_trace(trace, cache)

        self.assertEqual(skipped, 3)
        self.assertEqual(cache.misses, 1)
        self.assertEqual(cache.hits, 1)
        self.assertEqual(cache.hits + cache.misses, 2)

    def test_index_error_is_skipped(self):
        # The three-field check makes IndexError unlikely, but REQ-007
        # explicitly requires the loop to catch it. Replacing parse_line here
        # exercises that defensive path without weakening the real parser.
        cache = Cache(1024, 16)
        with patch("cache_sim.parse_line", side_effect=IndexError("bad field")):
            skipped = run_trace(io.StringIO("one broken line\n"), cache)

        self.assertEqual(skipped, 1)
        self.assertEqual(cache.hits + cache.misses, 0)

    def test_unexpected_error_stops_the_simulator(self):
        # A broad except would hide programming bugs as bad input. TypeError
        # represents such a bug and must escape run_trace() unchanged.
        with patch("cache_sim.parse_line", side_effect=TypeError("real bug")):
            with self.assertRaises(TypeError):
                run_trace(io.StringIO("one line\n"), Cache(1024, 16))


class TestMissRate(unittest.TestCase):
    """REQ-016: hand-calculated rates through the real parser and trace loop."""

    def test_mixed_reads_writes_return_unrounded_fraction(self):
        # One line: W A misses, R A hits, W B misses and evicts dirty A.
        # That write-back is not a fourth trace access. The fraction must
        # stay 2/3, rather than integer division, 0.67, or 66.67 percent.
        cache = Cache(64, 1)
        skipped = run_trace(io.StringIO(
            "0x100: W 0x00\n0x104: R 0x00\n0x108: W 0x40\n"
        ), cache)
        self.assertEqual(skipped, 0)
        self.assertEqual(cache.hits, 1)
        self.assertEqual(cache.misses, 2)
        self.assertEqual(cache.writebacks, 1)
        self.assertEqual(cache.miss_rate(), 2 / 3)
        # Reading the rate must not add accesses or evict the remaining line.
        self.assertEqual(cache.miss_rate(), 2 / 3)
        self.assertEqual((cache.hits, cache.misses, cache.writebacks), (1, 2, 1))

    def test_skipped_lines_do_not_enter_rate_denominator(self):
        # Five input lines contain only two valid accesses: M, H gives
        # 1/2, not 1/5. Use the real malformed-line checks, not a mock.
        cache = Cache(64, 1)
        skipped = run_trace(io.StringIO(
            "0x100: R 0x00\nbroken\n0x104: W 0x00\n"
            "0x108: X 0x40\n#eof\n"
        ), cache)
        self.assertEqual(skipped, 3)
        self.assertEqual((cache.hits, cache.misses), (1, 1))
        self.assertEqual(cache.miss_rate(), 0.5)

    def test_all_misses_give_fraction_one(self):
        # Three distinct blocks in a single-line cache: M, M, M = 3/3.
        cache = Cache(64, 1)
        skipped = run_trace(io.StringIO(
            "0x100: R 0x00\n0x104: R 0x40\n0x108: R 0x80\n"
        ), cache)
        self.assertEqual(skipped, 0)
        self.assertEqual((cache.hits, cache.misses), (0, 3))
        self.assertEqual(cache.miss_rate(), 1.0)

    def test_repeated_block_counts_initial_miss_and_later_hits(self):
        # A cold cache cannot hit on the first access. Four byte addresses
        # within A give M, H, H, H, so the rate is 1/4 rather than zero.
        cache = Cache(64, 1)
        skipped = run_trace(io.StringIO(
            "0x100: R 0x00\n0x104: R 0x01\n"
            "0x108: W 0x20\n0x10c: R 0x3f\n"
        ), cache)
        self.assertEqual(skipped, 0)
        self.assertEqual((cache.hits, cache.misses), (3, 1))
        self.assertEqual(cache.miss_rate(), 0.25)

    def test_empty_and_all_invalid_traces_keep_zero_access_convention(self):
        # 0/0 has no mathematical rate. Protect the existing program's
        # explicit 0.0 convention without claiming the handout requires it.
        for text, expected_skips in [("", 0), ("broken\n#eof\n", 2)]:
            with self.subTest(text=text):
                cache = Cache(64, 1)
                skipped = run_trace(io.StringIO(text), cache)
                self.assertEqual(skipped, expected_skips)
                self.assertEqual((cache.hits, cache.misses), (0, 0))
                self.assertEqual(cache.miss_rate(), 0.0)


class TestCornerCaseTraces(unittest.TestCase):
    """REQ-018: repeat the tiny cache checks through actual text-file parsing."""

    def simulate_trace(self, configuration, text):
        """Observe real accesses without substituting parser or cache behavior."""
        class RecordingCache(Cache):
            def __init__(self):
                super().__init__(*configuration)
                self.observed = []

            def access(self, address, op="R"):
                hit = super().access(address, op)
                self.observed.append((address, hit))
                return hit

        cache = RecordingCache()
        # A real file exercises the same iteration as main(). The temporary
        # trace is removed automatically, so no extra submission file remains.
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "corner.trace.txt"
            path.write_text(text, encoding="utf-8")
            with path.open(encoding="utf-8") as stream:
                skipped = run_trace(stream, cache)
        self.assertEqual(skipped, 0)
        return cache

    def test_64_byte_direct_mapped_cache_with_16_byte_blocks(self):
        # Four sets: 0x00 and 0x40 conflict in set 0; 0x10 stays in set 1.
        # Repeated accesses distinguish a real eviction from an address bug.
        cache = self.simulate_trace((64, 1, 16),
            "0x100: R 0x00\n0x104: R 0x10\n0x108: R 0x00\n"
            "0x10c: R 0x40\n0x110: R 0x00\n0x114: R 0x10\n")
        self.assertEqual(cache.observed, [
            (0x00, False), (0x10, False), (0x00, True),
            (0x40, False), (0x00, False), (0x10, True),
        ])
        self.assertEqual(cache.num_sets, 4)
        self.assertEqual([list(s) for s in cache.sets], [[0], [0], [], []])
        self.assertEqual((cache.hits, cache.misses, cache.writebacks), (2, 4, 0))

    def test_128_byte_fully_associative_cache_with_16_byte_blocks(self):
        # Eight ways, one set: all placement uses tags, with zero index bits.
        # Fill blocks 0..7, reuse 0, insert 8 (evict 1), then reuse 0 again.
        cache = self.simulate_trace((128, 8, 16),
            "0x100: R 0x00\n0x104: R 0x10\n0x108: R 0x20\n"
            "0x10c: R 0x30\n0x110: R 0x40\n0x114: R 0x50\n"
            "0x118: R 0x60\n0x11c: R 0x70\n0x120: R 0x00\n"
            "0x124: R 0x80\n0x128: R 0x00\n")
        self.assertEqual(cache.observed, [
            (0x00, False), (0x10, False), (0x20, False), (0x30, False),
            (0x40, False), (0x50, False), (0x60, False), (0x70, False),
            (0x00, True), (0x80, False), (0x00, True),
        ])
        self.assertEqual(cache.num_sets, 1)
        self.assertEqual(list(cache.sets[0]), [2, 3, 4, 5, 6, 7, 8, 0])
        self.assertEqual((cache.hits, cache.misses, cache.writebacks), (2, 9, 0))

    def test_64_byte_single_line_cache_with_64_byte_block(self):
        # First/last byte of block 0 share the only line. Block 1 replaces
        # block 0; returning to 0 then 1 must each miss, despite zero index bits.
        cache = self.simulate_trace((64, 1, 64),
            "0x100: R 0x00\n0x104: R 0x3f\n0x108: R 0x40\n"
            "0x10c: R 0x00\n0x110: R 0x40\n")
        self.assertEqual(cache.observed, [
            (0x00, False), (0x3F, True), (0x40, False),
            (0x00, False), (0x40, False),
        ])
        self.assertEqual(cache.num_sets, 1)
        self.assertEqual(list(cache.sets[0]), [1])
        self.assertEqual((cache.hits, cache.misses, cache.writebacks), (1, 4, 0))


class TestGradedConfiguration(unittest.TestCase):
    """REQ-022/023: inspect real caches built by the command-line entry point."""

    def simulate_entry(self, text, *flags):
        """Observe construction without substituting parser or cache behavior.

        Why record construction: stdout intentionally hides configuration
        and write-back counters. The observer calls the real Cache class;
        main() still parses arguments, opens a file, and runs its real loop.
        """
        created = []

        def observe_cache(size, ways, block_size):
            cache = Cache(size, ways, block_size)
            created.append(((size, ways, block_size), cache))
            return cache

        stdout, stderr = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "configuration trace.txt"
            trace.write_text(text, encoding="utf-8")
            with patch("sys.argv", ["cache_sim.py", str(trace), *flags]), \
                    patch("cache_sim.Cache", side_effect=observe_cache), \
                    redirect_stdout(stdout), redirect_stderr(stderr):
                main()
        self.assertEqual(len(created), 1)
        self.assertEqual(stderr.getvalue(), "")
        arguments, cache = created[0]
        return arguments, cache, stdout.getvalue()

    @staticmethod
    def colliding_reads(tags):
        """Use the graded set-0 stride: 1024 sets times 64 bytes = 65536."""
        return "".join(f"0x1000: R 0x{tag * 65536:x}\n" for tag in tags)

    def test_default_capacity_is_one_mib_with_16_ways(self):
        """REQ-022: no flags must construct 1048576 bytes and 16 ways."""
        arguments, cache, output = self.simulate_entry("0x1000: R 0x00\n")
        self.assertEqual(arguments, (1048576, 16, 64))
        self.assertEqual(cache.num_sets, 1024)
        self.assertEqual(cache.ways, 16)
        self.assertEqual(cache.num_sets * cache.ways * cache.block_size, 1048576)
        self.assertEqual(output, "Cache miss rate: 100.00%\n")

    def test_default_cache_promotes_hits_and_evicts_true_lru(self):
        """REQ-022: the graded cache must protect tag 0 after its hit."""
        text = self.colliding_reads([*range(16), 0, 16])
        _, cache, output = self.simulate_entry(text)
        self.assertEqual((cache.hits, cache.misses), (1, 17))
        self.assertEqual(list(cache.sets[0]), [*range(2, 16), 0, 16])
        self.assertNotIn(1, cache.sets[0])
        self.assertEqual(output, "Cache miss rate: 94.44%\n")

    def test_default_cache_defers_dirty_writeback_until_eviction(self):
        """REQ-022: write allocation is dirty, but only eviction writes back."""
        prefix = "0x1000: W 0x00\n" + self.colliding_reads(range(1, 16))
        _, resident, _ = self.simulate_entry(prefix)
        self.assertTrue(resident.sets[0][0])
        self.assertEqual(resident.writebacks, 0)
        _, evicted, _ = self.simulate_entry(prefix + self.colliding_reads([16]))
        self.assertNotIn(0, evicted.sets[0])
        self.assertFalse(evicted.sets[0][16])
        self.assertEqual(evicted.writebacks, 1)
        self.assertEqual((evicted.hits, evicted.misses), (0, 17))

    def test_reference_configurations_use_64_byte_blocks(self):
        """REQ-023: each distinct Table 1 size uses 16 ways and 64 B blocks.

        Why test byte 0x3f and 0x40: they straddle the exact 64-byte
        boundary. These short traces check setup, not Table 1's large rates.
        Reference commands explicitly set --block-size 64 so experimental
        block sizes cannot accidentally be used in a reference comparison.
        """
        text = "0x1000: R 0x00\n0x1004: R 0x3f\n0x1008: R 0x40\n"
        for size_kb in (1, 4096, 32, 256):
            with self.subTest(size_kb=size_kb):
                arguments, cache, output = self.simulate_entry(
                    text, "--size-kb", str(size_kb), "--ways", "16",
                    "--block-size", "64",
                )
                self.assertEqual(arguments, (size_kb * 1024, 16, 64))
                self.assertEqual(cache.block_size, 64)
                self.assertEqual((cache.hits, cache.misses), (1, 2))
                self.assertEqual(output, "Cache miss rate: 66.67%\n")


class TestCommandLine(unittest.TestCase):
    """Check exact graded output, optional diagnostics, and fatal failures."""

    def run_program(self, path, *flags):
        return subprocess.run(
            [sys.executable, str(Path(__file__).with_name("cache_sim.py")),
             str(path), *flags], capture_output=True, text=True, check=False)

    def test_native_python_preserves_trace_path_with_spaces(self):
        """A native Python launch must preserve the same path as the wrapper.

        Why check both folder and filename: shell-quoting bugs can lose an
        argument even though the parser and cache are correct. This launch
        passes an argument list directly to Python without shell code.
        """
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / "trace folder"
            folder.mkdir()
            trace = folder / "memory trace.txt"
            trace.write_text(
                "0x1000: R 0x00\n0x1004: R 0x00\n0x1008: W 0x40\n",
                encoding="utf-8",
            )
            result = self.run_program(trace)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Cache miss rate: 66.67%\n")
        self.assertEqual(result.stderr, "")

    def test_required_output_is_one_line_with_two_decimal_places(self):
        """REQ-019: two misses in three accesses must print exactly 66.67%."""
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "trace.txt"
            # A misses, A hits, B misses under the unchanged defaults.
            # Distinct PCs ensure the percentage comes from memory addresses.
            trace.write_text(
                "0x1000: R 0x00\n0x1004: R 0x00\n0x1008: W 0x40\n",
                encoding="utf-8",
            )
            result = self.run_program(trace)
        self.assertEqual(result.returncode, 0)
        # Exact equality rejects extra lines, spaces, labels, or wrong rounding.
        self.assertEqual(result.stdout, "Cache miss rate: 66.67%\n")
        self.assertEqual(result.stderr, "")

    def test_count_hidden_by_default(self):
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "trace.txt"
            trace.write_text("PC R 0x40\nbroken\nPC W 0x40\n#eof\n")
            result = self.run_program(trace)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "Cache miss rate: 50.00%\n")
        self.assertEqual(result.stderr, "")

    def test_optional_count_uses_stderr(self):
        # Two bad lines must not change the one miss and one hit.
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "trace.txt"
            trace.write_text("PC R 0x40\nbroken\nPC W 0x40\n#eof\n")
            result = self.run_program(trace, "--show-skipped")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "Cache miss rate: 50.00%\n")
        self.assertEqual(result.stderr, "Skipped lines: 2\n")

    def test_block_size_flag_changes_address_grouping(self):
        # With 64 B blocks, 0x00 and 0x40 are different lines. With 128 B
        # blocks they share one line, giving M, H, H and a 33.33% miss rate.
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "trace.txt"
            trace.write_text("PC R 0x00\nPC R 0x40\nPC R 0x00\n")
            result = self.run_program(trace, "--block-size", "128")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "Cache miss rate: 33.33%\n")
        self.assertEqual(result.stderr, "")

    def test_missing_file_keeps_traceback(self):
        with tempfile.TemporaryDirectory() as folder:
            result = self.run_program(Path(folder) / "missing.trace", "--show-skipped")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("Traceback", result.stderr)
        self.assertIn("FileNotFoundError", result.stderr)
        self.assertNotIn("Skipped lines:", result.stderr)

    def test_decoding_error_is_not_skipped(self):
        # Force UTF-8 so this test is independent of the host's default encoding.
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "trace.txt"
            trace.write_bytes(b"PC R 0x40\n\xff\n")
            with trace.open(encoding="utf-8") as stream:
                with self.assertRaises(UnicodeDecodeError):
                    run_trace(stream, Cache(1024, 16))


if __name__ == "__main__":
    unittest.main()
