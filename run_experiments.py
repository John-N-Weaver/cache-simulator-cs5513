"""
run_experiments.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Dec 1, 2026

Automates cache sensitivity analysis and writes exact measurements to a CSV
file. This experiment command is separate from cache_sim.py and run_sim.sh, so
its summaries and tabular output cannot add text to the simulator's required
one-line standard output. Only Python 3 standard-library modules are used.

Default command:
    python3 run_experiments.py

The default traces are ls.trace.txt and gcc.trace.txt beside this script, and
the default destination is experiment_results.csv beside this script. Other
inputs and destinations can be selected explicitly:
    python3 run_experiments.py --trace TRACE [--trace TRACE ...] [--output CSV]

The design varies one factor at a time around a 32 KB, 8-way, 64-byte, LRU
baseline:

* cache size: 1, 4, 16, 32, 64, 256, 1024, 8192, and 32768 KB;
* associativity: 1, 2, 4, 8, 16, and fully associative (all 512 baseline lines);
* block size: 16, 32, 64, 128, and 256 bytes;
* replacement policy: LRU and FIFO at each of the six associativity values.

The first three sweeps use LRU. The replacement-policy sweep pairs LRU and
FIFO at every associativity so the policy effect can be read across ways; its
direct-mapped pair should match because a one-line set leaves one possible
victim. The baseline appears once in each sweep, producing 32 rows per trace.
A sweep column distinguishes the four baseline measurements. Each trace is read once
and every valid access is sent to all valid cache objects in trace order.
Exact integer counts and unrounded rates come directly from those objects,
not from parsing the simulator's formatted output. Impossible custom cache
geometries remain visible as skipped rows with explanatory reasons.
"""

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

from cache import POLICIES, Cache
from trace_parser import parse_line

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_TRACES = (BASE_DIR / "ls.trace.txt", BASE_DIR / "gcc.trace.txt")
DEFAULT_OUTPUT = BASE_DIR / "experiment_results.csv"

BASELINE_SIZE_KB = 32
BASELINE_WAYS = 8
BASELINE_BLOCK_SIZE = 64
SIZE_KB_SWEEP = (1, 4, 16, 32, 64, 256, 1024, 8192, 32768)
WAYS_SWEEP = (1, 2, 4, 8, 16, "full")
BLOCK_SIZE_SWEEP = (16, 32, 64, 128, 256)

CSV_FIELDS = (
    "trace_file", "sweep", "cache_size_kb", "cache_size_bytes", "ways",
    "associativity", "block_size_bytes", "replacement_policy", "write_policy",
    "status", "accesses", "hits", "misses", "miss_rate_percent",
    "writebacks", "skipped_lines", "run_seconds", "timing_scope",
    "batch_configurations", "skip_reason",
)


@dataclass(frozen=True)
class Configuration:
    """One fully resolved cache geometry and its sensitivity-sweep label."""

    sweep: str
    size_kb: int
    ways: int
    block_size: int
    associativity: str
    policy: str = "LRU"


def sensitivity_configurations():
    """
    Purpose:
        Construct the 32 configurations used by the one-factor-at-a-time study.

    Returns:
        Nine cache-size rows, six associativity rows, five block-size rows,
        and twelve replacement-policy rows (LRU and FIFO at six
        associativities). Parameters not under study remain at the declared
        baseline.
    """
    configurations = []
    for size_kb in SIZE_KB_SWEEP:
        configurations.append(Configuration(
            "cache_size", size_kb, BASELINE_WAYS, BASELINE_BLOCK_SIZE,
            f"{BASELINE_WAYS}-way"))
    for ways in WAYS_SWEEP:
        resolved_ways, label = resolve_ways(ways)
        configurations.append(Configuration(
            "associativity", BASELINE_SIZE_KB, resolved_ways,
            BASELINE_BLOCK_SIZE, label))
    for block_size in BLOCK_SIZE_SWEEP:
        configurations.append(Configuration(
            "block_size", BASELINE_SIZE_KB, BASELINE_WAYS, block_size,
            f"{BASELINE_WAYS}-way"))
    for ways in WAYS_SWEEP:
        resolved_ways, label = resolve_ways(ways)
        for policy in POLICIES:
            configurations.append(Configuration(
                "replacement_policy", BASELINE_SIZE_KB, resolved_ways,
                BASELINE_BLOCK_SIZE, label, policy))
    return configurations


def resolve_ways(ways):
    """
    Purpose:
        Convert an associativity sweep value into a way count and a label.

    Returns:
        A (ways, label) tuple. A fully associative cache has one set
        containing every cache line, so "full" resolves to all 512 baseline
        lines and Cache validates it with the same geometry rules used for
        every other configuration.
    """
    if ways == "full":
        return BASELINE_SIZE_KB * 1024 // BASELINE_BLOCK_SIZE, "fully associative"
    return ways, f"{ways}-way"


def result_row(trace_path, configuration, cache, skipped_lines, elapsed,
               batch_size, skip_reason=""):
    """
    Purpose:
        Convert one completed or invalid configuration into a reproducible CSV
        record containing settings, exact counters, status, and timing scope.
    """
    valid = cache is not None
    return {
        "trace_file": trace_path.name,
        "sweep": configuration.sweep,
        "cache_size_kb": configuration.size_kb,
        "cache_size_bytes": configuration.size_kb * 1024,
        "ways": configuration.ways,
        "associativity": configuration.associativity,
        "block_size_bytes": configuration.block_size,
        "replacement_policy": configuration.policy,
        "write_policy": "write-back, write-allocate",
        "status": "ok" if valid else "skipped_invalid",
        "accesses": cache.hits + cache.misses if valid else "",
        "hits": cache.hits if valid else "",
        "misses": cache.misses if valid else "",
        # repr preserves the available double-precision value. Exact integer
        # counts remain authoritative instead of a two-decimal rendering.
        "miss_rate_percent": repr(cache.miss_rate() * 100) if valid else "",
        "writebacks": cache.writebacks if valid else "",
        "skipped_lines": skipped_lines,
        "run_seconds": f"{elapsed:.6f}",
        # One trace read serves many caches, so the measured interval belongs
        # to the whole batch rather than to an individual configuration.
        "timing_scope": f"one trace across {batch_size} configurations",
        "batch_configurations": batch_size,
        "skip_reason": skip_reason,
    }


def run_trace_batch(trace_path, configurations):
    """
    Purpose:
        Read one trace once and simulate every valid configuration in lockstep.

    Returns:
        One result dictionary per requested configuration. Constructor
        ValueError marks impossible geometry as skipped; parsing, file, and
        cache-access failures outside that boundary remain visible.
    """
    trace_path = Path(trace_path)
    configurations = list(configurations)
    started = perf_counter()
    caches = {}
    invalid = {}
    for configuration in configurations:
        try:
            caches[configuration] = Cache(
                configuration.size_kb * 1024,
                configuration.ways,
                configuration.block_size,
                policy=configuration.policy)
        except ValueError as error:
            invalid[configuration] = str(error)

    skipped_lines = 0
    with trace_path.open() as trace_file:
        for line in trace_file:
            try:
                op, address = parse_line(line)
            except (ValueError, IndexError):
                skipped_lines += 1
                continue
            # Cache access is outside the parser exception boundary so a cache
            # defect cannot be reclassified as an invalid trace record.
            for cache in caches.values():
                cache.access(address, op)

    elapsed = perf_counter() - started
    return [result_row(trace_path, configuration, caches.get(configuration),
                       skipped_lines, elapsed, len(configurations),
                       invalid.get(configuration, ""))
            for configuration in configurations]


def write_csv(rows, output_path):
    """
    Purpose:
        Write the complete experiment table with a stable column order.
        This operation does not modify the simulator's standard output.
    """
    with Path(output_path).open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    """
    Purpose:
        Run all selected traces through the sensitivity design and save CSV.

    Outputs:
        Prints one completion line per trace and one CSV destination summary.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", action="append", type=Path,
                        help="trace path; repeat for multiple traces")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT,
                        help="CSV destination (default: beside this script)")
    args = parser.parse_args(argv)
    traces = args.trace or list(DEFAULT_TRACES)
    configurations = sensitivity_configurations()

    rows = []
    for trace_path in traces:
        batch = run_trace_batch(trace_path, configurations)
        rows.extend(batch)
        print(f"Completed {trace_path}: {len(batch)} configurations, "
              f"{batch[0]['run_seconds']} seconds")
    write_csv(rows, args.output)
    print(f"Wrote {len(rows)} rows to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
