"""Check remaining REQ-025 traces using the unchanged simulator CLI.

Python 3 standard library only. Runs sequentially, compares exact two-decimal
stdout, and appends each check's count, outcome and elapsed seconds. Timing
and reports stay separate from run_sim.sh and its graded stdout.
"""

import argparse
from datetime import datetime, timezone
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter


ROOT = Path(__file__).resolve().parent
# Values and case-sensitive names come from Phase 4 Table 1, not filenames
# guessed from cache sizes. Already-confirmed ls and gcc are not rerun.
REFERENCES = {
    "bw_mem": ("bw_mem.traces.txt", 4096, "1.56"),
    "naive_dgemm": ("naive_dgemm.trace.txt", 256, "50.24"),
    "naive_dgemm_full": ("naive_dgemm_full.trace.txt", 256, "49.37"),
    "openblas_dgemm": ("openblas_dgemm.trace.txt", 256, "8.30"),
    "openblas_dgemm_full": ("openblas_dgemm_full.trace.txt", 256, "7.50"),
}


def check_reference(name, trace_dir, log_path, stream=None):
    """Run one real CLI check, preserving fatal stderr rather than hiding it.

    Process startup and trace execution are timed with a monotonic clock.
    A bad rate, unexpected output or launch failure must not count as a pass.
    Log-write errors propagate visibly, since an unsaved run is not logged.
    """
    output = sys.stdout if stream is None else stream
    filename, size_kb, expected = REFERENCES[name]
    command = [sys.executable, str(ROOT / "cache_sim.py"),
               str(Path(trace_dir).resolve() / filename),
               "--size-kb", str(size_kb), "--ways", "16", "--block-size", "64"]
    start = perf_counter()
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        stdout, stderr, code = result.stdout, result.stderr, result.returncode
    except OSError as error:
        stdout, stderr, code = "", f"{type(error).__name__}: {error}", None
    elapsed = perf_counter() - start
    passed = code == 0 and stdout == f"Cache miss rate: {expected}%\n" and not stderr
    status = "PASS" if passed else "FAIL"
    observed = stdout.strip() or "no stdout"
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    # Write a record immediately after each process, so a later failed check
    # cannot erase earlier measurements. Count trace checks, not unit tests.
    with Path(log_path).open("a", encoding="utf-8", newline="\n") as log:
        log.write(
            f"\n\n### Automated REQ-025 reference check ({stamp})\n"
            f"- Trace: {filename}\n- Trace directory: {Path(trace_dir).resolve()}\n"
            f"- Environment: {platform.system()}, Python {platform.python_version()}\n"
            f"- Configuration: {size_kb} KB, 16 ways, 64-byte blocks\n"
            f"- Tests run: 1 reference trace check (not a unittest method)\n"
            f"- Expected miss rate: {expected}%\n- Observed stdout: {observed}\n"
            f"- Result: {status}\n- Exit status: {code}\n"
            f"- Elapsed wall-clock seconds: {elapsed:.3f}\n"
            "- Timing scope: simulator process startup and execution, excluding log writing.\n"
            f"- stderr: {stderr.strip() or '(empty)'}\n"
        )
    print(f"REQ-025 {status}: {filename} | expected {expected}% | "
          f"observed {observed} | {elapsed:.3f} seconds", file=output, flush=True)
    if stderr:
        print(stderr, file=output, flush=True)
    return passed


def main(argv=None):
    """Default to all five remaining traces; allow a single small selection."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("traces", nargs="*", metavar="TRACE",
                        help="reference names: " + ", ".join(REFERENCES))
    parser.add_argument("--trace-dir", type=Path, default=ROOT)
    parser.add_argument("--log", type=Path, default=ROOT / "change_log.md")
    args = parser.parse_args(argv)
    names = args.traces or list(REFERENCES)
    for name in names:
        if name not in REFERENCES:
            parser.error(f"unknown reference: {name}")
    passed = 0
    for name in names:
        passed += check_reference(name, args.trace_dir, args.log)
    print(f"REQ-025 summary: {passed}/{len(names)} PASS, {len(names) - passed} FAIL")
    return 0 if passed == len(names) else 1


if __name__ == "__main__":
    sys.exit(main())