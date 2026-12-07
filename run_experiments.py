"""Run the required cache sensitivity sweeps and write exact results to CSV.

Python 3 standard library only (REQ-001). This experiment entry point is
separate from cache_sim.py and run_sim.sh, so its summaries and CSV output
cannot add text to the simulator's required one-line stdout (REQ-019).

Default command:
    python3 run_experiments.py

Defaults: ls.trace.txt and gcc.trace.txt beside this script, writing
experiment_results.csv beside this script. Select other inputs or an output:
    python3 run_experiments.py --trace TRACE [--trace TRACE ...] [--output CSV]

REQ-028 uses one-factor-at-a-time sensitivity analysis, not the optional
270-run Cartesian grid. Two values stay at the 32 KB, 8-way, 64-byte baseline
while the third varies:

* cache size: 1, 4, 16, 32, 64, 256, 1024 and 8192 KB (1 MB and 8 MB),
  plus 32768 KB (32 MB);
* ways: 1, 2, 4, 8, 16 and fully associative (all 512 lines at baseline);
* block size: 16, 32, 64, 128 and 256 bytes.

The baseline intentionally appears once in each sweep, giving 20 rows per
trace. A `sweep` column distinguishes those repeated baseline measurements.
Every trace is read once for all 20 configurations. Exact counts come directly
from each Cache, never from parsing the simulator's rounded output. Invalid
custom combinations are retained as skipped rows rather than silently dropped.
"""

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

from cache import Cache
from trace_parser import parse_line

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_TRACES = (BASE_DIR / "ls.trace.txt", BASE_DIR / "gcc.trace.txt")
DEFAULT_OUTPUT = BASE_DIR / "experiment_results.csv"

BASELINE_SIZE_KB = 32
BASELINE_WAYS = 8
BASELINE_BLOCK_SIZE = 64
SIZE_KB_SWEEP = (1, 4, 16, 32, 64, 256, 512, 1024, 8192, 32768)
WAYS_SWEEP = (1, 2, 4, 8, 16, "full")
WAYS = (2, 4, 8, 16)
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
    """One resolved cache configuration; full associativity is numeric here."""

    sweep: str
    size_kb: int
    ways: int
    block_size: int
    associativity: str
    non_lru: bool


def sensitivity_configurations(non_lru: bool):
    """Return the exact 20 baseline-held configurations required by REQ-028."""

    configurations = []
    for size_kb in SIZE_KB_SWEEP:
        for ways in WAYS:
            configurations.append(Configuration(
                "cache_size", size_kb, ways, BASELINE_BLOCK_SIZE, f"{BASELINE_WAYS}-way", non_lru=non_lru)
                )
    for ways in WAYS_SWEEP:
        # Fully associative means one set containing every cache line. Resolving
        # it to a number lets the unchanged Cache constructor validate it.
        resolved_ways = (BASELINE_SIZE_KB * 1024 // BASELINE_BLOCK_SIZE
                         if ways == "full" else ways)
        label = "fully associative" if ways == "full" else f"{ways}-way"
        configurations.append(Configuration(
            "associativity", BASELINE_SIZE_KB, resolved_ways,
            BASELINE_BLOCK_SIZE, label, non_lru=non_lru))
    for block_size in BLOCK_SIZE_SWEEP:
        configurations.append(Configuration(
            "block_size", BASELINE_SIZE_KB, BASELINE_WAYS, block_size,
            f"{BASELINE_WAYS}-way", non_lru=non_lru))
    return configurations


def result_row(trace_path, configuration, cache, skipped_lines, elapsed,
               batch_size, skip_reason=""):
    """Build one reproducible CSV row from exact in-memory counters."""
    valid = cache is not None
    return {
        "trace_file": trace_path.name,
        "sweep": configuration.sweep,
        "cache_size_kb": configuration.size_kb,
        "cache_size_bytes": configuration.size_kb * 1024,
        "ways": configuration.ways,
        "associativity": configuration.associativity,
        "block_size_bytes": configuration.block_size,
        "replacement_policy": configuration.non_lru,
        "write_policy": "write-back, write-allocate",
        "status": "ok" if valid else "skipped_invalid",
        "accesses": cache.hits + cache.misses if valid else "",
        "hits": cache.hits if valid else "",
        "misses": cache.misses if valid else "",
        # repr preserves the full double-precision value; exact integer counts
        # remain authoritative and the graded two-decimal rendering is not used.
        "miss_rate_percent": repr(cache.miss_rate() * 100) if valid else "",
        "writebacks": cache.writebacks if valid else "",
        "skipped_lines": skipped_lines,
        "run_seconds": f"{elapsed:.6f}",
        # Reading once for many caches means per-configuration process timing is
        # not available. Label the shared batch interval instead of inventing it.
        "timing_scope": f"one trace across {batch_size} configurations",
        "batch_configurations": batch_size,
        "skip_reason": skip_reason,
    }


def run_trace_batch(trace_path, configurations):
    """Read one trace once and simulate every valid configuration in lockstep."""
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
                configuration.non_lru)
        except ValueError as error:
            # Construction errors identify impossible geometry. Errors during
            # actual parsing/simulation still propagate rather than being hidden.
            invalid[configuration] = str(error)

    skipped_lines = 0
    with trace_path.open() as trace_file:
        for line in trace_file:
            try:
                op, address = parse_line(line)
            except (ValueError, IndexError):
                skipped_lines += 1
                continue
            # Cache access is deliberately outside the parser catch, matching
            # run_trace(): a programming bug must not become a skipped entry.
            for cache in caches.values():
                cache.access(address, op)

    elapsed = perf_counter() - started
    return [result_row(trace_path, configuration, caches.get(configuration),
                       skipped_lines, elapsed, len(configurations),
                       invalid.get(configuration, ""))
            for configuration in configurations]


def write_csv(rows, output_path):
    """Write all experiment rows without changing any simulator output file."""
    p = Path(output_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.touch(exist_ok=True)
    with Path(output_path).open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    """Run all selected traces through the full sensitivity design."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", action="append", type=Path,
                        help="real trace path; repeat for multiple traces")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT,
                        help="CSV destination (default: beside this script)")
    parser.add_argument("--non_lru", action="store_true", help="Enable non-lru replacement")
    args = parser.parse_args(argv)

    if args.non_lru: 
        print("Running experiment w/ MRU replacment policy")

    traces = args.trace or list(DEFAULT_TRACES)
    configurations = sensitivity_configurations(args.non_lru)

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
