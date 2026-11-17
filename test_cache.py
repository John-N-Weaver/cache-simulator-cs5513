"""
test_cache.py - unit tests for cache.py.

TestAddressMath: set counts and (set, tag) splitting.
TestLRU:         hits, misses, and which block gets evicted.
TestWriteBack:   dirty bits and write-backs.

Run with:  python3 test_cache.py -v
"""
import unittest
from cache import Cache, count_sets, split_address

MIB = 1024 * 1024


class TestAddressMath(unittest.TestCase):
    def test_default_cache_has_1024_sets(self):
        self.assertEqual(count_sets(1 * MIB, 16), 1024)

    def test_1kb_16way_is_one_set(self):          # fully associative
        self.assertEqual(count_sets(1024, 16), 1)

    def test_1kb_direct_mapped_has_16_sets(self):
        self.assertEqual(count_sets(1024, 1), 16)

    def test_bad_config_rejected(self):
        with self.assertRaises(ValueError):
            count_sets(64, 16)                      # 1 block can't be 16-way

    def test_same_block_same_place(self):
        # bytes 0 and 63 are in the same 64-byte block
        self.assertEqual(split_address(0, 1024), split_address(63, 1024))

    def test_next_block_next_set(self):
        self.assertEqual(split_address(64, 1024), (1, 0))

    def test_wraps_around_with_new_tag(self):
        self.assertEqual(split_address(64 * 1024, 1024), (0, 1))


class TestLRU(unittest.TestCase):
    # 2 sets x 2 ways = 256 bytes. Blocks 0, 2, 4 all land in set 0.
    def setUp(self):
        self.c = Cache(256, 2)

    def test_first_access_misses_second_hits(self):
        self.assertFalse(self.c.access(0))
        self.assertTrue(self.c.access(10))      # same block as 0

    def test_lru_block_is_evicted(self):
        a, b, d = 0, 2 * 64, 4 * 64             # three blocks, same set
        self.c.access(a); self.c.access(b)
        self.c.access(a)                        # a is now newer than b
        self.c.access(d)                        # set full: evicts b (oldest)
        self.assertTrue(self.c.access(a))
        self.assertFalse(self.c.access(b))

    def test_miss_rate(self):
        for addr in (0, 0, 0, 64):
            self.c.access(addr)
        self.assertEqual(self.c.miss_rate(), 0.5)


class TestWriteBack(unittest.TestCase):
    # 1 set x 2 ways = 128 bytes, so blocks 0, 64, 128 share the set.
    def setUp(self):
        self.c = Cache(128, 2)

    def test_write_makes_block_dirty(self):
        self.c.access(0, "W")
        self.assertTrue(self.c.sets[0][0])

    def test_read_leaves_block_clean(self):
        self.c.access(0, "R")
        self.assertFalse(self.c.sets[0][0])

    def test_write_hit_sets_dirty(self):
        self.c.access(0, "R")
        self.assertTrue(self.c.access(0, "W"))
        self.assertTrue(self.c.sets[0][0])

    def test_evicting_dirty_block_writes_back(self):
        self.c.access(0, "W"); self.c.access(64, "R")
        self.c.access(128, "R")                 # evicts block 0 (dirty)
        self.assertEqual(self.c.writebacks, 1)

    def test_evicting_clean_block_no_write_back(self):
        self.c.access(0, "R"); self.c.access(64, "R")
        self.c.access(128, "R")                 # evicts block 0 (clean)
        self.assertEqual(self.c.writebacks, 0)


if __name__ == "__main__":
    unittest.main()
