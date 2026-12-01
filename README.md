# README.md

Course:      CS 5513 - Computer Architecture - Team 1

Project:      Cache Simulator

Authors:      John N. Weaver and Diego Enriquez

GitHub:       <https://github.com/John-N-Weaver/cache-simulator-cs5513>

Created:      Nov 27, 2026

Last updated: Dec 1, 2026

This document explains the simulator's purpose, Python environment, file
organization, command-line interfaces, cache model, validation tools, reference
comparisons, and sensitivity-analysis data format. It also records the known
reference-data exception and identifies work that remains before final
submission.

## Project Overview

The Cache Simulator reads a memory trace and models a set-associative data
cache with configurable capacity, associativity, block size, and replacement
policy. It uses exact Least Recently Used (LRU) replacement by default, offers
First-In, First-Out (FIFO) replacement for experiments, and applies write-back
updates with dirty bits and write allocation on write misses. Each valid trace record produces one cache
access. Malformed records are skipped without entering the hit/miss
denominator.

An ordinary invocation uses a 1 MiB (1,048,576-byte), 16-way cache with
64-byte blocks. On success, standard output contains exactly one line followed
by a newline:

```text
Cache miss rate: XX.XX%
```

The implementation uses only the Python 3 standard library. Its primary files
have the following relationship:

```text
run_sim.sh TRACE -> cache_sim.py -> run_trace()               (one line at a time)
                                 |-> trace_parser.parse_line() (validates one entry)
                                 |-> cache.Cache.access()      (hit/miss, LRU, dirty bits)
                                 `-> prints the miss rate
```

The program has two interfaces:

1. **Single-trace user command:** `run_sim.sh` accepts exactly one trace path
   and uses the default configuration. No optional settings or extra reports
   are accepted.
2. **Configurable experiment command:** `cache_sim.py` additionally accepts
   cache-size, associativity, block-size, and skipped-line-report options.
   These options support measurements without changing ordinary defaults.

## Python Environment Setup

A virtual environment is recommended to isolate this project from other Python
work. The simulator has **no third-party dependencies**, so the environment
does not need downloaded packages. Create a separate environment on each
computer because operating systems, executable locations, and installation
paths differ.

### Step 1. Verify the Python Version

Python 3.14.10 was used for recent development. A compatible Python 3
installation is sufficient for the standard-library features used here.

**Linux or Git Bash**

```bash
python3 --version
```

**Windows PowerShell**

```powershell
python --version
```

In VS Code, select **Terminal -> New Terminal**, then run the appropriate
command. If Python is unavailable, install Python 3 from
[python.org](https://www.python.org/downloads/), reopen the terminal, and
repeat the check. Older Python installations do not need to be uninstalled.

### Step 2. Create a Virtual Environment

Run the appropriate command from the project root. The `-m venv` option invokes
Python's built-in environment module, and `.venv` names the local environment
folder.

**Linux or Git Bash**

```bash
python3 -m venv .venv
```

**Windows PowerShell**

```powershell
python -m venv .venv
```

### Step 3. Activate the Virtual Environment

**Linux or Git Bash**

```bash
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
```

The prompt should begin with `(.venv)`. Confirm the selected interpreter:

```shell
python -c "import sys; print(sys.executable)"
```

The reported path should point inside the project's `.venv` folder. In VS Code,
**Python: Select Interpreter** chooses the environment for the editor;
activating a terminal controls the interpreter used by terminal commands.

### Step 4. Confirm Project Dependencies

The simulator and all supporting tools import only Python 3 standard-library
modules. There is no third-party package dependency and no `requirements.txt`
file is needed or included. Do not run `pip install -r requirements.txt` for
this project.

No dependency-installation command is required. Activating the virtual
environment is sufficient to select an isolated Python interpreter.

### Step 5. Run the Cache Simulator

**Linux or Git Bash**

```bash
./run_sim.sh memory_trace_name.txt
```

This uses the default 1 MiB, 16-way, 64-byte-block configuration and prints
only the miss-rate line. The shell script must retain LF line endings and
executable permission on Linux. If copying removed that permission, restore it
with:

```bash
chmod +x run_sim.sh
```

**Windows PowerShell**

PowerShell does not directly execute Bash scripts. Invoke the same Python
entry point instead:

```powershell
python3 cache_sim.py ls.trace.txt
```

### Step 6. Deactivate the Virtual Environment

When switching projects in the same terminal, run:

```shell
deactivate
```

This changes only the active interpreter. It does not delete the environment,
project files, or measurement results. Closing the terminal makes explicit
deactivation unnecessary.

### Step 7. Resume Work Later

The `.venv` folder remains available after closing VS Code or restarting the
computer. Activate it again using Step 3. Recreate it only if it was deleted,
became unusable, or must be rebuilt. Checking `sys.executable` is more reliable
than checking only the Python version because global and virtual environments
can report the same version.

## File Map

| File | Purpose |
| --- | --- |
| `run_sim.sh` | Single-argument Bash wrapper. Locates `cache_sim.py` beside itself, preserves the trace path as one argument, and launches the default configuration. |
| `cache_sim.py` | Command-line coordinator and streaming `run_trace()` loop. Supports the ordinary one-line result and optional experiment settings. |
| `trace_parser.py` | Converts one trace record into `(operation, address)` and raises `ValueError` for malformed input. The unused PC field is not interpreted. |
| `cache.py` | Implements geometry validation, address splitting, exact LRU and FIFO replacement, write-back dirty state, and unrounded miss-rate arithmetic. |
| `run_tests.py` | Timed unittest launcher. Appends test count, environment, elapsed seconds, and outcome to `change_log.md`. |
| `test_parser.py` | Six parser tests covering valid input, malformed records, whitespace, and the unvalidated PC field. |
| `test_cache.py` | Forty-five cache tests covering address arithmetic, geometry, associativity, LRU, FIFO, dirty state, and write-back behavior. |
| `test_sim.py` | Twenty-eight trace-loop and command-line tests covering processing order, errors, rates, defaults, the policy option, paths, and exact output. |
| `test_wrapper.py` | Five Bash integration tests covering arguments, paths, direct execution, working directories, and default cache behavior. |
| `run_references.py` | Sequential comparison of five supplied traces with provided reference rates, including exact output and per-trace timing. |
| `test_references.py` | Eight tests of reference settings, comparisons, failures, timing, selection, paths, and logging. |
| `diagnose_trace.py` | Multi-line diagnostic showing exact counts, unrounded rates, denominator alternatives, and rounding boundaries. |
| `test_diagnose.py` | Six tests comparing the diagnostic with independently calculated results and unchanged simulator stdout. |
| `run_experiments.py` | One-factor-at-a-time sensitivity runner with exact-count CSV output and shared batch timing. |
| `test_experiments.py` | Fifteen tests of sweep values, fixed factors, the policy sweep, invalid geometry, exact counts, CSV output, and simulator-output isolation. |
| `test_runner.py` | Seven tests of timing, counts, append-only history, skips, failures, empty suites, and log errors. |
| `.gitattributes` | Requires LF line endings for shell scripts. It does not set executable permission. |
| `.gitignore` | Excludes generated Python files, local environments, editor state, and other non-source artifacts. |

## Running the Simulator

### Ordinary User Command

From the project folder in Linux or Git Bash:

```bash
./run_sim.sh TRACE_FILE
```

The wrapper accepts exactly one argument. A missing or extra argument produces
exit status 2, empty stdout, and this stderr message:

```text
Usage: run_sim.sh TRACE_FILE
```

The wrapper quotes the trace path so spaces remain within one argument. It
finds the Python program relative to the script rather than the caller's
working directory. `exec` transfers execution to Python so output and exit
status reach the user directly.

### Configurable Experiment Command

```bash
python3 cache_sim.py TRACE_FILE [--size-kb N] [--ways N]
                       [--block-size N] [--policy {LRU,FIFO}]
                       [--show-skipped]
```

| Option | Meaning | Default |
| --- | --- | --- |
| `--size-kb N` | Total cache capacity in KB | 1024 KB |
| `--ways N` | Number of lines per set | 16 |
| `--block-size N` | Bytes per block | 64 |
| `--policy {LRU,FIFO}` | Replacement policy; lowercase input is accepted | LRU |
| `--show-skipped` | Print malformed-line count to stderr after success | Disabled |

Example with a 32 KB cache and an optional skipped-line report:

```bash
python3 cache_sim.py ls.trace.txt --size-kb 32 --show-skipped
```

The result remains the only stdout line. The additional `Skipped lines: N`
message is written to stderr. To save diagnostics separately:

```bash
python3 cache_sim.py ls.trace.txt --show-skipped 2> skipped.txt
```

The option does not change which records are simulated or how the miss rate is
calculated.

Example comparing replacement policies on the same 32 KB cache:

```bash
python3 cache_sim.py gcc.trace.txt --size-kb 32 --ways 8
python3 cache_sim.py gcc.trace.txt --size-kb 32 --ways 8 --policy FIFO
```

`run_sim.sh` passes no options, so the ordinary wrapper command always uses LRU.

## Trace Format and Error Handling

### Record Interpretation

A valid record has three whitespace-delimited fields:

```text
0x7f53a8cb3c23: W 0x7fffa80977a8
```

The first field is the program-counter value, the second is `R` or `W`, and the
third is the data memory address. Only the data address determines cache
placement. The PC is not interpreted or validated. Hexadecimal addresses may
include or omit the `0x` prefix because both forms occur in supplied traces.

`parse_line()` checks four conditions:

1. The record contains exactly three fields.
2. The operation is `R` or `W`.
3. The memory address can be converted from hexadecimal to an integer.
4. The converted memory address is nonnegative. Negative read and write
   addresses raise `ValueError`, are counted as malformed, and are skipped
   by both the simulator and experiment batch. Zero remains valid.

No-argument `split()` accepts repeated spaces, tabs, and a trailing newline.
Empty records, fragments, unsupported operations, invalid addresses, missing
fields, extra fields, and trace metadata markers raise `ValueError`.

### Exception Boundaries

`run_trace()` surrounds only `parse_line()` with its parser exception handler.
It catches `ValueError` and `IndexError`, increments `skipped_lines`, and
continues. File iteration and `cache.access()` are outside that handler.

| Condition | Behavior |
| --- | --- |
| Malformed record | Counted and skipped; no cache access occurs. |
| Missing trace | `FileNotFoundError` propagates with a traceback and exit status 1. |
| Permission or read failure | `PermissionError` or another `OSError` propagates. |
| Text decoding failure | `UnicodeDecodeError` stops processing with a traceback. |
| Unexpected programming error | The exception propagates rather than becoming a skipped record. |
| Missing argument or invalid integer option | `argparse` reports usage on stderr and exits with status 2. |
| Invalid cache geometry | `ValueError` from cache construction propagates. |

A decoding failure is not counted as a malformed record even though
`UnicodeDecodeError` inherits from `ValueError`, because it arises during file
iteration outside the parser handler. Fatal errors retain Python tracebacks,
exit nonzero, and produce no miss-rate result. The `with open(...)` statement
closes the file on both normal completion and exceptional exit.

### Skipped-Line Denominator

Malformed records are excluded because they do not represent valid memory
accesses and have no hit/miss outcome. Comparisons with supplied traces also
considered stricter PC validation and the alternative of adding skipped lines
to the denominator. Neither alternative improved the displayed two-decimal
reference agreement. Strict PC validation rejected one additional `bw_mem`
record without changing its printed rate. The current rule therefore preserves
all usable data accesses while excluding malformed records from the ratio.

## Cache Model

### Geometry and Address Partition

The number of blocks and sets is calculated as:

```text
number of blocks = cache size / block size
number of sets   = number of blocks / ways
```

A one-way cache is direct-mapped. A cache with one set containing every line is
fully associative. Other organizations are set-associative. Capacity and ways
need not be powers of two. Capacity must be positive and hold whole blocks;
ways must be positive and divide the line count into complete, equal sets.
The block size remains a positive power of two. Set counts may be any
positive integer, not only a power of two.

For 64-byte blocks:

| Capacity | Ways | Sets |
| --- | ---: | ---: |
| 96 KB | 3 | 512 |
| 48 KB | 6 | 128 |
| 192 KB | 12 | 256 |
| 48 KB | 8 | 96 |

General address placement uses:

```text
block     = address // block_size
set index = block % number_of_sets
tag       = block // number_of_sets
```

For a 64-byte block, six low bits identify the byte offset. When the set
count is a power of two, index masks and tag shifts give the same result.
For 1024 sets and address `0x10040` (65600), block 1025 gives set 1, tag 1.
For 96 sets, block 96 wraps to set 0 with tag 1 using quotient/remainder;
there is no integer binary index width for that set count.

`Cache` validates geometry and prepares offset bits, index bits, and the
set mask once during construction. `access()` reuses those values; it does
not validate constant geometry or recalculate field widths for every access.
The separately callable `split_address()` retains validation for direct callers.

### Exact LRU Replacement

Each set has an `OrderedDict` whose keys are tags and whose values are dirty
bits. Entries are ordered from least to most recently used. Every read or write
hit promotes its tag. Every miss inserts the new tag at the most-recent end.
When a set is full, only its first entry is evicted. Replacement order in one
set is independent of activity in every other set.

The seven-access fully associative sequence A, B, C, D, E, B, F verifies this
behavior. A through D fill four ways, E evicts A, B hits and becomes newest,
and F evicts C. Final order from least to most recent is D, E, B, F. This
sequence distinguishes true LRU from first-in, first-out replacement.

### FIFO Replacement

`--policy FIFO` uses the same `OrderedDict` structure and the same eviction
step. A hit leaves its tag in place, so entries stay ordered from oldest to
newest arrival and the first entry is the oldest block. A write hit still sets
the dirty bit without moving the tag.

For the same A, B, C, D, E, B, F sequence, E evicts A, the B hit leaves B in
its arrival position, and F evicts B. The final order is C, D, E, F. In a
direct-mapped cache, each set holds one line, so FIFO and LRU always choose the
same victim and produce identical results.

### Write-Back and Dirty State

A read never sets or clears a dirty bit. A write hit sets it, and a write miss
allocates a dirty block. Read misses allocate clean blocks. When either policy evicts a
dirty block, `writebacks` increases once, representing the deferred memory
update. Evicting a clean block does not increase the counter.

A dirty block becomes clean when eviction writes its pending update to memory.
Since eviction removes the block from the cache, no resident dirty bit remains
to clear. If that block returns later, a read miss creates a clean entry and a
write miss creates a dirty entry. Multiple writes to a resident block still
produce only one eventual dirty-eviction event. Dirty blocks remaining at
trace end are not flushed or counted as evictions.

Traces contain no data values, so the simulator models pending modifications
with Boolean state and counts write-back events rather than storing memory
contents.

### Miss-Rate Arithmetic

```text
miss rate = misses / (hits + misses)
```

Reads and writes are accesses; skipped records and write-back events are not.
The cache retains the unrounded fraction. Only the output boundary multiplies
by 100 and formats two decimal places. For zero valid accesses, the mathematical
ratio is undefined, so the program uses its documented `0.0` convention to
avoid division by zero.

## Automated Tests

The test suite uses small fixtures with hand-calculated expected
values. Unit tests isolate parser, cache, and reporting functions. Integration
tests combine actual text files, argument parsing, trace iteration, cache
access, subprocesses, and the Bash wrapper. Temporary fixtures are not memory
trace deliverables.

| Test module | Test methods | Coverage |
| --- | ---: | --- |
| `test_parser.py` | 6 | Record structure, operations, addresses, malformed partitions, and PC handling |
| `test_cache.py` | 45 | Address math, geometry, associativity, LRU, FIFO, dirty state, and write-back |
| `test_sim.py` | 28 | Trace order, skips, exception boundaries, rates, defaults, CLI, policy option, and output |
| `test_wrapper.py` | 5 | Bash arguments, spaced paths, working directories, direct execution, and defaults |
| `test_diagnose.py` | 6 | Exact diagnostic counts, rates, rounding, reports, and failures |
| `test_experiments.py` | 15 | Sweep design, fixed factors, policy sweep, batches, invalid rows, and CSV |
| `test_references.py` | 8 | Reference runner comparisons, timing, selection, failures, and logs |
| `test_runner.py` | 7 | Timed-runner measurements, statuses, history, skips, and failures |

The six default groups contain 105 tests. `test_references` and `test_runner`
are selectable additional groups containing 15 more tests.

### Timed Test Runner

This section describes a separate tool for repeatable test execution and
historical timing. `run_tests.py` does not import or modify the simulator's
entry point. It uses the actual `unittest.TestResult`, not terminal-text
parsing, to determine counts and outcomes.

Run the default 105-test suite:

```bash
python3 run_tests.py
```

Run one group or a selected combination:

```bash
python3 run_tests.py test_runner
python3 run_tests.py test_references
python3 run_tests.py test_parser test_cache
```

Each invocation appends UTC date/time, selected groups, operating system,
Python version, test-method count, elapsed wall-clock seconds, and outcome
counts to `change_log.md`. Timing includes test loading and execution but not
log writing. Repeated runs append rather than replace earlier records.

Failed or empty suites return exit status 1. Skips produce `PASS WITH SKIPS`,
which is not equivalent to complete execution. A log-write error remains
visible. `--log PATH` selects another log whose parent directory must already
exist. Timings from different computers or test groups are not directly
comparable.

### Wrapper Verification on Different Systems

Bash is required for `test_wrapper.py`. If Bash is unavailable, those tests are
skipped. Asking Bash to read `run_sim.sh` does not prove Unix execute
permission, so one test also launches `./run_sim.sh` directly without repairing
its mode. Git Bash verifies Windows command behavior, while a fresh Linux
extraction verifies archive permissions and shebang execution.

## Reference Example Validation

The following rates come from the provided reference examples. The listed
cache settings apply to each comparison, not necessarily to the ordinary
1 MiB default invocation.

| Trace | Reference cache | Expected miss rate | Observed status |
| --- | --- | ---: | --- |
| `1KB_64B` | 1 KB, 16-way, 64 B blocks | 50.00% | Match |
| `4MB_4B` | 4 MB, 16-way, 64 B blocks | 2.08% | Match |
| `32MB_4B` | 4 MB, 16-way, 64 B blocks | 6.25% | Match |
| `bw_mem.traces.txt` | 4096 KB, 16-way, 64 B blocks | 1.56% | Match |
| `ls.trace.txt` | 32 KB, 16-way, 64 B blocks | 2.17% | Match |
| `gcc.trace.txt` | 32 KB, 16-way, 64 B blocks | 1.89% | Match |
| `naive_dgemm.trace.txt` | 256 KB, 16-way, 64 B blocks | 50.24% | Observed 50.25%; documented exception |
| `naive_dgemm_full.trace.txt` | 256 KB, 16-way, 64 B blocks | 49.37% | Match |
| `openblas_dgemm.traces.txt` | 256 KB, 16-way, 64 B blocks | 8.30% | Match |
| `openblas_dgemm_full.trace.txt` | 256 KB, 16-way, 64 B blocks | 7.50% | Match |

For `naive_dgemm.trace.txt`, the simulator reports 1,000,001 valid accesses,
497,514 hits, and 502,487 misses. The unrounded rate is 50.24864975%, which
formats as 50.25%. An independent C++ LRU implementation produced the same
counts. The 50.24% reference expectation is retained for strict comparison,
and the 0.01-percentage-point difference is documented rather than hidden by
changing parser or rounding behavior. Nine of ten reference rates match
exactly.

### Reference Comparison Command

```bash
python3 run_references.py
```

This command sequentially checks `bw_mem`, `naive_dgemm`, `naive_dgemm_full`,
`openblas_dgemm`, and `openblas_dgemm_full`. It launches the unchanged
`cache_sim.py` command-line interface (CLI), compares complete stdout exactly,
and appends one trace-check record and elapsed duration per process. The CLI
is the text-based interface used to supply arguments and read results.

Select one reference or override locations:

```bash
python3 run_references.py bw_mem
python3 run_references.py bw_mem --trace-dir PATH --log PATH
```

Names are case-sensitive. Trace files must already be extracted and default to
the folder beside the script. Missing files, tracebacks, wrong rates, extra
output, stderr, and nonzero exits fail the affected comparison. Later checks
continue, and the final exit status is zero only when every selected comparison
passes. The known `naive_dgemm` exception therefore still reports `FAIL` in
this strict tool.

## Diagnostic Reports

`diagnose_trace.py` explains the values behind a rate without changing the
simulator. It reuses the same parser, `run_trace()` loop, and `Cache` class.

```bash
python3 diagnose_trace.py naive_dgemm.trace.txt --size-kb 256 --ways 16 \
  --block-size 64 --expected 50.24
```

The multi-line report includes:

- valid accesses, hits, misses, skipped records, and write-backs;
- the unrounded miss rate and the simulator's two-decimal rendering;
- the alternative rate obtained by including skipped lines in the denominator;
- the displayed rates for one fewer and one additional miss;
- an optional expected value, rounding boundary, and `MATCH`/`DIFFERS` result.

These values help distinguish rounding sensitivity from a different
denominator or trace interpretation. The report belongs only to this
diagnostic command; it never replaces the simulator's one-line result.

## Sensitivity Experiment Data

`run_experiments.py` automates one-factor-at-a-time measurements around a
**32 KB, 8-way, 64-byte, LRU** baseline:

| Sweep | Values | Fixed settings |
| --- | --- | --- |
| Cache size | 1, 4, 16, 32, 64, 256, 1024, 8192, 32768 KB | 8 ways, 64 B blocks |
| Associativity | 1, 2, 4, 8, 16, fully associative | 32 KB, 64 B blocks |
| Block size | 16, 32, 64, 128, 256 B | 32 KB, 8 ways |
| Replacement policy | LRU and FIFO at 1, 2, 4, 8, 16 ways and fully associative | 32 KB, 64 B blocks |

The first three sweeps use LRU. The replacement-policy sweep is the
additional performance factor: it pairs both policies at every associativity
so the policy effect can be compared as ways increase. The direct-mapped pair
serves as a built-in check because the two policies must match there.

Fully associative resolves to 512 ways because the baseline contains
\(32 \times 1024 / 64 = 512\) lines in one set. The baseline occurs once per
sweep, producing 32 rows per trace. The `sweep` column distinguishes those
four rows, and the `replacement_policy` column records each row's policy.

```bash
python3 run_experiments.py
python3 run_experiments.py --trace TRACE --output CSV
```

Each selected trace is read once, and every valid access is sent to all valid
cache objects in trace order. Exact hits, misses, write-backs, and unrounded
rates come directly from cache counters. Invalid custom geometries are saved
as `skipped_invalid` rows with reasons rather than omitted silently.

`run_seconds` measures the shared interval for one trace across all 32
configurations, including construction, file reading, and simulation. The
`timing_scope` and `batch_configurations` columns make that scope explicit;
the tool does not claim separate per-configuration timings. CSV writing occurs
outside the measured interval. The experiment command prints its own summary,
while `cache_sim.py` and `run_sim.sh` retain the required one-line output.

## Repository and Packaging Notes

- Keep memory traces in the project root when running the documented commands;
  no `memory_traces` directory is required.
- `.gitattributes` preserves LF endings for `*.sh`. It does not set executable
  permission. Git must record `run_sim.sh` as mode `100755` for direct Linux
  execution after checkout.
- `.venv`, `__pycache__`, editor settings, and generated artifacts are local
  files rather than simulator source.
- `experiment_results.csv` is generated by an experiment run and is not
  evidence by itself that the default trace measurements have completed.
- The remaining measurement, report, course-server, and final-archive tasks
  are tracked in `TODO.md`.
