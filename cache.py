"""
cache.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Dec 8, 2026

Implements the set-associative cache used by the command-line simulator, the
trace diagnostic, and the sensitivity-analysis tools. The module validates
cache geometry, divides each memory address into a block offset, set index,
and tag, applies Least Recently Used (LRU), First-In, First-Out (FIFO), or
Most Recently Used (MRU) replacement, and models a write-back cache with
write allocation on write misses. LRU remains the default. All three policies are available to direct cache
callers, command-line choices, and automatic experiment sweeps.

Memory is organized into fixed-size blocks. Every byte in one block shares a
cache line, so an access to any byte in that block produces the same placement
and hit/miss decision. The number of sets is derived as follows:

    number of blocks = cache size / block size
    number of sets   = number of blocks / ways

A one-way cache is direct-mapped. A cache with one set containing every line
is fully associative. Other configurations are set-associative. Capacity and
associativity may take any positive values that divide evenly, such as a
48 KB, 12-way cache. Only the block size must be a power of two. Set counts
need not be powers of two: a remainder selects the set and integer division
supplies its tag.
Capacity must still hold whole blocks and complete, equally sized sets.

Each set stores its tags in an OrderedDict. A miss inserts the incoming tag
at the end. Under LRU and MRU, a hit moves its tag to the end, so the order
runs from least to most recently used. LRU evicts the first tag; MRU evicts
the last tag before inserting the incoming block. Under FIFO, hits leave
arrival order unchanged and eviction removes the first tag. Activity in one
set cannot alter replacement order in another. In a direct-mapped cache each
set holds one line, so all three policies produce identical results.

A write marks the resident or newly allocated block dirty. A read never sets
or clears that state. A dirty block becomes clean when its pending update is
written to memory during eviction. The block has left the cache at that point,
so no resident dirty bit remains to clear. If the block is loaded again later,
a read miss creates a clean entry and a write miss creates a dirty entry.
Dirty blocks still resident when the trace ends are not flushed or counted as
evictions.

The trace supplies addresses and operation types but no data values. The
simulator therefore records pending modifications with Boolean dirty bits and
counts dirty evictions with writebacks; it does not model memory contents.
"""

from collections import OrderedDict

BLOCK_SIZE = 64  # Default block size in bytes; experiments may override it.
POLICIES = ("LRU", "FIFO", "MRU")  # Shared cache, CLI, and sweep choices.
CACHE_POLICIES = POLICIES  # Preserve the direct-cache policy-list alias.


def require_power_of_two(value, name):
    """
    Purpose:
        Validate a cache-geometry value used in bit-shift address arithmetic.

    Inputs:
        value - Integer block size used for offset-bit arithmetic.
        name  - Human-readable value name used in the validation error.

    Outputs:
        No caller-owned data is modified.

    Returns:
        None when value is a positive power of two; otherwise raises
        ValueError.

    Rationale:
        Shifting and masking divide an address exactly only when the relevant
        sizes are powers of two. Rejecting other values prevents an invalid
        configuration from producing plausible but incorrect cache results.
    """
    if value < 1 or value & (value - 1):
        raise ValueError("{} must be a positive power of two".format(name))


def count_sets(cache_size, ways, block_size=BLOCK_SIZE):
    """
    Purpose:
        Calculate and validate the number of sets in a cache.

    Inputs:
        cache_size - Total cache capacity in bytes.
        ways       - Number of cache lines competing within each set.
        block_size - Number of bytes stored in each cache line.

    Outputs:
        No cache state is created or modified.

    Returns:
        The integer number of sets.

    Rationale:
        Capacity is divided first into equally sized blocks and then into
        groups containing ways blocks. The capacity must hold a whole number
        of blocks, and the block count must be divisible by the way count with
        at least one block per way. These conditions exclude incomplete or
        impossible sets before simulation.

        Only the block size must be a power of two. Capacity, associativity,
        and set count may be any positive integers satisfying divisibility.
        For 64-byte blocks, 96 KB / 3 ways gives 512 sets, 48 KB / 6 ways
        gives 128 sets, and 192 KB / 12 ways gives 256 sets. A 48 KB,
        8-way cache has 96 sets and is also valid.
    """
    require_power_of_two(block_size, "block size")
    if cache_size < 1 or ways < 1:
        raise ValueError("cache size and ways must be positive")
    if cache_size % block_size != 0:
        raise ValueError("cache size must be a multiple of block size")

    num_blocks = cache_size // block_size
    if num_blocks < ways or num_blocks % ways != 0:
        raise ValueError("cache size and ways don't fit together")

    return num_blocks // ways


def split_address(address, num_sets, block_size=BLOCK_SIZE):
    """
    Purpose:
        Extract the set index and tag from a byte-addressable memory address.

    Inputs:
        address    - Nonnegative integer memory address from a valid trace.
        num_sets   - Number of sets in the configured cache.
        block_size - Number of bytes in each cache block.

    Outputs:
        No cache state is modified.

    Returns:
        A (set_index, tag) tuple. The block offset is intentionally omitted
        because all offsets within one block share the same cache line.

    Address partition:
        First remove the byte offset: block = address // block_size.
        Then set_index = block % num_sets and tag = block // num_sets.
        This works for any positive set count, including 96 sets. For powers
        of two it equals the usual shifts and masks: 64-byte blocks discard
        six low bits, and 1024 sets use the next ten bits as their index.

    Example:
        Address 0x10040 (65600), 1024 sets, and 64-byte blocks gives block
        1025, set 1, and tag 1. With 96 sets, block 96 instead wraps to set
        0 with tag 1. No fractional index-bit width is needed.

    Notes:
        This standalone helper validates its inputs for direct callers.
        Cache.access() uses geometry prepared once during construction,
        rather than repeating validation and bit-width calculations.
    """
    require_power_of_two(block_size, "block size")
    if num_sets < 1:
        raise ValueError("number of sets must be positive")
    if address < 0:
        raise ValueError("memory address must be nonnegative")
    tag, set_index = divmod(address // block_size, num_sets)
    return set_index, tag


class Cache:
    """
    A set-associative cache with LRU, FIFO, or MRU and write-back updates.

    Each OrderedDict key is a tag and each value is its dirty bit. The first
    item is the LRU/FIFO victim and the last item is the MRU victim:
    least to most recently used under LRU, oldest to newest arrival under
    FIFO. Counters record hits, misses, and dirty evictions throughout the
    trace.
    """

    def __init__(self, cache_size, ways, block_size=BLOCK_SIZE, policy="LRU"):
        """
        Purpose:
            Construct an empty cache with validated geometry and zero counters.

        Inputs:
            cache_size - Total capacity in bytes.
            ways       - Lines per set; one means direct-mapped.
            block_size - Bytes per line, defaulting to 64.
            policy     - "LRU" (default), "FIFO", or "MRU" replacement.

        Outputs:
            Initializes one empty OrderedDict per set and three counters.
            Raises ValueError for an unsupported policy or invalid geometry.
        """
        if policy not in CACHE_POLICIES:
            raise ValueError("policy must be one of {}".format(
                                 ', '.join(CACHE_POLICIES)))
        self.policy = policy
        # Prepare policy decisions once, rather than adding string comparisons
        # to every access. LRU and MRU share recency updates, not their victim.
        self._promote_hits = policy != "FIFO"
        self._evict_last = policy == "MRU"
        self.ways = ways
        self.block_size = block_size
        self.num_sets = count_sets(cache_size, ways, block_size)

        # Section: Prepare constant address arithmetic once per cache
        # A power-of-two block size allows the offset to be removed by a shift.
        # Power-of-two set counts also allow an index mask and tag shift.
        # Other set counts use quotient/remainder instead of an invalid mask.
        self.offset_bits = block_size.bit_length() - 1
        self.index_bits = (self.num_sets.bit_length() - 1
                           if self.num_sets & (self.num_sets - 1) == 0 else None)
        self.set_mask = self.num_sets - 1

        # Section: Allocate independent replacement state for every set
        # OrderedDict provides constant-time lookup, promotion, and removal of
        # the oldest entry. Only tags in the selected set compete for eviction.
        self.sets = [OrderedDict() for _ in range(self.num_sets)]

        self.hits = 0
        self.misses = 0
        self.writebacks = 0

    def access(self, address, op="R"):
        """
        Purpose:
            Simulate one read or write and update contents, recency, and counts.

        Inputs:
            address - Integer memory address being accessed.
            op      - "R" for a read or "W" for a write. The default "R"
                      makes a direct Cache.access(address) call a read when
                      no operation is supplied. Trace processing normally
                      passes the parsed operation explicitly, so the default
                      does not replace or bypass trace validation.

        Outputs:
            Updates hit/miss totals, set contents, replacement order, dirty state,
            and the dirty-eviction count.

        Returns:
            True for a hit and False for a miss.

        Dirty-state transition:
            A write hit or write allocation sets the incoming/resident bit.
            A read preserves the bit exactly as it was. When eviction selects
            a dirty victim, its pending memory update is counted once and the
            victim is removed. That write-back makes the evicted block's
            memory copy current; no dirty entry remains in the cache. The
            incoming block receives a new bit based only on its own operation.
        """
        # Negative direct calls are errors; trace negatives are rejected by
        # parse_line() first, so both trace loops classify them as malformed.
        if address < 0:
            raise ValueError("memory address must be nonnegative")
        block = address >> self.offset_bits
        if self.index_bits is None:
            tag, set_index = divmod(block, self.num_sets)
        else:
            set_index = block & self.set_mask
            tag = block >> self.index_bits
        selected_set = self.sets[set_index]
        is_write = (op == "W")

        if tag in selected_set:
            self.hits += 1

            # Section: Apply the replacement policy's hit rule
            # LRU and MRU record every read or write hit as the newest use. FIFO
            # keeps each tag at its arrival position, so eviction order
            # depends only on when blocks entered the set.
            if self._promote_hits:
                selected_set.move_to_end(tag)
            if is_write:
                # A read deliberately leaves both clean and dirty states
                # unchanged, while any write establishes a pending update.
                # Assigning to an existing OrderedDict key keeps its position.
                selected_set[tag] = True
            return True

        self.misses += 1
        if len(selected_set) >= self.ways:
            # Section: Evict the selected policy's victim before allocation
            # LRU/FIFO remove the first entry; MRU removes the most recent,
            # last entry. The incoming block is not yet a possible victim.
            _, was_dirty = selected_set.popitem(last=self._evict_last)
            if was_dirty:
                # The deferred memory update occurs at dirty eviction. Repeated
                # writes to that resident block still produce only this event.
                self.writebacks += 1

        # Section: Allocate the incoming block at the most-recent position
        # Write misses use write allocation and arrive dirty; read misses
        # arrive clean. The victim's state is never copied to this new tag.
        selected_set[tag] = is_write
        return False

    def miss_rate(self):
        """
        Purpose:
            Calculate the unrounded fraction of valid accesses that missed.

        Inputs:
            Uses the cache's current hit and miss counters.

        Outputs:
            No cache state is modified.

        Returns:
            misses / (hits + misses), or 0.0 when no valid access occurred.

        Rationale:
            Skipped trace lines and write-back events are not memory accesses
            in the trace and therefore do not enter the denominator. Formatting
            as a percentage occurs only at an output boundary, preserving full
            precision for experiments. The zero-access convention avoids
            division by zero; the mathematical ratio 0/0 would be undefined.
        """
        total = self.hits + self.misses
        return 0.0 if total == 0 else self.misses / total
