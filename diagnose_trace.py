"""
diagnose_trace.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Dec 7, 2026

Reports the exact measurements behind a cache miss rate for one trace. This
diagnostic uses the unchanged trace parser, run_trace() processing loop, and
Cache implementation, ensuring that its counts come from the same simulation
logic as cache_sim.py. It does not modify the simulator or its one-line output.

The report supports investigation of small differences between an observed
rate and a provided reference example. It displays valid accesses, hits,
misses, skipped records, dirty-eviction write-backs, the unrounded percentage,
and the simulator's two-decimal rendering. It also calculates the alternative
rate obtained by counting skipped lines as accesses and shows how one fewer or
one additional miss would affect the displayed result. These values distinguish
rounding effects from denominator or trace-interpretation differences.

Usage:
    python3 diagnose_trace.py TRACE_FILE [--size-kb N] [--ways N]
                           [--block-size N] [--expected XX.XX]

The multi-line report belongs to this diagnostic command. cache_sim.py remains
the program that produces the simulator's required single-line stdout.
"""

import argparse
import sys

from cache import BLOCK_SIZE, Cache
from cache_sim import run_trace

DEFAULT_SIZE_KB = 1024  # Match cache_sim.py when no geometry is supplied.
DEFAULT_WAYS = 16


def summarize(trace_path, size_kb, ways, block_size):
    """
    Purpose:
        Simulate one trace and collect exact counts and alternative rates.

    Inputs:
        trace_path - Path to the memory trace.
        size_kb    - Cache capacity in KB.
        ways       - Number of lines per set.
        block_size - Bytes per cache block.

    Returns:
        A dictionary containing hits, misses, valid accesses, skipped lines,
        write-backs, the unrounded miss percentage, and the percentage obtained
        by adding skipped records to the denominator.

    Rationale:
        Reusing run_trace() applies the same parser exception boundary and
        skip-counting rule as the simulator. No rounded output is parsed to
        reconstruct these measurements.
    """
    cache = Cache(size_kb * 1024, ways, block_size)
    # str() lets a Path be opened on Python 3.4, whose open() needs text.
    with open(str(trace_path)) as trace_file:
        skipped = run_trace(trace_file, cache)

    valid = cache.hits + cache.misses
    denominator_with_skipped = valid + skipped
    return {
        "hits": cache.hits,
        "misses": cache.misses,
        "valid": valid,
        "skipped": skipped,
        "writebacks": cache.writebacks,
        "rate": cache.miss_rate() * 100,
        "rate_with_skipped": (cache.misses / denominator_with_skipped * 100
                              if denominator_with_skipped else 0.0),
    }


def render(misses, valid):
    """
    Purpose:
        Render a miss count as a two-decimal percentage using the same numeric
        convention as cache_sim.py, including the zero-access convention.
    """
    return "{:.2f}".format((misses / valid * 100) if valid else 0.0)


def build_report(summary, size_kb, ways, block_size, expected=None):
    """
    Purpose:
        Convert exact measurements into a readable diagnostic report.

    Inputs:
        summary    - Dictionary returned by summarize().
        size_kb    - Cache capacity used for the simulation.
        ways       - Associativity used for the simulation.
        block_size - Block size used for the simulation.
        expected   - Optional two-decimal reference percentage as text.

    Returns:
        A multi-line string. Neighboring miss counts reveal sensitivity to a
        single access, while the optional rounding boundary identifies the
        midpoint between the expected value and the next displayed hundredth.
    """
    valid = summary["valid"]
    misses = summary["misses"]
    lines = [
        "Valid accesses: {} (hits {}, misses {})".format(
            valid, summary['hits'], misses),
        "Skipped lines: {}".format(summary['skipped']),
        "Write-backs: {}".format(summary['writebacks']),
        "Unrounded miss rate: {:.8f}%".format(summary['rate']),
        "Simulator rendering: Cache miss rate: {:.2f}%".format(summary['rate']),
        ("Skipped lines counted as accesses: {:.8f}% (renders {}%)".format(
             summary['rate_with_skipped'],
             render(misses, valid + summary['skipped']))),
        "One fewer miss: {}%   One more miss: {}%".format(
            render(misses - 1, valid), render(misses + 1, valid)),
    ]
    if expected is not None:
        midpoint = float(expected) + 0.005
        lines.append("Expected: {}%".format(expected))
        lines.append(
            "Rounding boundary {:.3f}%: {:.3f} misses of {} accesses".format(
                midpoint, midpoint / 100 * valid, valid))
        lines.append("Result: MATCH" if render(misses, valid) == expected
                     else "Result: DIFFERS")
    return "\n".join(lines)


def main(argv=None):
    """
    Purpose:
        Provide the command-line interface for one diagnostic report.

    Returns:
        Zero after printing the report. File, decoding, and unexpected errors
        propagate rather than being converted into a successful simulation.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", help="path to a plain-text memory trace file")
    parser.add_argument("--size-kb", type=int, default=DEFAULT_SIZE_KB)
    parser.add_argument("--ways", type=int, default=DEFAULT_WAYS)
    parser.add_argument("--block-size", type=int, default=BLOCK_SIZE)
    parser.add_argument("--expected", metavar="XX.XX",
                        help="provided reference rate to compare, for example 50.25")
    args = parser.parse_args(argv)

    summary = summarize(args.trace, args.size_kb, args.ways, args.block_size)
    print("Trace: {}".format(args.trace))
    print("Configuration: {} KB, {} ways, {}-byte blocks".format(
              args.size_kb, args.ways, args.block_size))
    print(build_report(summary, args.size_kb, args.ways, args.block_size,
                       args.expected))
    return 0


if __name__ == "__main__":
    sys.exit(main())
