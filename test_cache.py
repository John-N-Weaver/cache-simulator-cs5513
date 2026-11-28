"""
test_cache.py - unit tests for cache.py.

Each group protects one requirement from the handout:
  TestAddressMath: 64-byte blocks and configurable size/ways map every
                   address to the right set and tag (including the
                   direct-mapped and fully associative special cases).
  TestConfigurableBlockSize: block-size validation and address splitting.
  TestCornerCases: the three tiny REQ-018 configurations, with every hit
                   and miss worked out by hand.
  TestAssociativity: direct-mapped conflicts and fully associative placement,
                     with every hit and miss worked out by hand.
  TestLectureLRU:  the Week 13 A, B, C, D, E, B, F example, including its
                   exact final contents and recency order.
  TestLRU:         true LRU, so the least recently used block, and only
                   that block, is evicted from a full set. Checks read/write
                   hit promotion, newest insertion, repeated evictions,
                   and independent recency in different sets (REQ-014).
  TestWriteBack: write-back with dirty bits: writes mark blocks dirty,
                 reads never set or clear dirty bits, and memory is written
                 only when a modified block is evicted. Checks deferred
                 writes, exact eviction counts, replacement dirty bits,
                 and interaction with true LRU (REQ-015).

Tiny caches are used on purpose: with 1 or 2 sets the expected hits,
misses and evictions can be worked out by hand.

Run with:  python3 test_cache.py -v
"""

import unittest

from cache import Cache, count_sets, split_address

MIB = 1024 * 1024


class TestAddressMath(unittest.TestCase):
    """Set counts and (set, tag) splitting."""

    def test_default_cache_has_1024_sets(self):
        # The graded configuration: 1 MiB / 64 B / 16 ways.
        self.assertEqual(count_sets(1 * MIB, 16), 1024)

    def test_1kb_16way_is_one_set(self):
        # 16 blocks in 16 ways: fully associative, used by the 1KB_64B trace.
        self.assertEqual(count_sets(1024, 16), 1)

    def test_1kb_direct_mapped_has_16_sets(self):
        # ways = 1 is the direct-mapped special case.
        self.assertEqual(count_sets(1024, 1), 16)

    def test_bad_config_rejected(self):
        # Must fail loudly rather than simulate an impossible cache.
        with self.assertRaises(ValueError):
            count_sets(64, 16)                      # 1 block can't be 16-way

    def test_same_block_same_place(self):
        # First and last byte of one 64-byte block must share a cache line.
        self.assertEqual(split_address(0, 1024), split_address(63, 1024))

    def test_next_block_next_set(self):
        # Consecutive blocks spread across sets instead of colliding.
        self.assertEqual(split_address(64, 1024), (1, 0))

    def test_wraps_around_with_new_tag(self):
        # After the last set, blocks reuse set 0 and need a different tag.
        self.assertEqual(split_address(64 * 1024, 1024), (0, 1))


class TestConfigurableBlockSize(unittest.TestCase):
    """REQ-011 and REQ-012: configurable blocks and bit-shift address splitting."""

    def test_16_byte_blocks_change_set_count(self):
        # 64 B / 16 B = four lines, so 1-way gives four sets.
        self.assertEqual(count_sets(64, 1, 16), 4)
        # 128 B / 16 B = eight lines, so 8-way gives one set.
        self.assertEqual(count_sets(128, 8, 16), 1)

    def test_address_split_uses_configured_block_size(self):
        # With 16 B blocks and four sets: offset = 4 bits, index = 2 bits.
        # 0x2F is block 2, so set 2, tag 0. 0x40 is block 4, so set 0, tag 1.
        self.assertEqual(split_address(0x2F, 4, 16), (2, 0))
        self.assertEqual(split_address(0x40, 4, 16), (0, 1))
        # The same 0x2F address belongs to block 0 with 64 B blocks.
        self.assertEqual(split_address(0x2F, 4, 64), (0, 0))

    def test_non_power_of_two_configuration_rejected(self):
        # Bit masks and shifts are exact only for powers of two; rejecting
        # other values prevents an invalid experiment from looking successful.
        configurations = [(192, 1, 64), (256, 3, 64), (256, 4, 24)]
        for cache_size, ways, block_size in configurations:
            with self.subTest(cache_size=cache_size, ways=ways, block_size=block_size):
                with self.assertRaises(ValueError):
                    Cache(cache_size, ways, block_size)


class TestCornerCases(unittest.TestCase):
    """REQ-018: tiny configurations with hand-worked hit/miss sequences."""

    def test_tiny_direct_mapped_high_conflict(self):
        # 64 B cache, 1-way, 16 B blocks: four sets. 0x00 and 0x40 both
        # map to set 0; 0x10 maps to set 1. The hand-worked sequence is
        # M, M, H, M, M, H, with 0x40 evicting 0x00 before 0x00 returns.
        cache = Cache(64, 1, 16)
        addresses = [0x00, 0x10, 0x00, 0x40, 0x00, 0x10]

        hits = [cache.access(address) for address in addresses]

        self.assertEqual(hits, [False, False, True, False, False, True])
        self.assertEqual(cache.hits, 2)
        self.assertEqual(cache.misses, 4)
        self.assertEqual(cache.num_sets, 4)

    def test_single_set_uses_only_tags_and_lru(self):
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
    """REQ-008 through REQ-010: size/ways configuration and special cases."""

    def test_direct_mapped_conflict_and_replacement(self):
        # 256 B / 64 B / 1 way = four sets. Addresses 0x000 and 0x100
        # both map to set 0, while 0x040 maps to set 1. By hand:
        # M, M, H, M, M; the fourth access evicts 0x000 from set 0.
        cache = Cache(256, 1)
        addresses = [0x000, 0x040, 0x000, 0x100, 0x000]

        hits = [cache.access(address) for address in addresses]

        self.assertEqual(hits, [False, False, True, False, False])
        self.assertEqual(cache.hits, 1)
        self.assertEqual(cache.misses, 4)
        self.assertEqual(list(cache.sets[0]), [0])

    def test_fully_associative_blocks_share_one_set(self):
        # 256 B / 64 B / 4 ways = one set with four lines. Four distinct
        # blocks fill that set without conflict, so all four repeated
        # accesses hit; a multi-set cache would not exercise this case.
        cache = Cache(256, 4)
        addresses = [0x000, 0x040, 0x080, 0x0C0]

        first_pass = [cache.access(address) for address in addresses]
        second_pass = [cache.access(address) for address in reversed(addresses)]

        self.assertEqual(first_pass, [False, False, False, False])
        self.assertEqual(second_pass, [True, True, True, True])
        self.assertEqual(cache.hits, 4)
        self.assertEqual(cache.misses, 4)
        self.assertEqual(cache.num_sets, 1)


class TestLectureLRU(unittest.TestCase):
    """REQ-017: the hand-worked Week 13 true-LRU example."""

    def test_week_13_lru_example(self):
        # A, B, C, D fill the four ways. E evicts A, B then hits and becomes
        # most recent, and F evicts C. Final contents are E, B, F, D.
        # Lecture recency is F, B, E, D (most to least recent); OrderedDict
        # stores the reverse, so D, E, B, F is the expected key order.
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

        self.assertEqual(hits, [False, False, False, False, False, True, False])
        self.assertEqual(cache.hits, 1)
        self.assertEqual(cache.misses, 6)
        self.assertEqual(set(cache.sets[0]), {1, 3, 4, 5})
        self.assertEqual(list(cache.sets[0]), [3, 4, 1, 5])


class TestLRU(unittest.TestCase):
    """REQ-014: exact per-set recency, not insertion order or approximate LRU."""

    # 2 sets x 2 ways = 256 bytes. Even-numbered blocks (0, 2, 4) all map
    # to set 0, so three of them are enough to force an eviction.
    def setUp(self):
        self.c = Cache(256, 2)

    def test_first_access_misses_second_hits(self):
        self.assertFalse(self.c.access(0))
        self.assertTrue(self.c.access(10))      # address 10 is in block 0

    def test_lru_block_is_evicted(self):
        a, b, d = 0, 2 * 64, 4 * 64             # three blocks, same set
        self.c.access(a); self.c.access(b)
        self.c.access(a)                        # reuse makes a newer than b
        self.c.access(d)                        # FIFO would evict a; LRU evicts b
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
                self.assertNotIn(1, cache.sets[0])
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
        # 2 misses (first 0, first 64) out of 4 accesses = 0.5.
        for addr in (0, 0, 0, 64):
            self.c.access(addr)
        self.assertEqual(self.c.miss_rate(), 0.5)


class TestWriteBack(unittest.TestCase):
    """REQ-015: model deferred memory writes with dirty bits and eviction counts."""

    # 1 set x 2 ways = 128 bytes, so addresses 0, 64 and 128 share the one
    # set and the third access always evicts the oldest block.
    def setUp(self):
        self.c = Cache(128, 2)

    def test_write_makes_block_dirty(self):
        # Write-allocate: a write miss loads the block already dirty.
        self.assertFalse(self.c.access(0, "W"))
        self.assertTrue(self.c.sets[0][0])
        self.assertEqual(self.c.writebacks, 0)

    def test_read_leaves_block_clean(self):
        self.c.access(0, "R")
        self.assertFalse(self.c.sets[0][0])

    def test_write_hit_sets_dirty(self):
        # A clean block becomes dirty when it is later written.
        self.c.access(0, "R")
        self.assertTrue(self.c.access(0, "W"))
        self.assertTrue(self.c.sets[0][0])
        self.assertEqual(self.c.writebacks, 0)

    def test_read_hit_preserves_dirty_bit(self):
        # A read must not clear an earlier write's dirty bit, or the pending
        # memory update would be lost when the block is eventually evicted.
        self.c.access(0, "W")
        self.assertTrue(self.c.access(0, "R"))
        self.assertTrue(self.c.sets[0][0])

    def test_evicting_dirty_block_writes_back(self):
        self.c.access(0, "W"); self.c.access(64, "R")
        self.assertEqual(self.c.writebacks, 0)
        self.assertFalse(self.c.access(128, "R"))  # evicts block 0 (dirty)
        self.assertEqual(self.c.writebacks, 1)
        self.assertNotIn(0, self.c.sets[0])
        # A read-loaded replacement is clean, not a copy of the victim's bit.
        self.assertFalse(self.c.sets[0][2])

    def test_evicting_clean_block_no_write_back(self):
        self.c.access(0, "R"); self.c.access(64, "R")
        self.c.access(128, "R")                 # evicts block 0 (clean)
        self.assertEqual(self.c.writebacks, 0)

    def test_repeated_write_hits_defer_one_writeback_until_eviction(self):
        """Several writes to one resident line must not become several write-backs."""
        # Read A, write A twice, read A, read B, then read C. Only the last
        # access evicts dirty A; reads must preserve its pending update.
        sequence = [(0x00, "R"), (0x00, "W"), (0x00, "W"),
                    (0x00, "R"), (0x40, "R"), (0x80, "R")]
        expected_hits = [False, True, True, True, False, False]
        expected_writebacks = [0, 0, 0, 0, 0, 1]
        for (address, op), hit, writebacks in zip(
            sequence, expected_hits, expected_writebacks
        ):
            with self.subTest(address=address, op=op, writebacks=writebacks):
                self.assertEqual(self.c.access(address, op), hit)
                self.assertEqual(self.c.writebacks, writebacks)
                if address == 0x00:
                    self.assertEqual(self.c.sets[0][0], op == "W" or hit)
        self.assertEqual(list(self.c.sets[0].items()), [(1, False), (2, False)])
        self.assertEqual(self.c.hits, 3)
        self.assertEqual(self.c.misses, 3)

    def test_write_miss_writes_back_dirty_victim_and_loads_dirty_line(self):
        """A write miss can write back its victim, but not the incoming line yet."""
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
        self.assertEqual(list(self.c.sets[0].items()), [(2, False), (3, False)])


if __name__ == "__main__":
    unittest.main()
