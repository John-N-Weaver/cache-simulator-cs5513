"""
test_sim.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Dec 8, 2026

Unit and integration tests for cache_sim.py. The suite verifies that valid
records reach the cache exactly once and in trace order, malformed records
are counted without becoming accesses, and only parser-raised ValueError or
IndexError is skipped. Unexpected errors continue to propagate so defects
are not hidden as invalid input.

Additional groups verify valid-access miss-rate arithmetic, the zero-access
convention, tiny-cache address and replacement sequences, default constructor
settings, exact two-decimal stdout, optional stderr diagnostics, configurable
block size, the FIFO and MRU replacement options, paths containing spaces, and fatal file/decoding errors. Expected
outcomes are calculated independently from short input sequences before test
execution. File-based fixtures exercise actual text iteration and parsing
rather than substituting precomputed cache results.

Run with: python3 test_sim.py -v
"""

import io
from contextlib import redirect_stdout
import sys
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from cache import Cache
from cache_sim import main, run_trace
from py34_compat import redirect_stderr, run_process, write_text


class TestRunTrace(unittest.TestCase):
    """Line-by-line processing, skip counting, and error boundaries."""

    def test_seven_access_lru_sequence_through_text_trace(self):
        """Verify the seven-access fully associative LRU sequence end to end.

        A, B, C, and D fill one four-way set; E evicts A; B then hits and
        becomes most recent; F must evict C. The test checks every result
        and recency order through actual text parsing and run_trace().
        """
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
            path = Path(folder) / "lru_sequence.trace.txt"
            write_text(path, text, encoding="utf-8")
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
        # Tags 3/4/1/5 represent D/E/B/F from least to most recent. Reversing
        # them gives F/B/E/D from most to least recent; C was the final victim.
        self.assertEqual(list(cache.sets[0]), [3, 4, 1, 5])
        self.assertEqual(cache.num_sets, 1)
        self.assertEqual((cache.hits, cache.misses, cache.writebacks), (1, 6, 0))

    def test_each_valid_entry_runs_once_in_trace_order(self):
        """Record every access to detect omission, duplication, or reordering."""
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
        # not affect placement. Malformed entries must neither access the
        # cache nor advance its recency state.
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
        """Use equivalence partitions to distinguish accesses from skips.

        This is a representative-input unit test based on equivalence
        partitioning: records are divided into valid and malformed classes,
        with expected counters for each class. It is not the exhaustive parser
        validation suite, which resides in test_parser.py.

        Two valid records are the smallest sequence containing both a miss and
        a hit: the first read loads a block and the subsequent write to that
        block hits. This checks that hits and misses both enter the access
        denominator. Three malformed records make the expected skip count
        distinct from the access count and cover unsupported operation syntax
        plus non-record text and end markers with the wrong field count.
        """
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

    def test_negative_addresses_are_skipped_without_cache_effects(self):
        """Two negative records must not become accesses or dirty evictions."""
        for policy in ('LRU', 'FIFO'):
            with self.subTest(policy=policy):
                cache = Cache(64, 1, policy=policy)
                skipped = run_trace(io.StringIO(
                    'PC W 0x0\nPC R -0x40\nPC W -1\nPC R 0x0\n'
                ), cache)
                self.assertEqual(skipped, 2)
                self.assertEqual((cache.hits, cache.misses, cache.writebacks), (1, 1, 0))
                self.assertEqual(list(cache.sets[0].items()), [(0, True)])
                self.assertEqual(cache.miss_rate(), 0.5)

    def test_index_error_is_skipped(self):
        # The three-field check makes IndexError unlikely during ordinary
        # parsing. Replacing parse_line only in this test exercises the loop's
        # documented defensive exception boundary without weakening the parser.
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
    """Verify independently calculated rates through parsing and trace processing."""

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
        # 0/0 has no mathematical rate. Verify the program's explicit 0.0
        # convention without treating it as a requirement from the guidance
        # document.
        for text, expected_skips in [("", 0), ("broken\n#eof\n", 2)]:
            with self.subTest(text=text):
                cache = Cache(64, 1)
                skipped = run_trace(io.StringIO(text), cache)
                self.assertEqual(skipped, expected_skips)
                self.assertEqual((cache.hits, cache.misses), (0, 0))
                self.assertEqual(cache.miss_rate(), 0.0)


class TestCornerCaseTraces(unittest.TestCase):
    """Repeat tiny-cache checks through actual temporary text files."""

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
        # Opening and iterating an actual temporary file exercises the same
        # text-file line delivery used by main(), including newline handling
        # and file closure. Unlike a StringIO fixture, this also verifies path
        # creation and operating-system file I/O. main() itself is not called;
        # run_trace() remains the unit under direct observation. The temporary
        # directory removes the trace after the check.
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "corner.trace.txt"
            write_text(path, text, encoding="utf-8")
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


class TestDefaultConfiguration(unittest.TestCase):
    """Inspect actual caches constructed by the command-line entry point."""

    def simulate_entry(self, text, *flags):
        """Observe construction without substituting parser or cache behavior.

        Standard output intentionally contains no constructor settings or
        write-back counters. Recording construction exposes those values to
        the test without adding user-facing output. The observer instantiates
        the real Cache class, while main() still parses arguments, opens a
        file, and executes the actual trace loop.
        """
        created = []

        def observe_cache(size, ways, block_size, policy="LRU"):
            cache = Cache(size, ways, block_size, policy=policy)
            created.append(((size, ways, block_size), cache))
            return cache

        stdout, stderr = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "configuration trace.txt"
            write_text(trace, text, encoding="utf-8")
            with patch("sys.argv", ["cache_sim.py", str(trace)] + list(flags)), \
                    patch("cache_sim.Cache", side_effect=observe_cache), \
                    redirect_stdout(stdout), redirect_stderr(stderr):
                main()
        self.assertEqual(len(created), 1)
        self.assertEqual(stderr.getvalue(), "")
        arguments, cache = created[0]
        return arguments, cache, stdout.getvalue()

    @staticmethod
    def colliding_reads(tags):
        """Use the default set-0 stride: 1024 sets times 64 bytes = 65536."""
        return "".join("0x1000: R 0x{:x}\n".format(tag * 65536) for tag in tags)

    def test_default_capacity_is_one_mib_with_16_ways(self):
        """No flags must construct a 1,048,576-byte, 16-way cache."""
        arguments, cache, output = self.simulate_entry("0x1000: R 0x00\n")
        self.assertEqual(arguments, (1048576, 16, 64))
        self.assertEqual(cache.num_sets, 1024)
        self.assertEqual(cache.ways, 16)
        self.assertEqual(cache.policy, "LRU")
        self.assertEqual(cache.num_sets * cache.ways * cache.block_size, 1048576)
        self.assertEqual(output, "Cache miss rate: 100.00%\n")

    def test_default_cache_promotes_hits_and_evicts_true_lru(self):
        """The default cache must protect tag 0 after its hit."""
        text = self.colliding_reads(list(range(16)) + [0, 16])
        _, cache, output = self.simulate_entry(text)
        self.assertEqual((cache.hits, cache.misses), (1, 17))
        self.assertEqual(list(cache.sets[0]), list(range(2, 16)) + [0, 16])
        self.assertNotIn(1, cache.sets[0])
        self.assertEqual(output, "Cache miss rate: 94.44%\n")

    def test_default_cache_defers_dirty_writeback_until_eviction(self):
        """Write allocation is dirty, but only dirty eviction writes back."""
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
        """Each provided reference capacity uses 16 ways and 64 B blocks.

        Bytes 0x3f and 0x40 straddle the exact 64-byte boundary: the first
        belongs to block 0 and the second begins block 1. These short traces
        verify configuration and address grouping, not the large reference
        miss rates. Explicit --block-size 64 prevents an experimental block
        size from entering a reference comparison accidentally.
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
    """Check exact user-facing output, optional diagnostics, and fatal failures."""

    def run_program(self, path, *flags):
        return run_process(
            [sys.executable, str(Path(__file__).with_name("cache_sim.py")),
             str(path)] + list(flags))

    def test_native_python_preserves_trace_path_with_spaces(self):
        """A native Python launch must preserve the same path as the wrapper.

        Both the folder and filename contain spaces because argument-splitting
        defects can lose or alter a path even when parsing and cache logic are
        correct. This launch passes an argument list directly to Python,
        isolating native path preservation from shell-specific behavior.
        """
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / "trace folder"
            folder.mkdir()
            trace = folder / "memory trace.txt"
            write_text(trace, 
                "0x1000: R 0x00\n0x1004: R 0x00\n0x1008: W 0x40\n",
                encoding="utf-8",
            )
            result = self.run_program(trace)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Cache miss rate: 66.67%\n")
        self.assertEqual(result.stderr, "")

    def test_required_output_is_one_line_with_two_decimal_places(self):
        """Two misses in three accesses must print exactly 66.67%."""
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "trace.txt"
            # A misses, A hits, B misses under the unchanged defaults.
            # Distinct PCs ensure the percentage comes from memory addresses.
            write_text(trace, 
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
            write_text(trace, "PC R 0x40\nbroken\nPC W 0x40\n#eof\n")
            result = self.run_program(trace)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "Cache miss rate: 50.00%\n")
        self.assertEqual(result.stderr, "")

    def test_optional_count_uses_stderr(self):
        # Two bad lines must not change the one miss and one hit.
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "trace.txt"
            write_text(trace, "PC R 0x40\nbroken\nPC W 0x40\n#eof\n")
            result = self.run_program(trace, "--show-skipped")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "Cache miss rate: 50.00%\n")
        self.assertEqual(result.stderr, "Skipped lines: 2\n")

    def test_block_size_flag_changes_address_grouping(self):
        # With 64 B blocks, 0x00 and 0x40 are different lines. With 128 B
        # blocks they share one line, giving M, H, H and a 33.33% miss rate.
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "trace.txt"
            write_text(trace, "PC R 0x00\nPC R 0x40\nPC R 0x00\n")
            result = self.run_program(trace, "--block-size", "128")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "Cache miss rate: 33.33%\n")
        self.assertEqual(result.stderr, "")

    def fifo_contrast_trace(self, folder):
        # 1 KB, 16-way, 64 B blocks: one set with 16 lines. Blocks 0-15 fill
        # the set (16 misses). Block 0 then hits. Block 16 misses and evicts
        # block 1 under LRU (block 0 was promoted) or block 0 under FIFO.
        # The final block 0 access hits under LRU and misses under FIFO.
        # LRU: 17 misses / 19 accesses = 89.47%.
        # FIFO: 18 misses / 19 accesses = 94.74%.
        blocks = list(range(16)) + [0, 16, 0]
        trace = Path(folder) / "policy.trace.txt"
        write_text(trace, "".join("PC R 0x{:x}\n".format(b * 64) for b in blocks))
        return trace

    def test_policy_flag_selects_fifo_replacement(self):
        with tempfile.TemporaryDirectory() as folder:
            trace = self.fifo_contrast_trace(folder)
            base = ("--size-kb", "1", "--ways", "16")
            lru = self.run_program(trace, *base)
            fifo = self.run_program(trace, *(base + ("--policy", "FIFO")))
            lowercase = self.run_program(trace, *(base + ("--policy", "fifo")))
        self.assertEqual(lru.stdout, "Cache miss rate: 89.47%\n")
        self.assertEqual(fifo.stdout, "Cache miss rate: 94.74%\n")
        self.assertEqual(lowercase.stdout, "Cache miss rate: 94.74%\n")
        self.assertEqual((fifo.returncode, fifo.stderr), (0, ""))

    def test_policy_flag_selects_mru_with_uppercase_and_lowercase(self):
        """A reuse sequence distinguishes MRU from both LRU and FIFO."""
        # Fill 16 lines, hit 0, insert 16, then reuse 0 and 16.
        # LRU protects 0: 3 hits, 17 misses. FIFO loses 0: 2 hits,
        # 18 misses. MRU loses 0, then 16: 1 hit, 19 misses.
        blocks = list(range(16)) + [0, 16, 0, 16]
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / "mru.trace.txt"
            write_text(trace, "".join("PC R 0x{:x}\n".format(b * 64)
                                     for b in blocks))
            for policy, expected in (("LRU", "85.00"), ("FIFO", "90.00"),
                                     ("MRU", "95.00"), ("mru", "95.00")):
                with self.subTest(policy=policy):
                    result = self.run_program(trace, "--size-kb", "1",
                                              "--ways", "16", "--policy", policy)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout,
                                     "Cache miss rate: {}%\n".format(expected))
                    self.assertEqual(result.stderr, "")

    def test_unknown_policy_is_rejected_by_argparse(self):
        with tempfile.TemporaryDirectory() as folder:
            trace = self.fifo_contrast_trace(folder)
            result = self.run_program(trace, "--policy", "RANDOM")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("invalid choice", result.stderr)

    def test_requested_geometry_flags_and_negative_skip_report(self):
        """Real CLI input accepts all requested geometries and skips negatives."""
        with tempfile.TemporaryDirectory() as folder:
            trace = Path(folder) / 'negative.trace.txt'
            write_text(trace, 'PC R 0x0\nPC R -0x40\nPC W -1\nPC W 0x0\n')
            for kb, ways in ((96, 3), (48, 6), (192, 12), (48, 8)):
                with self.subTest(kb=kb, ways=ways):
                    result = self.run_program(trace, '--size-kb', str(kb),
                                              '--ways', str(ways), '--show-skipped')
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, 'Cache miss rate: 50.00%\n')
                    self.assertEqual(result.stderr, 'Skipped lines: 2\n')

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
            with trace.open("wb") as raw:
                raw.write(b"PC R 0x40\n\xff\n")
            with trace.open(encoding="utf-8") as stream:
                with self.assertRaises(UnicodeDecodeError):
                    run_trace(stream, Cache(1024, 16))


if __name__ == "__main__":
    unittest.main()
