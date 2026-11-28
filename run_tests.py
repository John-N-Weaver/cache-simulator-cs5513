"""Run selected unittest groups and append one measured record per invocation.

Uses Python 3's standard library only (REQ-001). Kept separate from the
grading entry point so timing never changes its output (REQ-019/REQ-020).
The default groups contain 80 simulator/experiment tests, not the runner's
own tests. Use: python3 run_tests.py [test_module ...] [--log PATH]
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
    """Append, never replace, measurements and outcomes from this actual run.

    testsRun counts unittest test methods, not assertions or subtests.
    Skips remain visible because a skipped wrapper check is not confirmation.
    A monotonic elapsed measurement is independent of clock adjustments.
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
    # A log-write error must remain visible, rather than claim it was saved.
    with Path(log_path).open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(record)


def run_tests(groups, log_path=DEFAULT_LOG, stream=None):
    """Run once, log even failing results, and preserve failure exit status."""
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
    """Allow one small group or the default simulator/experiment groups."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("groups", nargs="*", help="unittest module or test names")
    parser.add_argument("--log", type=Path, default=DEFAULT_LOG,
                        help="log file (default: change_log.md beside this runner)")
    args = parser.parse_args(argv)
    return run_tests(args.groups or DEFAULT_GROUPS, args.log)


if __name__ == "__main__":
    raise SystemExit(main())