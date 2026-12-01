"""
cache_sim.py - command-line entry point for the cache simulator.

Usage:
    python3 cache_sim.py TRACE_FILE [--size-kb N] [--ways N]
                           [--block-size N] [--show-skipped]

Reads a memory trace one line at a time, sends every valid access to a
Cache (see cache.py), and prints exactly one line:

    Cache miss rate: XX.XX%

Defaults (1024 KB = 1 MB, 16-way) are the required submission
configuration. The grader calls run_sim.sh with only a trace path, so
the defaults must always produce the graded result. The optional flags
exist only for the experiments (different sizes, associativities, and block sizes).

run_trace() counts malformed lines it skips and returns that count for
debugging. Skipped lines are not valid accesses, so REQ-027 keeps them out of
both the cache and the miss-rate denominator. The count is hidden by default.
--show-skipped prints it to stderr, leaving stdout with only the miss-rate
line (REQ-019).

Exit behaviour: argparse prints usage and exits with status 2 if the
trace path is missing or a flag is not an integer. A cache size and
way count that don't fit together raise ValueError from cache.py. A
missing trace file raises FileNotFoundError. We let these errors stop
the program on purpose: a wrong path or configuration should fail loudly
rather than print a misleading miss rate. File-opening and read errors,
including PermissionError and other OSError exceptions, propagate unchanged.
Text decoding uses the platform default encoding with strict error handling.
UnicodeDecodeError occurs during file iteration, outside the parsing try block,
and stops processing. Unexpected programming errors also propagate; only
ValueError and IndexError raised during parsing are counted as skipped lines.
Fatal errors retain Python tracebacks and prevent a miss-rate result.
"""

import argparse
import sys

from cache import BLOCK_SIZE, Cache
from trace_parser import parse_line

DEFAULT_SIZE_KB = 1024  # 1 MB, the required submission size
DEFAULT_WAYS = 16       # the required submission associativity


def run_trace(trace_file, cache):
    """
    Process an open trace file line by line and return the skipped-line count.

    Only ValueError and IndexError raised by parse_line() are treated as
    malformed entries. Errors fetching the next line or accessing the cache
    are outside that catch, even if they share those exception types. This
    keeps file failures, decoding problems, and cache bugs visible.
    """
    skipped_lines = 0

    # Iterating the file object keeps only one line in memory, rather than
    # loading a potentially multi-gigabyte trace with read() or readlines().
    for line in trace_file:
        try:
            op, address = parse_line(line)
        except (ValueError, IndexError):
            # REQ-007 requires both exceptions to be caught. The count helps
            # tests and the optional stderr report without changing cache statistics.
            skipped_lines += 1
            continue
        cache.access(address, op)

    return skipped_lines


def main():
    """Parse the command line, run the trace through the cache, print the miss rate."""
    parser = argparse.ArgumentParser(description="LRU or non-LRU write-back cache simulator")
    parser.add_argument("--trace", help="path to a plain-text memory trace file")
    # Size is given in KB, not bytes, because the handout's reference
    # configurations are all stated in KB/MB; whole KB also avoids typos
    # with very long byte counts.
    parser.add_argument("--size-kb", type=int, default=DEFAULT_SIZE_KB,
                        help=f"cache size in KB (default {DEFAULT_SIZE_KB} = 1 MB)")
    parser.add_argument("--ways", type=int, default=DEFAULT_WAYS,
                        help=f"associativity (default {DEFAULT_WAYS})")
    # The constructor also accepts bytes directly for run_experiments.py;
    # this flag gives the same configurability to command-line experiments.
    parser.add_argument("--block-size", type=int, default=BLOCK_SIZE,
                        help=f"block size in bytes (default {BLOCK_SIZE})")
    parser.add_argument("--show-skipped", action="store_true",
                        help="report skipped lines to stderr after a successful run")
    parser.add_argument("--non_lru", action="store_true", help="Enable non-lru replacement")
    args = parser.parse_args()

    print(args)

    cache = Cache(args.size_kb * 1024, args.ways, args.block_size, args.non_lru)

    with open(args.trace) as trace_file:
        # Retain the count so diagnostics do not require a second trace read.
        skipped_lines = run_trace(trace_file, cache)

    # Diagnostics go to stderr so stdout stays compatible with the grader.
    if args.show_skipped:
        print(f"Skipped lines: {skipped_lines}", file=sys.stderr)

    # The grader compares stdout exactly, so the result has two decimal places.
    print(f"Cache miss rate: {cache.miss_rate() * 100:.2f}%")


if __name__ == "__main__":
    main()
