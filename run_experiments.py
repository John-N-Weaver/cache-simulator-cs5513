"""
run_experiments.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Dec 8, 2026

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

Each run appends its rows to the destination CSV, so earlier results are kept.
A new or empty file receives the header first. The run_timestamp column
records when the run started, in the local time of the computer running it
(YYYY-MM-DD HH:MM:SS), and every row from one run shares that value. If an
existing file has different columns, such as a CSV from an older version of
this script, the run stops before simulating anything and leaves the file
unchanged. Choose another --output path, or rename the old file, to continue.

The design varies one factor at a time around a 32 KB, 8-way, 64-byte
baseline, and repeats every sweep for every replacement policy that cache.py
supports (the POLICIES tuple, currently LRU, FIFO, and MRU):

* cache size: 1, 4, 16, 32, 64, 256, 1024, 8192, and 32768 KB;
* associativity: 1, 2, 4, 8, 16, and fully associative (all 512 baseline lines);
* block size: 16, 32, 64, 128, and 256 bytes.

That is 20 rows per policy, so 60 rows per trace with three policies. A policy
added to POLICIES later receives the same 20 rows with no change here. The
baseline appears once in each sweep of each policy; the sweep column tells
those rows apart. The cache-size sweep is also the number-of-blocks sweep:
block size and ways stay fixed, so only the block count changes. The
total_blocks and num_sets columns record both values directly.

Each trace is read once and every valid access is sent to all valid cache
objects in trace order. Exact integer counts and unrounded rates come directly
from those objects, not from parsing the simulator's formatted output.
Impossible custom cache geometries remain visible as skipped rows with
explanatory reasons.

Timing columns, and what each one means:

* hit_time_ns and miss_penalty_ns are assumptions, not measurements. A trace
  contains no timing. The defaults are 1 ns and 100 ns; change them with
  --hit-ns and --miss-penalty-ns. The values used are written in every row.
* amat_ns is the average memory access time under those assumptions:
  hit time + miss rate x miss penalty.
* estimated_memory_ms is accesses x amat_ns, in milliseconds. It estimates
  time spent on memory accesses only. It is not real program execution time.
* config_seconds is measured: the time this simulator spent in the cache
  access calls of that one configuration, excluding file reading and parsing.
  It describes the Python simulator, not the traced program or real hardware.
* run_seconds is measured: the whole batch for one trace, shared by its rows.
"""

import argparse
import csv
import sys
from collections import namedtuple
from datetime import datetime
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

# Assumed timing model. The assignment gives no values, so these defaults are
# assumptions that --hit-ns and --miss-penalty-ns can change.
DEFAULT_HIT_NS = 1.0
DEFAULT_MISS_PENALTY_NS = 100.0
TIMING_MODEL_NOTE = ("assumed hit time and miss penalty; estimates memory "
                     "access time only, not program execution time")
CONFIG_TIMING_SCOPE = ("cache access calls for this configuration only; "
                       "excludes file reading and parsing")
# Accesses are parsed in chunks so each cache can be timed on its own while
# the trace is still read only once and memory use stays bounded.
CHUNK_ACCESSES = 50000

TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"  # Excel reads this as a date and time.

CSV_FIELDS = (
    "run_timestamp", "trace_file", "sweep", "cache_size_kb",
    "cache_size_bytes", "ways",
    "associativity", "block_size_bytes", "total_blocks", "num_sets",
    "replacement_policy", "write_policy",
    "status", "accesses", "hits", "misses", "miss_rate_percent",
    "writebacks", "skipped_lines",
    "hit_time_ns", "miss_penalty_ns", "amat_ns", "estimated_memory_ms",
    "timing_model_note", "config_seconds", "config_timing_scope",
    "run_seconds", "timing_scope",
    "batch_configurations", "skip_reason",
)


class Configuration(namedtuple(
        "Configuration",
        "sweep size_kb ways block_size associativity policy")):
    """
    One fully resolved cache geometry and its sensitivity-sweep label.

    A namedtuple keeps each configuration unchangeable and usable as a
    dictionary key on Python 3.4, which has no dataclasses. The fields are
    sweep (text), size_kb, ways, block_size (whole numbers), associativity
    (label text), and policy (text, LRU unless stated).
    """

    __slots__ = ()

    def __new__(cls, sweep, size_kb, ways, block_size, associativity,
                policy="LRU"):
        return super().__new__(cls, sweep, size_kb, ways, block_size,
                               associativity, policy)


def sensitivity_configurations(policies=POLICIES):
    """
    Purpose:
        Construct the one-factor-at-a-time study for every replacement policy.

    Inputs:
        policies - Policy names to study; defaults to every policy cache.py
                   supports, so a newly added policy is included automatically.

    Returns:
        For each policy, in order: nine cache-size rows, six associativity
        rows, and five block-size rows (20 rows per policy). Parameters not
        under study remain at the declared baseline.
    """
    configurations = []
    for policy in policies:
        for size_kb in SIZE_KB_SWEEP:
            configurations.append(Configuration(
                "cache_size", size_kb, BASELINE_WAYS, BASELINE_BLOCK_SIZE,
                "{}-way".format(BASELINE_WAYS), policy))
        for ways in WAYS_SWEEP:
            resolved_ways, label = resolve_ways(ways)
            configurations.append(Configuration(
                "associativity", BASELINE_SIZE_KB, resolved_ways,
                BASELINE_BLOCK_SIZE, label, policy))
        for block_size in BLOCK_SIZE_SWEEP:
            configurations.append(Configuration(
                "block_size", BASELINE_SIZE_KB, BASELINE_WAYS, block_size,
                "{}-way".format(BASELINE_WAYS), policy))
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
    return ways, "{}-way".format(ways)


def timing_estimates(accesses, misses, hit_ns, miss_penalty_ns):
    """
    Purpose:
        Apply the assumed timing model to exact access and miss counts.

    Returns:
        (amat_ns, estimated_memory_ms). AMAT is hit time plus miss rate times
        miss penalty. The total is accesses times AMAT, written as
        accesses x hit time + misses x miss penalty so it uses whole counts.
        With no accesses there is no average, so both values are None.
    """
    if accesses == 0:
        return None, None
    amat_ns = hit_ns + misses / accesses * miss_penalty_ns
    total_ns = accesses * hit_ns + misses * miss_penalty_ns
    return amat_ns, total_ns / 1000000


def result_row(trace_path, configuration, cache, skipped_lines, elapsed,
               batch_size, skip_reason="", hit_ns=DEFAULT_HIT_NS,
               miss_penalty_ns=DEFAULT_MISS_PENALTY_NS, config_seconds=None):
    """
    Purpose:
        Convert one completed or invalid configuration into a reproducible CSV
        record containing settings, exact counters, status, the assumed timing
        model with its estimates, and both measured timing scopes.
    """
    valid = cache is not None
    amat_ns = memory_ms = None
    if valid:
        amat_ns, memory_ms = timing_estimates(
            cache.hits + cache.misses, cache.misses, hit_ns, miss_penalty_ns)
    return {
        "trace_file": trace_path.name,
        "sweep": configuration.sweep,
        "cache_size_kb": configuration.size_kb,
        "cache_size_bytes": configuration.size_kb * 1024,
        "ways": configuration.ways,
        "associativity": configuration.associativity,
        "block_size_bytes": configuration.block_size,
        # A valid cache holds whole blocks in complete sets, so both
        # divisions are exact.
        "total_blocks": cache.num_sets * cache.ways if valid else "",
        "num_sets": cache.num_sets if valid else "",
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
        "hit_time_ns": repr(hit_ns),
        "miss_penalty_ns": repr(miss_penalty_ns),
        "amat_ns": "" if amat_ns is None else repr(amat_ns),
        "estimated_memory_ms": "" if memory_ms is None else repr(memory_ms),
        "timing_model_note": TIMING_MODEL_NOTE,
        "config_seconds": ("" if config_seconds is None
                           else "{:.6f}".format(config_seconds)),
        "config_timing_scope": CONFIG_TIMING_SCOPE if valid else "",
        "run_seconds": "{:.6f}".format(elapsed),
        # One trace read serves many caches, so this interval belongs to the
        # whole batch rather than to an individual configuration.
        "timing_scope": "one trace across {} configurations".format(batch_size),
        "batch_configurations": batch_size,
        "skip_reason": skip_reason,
    }


def run_trace_batch(trace_path, configurations, hit_ns=DEFAULT_HIT_NS,
                    miss_penalty_ns=DEFAULT_MISS_PENALTY_NS):
    """
    Purpose:
        Read one trace once, simulate every valid configuration, and time the
        cache work of each configuration separately.

    Inputs:
        hit_ns, miss_penalty_ns - Assumed timing model for the AMAT columns.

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
    seconds = dict.fromkeys(caches, 0.0)

    def replay(chunk):
        # Every cache receives the same accesses in trace order, so results
        # match a single interleaved pass. Cache access stays outside the
        # parser exception boundary so a cache defect cannot be reclassified
        # as an invalid trace record.
        for configuration, cache in caches.items():
            access = cache.access
            chunk_started = perf_counter()
            for address, op in chunk:
                access(address, op)
            seconds[configuration] += perf_counter() - chunk_started

    skipped_lines = 0
    chunk = []
    with trace_path.open() as trace_file:
        for line in trace_file:
            try:
                op, address = parse_line(line)
            except (ValueError, IndexError):
                skipped_lines += 1
                continue
            chunk.append((address, op))
            if len(chunk) >= CHUNK_ACCESSES:
                replay(chunk)
                chunk = []
    replay(chunk)

    elapsed = perf_counter() - started
    return [result_row(trace_path, configuration, caches.get(configuration),
                       skipped_lines, elapsed, len(configurations),
                       invalid.get(configuration, ""), hit_ns,
                       miss_penalty_ns, seconds.get(configuration))
            for configuration in configurations]


def nonnegative_ns(text):
    """
    Purpose:
        Parse a --hit-ns or --miss-penalty-ns value as a finite number of
        nanoseconds that is zero or greater.
    """
    try:
        value = float(text)
    except ValueError:
        value = float("nan")
    if not 0 <= value < float("inf"):
        raise argparse.ArgumentTypeError(
            "{!r} must be a number of nanoseconds, zero or greater".format(
                text))
    return value


def check_output(output_path):
    """
    Purpose:
        Confirm that results can be appended to output_path.

    Returns:
        True when the file is missing or empty and needs a header, and False
        when it already has the current header.

    Raises:
        ValueError when the existing header differs from CSV_FIELDS, so rows
        with different columns are never mixed into one file.
    """
    path = Path(output_path)
    if not path.exists() or path.stat().st_size == 0:
        return True
    # utf-8-sig accepts the byte-order mark Excel adds when it saves a CSV.
    with path.open(newline="", encoding="utf-8-sig") as csv_file:
        header = next(csv.reader(csv_file), [])
    if header != list(CSV_FIELDS):
        raise ValueError(
            "{} has different columns than this version of "
            "run_experiments.py writes. Use --output to choose another file, "
            "or rename the existing file, then run again.".format(path))
    return False


def write_csv(rows, output_path, run_timestamp=None):
    """
    Purpose:
        Append experiment rows with a stable column order and a shared
        run timestamp. This operation does not modify the simulator's
        standard output.

    Inputs:
        rows          - Result dictionaries from run_trace_batch().
        output_path   - CSV destination; created if missing.
        run_timestamp - Text for the run_timestamp column. Defaults to the
                        current local time in TIMESTAMP_FORMAT.

    Outputs:
        Returns True when a new file (with header) was started and False
        when rows were appended to an existing file.
    """
    if run_timestamp is None:
        run_timestamp = datetime.now().strftime(TIMESTAMP_FORMAT)
    path = Path(output_path)
    needs_header = check_output(path)
    if not needs_header:
        # A file edited by hand may end without a newline; add one so the
        # first appended row starts on its own line.
        with path.open("rb") as existing:
            existing.seek(-1, 2)
            ends_with_newline = existing.read(1) in (b"\n", b"\r")
        if not ends_with_newline:
            with path.open("a", encoding="utf-8", newline="") as csv_file:
                csv_file.write("\r\n")
    with path.open("a", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        if needs_header:
            writer.writeheader()
        writer.writerows(dict(row, run_timestamp=run_timestamp)
                         for row in rows)
    return needs_header


def main(argv=None):
    """
    Purpose:
        Run all selected traces through the sensitivity design and save CSV.

    Outputs:
        Prints one completion line per trace and one CSV destination summary.
    """
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--trace", action="append", type=Path,
                        help="trace path; repeat for multiple traces")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT,
                        help="CSV destination; results are appended "
                             "(default: beside this script)")
    parser.add_argument("--hit-ns", type=nonnegative_ns,
                        default=DEFAULT_HIT_NS,
                        help="assumed time for a cache hit, in nanoseconds "
                             "(default: %(default)s)")
    parser.add_argument("--miss-penalty-ns", type=nonnegative_ns,
                        default=DEFAULT_MISS_PENALTY_NS,
                        help="assumed extra time for a cache miss, in "
                             "nanoseconds (default: %(default)s)")
    args = parser.parse_args(argv)
    traces = args.trace or list(DEFAULT_TRACES)
    configurations = sensitivity_configurations()
    # Record the start time once so every row from this run shares it.
    run_timestamp = datetime.now().strftime(TIMESTAMP_FORMAT)

    # Check the destination before simulating, so a column mismatch is
    # reported in seconds rather than after a long run.
    try:
        check_output(args.output)
    except ValueError as error:
        print("Error: {}".format(error), file=sys.stderr)
        return 1

    rows = []
    for trace_path in traces:
        batch = run_trace_batch(trace_path, configurations, args.hit_ns,
                                args.miss_penalty_ns)
        rows.extend(batch)
        print("Completed {}: {} configurations, {} seconds".format(
                  trace_path, len(batch), batch[0]['run_seconds']))
    new_file = write_csv(rows, args.output, run_timestamp)
    action = "Wrote" if new_file else "Appended"
    print("{} {} rows to {} (run {})".format(
              action, len(rows), args.output, run_timestamp))
    print("Timing model (assumed, not measured): hit {:g} ns, miss penalty "
          "{:g} ns".format(args.hit_ns, args.miss_penalty_ns))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
