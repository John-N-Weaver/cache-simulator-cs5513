"""diagnose_trace.py - report the exact counts behind a cache miss rate.

Python 3 standard library only. This is a diagnostic companion to the
simulator, not a grading path. It imports the unchanged trace parser, the
run_trace() loop and Cache, so every number here comes from the same code
the grader runs, while run_sim.sh and cache_sim.py stay byte-for-byte
identical.

Why this exists: Table 1 asks for two-decimal rates, and a 0.01-percentage
difference is usually one access out of tens of thousands, or a denominator
choice (do skipped lines count?). Printing raw counts, the unrounded rate and
the rounding boundary shows which case it is instead of guessing.

Usage:
    python3 diagnose_trace.py TRACE_FILE [--size-kb N] [--ways N]
                           [--block-size N] [--expected XX.XX]

Output is a multi-line report on this tool's own stdout. The simulator's
required single-line stdout is produced only by cache_sim.py.
"""

import argparse
import sys

from cache import BLOCK_SIZE, Cache
from cache_sim import run_trace

DEFAULT_SIZE_KB = 1024  # same defaults as cache_sim.py, so a bare run matches
DEFAULT_WAYS = 16


def summarize(trace_path, size_kb, ways, block_size):
    """Run the real parser and cache over one trace and return exact counts.

    run_trace() is the same loop the simulator uses, so skipped lines are
    counted by the same rule. miss_rate() is the same unrounded fraction the
    simulator prints, which keeps this report honest about what the printed
    value is rounded from.
    """
    cache = Cache(size_kb * 1024, ways, block_size)
    with open(trace_path) as trace_file:
        skipped = run_trace(trace_file, cache)

    valid = cache.hits + cache.misses
    denominator_with_skipped = valid + skipped
    return {
        "hits": cache.hits,
        "misses": cache.misses,
        "valid": valid,
        "skipped": skipped,
        "writebacks": cache.writebacks,
        # Unrounded, exactly as cache_sim.py receives it before formatting.
        "rate": cache.miss_rate() * 100,
        # Alternative denominator: what the rate would be if every skipped
        # line also counted as an access.
        "rate_with_skipped": (cache.misses / denominator_with_skipped * 100
                              if denominator_with_skipped else 0.0),
    }


def render(misses, valid):
    """Format one miss count the way cache_sim.py formats the real result."""
    return f"{(misses / valid * 100) if valid else 0.0:.2f}"


def build_report(summary, size_kb, ways, block_size, expected=None):
    """Turn counts into the lines shown to the reader.

    The neighbour rows answer the question a mismatch really poses: how many
    accesses is the result from its neighbour, and what would the report say
    if the denominator were different.
    """
    valid = summary["valid"]
    misses = summary["misses"]
    lines = [
        f"Valid accesses: {valid} (hits {summary['hits']}, misses {misses})",
        f"Skipped lines: {summary['skipped']}",
        f"Write-backs: {summary['writebacks']}",
        f"Unrounded miss rate: {summary['rate']:.8f}%",
        f"Simulator rendering: Cache miss rate: {summary['rate']:.2f}%",
        (f"Skipped lines counted as accesses: {summary['rate_with_skipped']:.8f}% "
         f"(renders {render(misses, valid + summary['skipped'])}%)"),
        f"One fewer miss: {render(misses - 1, valid)}%   "
        f"One more miss: {render(misses + 1, valid)}%",
    ]
    if expected is not None:
        midpoint = float(expected) + 0.005
        lines.append(f"Expected: {expected}%")
        lines.append(
            f"Rounding boundary {midpoint:.3f}%: {midpoint / 100 * valid:.3f} "
            f"misses of {valid} accesses")
        lines.append("Result: MATCH" if render(misses, valid) == expected
                     else "Result: DIFFERS")
    return "\n".join(lines)


def main(argv=None):
    """Read one trace and print its counts; the report never replaces grade output."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", help="path to a plain-text memory trace file")
    parser.add_argument("--size-kb", type=int, default=DEFAULT_SIZE_KB)
    parser.add_argument("--ways", type=int, default=DEFAULT_WAYS)
    parser.add_argument("--block-size", type=int, default=BLOCK_SIZE)
    parser.add_argument("--expected", metavar="XX.XX",
                        help="Table 1 rate to compare against, e.g. 50.24")
    args = parser.parse_args(argv)

    summary = summarize(args.trace, args.size_kb, args.ways, args.block_size)
    print(f"Trace: {args.trace}")
    print(f"Configuration: {args.size_kb} KB, {args.ways} ways, "
          f"{args.block_size}-byte blocks")
    print(build_report(summary, args.size_kb, args.ways, args.block_size,
                       args.expected))
    return 0


if __name__ == "__main__":
    sys.exit(main())
