"""
test_cache.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Dec 8, 2026

Unit tests for cache.py. Each test group isolates one cache invariant so a
failure identifies the affected behavior and detects a later edit that
regresses it. Collectively, the groups verify address arithmetic,
geometry validation, placement, exact LRU replacement, FIFO and MRU replacement,
dirty state, deferred write-back events, and miss-rate arithmetic.

  TestAddressMath: block offsets, set indices, tags, and set counts, including
                   direct-mapped and fully associative special cases.
  TestConfigurableBlockSize: nondefault block sizes, capacities and
                   associativities that are not powers of two, and
                   geometry rejection.
  TestCornerCases: small caches with zero or few index bits and forced
                   conflicts.
  TestAssociativity: direct-mapped conflicts and fully associative placement.
  TestFullyAssociativeLRU: a seven-access A/B/C/D/E/B/F replacement sequence.
  TestLRU: hit promotion, newest insertion, repeated eviction, and independent
           recency in separate sets.
  TestWriteBack: clean/dirty transitions, read preservation, write allocation,
                 exact dirty-eviction counts, and interaction with LRU.
  TestFIFO: arrival-order eviction, unchanged position on read and write
            hits, direct-mapped equivalence with LRU, and policy validation.
  TestMRU: newest-use eviction, read/write promotion, insertion, dirty victims,
           independent sets, direct-mapped equivalence, and general geometry.

  TestGeometryExtensions: capacities and ways that are not powers of two,
                          general set counts, and address arithmetic
                          prepared once per cache.

Where the tests came from:

  1. The cache rules the simulator must follow: 1 MiB capacity, 64 B blocks,
     16 ways, true LRU replacement, and write-back with dirty bits. Each rule
     has at least one test, so a later edit that breaks it causes a failure.
  2. The provided example traces. Some configurations, such as the 1 KiB
     16-way cache, match settings used by those traces.
  3. Known corner cases: direct-mapped caches, fully associative caches,
     single-block caches, and caches with zero index bits.
  4. Mistakes that are easy to make: applying FIFO when LRU is selected,
     clearing a dirty bit on a read, or counting a write-back on every write
     instead of at eviction.

What "hand-calculated" means:

"Hand-calculated" means the expected answer in each test was worked out by
reasoning through the cache rules, not by running the program and copying
what it printed. A test written by copying program output only proves the
code still does what it did before; if the code was wrong from the start, the
test locks the mistake in. An answer worked out separately can catch a bug,
because the expected value and the actual value come from different places.
Tiny caches keep each calculation short enough to trace every step.

Example: test_tiny_direct_mapped_high_conflict uses a 64 B, 1-way cache with
16 B blocks, which gives 64 / 16 / 1 = 4 sets. For each address:

  1. Find its set: (address // 16) % 4.
  2. Check whether that block is already in the set (hit) or not (miss).
  3. On a miss, note which block is evicted.

  Address  Block  Set  Set 0 / Set 1 before  Result
  0x00     0      0    empty / empty         miss (load block 0)
  0x10     1      1    0 / empty             miss (load block 1)
  0x00     0      0    0 / 1                 hit
  0x40     4      0    0 / 1                 miss (evict block 0)
  0x00     0      0    4 / 1                 miss (evict block 4)
  0x10     1      1    0 / 1                 hit

The result, miss, miss, hit, miss, miss, hit, goes into the test as the
expected answer, and the test checks that cache.py produces the same list.

The seven-access fully associative sequence fills four ways with A, B, C, and
D; E evicts A; a later B hit promotes B; and F consequently evicts C. Its
purpose is to distinguish exact recency-based replacement from FIFO and to
verify the final D/E/B/F order from least to most recently used.

Run with: python3 test_cache.py -v
"""

import unittest
from unittest.mock import patch

from cache import Cache, count_sets, split_address

MIB = 1024 * 1024


class TestAddressMath(unittest.TestCase):
    """Set counts and (set, tag) splitting.

    Purpose: every later result depends on putting each address in the right
    set with the right tag. If this arithmetic is wrong, hits and misses are
    wrong everywhere. Source: the default geometry, the 1 KiB example-trace
    settings, and the rule that invalid geometry must be rejected.
    """

    def test_default_cache_has_1024_sets(self):
        """Verify 1 MiB with 16 ways and 64-byte blocks gives 1024 sets."""
        # Default configuration: 1 MiB capacity, 64 B blocks, and 16 ways.
        self.assertEqual(count_sets(1 * MIB, 16), 1024)

    def test_1kb_16way_is_one_set(self):
        """Verify the 1 KiB example configuration is fully associative."""
        # 16 blocks in 16 ways: fully associative, used by the 1KB_64B trace.
        self.assertEqual(count_sets(1024, 16), 1)

    def test_1kb_direct_mapped_has_16_sets(self):
        """Verify one way places each of the 16 cache lines in its own set."""
        # ways = 1 is the direct-mapped special case.
        self.assertEqual(count_sets(1024, 1), 16)

    def test_bad_config_rejected(self):
        """Reject a cache that cannot hold even one complete 16-way set."""
        # Invalid geometry must raise an error rather than simulate an
        # impossible cache and produce misleading measurements.
        with self.assertRaises(ValueError):
            count_sets(64, 16)              # One block cannot be 16-way.

    def test_same_block_same_place(self):
        """Verify the first and last byte of a block share one cache line."""
        # First and last byte of one 64-byte block must share a cache line.
        # Both addresses are in block 0, so each maps to set 0 with tag 0.
        self.assertEqual(split_address(0, 1024), (0, 0))
        self.assertEqual(split_address(63, 1024), (0, 0))

    def test_next_block_next_set(self):
        """Verify consecutive blocks advance the set index."""
        # Consecutive blocks spread across sets instead of colliding.
        self.assertEqual(split_address(64, 1024), (1, 0))

    def test_wraps_around_with_new_tag(self):
        """Verify set-index wrapping gives the block a new tag."""
        # After the last set, blocks reuse set 0 and need a different tag.
        self.assertEqual(split_address(64 * 1024, 1024), (0, 1))

    def test_48_bit_trace_address(self):
        """Verify a realistic 48-bit trace address keeps every tag bit."""
        # 0x7FFF5FBFF040 with 64 B blocks and 1024 sets: drop 6 offset bits,
        # take the next 10 bits as the set, and keep the rest as the tag.
        # Block = 0x1FFFD7EFFC1. Its low 10 bits are 0x3C1 = 961, and the
        # remaining high bits give tag 0x7FFF5FBF (the address >> 16).
        self.assertEqual(split_address(0x7FFF5FBFF040, 1024),
                         (961, 0x7FFF5FBF))


class TestConfigurableBlockSize(unittest.TestCase):
    """Verify nondefault block sizes and power-of-two address splitting.

    Purpose: the block size is configurable, so the offset bits must follow
    the chosen size instead of a hardcoded 64. Source: the block-size option
    and the rule that blocks must be powers of two, with whole lines and
    complete sets. Other geometry values need not be powers of two.
    """

    def test_16_byte_blocks_change_set_count(self):
        """Verify the block size determines the number of lines and sets."""
        # 64 B / 16 B = four lines, so 1-way gives four sets.
        self.assertEqual(count_sets(64, 1, 16), 4)
        # 128 B / 16 B = eight lines, so 8-way gives one set.
        self.assertEqual(count_sets(128, 8, 16), 1)

    def test_address_split_uses_configured_block_size(self):
        """Verify placement follows the configured block size."""
        # With 16 B blocks and four sets: offset = 4 bits, index = 2 bits.
        # 0x2F is block 2, so set 2, tag 0. 0x40 is block 4, so set 0, tag 1.
        self.assertEqual(split_address(0x2F, 4, 16), (2, 0))
        self.assertEqual(split_address(0x40, 4, 16), (0, 1))
        # The same 0x2F address belongs to block 0 with 64 B blocks.
        self.assertEqual(split_address(0x2F, 4, 64), (0, 0))

    def test_capacity_and_ways_need_not_be_powers_of_two(self):
        """Verify 48 KiB, 12-way and three-way geometries are accepted."""
        # 48 KB / 64 B = 768 lines; 768 / 12 ways = 64 sets, a power of two.
        self.assertEqual(count_sets(48 * 1024, 12), 64)
        # 192 B / 64 B = 3 lines; 3 ways gives one fully associative set.
        self.assertEqual(count_sets(192, 3), 1)
        # 0xC00 is block 48; 48 mod 64 = set 48, and 48 // 64 = tag 0.
        self.assertEqual(split_address(0xC00, 64), (48, 0))

    def test_three_way_fully_associative_cache_uses_lru(self):
        """Verify three ways preserve exact LRU when a fourth block arrives."""
        # One set, three ways. A, B, C fill it (blocks 0, 1, 2). The A hit
        # makes B least recent, so D evicts B, then B returns and evicts C.
        cache = Cache(192, 3)
        addresses = [0x00, 0x40, 0x80, 0x00, 0xC0, 0x40]

        hits = [cache.access(address) for address in addresses]

        self.assertEqual(hits, [False, False, False, True, False, False])
        self.assertEqual(list(cache.sets[0]), [0, 3, 1])
        self.assertEqual(cache.num_sets, 1)

    def test_invalid_geometry_rejected(self):
        """Reject partial blocks or sets, bad block sizes, and zero values."""
        # Each case breaks one rule, so an invalid experiment cannot run:
        #   (256, 3, 64): 4 lines do not divide into 3 ways.
        #   (256, 4, 24): 24-byte blocks are not a power of two.
        #   (100, 1, 64): 100 bytes is not a whole number of 64-byte blocks.
        #   (0, 1, 64) and (1024, 0, 64): capacity and ways must be positive.
        configurations = [(256, 3, 64), (256, 4, 24),
                          (100, 1, 64), (0, 1, 64), (1024, 0, 64)]
        for cache_size, ways, block_size in configurations:
            with self.subTest(cache_size=cache_size, ways=ways,
                              block_size=block_size):
                with self.assertRaises(ValueError):
                    Cache(cache_size, ways, block_size)


class TestCornerCases(unittest.TestCase):
    """Verify tiny configurations with hand-calculated outcomes.

    Purpose: extreme geometries (four sets, one set, one line) expose
    off-by-one and zero-index-bit mistakes that a large cache hides.
    Source: known corner cases, small enough to trace every access.
    """

    def test_tiny_direct_mapped_high_conflict(self):
        """Verify the worked example's set-0 conflicts leave set 1 intact."""
        # 64 B cache, 1-way, 16 B blocks: four sets. 0x00 and 0x40 both
        # map to set 0; 0x10 maps to set 1. The hand-calculated sequence is
        # M, M, H, M, M, H, with 0x40 evicting 0x00 before 0x00 returns.
        cache = Cache(64, 1, 16)
        addresses = [0x00, 0x10, 0x00, 0x40, 0x00, 0x10]

        hits = [cache.access(address) for address in addresses]

        self.assertEqual(hits, [False, False, True, False, False, True])
        self.assertEqual(cache.hits, 2)
        self.assertEqual(cache.misses, 4)
        self.assertEqual(cache.num_sets, 4)

    def test_single_set_uses_only_tags_and_lru(self):
        """Verify a one-set cache protects a reused line, evicting by LRU."""
        # 128 B cache, 8-way, 16 B blocks: one set and zero index bits.
        # Blocks 0 through 7 fill the set. Reusing block 0 makes it newest,
        # so block 8 evicts block 1 rather than block 0; block 0 then hits.
        cache = Cache(128, 8, 16)
        addresses = [block * 16 for block in range(8)] + [0x00, 0x80, 0x00]

        hits = [cache.access(address) for address in addresses]

        self.assertEqual(hits, [False] * 8 + [True, False, True])
        self.assertEqual(cache.hits, 2)
        self.assertEqual(cache.misses, 9)
        self.assertEqual(cache.num_sets, 1)
        self.assertEqual(list(cache.sets[0]), [2, 3, 4, 5, 6, 7, 8, 0])

    def test_single_block_cache(self):
        """Verify within-block hits and replacement in a one-line cache."""
        # 64 B cache, 1-way, 64 B block: one line and zero index bits.
        # Addresses 0 and 63 share that line. Address 64 replaces it, then
        # the final two accesses alternate replacements: M, H, M, M, M.
        cache = Cache(64, 1, 64)
        addresses = [0, 63, 64, 0, 64]

        hits = [cache.access(address) for address in addresses]

        self.assertEqual(hits, [False, True, False, False, False])
        self.assertEqual(cache.hits, 1)
        self.assertEqual(cache.misses, 4)
        self.assertEqual(cache.num_sets, 1)


class TestAssociativity(unittest.TestCase):
    """Verify direct-mapped and fully associative placement behavior.

    Purpose: confirm the two ends of associativity behave correctly: 1-way
    blocks that share a set conflict, and a single-set cache holds any
    blocks up to its way count. Source: standard cache organization cases.
    """

    def test_direct_mapped_conflict_and_replacement(self):
        """Verify colliding blocks replace each other; other sets stay put."""
        # 256 B / 64 B / 1 way = four sets. Addresses 0x000 and 0x100
        # both map to set 0, while 0x040 maps to set 1. The hand-calculated
        # sequence is M, M, H, M, M; the fourth access evicts 0x000.
        cache = Cache(256, 1)
        addresses = [0x000, 0x040, 0x000, 0x100, 0x000]

        hits = [cache.access(address) for address in addresses]

        self.assertEqual(hits, [False, False, True, False, False])
        self.assertEqual(cache.hits, 1)
        self.assertEqual(cache.misses, 4)
        self.assertEqual(list(cache.sets[0]), [0])

    def test_fully_associative_blocks_share_one_set(self):
        """Verify any four blocks fit in a four-way single-set cache."""
        # 256 B / 64 B / 4 ways = one set with four lines. Four distinct
        # blocks fill that set without conflict, so all four repeated
        # accesses hit; a multi-set cache would not exercise this case.
        cache = Cache(256, 4)
        addresses = [0x000, 0x040, 0x080, 0x0C0]

        first_pass = [cache.access(address) for address in addresses]
        second_pass = [cache.access(address)
                       for address in reversed(addresses)]

        self.assertEqual(first_pass, [False, False, False, False])
        self.assertEqual(second_pass, [True, True, True, True])
        self.assertEqual(cache.hits, 4)
        self.assertEqual(cache.misses, 4)
        self.assertEqual(cache.num_sets, 1)


class TestFullyAssociativeLRU(unittest.TestCase):
    """Verify the seven-access single-set recency and replacement sequence.

    Purpose: one sequence that gives a different final state under FIFO and
    LRU, so it proves the cache uses true LRU. Source: the LRU rule and the
    common FIFO mistake.
    """

    def test_seven_access_lru_replacement_sequence(self):
        """Verify the A/B/C/D/E/B/F example ends in D/E/B/F order under LRU."""
        # A, B, C, and D fill four ways. E evicts A, the subsequent B hit
        # promotes B, and F evicts C rather than B. The OrderedDict stores
        # the final set as D, E, B, F from least to most recently used.
        cache = Cache(256, 4)  # one fully associative set, four 64 B blocks
        blocks = {
            "A": 0x000,
            "B": 0x040,
            "C": 0x080,
            "D": 0x0C0,
            "E": 0x100,
            "F": 0x140,
        }
        sequence = ["A", "B", "C", "D", "E", "B", "F"]

        hits = [cache.access(blocks[name]) for name in sequence]

        self.assertEqual(hits,
                         [False, False, False, False, False, True, False])
        self.assertEqual(cache.hits, 1)
        self.assertEqual(cache.misses, 6)
        self.assertEqual(list(cache.sets[0]), [3, 4, 1, 5])


class TestLRU(unittest.TestCase):
    """Verify exact per-set recency rather than insertion-order replacement.

    Purpose: check each LRU detail separately: hits promote, reads and
    writes both count as uses, new blocks are newest, sets keep their own
    order, and the miss-rate arithmetic is correct. Source: the LRU rule.
    """

    # 2 sets x 2 ways = 256 bytes. Even-numbered blocks (0, 2, 4) all map
    # to set 0, so three of them are enough to force an eviction.
    def setUp(self):
        self.c = Cache(256, 2)

    def test_first_access_misses_second_hits(self):
        """Verify a cold access misses and a later byte in its block hits."""
        self.assertFalse(self.c.access(0))
        self.assertTrue(self.c.access(10))      # address 10 is in block 0

    def test_lru_block_is_evicted(self):
        """Verify reusing A protects it and makes B the next victim."""
        a, b, d = 0, 2 * 64, 4 * 64             # three blocks, same set
        self.c.access(a); self.c.access(b)
        self.c.access(a)                        # reuse makes a newer than b
        self.c.access(d)                # FIFO would evict a; LRU evicts b
        self.assertTrue(self.c.access(a))
        self.assertFalse(self.c.access(b))

    def test_read_and_write_hits_promote_to_most_recent(self):
        """Both operations count as uses; FIFO would wrongly evict A here."""
        # A and B fill one set. Reusing A must protect it, making B the
        # next victim regardless of whether that reuse reads or writes.
        for op in ("R", "W"):
            with self.subTest(op=op):
                cache = Cache(128, 2)
                self.assertFalse(cache.access(0x00))       # A
                self.assertFalse(cache.access(0x40))       # B
                self.assertEqual(list(cache.sets[0]), [0, 1])
                self.assertTrue(cache.access(0x00, op))
                self.assertEqual(list(cache.sets[0]), [1, 0])
                self.assertFalse(cache.access(0x80))       # C evicts B
                self.assertEqual(list(cache.sets[0]), [0, 2])
                self.assertEqual(cache.hits, 1)
                self.assertEqual(cache.misses, 3)

    def test_new_blocks_are_newest_across_repeated_evictions(self):
        """A newly loaded block must not become the next victim immediately."""
        # A, B, C, D fill four ways. A's hit protects it; E evicts B,
        # then F evicts C. E must remain newer than D and A after loading.
        cache = Cache(256, 4)
        addresses = [0x00, 0x40, 0x80, 0xC0, 0x00, 0x100, 0x140]
        expected_hits = [False, False, False, False, True, False, False]
        expected_orders = [
            [0], [0, 1], [0, 1, 2], [0, 1, 2, 3],
            [1, 2, 3, 0], [2, 3, 0, 4], [3, 0, 4, 5],
        ]
        for address, expected_hit, expected_order in zip(
            addresses, expected_hits, expected_orders
        ):
            with self.subTest(address=address, expected_order=expected_order):
                self.assertEqual(cache.access(address), expected_hit)
                self.assertEqual(list(cache.sets[0]), expected_order)
        self.assertEqual(cache.hits, 1)
        self.assertEqual(cache.misses, 6)

    def test_recency_and_eviction_are_independent_per_set(self):
        """Using one set must neither reorder nor evict lines in another."""
        # Two sets, two ways. A/B map to set 0; X/Y map to set 1.
        # A then X are reused, making B and Y their own sets' victims.
        cache = Cache(256, 2)
        for address in (0x00, 0x80, 0x40, 0xC0):
            self.assertFalse(cache.access(address))
        self.assertEqual(list(cache.sets[0]), [0, 1])
        self.assertEqual(list(cache.sets[1]), [0, 1])
        self.assertTrue(cache.access(0x00))
        self.assertEqual(list(cache.sets[0]), [1, 0])
        self.assertEqual(list(cache.sets[1]), [0, 1])
        self.assertTrue(cache.access(0x40))
        self.assertEqual(list(cache.sets[0]), [1, 0])
        self.assertEqual(list(cache.sets[1]), [1, 0])
        self.assertFalse(cache.access(0x100))       # evicts B from set 0
        self.assertEqual(list(cache.sets[0]), [0, 2])
        self.assertEqual(list(cache.sets[1]), [1, 0])
        self.assertFalse(cache.access(0x140))       # evicts Y from set 1
        self.assertEqual(list(cache.sets[0]), [0, 2])
        self.assertEqual(list(cache.sets[1]), [0, 2])
        self.assertEqual(cache.hits, 2)
        self.assertEqual(cache.misses, 6)

    def test_miss_rate(self):
        """Verify two misses in four accesses give the unrounded rate 0.5."""
        # 2 misses (first 0, first 64) out of 4 accesses = 0.5.
        for addr in (0, 0, 0, 64):
            self.c.access(addr)
        self.assertEqual(self.c.miss_rate(), 0.5)


class TestWriteBack(unittest.TestCase):
    """Verify deferred memory updates with dirty bits and eviction counts.

    Purpose: write-back delays memory updates until a dirty block is evicted.
    These tests check when the dirty bit is set and kept, and that exactly
    one write-back happens per dirty eviction. Source: the write-back and
    write-allocate rules and the easy mistakes listed above.
    """

    # 1 set x 2 ways = 128 bytes, so addresses 0, 64, and 128 share the one
    # set. Once the set is full, a third distinct block evicts the least
    # recently used block.
    def setUp(self):
        self.c = Cache(128, 2)

    def test_write_makes_block_dirty(self):
        """Verify a write miss loads a dirty line with no write-back yet."""
        # Write-allocate: a write miss loads the block already dirty.
        self.assertFalse(self.c.access(0, "W"))
        self.assertTrue(self.c.sets[0][0])
        self.assertEqual(self.c.writebacks, 0)

    def test_read_leaves_block_clean(self):
        """Verify a read miss allocates a clean line."""
        self.c.access(0, "R")
        self.assertFalse(self.c.sets[0][0])

    def test_write_hit_sets_dirty(self):
        """Verify a write hit on a clean line marks it dirty."""
        # A clean block becomes dirty when it is later written.
        self.c.access(0, "R")
        self.assertTrue(self.c.access(0, "W"))
        self.assertTrue(self.c.sets[0][0])
        self.assertEqual(self.c.writebacks, 0)

    def test_read_hit_preserves_dirty_bit(self):
        """Verify a read cannot erase a pending modification."""
        # A read must not clear an earlier write's dirty bit, or the pending
        # memory update would be lost when the block is eventually evicted.
        self.c.access(0, "W")
        self.assertTrue(self.c.access(0, "R"))
        self.assertTrue(self.c.sets[0][0])

    def test_evicting_dirty_block_writes_back(self):
        """Verify a dirty eviction counts one write-back, then loads clean."""
        self.c.access(0, "W"); self.c.access(64, "R")
        self.assertEqual(self.c.writebacks, 0)
        self.assertFalse(self.c.access(128, "R"))  # evicts block 0 (dirty)
        self.assertEqual(self.c.writebacks, 1)
        self.assertNotIn(0, self.c.sets[0])
        # A read-loaded replacement is clean, not a copy of the victim's bit.
        self.assertFalse(self.c.sets[0][2])

    def test_evicting_clean_block_no_write_back(self):
        """Verify clean eviction never counts a memory write-back."""
        self.c.access(0, "R"); self.c.access(64, "R")
        self.c.access(128, "R")                 # evicts block 0 (clean)
        self.assertEqual(self.c.writebacks, 0)

    def test_repeated_write_hits_defer_one_writeback_until_eviction(self):
        """Verify repeated writes to one resident line cause one write-back."""
        # Read A, write A twice, read A, read B, then read C. Only the last
        # access evicts dirty A; reads must preserve its pending update.
        # A's dirty bit is checked after each of its four accesses:
        # clean after the read miss, then dirty after the first write and
        # still dirty after the later write and read hits. None marks the
        # B and C accesses, where A's bit is not checked.
        sequence = [(0x00, "R"), (0x00, "W"), (0x00, "W"),
                    (0x00, "R"), (0x40, "R"), (0x80, "R")]
        expected_hits = [False, True, True, True, False, False]
        expected_writebacks = [0, 0, 0, 0, 0, 1]
        expected_dirty_a = [False, True, True, True, None, None]
        for (address, op), hit, writebacks, dirty_a in zip(
            sequence, expected_hits, expected_writebacks, expected_dirty_a
        ):
            with self.subTest(address=address, op=op, writebacks=writebacks):
                self.assertEqual(self.c.access(address, op), hit)
                self.assertEqual(self.c.writebacks, writebacks)
                if dirty_a is not None:
                    self.assertEqual(self.c.sets[0][0], dirty_a)
        self.assertEqual(list(self.c.sets[0].items()),
                         [(1, False), (2, False)])
        self.assertEqual(self.c.hits, 3)
        self.assertEqual(self.c.misses, 3)

    def test_write_miss_writes_back_dirty_victim_and_loads_dirty_line(self):
        """Verify a write miss writes back a dirty victim, then loads dirty."""
        # One line makes the victim unambiguous. W A dirties it with no
        # eviction. W B writes back A once and loads dirty B. W B again
        # must not write back; R C then writes back B and loads clean C.
        cache = Cache(64, 1)
        self.assertFalse(cache.access(0x00, "W"))
        self.assertEqual(cache.writebacks, 0)
        self.assertFalse(cache.access(0x40, "W"))
        self.assertEqual(cache.writebacks, 1)
        self.assertEqual(list(cache.sets[0].items()), [(1, True)])
        self.assertTrue(cache.access(0x40, "W"))
        self.assertEqual(cache.writebacks, 1)
        self.assertFalse(cache.access(0x80, "R"))
        self.assertEqual(cache.writebacks, 2)
        self.assertEqual(list(cache.sets[0].items()), [(2, False)])

    def test_writeback_depends_on_lru_victim_not_other_dirty_lines(self):
        """A dirty non-victim must not cause a write-back or override LRU."""
        # Dirty A and clean B fill the set. Read A protects it, so C evicts
        # clean B (zero write-backs). D then evicts dirty A (exactly one).
        self.assertFalse(self.c.access(0x00, "W"))
        self.assertFalse(self.c.access(0x40, "R"))
        self.assertTrue(self.c.access(0x00, "R"))
        self.assertFalse(self.c.access(0x80, "R"))
        self.assertEqual(self.c.writebacks, 0)
        self.assertEqual(list(self.c.sets[0].items()), [(0, True), (2, False)])
        self.assertFalse(self.c.access(0xC0, "R"))
        self.assertEqual(self.c.writebacks, 1)
        self.assertEqual(list(self.c.sets[0].items()),
                         [(2, False), (3, False)])


class TestFIFO(unittest.TestCase):
    """Verify first-in, first-out replacement and policy selection.

    Purpose: distinguish arrival order from LRU recency without changing
    dirty-bit rules or the default policy. Source: the optional FIFO rule,
    the shared A/B/C/D/E/B/F example, and direct-mapped equivalence.
    """

    def test_default_policy_is_lru(self):
        """Verify LRU is the policy when none is given."""
        self.assertEqual(Cache(256, 4).policy, "LRU")

    def test_unknown_policy_rejected(self):
        """Verify unknown or lowercase policy names raise ValueError."""
        # Policy names are exact; the command line converts input to uppercase.
        for policy in ("RANDOM", "lru", ""):
            with self.subTest(policy=policy):
                with self.assertRaises(ValueError):
                    Cache(256, 4, policy=policy)

    def test_seven_access_sequence_evicts_in_arrival_order(self):
        """Verify FIFO leaves B in place on a hit and ends in C/D/E/F order."""
        # Same A/B/C/D/E/B/F sequence as TestFullyAssociativeLRU. E evicts A.
        # The B hit leaves B in its arrival position, so F evicts B. LRU
        # evicts C at that step and finishes with D, E, B, F instead.
        cache = Cache(256, 4, policy="FIFO")
        addresses = [0x000, 0x040, 0x080, 0x0C0, 0x100, 0x040, 0x140]

        hits = [cache.access(address) for address in addresses]

        self.assertEqual(hits,
                         [False, False, False, False, False, True, False])
        self.assertEqual(list(cache.sets[0]), [2, 3, 4, 5])
        self.assertEqual(cache.hits, 1)
        self.assertEqual(cache.misses, 6)

    def test_write_hit_sets_dirty_without_moving_the_line(self):
        """Verify a FIFO write hit marks the line dirty without moving it."""
        # One set, two ways. R A and R B fill it. W A hits, marks A dirty,
        # and leaves A first in line. R C therefore evicts dirty A, which
        # produces one write-back and loads clean C.
        cache = Cache(128, 2, policy="FIFO")
        self.assertFalse(cache.access(0x00, "R"))
        self.assertFalse(cache.access(0x40, "R"))
        self.assertTrue(cache.access(0x00, "W"))
        self.assertEqual(list(cache.sets[0].items()), [(0, True), (1, False)])
        self.assertFalse(cache.access(0x80, "R"))
        self.assertEqual(cache.writebacks, 1)
        self.assertEqual(list(cache.sets[0].items()), [(1, False), (2, False)])
        self.assertEqual((cache.hits, cache.misses), (1, 3))

    def test_direct_mapped_fifo_matches_lru(self):
        """Verify one-line sets give identical FIFO and LRU results."""
        # Each set holds one line, so the only possible victim is the same
        # under both policies. Expected values match the LRU corner case.
        cache = Cache(64, 1, 16, policy="FIFO")
        addresses = [0x00, 0x10, 0x00, 0x40, 0x00, 0x10]

        hits = [cache.access(address) for address in addresses]

        self.assertEqual(hits, [False, False, True, False, False, True])
        self.assertEqual((cache.hits, cache.misses), (2, 4))


class TestMRU(unittest.TestCase):
    """Verify most-recent-use eviction with hand-calculated small caches.

    MRU shares LRU's recency order but evicts its opposite end. Each case
    checks contents as well as counters, so FIFO or an insertion-only policy
    cannot accidentally pass. These tests do not enable MRU in the CLI.
    """

    def test_read_and_write_hits_select_the_mru_victim(self):
        """A/B/A/C evicts A under MRU, for either kind of A hit."""
        for op in ("R", "W"):
            with self.subTest(op=op):
                cache = Cache(128, 2, policy="MRU")
                self.assertFalse(cache.access(0))
                self.assertFalse(cache.access(64))
                self.assertTrue(cache.access(0, op))
                self.assertEqual(list(cache.sets[0]), [1, 0])
                self.assertFalse(cache.access(128))
                self.assertEqual(list(cache.sets[0]), [1, 2])
                self.assertEqual((cache.hits, cache.misses), (1, 3))
                self.assertEqual(cache.writebacks, 1 if op == "W" else 0)

    def test_new_allocation_is_most_recent_for_the_next_miss(self):
        """A/B/C/D retains A, evicting B then newly loaded C."""
        cache = Cache(128, 2, policy="MRU")
        hits = [cache.access(a) for a in (0, 64, 128, 192)]
        self.assertEqual(hits, [False, False, False, False])
        self.assertEqual(list(cache.sets[0]), [0, 3])
        self.assertEqual((cache.hits, cache.misses), (0, 4))

    def test_dirty_mru_eviction_writes_back_once(self):
        """Repeated writes and a read preserve dirty A until MRU evicts it."""
        cache = Cache(128, 2, policy="MRU")
        sequence = ((0, "R"), (64, "R"), (0, "W"),
                    (0, "W"), (0, "R"), (128, "R"))
        hits = [cache.access(a, op) for a, op in sequence]
        self.assertEqual(hits, [False, False, True, True, True, False])
        self.assertEqual(cache.writebacks, 1)
        self.assertEqual(list(cache.sets[0].items()), [(1, False), (2, False)])
        self.assertEqual((cache.hits, cache.misses), (3, 3))

    def test_clean_victim_does_not_write_back_an_older_dirty_line(self):
        """W A/R B/W C evicts clean B and allocates dirty C."""
        cache = Cache(128, 2, policy="MRU")
        for address, op in ((0, "W"), (64, "R"), (128, "W")):
            self.assertFalse(cache.access(address, op))
        self.assertEqual(cache.writebacks, 0)
        self.assertEqual(list(cache.sets[0].items()), [(0, True), (2, True)])

    def test_mru_order_is_independent_per_set(self):
        """A/B and X/Y use separate recency and eviction decisions."""
        cache = Cache(256, 2, policy="MRU")
        for address in (0, 128, 64, 192):
            self.assertFalse(cache.access(address))
        self.assertTrue(cache.access(0))
        self.assertEqual(list(cache.sets[0]), [1, 0])
        self.assertEqual(list(cache.sets[1]), [0, 1])
        self.assertFalse(cache.access(256))
        self.assertEqual(list(cache.sets[0]), [1, 2])
        self.assertEqual(list(cache.sets[1]), [0, 1])
        self.assertFalse(cache.access(320))
        self.assertEqual(list(cache.sets[1]), [0, 2])
        self.assertEqual((cache.hits, cache.misses), (1, 6))

    def test_direct_mapped_mru_matches_lru_and_fifo(self):
        """With one way there is only one possible victim under any policy."""
        for policy in ("LRU", "FIFO", "MRU"):
            with self.subTest(policy=policy):
                cache = Cache(64, 1, 16, policy=policy)
                hits = [cache.access(a) for a in (0, 16, 0, 64, 0, 16)]
                self.assertEqual(hits, [False, False, True, False, False, True])
                self.assertEqual((cache.hits, cache.misses), (2, 4))

    def test_three_sets_three_ways_use_the_same_mru_rule(self):
        """Nine lines give three non-power-of-two sets with three ways each."""
        cache = Cache(576, 3, policy="MRU")
        self.assertEqual(cache.num_sets, 3)
        hits = [cache.access(a) for a in (0, 192, 384, 0, 576)]
        self.assertEqual(hits, [False, False, False, True, False])
        self.assertEqual(list(cache.sets[0]), [1, 2, 3])
        self.assertEqual([list(s) for s in cache.sets[1:]], [[], []])
        self.assertEqual((cache.hits, cache.misses), (1, 4))

    def test_default_cache_still_uses_lru(self):
        """Adding MRU must not change a caller that omits the policy."""
        cache = Cache(128, 2)
        hits = [cache.access(a) for a in (0, 64, 0, 128)]
        self.assertEqual(cache.policy, "LRU")
        self.assertEqual(hits, [False, False, True, False])
        self.assertEqual(list(cache.sets[0]), [0, 2])

    def test_mru_rejects_invalid_geometry_and_negative_addresses(self):
        """MRU uses the shared validation without mutating on bad access."""
        with self.assertRaises(ValueError):
            Cache(256, 3, policy="MRU")
        cache = Cache(128, 2, policy="MRU")
        with self.assertRaises(ValueError):
            cache.access(-64, "W")
        self.assertEqual(list(cache.sets[0]), [])
        self.assertEqual((cache.hits, cache.misses, cache.writebacks), (0, 0, 0))


class TestGeometryExtensions(unittest.TestCase):
    """Verify geometries beyond powers of two and prepared address arithmetic.

    Source: the 96 KB/3-way, 48 KB/6-way, 192 KB/12-way, and 48 KB/8-way
    configurations, plus the general whole-block, complete-set rule. Each
    conflict sequence is hand-calculated from the set stride: blocks one
    stride apart map to the same set.
    """

    def check_geometry(self, size_kb, ways, expected_sets):
        cache = Cache(size_kb * 1024, ways)
        self.assertEqual(cache.num_sets, expected_sets)
        stride = expected_sets * 64
        # Fill set 0, reuse tag 0, then load one additional colliding block.
        # LRU must evict tag 1, while tag 0 remains protected.
        for tag in range(ways):
            self.assertFalse(cache.access(tag * stride))
        self.assertTrue(cache.access(0))
        self.assertFalse(cache.access(ways * stride))
        self.assertEqual(list(cache.sets[0]), list(range(2, ways)) + [0, ways])
        self.assertEqual((cache.hits, cache.misses), (1, ways + 1))

    def test_96kb_three_way(self):
        """Verify a 96 KB, 3-way cache has 512 sets and evicts by LRU."""
        self.check_geometry(96, 3, 512)

    def test_48kb_six_way(self):
        """Verify a 48 KB, 6-way cache has 128 sets and evicts by LRU."""
        self.check_geometry(48, 6, 128)

    def test_192kb_twelve_way(self):
        """Verify a 192 KB, 12-way cache has 256 sets and evicts by LRU."""
        self.check_geometry(192, 12, 256)

    def test_non_power_of_two_set_counts_use_quotient_and_remainder(self):
        """Three sets and 96 sets must wrap correctly without a binary mask."""
        cache = Cache(192, 1)
        self.assertEqual(cache.num_sets, 3)
        self.assertEqual(split_address(191, 3), (2, 0))
        self.assertEqual(split_address(192, 3), (0, 1))
        self.assertEqual([cache.access(a) for a in (0, 64, 128, 0, 192, 0)],
                         [False, False, False, True, False, False])
        self.assertEqual([list(s) for s in cache.sets], [[0], [0], [0]])
        self.check_geometry(48, 8, 96)

    def test_access_reuses_prepared_geometry(self):
        """Verify access() reuses geometry prepared at construction."""
        for size, ways, bits in ((1048576, 16, 10), (49152, 8, None)):
            with self.subTest(size=size):
                cache = Cache(size, ways)
                self.assertEqual(cache.offset_bits, 6)
                self.assertEqual(cache.index_bits, bits)
                revalidated = AssertionError('revalidated')
                recomputed = AssertionError('recomputed')
                with patch('cache.count_sets', side_effect=revalidated), \
                     patch('cache.require_power_of_two',
                           side_effect=revalidated), \
                     patch('cache.split_address', side_effect=recomputed):
                    self.assertFalse(cache.access(0))
                    self.assertTrue(cache.access(63))
                    self.assertFalse(cache.access(64))
                self.assertEqual((cache.hits, cache.misses), (1, 2))

    def test_negative_direct_access_does_not_mutate_cache(self):
        """Direct negative calls raise an error before changing cache state."""
        cache = Cache(64, 1)
        with self.assertRaises(ValueError):
            cache.access(-64, 'W')
        with self.assertRaises(ValueError):
            split_address(-64, 1)
        self.assertEqual((cache.hits, cache.misses, cache.writebacks),
                         (0, 0, 0))
        self.assertEqual(list(cache.sets[0]), [])


if __name__ == "__main__":
    unittest.main()
