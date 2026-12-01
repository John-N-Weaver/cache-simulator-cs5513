"""
run_tests.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Dec 1, 2026

Runs selected Python unittest groups, measures the actual loading and execution
interval, and appends one outcome record per invocation to change_log.md. The
runner uses only the Python 3 standard library and remains separate from
cache_sim.py and run_sim.sh, so test timing and log messages cannot alter the
simulator's one-line standard output.

Usage:
    python3 run_tests.py [test_module ...] [--log PATH]

The default groups contain 110 simulator, wrapper, diagnostic, parser, cache,
and experiment tests. test_runner and test_references can be selected
explicitly as additional groups. Counts refer to unittest methods rather than
individual assertions or subtests. Failures, errors, skips, repeated runs, and
empty suites remain visible in both the exit status and appended history.
"""

import argparse
from datetime import datetime, timezone
from pathlib import Path
import platform
import sys
from time import perf_counter
import unittest


DEFAULT_GROUPS = ("test_parser", "test_cache", "test_sim", "test_wrapper",
                  "test_diagnose", "test_experiments")
DEFAULT_LOG = Path(__file__).resolve().with_name("change_log.md")


def append_run(log_path, groups, result, elapsed):
    """
    Purpose:
        Append a complete measurement record without replacing earlier runs.

    Inputs:
        log_path - Destination Markdown history file.
        groups   - Selected unittest module or test names.
        result   - Completed unittest.TestResult containing actual outcomes.
        elapsed  - Measured monotonic interval in seconds.

    Outputs:
        Appends UTC time, environment, test count, elapsed seconds, and result
        details to log_path. A log-write exception propagates to the caller.
    """
    status = "PASS" if result.wasSuccessful() else "FAIL"
    if result.testsRun == 0:
        status = "NO TESTS"
    elif result.skipped and result.wasSuccessful():
        status = "PASS WITH SKIPS"
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    record = (
        f"\n\n### Automated test run ({stamp})\n"
        f"- Test groups: {', '.join(groups)}\n"
        f"- Environment: {platform.system()}, Python {platform.python_version()}\n"
        f"- Tests run: {result.testsRun}\n"
        f"- Elapsed wall-clock seconds: {elapsed:.3f}\n"
        f"- Result: {status}\n"
        f"- Failures: {len(result.failures)}; errors: {len(result.errors)}; "
        f"skipped: {len(result.skipped)}; expected failures: "
        f"{len(result.expectedFailures)}; unexpected successes: "
        f"{len(result.unexpectedSuccesses)}\n"
        "- Timing scope: test loading and execution, excluding log writing.\n"
    )
    # A failed write must remain visible so an unsaved result is not presented
    # as preserved history.
    with Path(log_path).open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(record)


def run_tests(groups, log_path=DEFAULT_LOG, stream=None):
    """
    Purpose:
        Execute one selected suite, record its result, and return a status code.

    Returns:
        Zero only when at least one test ran and unittest reported success;
        otherwise one. Timing and logging are performed for failures as well
        as passes, preserving evidence of every invocation.
    """
    output = sys.stderr if stream is None else stream
    start = perf_counter()
    suite = unittest.defaultTestLoader.loadTestsFromNames(groups)
    result = unittest.TextTestRunner(stream=output, verbosity=2).run(suite)
    elapsed = perf_counter() - start
    append_run(log_path, groups, result, elapsed)
    print(f"Recorded {result.testsRun} tests, {elapsed:.3f} seconds in {log_path}",
          file=output)
    return 0 if result.wasSuccessful() and result.testsRun > 0 else 1


def main(argv=None):
    """
    Purpose:
        Provide the command-line interface for selecting tests and a log file.

    Inputs:
        argv - Optional argument list for programmatic testing; None reads
               the process command line.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("groups", nargs="*", help="unittest module or test names")
    parser.add_argument("--log", type=Path, default=DEFAULT_LOG,
                        help="log file (default: change_log.md beside this runner)")
    args = parser.parse_args(argv)
    return run_tests(args.groups or DEFAULT_GROUPS, args.log)


if __name__ == "__main__":
    raise SystemExit(main())
