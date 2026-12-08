"""
cache_sim.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Dec 8, 2026

Coordinates command-line argument processing, streaming trace input, cache
simulation, optional skipped-line diagnostics, and final miss-rate formatting.
The trace parser and cache implementation remain in separate modules so input
validation and cache behavior can be tested independently.

The module supports two uses:

1. Single-trace user command. A trace path with no optional settings uses a
   1024 KB (1 MiB), 16-way cache with 64-byte blocks, exact LRU replacement,
   and write-back updates. Standard output contains exactly one line:

       Cache miss rate: XX.XX%

   run_sim.sh supplies this simple one-argument interface. The skipped-line
   count is hidden unless explicitly requested, and no experiment summary is
   added to standard output.

2. Configurable experiment command. Optional --size-kb, --ways, and
   --block-size settings vary the cache geometry, and --policy selects LRU
   (default), FIFO, or MRU replacement for sensitivity analysis.
   --show-skipped reports malformed-line counts to standard error after a
   successful run. These options support investigation without changing the
   default one-line result used for an ordinary invocation.

Usage:
    python3 cache_sim.py TRACE_FILE [--size-kb N] [--ways N]
                           [--block-size N] [--policy {LRU,FIFO,MRU}]
                           [--show-skipped]

run_trace() processes one record at a time and returns the number of malformed
lines skipped. Such lines never reach the cache and do not enter the miss-rate
denominator because they are not valid memory accesses.

Argument syntax errors are reported by argparse with exit status 2. Invalid
cache geometry raises ValueError, and a missing trace raises
FileNotFoundError. File-opening, reading, decoding, and unexpected programming
errors propagate with their Python tracebacks. Only ValueError and IndexError
raised directly by the parser are counted as malformed entries. Fatal errors
produce no miss-rate result.
"""

import argparse
import sys

from cache import BLOCK_SIZE, POLICIES, Cache
from trace_parser import parse_line

DEFAULT_SIZE_KB = 1024  # 1024 KB = 1 MiB for an ordinary user invocation.
DEFAULT_WAYS = 16       # Sixteen lines per set for the default configuration.


def run_trace(trace_file, cache):
    """
    Purpose:
        Process an open text trace sequentially and return its skip count.

    Inputs:
        trace_file - Iterable text stream containing one trace record per line.
        cache      - Cache-compatible object receiving each valid access.

    Outputs:
        Sends every valid address and operation to cache.access() exactly once.

    Returns:
        The number of records rejected by parse_line().

    Rationale:
        Streaming avoids storing a potentially large trace in memory. The
        exception boundary surrounds parsing only: file iteration and cache
        access remain outside it so read failures, decoding failures, and
        cache defects cannot be mislabeled as malformed trace entries.
    """
    skipped_lines = 0

    for line in trace_file:
        try:
            op, address = parse_line(line)
        except (ValueError, IndexError):
            # The parser identified an unusable record. Counting it supports
            # diagnostics without changing hit, miss, or write-back totals.
            skipped_lines += 1
            continue
        cache.access(address, op)

    return skipped_lines


def main():
    """
    Purpose:
        Parse command-line settings, simulate the selected trace, and print
        the required two-decimal cache miss rate.

    Outputs:
        Writes one result line to stdout. With --show-skipped, also writes one
        diagnostic line to stderr after successful processing.
    """
    parser = argparse.ArgumentParser(description="LRU/FIFO/MRU write-back cache simulator")
    parser.add_argument("--trace", help="path to a plain-text memory trace file")

    # Section: Expose experiment settings without changing ordinary defaults
    # Capacities are expressed in KB to match the provided reference examples.
    parser.add_argument("--size-kb", type=int, default=DEFAULT_SIZE_KB,
                        help="cache size in KB (default {} = 1 MB)".format(
                                 DEFAULT_SIZE_KB))
    parser.add_argument("--ways", type=int, default=DEFAULT_WAYS,
                        help="associativity (default {})".format(DEFAULT_WAYS))
    parser.add_argument("--block-size", type=int, default=BLOCK_SIZE,
                        help="block size in bytes (default {})".format(
                                 BLOCK_SIZE))
    # str.upper accepts lowercase policy names as well as uppercase.
    parser.add_argument("--policy", type=str.upper, choices=POLICIES,
                        default="LRU",
                        help="replacement policy (default LRU)")
    parser.add_argument("--show-skipped", action="store_true",
                        help="report skipped lines to stderr after a successful run")
    args = parser.parse_args()

    cache = Cache(args.size_kb * 1024, args.ways, args.block_size,
                  policy=args.policy)

    with open(args.trace) as trace_file:
        # Retain the count so an optional report does not require a second read.
        skipped_lines = run_trace(trace_file, cache)

    # Section: Keep diagnostics separate from the simulator result
    if args.show_skipped:
        print("Skipped lines: {}".format(skipped_lines), file=sys.stderr)

    # Section: Format only at the output boundary
    # The cache retains an unrounded fraction; this line alone converts it to
    # a percentage and rounds it to exactly two decimal places.
    print("Cache miss rate: {:.2f}%".format(cache.miss_rate() * 100))


if __name__ == "__main__":
    main()
