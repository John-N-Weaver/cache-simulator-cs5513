"""
run_references.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Dec 7, 2026

Compares selected supplied traces with the miss rates in the provided reference
examples. Each check launches the unchanged cache_sim.py command-line interface
(CLI), meaning the text-based interface used to supply arguments and read
program output. The tool compares the complete two-decimal stdout line, records
the process exit status and elapsed seconds, and appends the result to
change_log.md.

Usage:
    python3 run_references.py [REFERENCE ...] [--trace-dir PATH] [--log PATH]

With no reference names, five checks run sequentially. Each selected trace is
launched in a separate Python process with its specified capacity, 16-way
associativity, and 64-byte blocks. The comparison and reporting tool is separate
from run_sim.sh, so its multi-line output and timing records cannot change the
simulator's required one-line result. A mismatch or launch failure is recorded
without preventing later selected checks from running.
"""

import argparse
from collections import OrderedDict
from pathlib import Path
import platform
import sys
from time import perf_counter

from py34_compat import absolute_path, run_process, utc_stamp


ROOT = Path(__file__).resolve().parent

# An OrderedDict keeps the checks in this order on Python 3.4, where a plain
# dictionary has no fixed order.
# The filenames, capacities, and expected rates follow the provided examples
# and professor-confirmed corrections. The separate ls and gcc checks are not
# repeated here.
REFERENCES = OrderedDict((
    ("bw_mem", ("bw_mem.traces.txt", 4096, "1.56")),
    ("naive_dgemm", ("naive_dgemm.trace.txt", 256, "50.25")),
    ("naive_dgemm_full", ("naive_dgemm_full.trace.txt", 256, "49.37")),
    ("openblas_dgemm", ("openblas_dgemm.trace.txt", 256, "8.30")),
    ("openblas_dgemm_full", ("openblas_dgemm_full.trace.txt", 256, "7.50")),
))


def check_reference(name, trace_dir, log_path, stream=None):
    """
    Purpose:
        Execute and evaluate one reference trace, then append its measurement.

    Inputs:
        name      - Case-sensitive key in REFERENCES.
        trace_dir - Directory containing the supplied trace files.
        log_path  - Markdown file receiving the run record.
        stream    - Optional report stream, defaulting to sys.stdout.

    Outputs:
        Prints expected and observed values, elapsed seconds, and any stderr.
        Appends one trace-check record immediately after process completion.

    Returns:
        True only for exit status zero, empty stderr, and exact expected
        stdout; otherwise False. File logging errors remain visible.
    """
    output = sys.stdout if stream is None else stream
    filename, size_kb, expected = REFERENCES[name]
    command = [sys.executable, str(ROOT / "cache_sim.py"),
               str(absolute_path(trace_dir) / filename),
               "--size-kb", str(size_kb), "--ways", "16", "--block-size", "64"]
    start = perf_counter()
    try:
        result = run_process(command)
        stdout, stderr, code = result.stdout, result.stderr, result.returncode
    except OSError as error:
        stdout, stderr, code = "", "{}: {}".format(type(error).__name__, error), None
    elapsed = perf_counter() - start
    passed = code == 0 and stdout == "Cache miss rate: {}%\n".format(expected) and not stderr
    status = "PASS" if passed else "FAIL"
    observed = stdout.strip() or "no stdout"
    stamp = utc_stamp()

    # Section: Preserve each measurement before starting another trace
    # This count represents one reference comparison, not a unittest method.
    with Path(log_path).open("a", encoding="utf-8", newline="\n") as log:
        log.write(
            "\n"
            "\n"
            "### Automated reference check ({})\n"
            "- Trace: {}\n"
            "- Trace directory: {}\n"
            "- Environment: {}, Python {}\n"
            "- Configuration: {} KB, 16 ways, 64-byte blocks\n"
            "- Tests run: 1 reference trace check (not a unittest method)\n"
            "- Expected miss rate: {}%\n"
            "- Observed stdout: {}\n"
            "- Result: {}\n"
            "- Exit status: {}\n"
            "- Elapsed wall-clock seconds: {:.3f}\n"
            "- Timing scope: simulator process startup and execution, "
            "excluding log writing.\n"
            "- stderr: {}\n".format(
                stamp,
                filename,
                absolute_path(trace_dir),
                platform.system(),
                platform.python_version(),
                size_kb,
                expected,
                observed,
                status,
                code,
                elapsed,
                stderr.strip() or '(empty)')
        )
    print("Reference {}: {} | expected {}% | observed {} | {:.3f} seconds".format(
              status, filename, expected, observed, elapsed), file=output, flush=True)
    if stderr:
        print(stderr, file=output, flush=True)
    return passed


def main(argv=None):
    """
    Purpose:
        Select all five references by default or restrict the run by name.

    Returns:
        Zero when every selected comparison passes and one otherwise. Argument
        validation rejects unknown names before any simulation is launched.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("traces", nargs="*", metavar="TRACE",
                        help="reference names: " + ", ".join(REFERENCES))
    parser.add_argument("--trace-dir", type=Path, default=ROOT)
    parser.add_argument("--log", type=Path, default=ROOT / "change_log.md")
    args = parser.parse_args(argv)
    names = args.traces or list(REFERENCES)
    for name in names:
        if name not in REFERENCES:
            parser.error("unknown reference: {}".format(name))
    passed = 0
    for name in names:
        passed += check_reference(name, args.trace_dir, args.log)
    print("Reference summary: {}/{} PASS, {} FAIL".format(
              passed, len(names), len(names) - passed))
    return 0 if passed == len(names) else 1


if __name__ == "__main__":
    sys.exit(main())
