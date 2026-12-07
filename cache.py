"""
cache.py - a set-associative cache with true LRU replacement and write-back.

Key ideas:

  * Memory is handled in BLOCKS. Every byte in the same block is cached
    together. The block size defaults to 64 bytes for the submission and
    can be changed for experiments.

  * The cache is split into SETS. Each block can only live in one set
    (decided by its address), and each set holds up to WAYS blocks.
        number of blocks = cache size / block size
        number of sets   = number of blocks / ways
    Special cases: ways = 1 is "direct-mapped"; one single set holding
    every block is "fully associative".

  * The TAG tells apart the different blocks that share one set.

  * LRU (Least Recently Used): when a set is full, throw out the block
    that was used longest ago. This is TRUE LRU, not an approximation:
    we keep every set in exact order of use.

  * Write-back: a write only changes the cache copy and marks the block
    DIRTY. A read never sets the dirty bit: clean blocks stay clean, and
    blocks already dirtied by an earlier write stay dirty. Memory is
    updated (a "write-back") only when a dirty block is evicted. On a
    write miss we load the block into the cache ("write-allocate");
    this matches the reference miss rates.

    This simulator models the policy, not memory contents: traces supply
    addresses and operations but no data values. Dirty bits represent
    pending modifications, and writebacks counts dirty eviction events.
    Several writes to one resident block still require only one eventual
    write-back. Dirty blocks still resident at trace end are not evictions.
"""

from collections import OrderedDict

BLOCK_SIZE = 64  # default bytes per block; experiments may override it


def require_power_of_two(value, name):
    """Reject values for which the bit-shift address formulas are invalid."""
    if value < 1 or value & (value - 1):
        raise ValueError("{} must be a positive power of two".format(name))


# X/2^S*N, 1MB/2^6*16 = 2^20/2^6*2^4 => 2^20 / 2^10 => 2^10
def count_sets(cache_size, ways, block_size=BLOCK_SIZE):
    """
    Return the number of sets in a cache.

    All sizes are in bytes. The handout uses power-of-two configurations,
    which make the bit-shift address split exact. Rejecting other values
    prevents a silently misleading configuration. There must also be at
    least as many cache lines as ways.
    """
    require_power_of_two(cache_size, "cache size")
    require_power_of_two(ways, "ways")
    require_power_of_two(block_size, "block size")

    # X / (2^S * N)
    num_blocks = cache_size // block_size
    if num_blocks < ways or num_blocks % ways != 0:
        raise ValueError("cache size and ways don't fit together")
    return num_blocks // ways


def split_address(address, num_sets, block_size=BLOCK_SIZE):
    """
    Return (set_index, tag) for a memory address.

    The low log2(block_size) bits are the block offset. They are discarded
    because every byte in a block shares one cache line. The next
    log2(num_sets) bits select the set; all remaining high bits form the tag.

    Example with 1024 sets, 64-byte blocks, address 0x10040 (= 65600):
        set_index = (65600 >> 6) & 1023 = 1
        tag       = 65600 >> (6 + 10)   = 1
    """
    require_power_of_two(num_sets, "number of sets")
    require_power_of_two(block_size, "block size")

    offset_bits = block_size.bit_length() - 1
    index_bits = num_sets.bit_length() - 1
    set_index = (address >> offset_bits) & (num_sets - 1)
    tag = address >> (offset_bits + index_bits)
    return set_index, tag


class Cache:
    """A set-associative cache with true LRU replacement and write-back."""

    def __init__(self, cache_size, ways, block_size=BLOCK_SIZE, non_lru=False):
        """Build an empty cache; all sizes are bytes and default blocks are 64 B."""
        self.ways = ways
        self.block_size = block_size
        self.num_sets = count_sets(cache_size, ways, block_size)

        self.non_lru = non_lru

        # One OrderedDict per set: keys are tags, values are dirty bits.
        # OrderedDict gives true LRU with O(1) lookup, move-to-newest and
        # pop-oldest, using only the standard library. Order is kept so the
        # first item is least recently used and the last is most recent.
        # Each set has its own order because only lines in the selected set
        # compete for replacement; activity in other sets cannot change it.
        self.sets = [OrderedDict() for _ in range(self.num_sets)]

        self.hits = 0
        self.misses = 0
        self.writebacks = 0   # dirty blocks written back to memory on eviction

    def access(self, address, op="R"):
        """
        Simulate one memory access.

        op is 'R' (read) or 'W' (write). A write marks the block dirty on
        either a hit or a miss. A read never sets or clears the dirty bit.
        Returns True on a hit and False on a miss, and updates the
        hit/miss/write-back counters.
        """

        # evict most recently used, so MRU
        # most recently used: evict the way with the
        # most-recently-used cache line. MRU assumes if a cache
        # line is frequently accessed, then it is probably not needed
        # in the future
        
        if self.non_lru:    
            set_index, tag = split_address(address, self.num_sets, self.block_size)
            s = self.sets[set_index]
            is_write = (op == "W")

            if tag in s: 
                self.hits += 1
                s.move_to_end(tag)
                if is_write:
                    s[tag] = True
                return True

            self.misses += 1
            if len(s) >= self.ways:
                # last=True pops the newest entry, which is the MRU victim.
                _, was_dirty = s.popitem(last=True)
                if was_dirty:
                    self.writebacks += 1
            s[tag] = is_write
            return False

        else:
            set_index, tag = split_address(address, self.num_sets, self.block_size)
            s = self.sets[set_index]
            is_write = (op == "W")

            if tag in s:
                self.hits += 1
                # Reads and writes both count as a "use" for LRU purposes.
                # Without promotion on every hit, this would behave like FIFO.
                s.move_to_end(tag)
                if is_write:
                    # Only a write sets dirty. A read deliberately leaves the bit
                    # unchanged: clean stays clean, and dirty still needs write-back.
                    s[tag] = True
                return True

            self.misses += 1
            if len(s) >= self.ways:
                # last=False pops the oldest entry, which is the LRU victim.
                _, was_dirty = s.popitem(last=False)
                if was_dirty:
                    # The deferred memory update happens only at eviction.
                    # Count the victim once, regardless of its number of writes;
                    # other dirty lines stay cached and do not count (REQ-015).
                    self.writebacks += 1
            # Write-allocate: write misses also load the block. Confirmed by
            # matching the handout's reference miss rates for ls and gcc.
            # W inserts a dirty block; R inserts a clean one. This fresh dirty
            # bit belongs to the incoming block, never to the evicted victim.
            # A new key is appended at the most-recent end because loading the
            # block serves the current access, which is its first use (REQ-014).
            s[tag] = is_write
            return False

    def miss_rate(self):
        """Return misses / valid accesses as a fraction, not a percentage.

        Every simulated access is either a hit or a miss, so their sum is
        the denominator (REQ-016). Skipped trace lines and write-backs are
        not extra accesses. Only the command-line output multiplies by 100
        and rounds; keeping the fraction unrounded preserves experiment
        precision. With no accesses, retain the existing 0.0 convention to
        avoid dividing by zero; the mathematical ratio would be undefined.
        """
        total = self.hits + self.misses
        return 0.0 if total == 0 else self.misses / total
