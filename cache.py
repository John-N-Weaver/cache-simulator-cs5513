"""
cache.py - a set-associative cache with true LRU replacement and write-back.

Key ideas:

  * Memory is handled in BLOCKS of 64 bytes. Every byte in the same
    64-byte block is cached together.

  * The cache is split into SETS. Each block can only live in one set
    (decided by its address), and each set holds up to WAYS blocks.
        number of blocks = cache size / 64
        number of sets   = number of blocks / ways
    Special cases: ways = 1 is "direct-mapped"; one single set holding
    every block is "fully associative".

  * The TAG tells apart the different blocks that share one set.

  * LRU (Least Recently Used): when a set is full, throw out the block
    that was used longest ago. This is TRUE LRU, not an approximation:
    we keep every set in exact order of use.

  * Write-back: a write only changes the cache copy and marks the block
    DIRTY. Memory is updated (a "write-back") only when a dirty block
    is evicted. On a write miss we load the block into the cache
    ("write-allocate"); this matches the reference miss rates.
"""

from collections import OrderedDict

BLOCK_SIZE = 64  # bytes per cache block (fixed by the assignment)


def count_sets(cache_size, ways):
    """
    Returns the number of sets in a cache.

    cache_size is in bytes, ways is the associativity. Raises
    ValueError if the two don't fit together (for example, a cache too
    small to hold even one full set).
    """
    num_blocks = cache_size // BLOCK_SIZE
    if ways < 1 or num_blocks < ways or num_blocks % ways != 0:
        raise ValueError("cache size and ways don't fit together")
    return num_blocks // ways


def split_address(address, num_sets):
    """
    Return (set_index, tag) for a memory address.

    Example with 1024 sets, address 0x10040 (= 65600):
        block_number = 65600 // 64   = 1025
        set_index    = 1025 % 1024   = 1
        tag          = 1025 // 1024  = 1
    """
    block_number = address // BLOCK_SIZE   # which 64-byte chunk of memory
    set_index = block_number % num_sets    # which set it must go in
    tag = block_number // num_sets         # tells blocks in the same set apart
    return set_index, tag


class Cache:
    """A set-associative cache with true LRU replacement and write-back."""

    def __init__(self, cache_size, ways):
        """Build an empty cache. cache_size is in bytes."""
        self.ways = ways
        self.num_sets = count_sets(cache_size, ways)

        # One OrderedDict per set.
        #   keys   = tags of the blocks currently in that set
        #   values = dirty bits (True = changed since loaded, False = clean)
        # An OrderedDict remembers insertion order, and we keep it so that
        # the FIRST item is the least recently used and the LAST item is
        # the most recently used. That ordering is our true LRU.
        self.sets = [OrderedDict() for _ in range(self.num_sets)]

        # Counters for the results.
        self.hits = 0
        self.misses = 0
        self.writebacks = 0   # dirty blocks written back to memory on eviction

    def access(self, address, op="R"):
        """
        Simulate one memory access.

        op is 'R' (read) or 'W' (write). Returns True on a hit and False
        on a miss, and updates the hit/miss/write-back counters.
        """
        set_index, tag = split_address(address, self.num_sets)
        s = self.sets[set_index]
        is_write = (op == "W")

        # ---- HIT: the block is already in its set ----
        if tag in s:
            self.hits += 1
            s.move_to_end(tag)          # just used, so it becomes the newest
            if is_write:
                s[tag] = True           # block now differs from memory: dirty
            return True

        # ---- MISS: the block must be brought in from memory ----
        self.misses += 1
        if len(s) >= self.ways:         # set is full, so make room
            # popitem(last=False) removes the FIRST item: the LRU block.
            _, was_dirty = s.popitem(last=False)
            if was_dirty:
                self.writebacks += 1    # write-back: memory updated only now
        # Add the new block as the newest. It is dirty only if this access
        # is a write (write-allocate: write misses load the block too).
        s[tag] = is_write
        return False

    def miss_rate(self):
        """Return misses / total accesses as a fraction (0.0 if no accesses)."""
        total = self.hits + self.misses
        return 0.0 if total == 0 else self.misses / total
