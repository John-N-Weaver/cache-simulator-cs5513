# README.md

Course:      CS 5513 - Computer Architecture - Team 1

Project:      Cache Simulator

Authors:      John N. Weaver and Diego Enriquez

GitHub:       <https://github.com/John-N-Weaver/cache-simulator-cs5513>

Created:      Nov 27, 2026

Last updated: Dec 8, 2026

This document explains the simulator's purpose, Python environment, file
organization, command-line interfaces, cache model, validation tools, reference
comparisons, and sensitivity-analysis data format. It also identifies work
that remains before final submission.

## Project Overview

The Cache Simulator reads a memory trace and models a set-associative data
cache with configurable capacity, associativity, block size, and replacement
policy. It uses exact Least Recently Used (LRU) replacement by default, offers
First-In, First-Out (FIFO) and Most Recently Used (MRU) replacement for
experiments, and applies write-back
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

The project provides three execution interfaces:

1. **Single-trace user command:** `run_sim.sh` accepts exactly one trace path
   and uses the default configuration. No optional settings or extra reports
   are accepted.
2. **Configurable experiment command:** `cache_sim.py` additionally accepts
   cache-size, associativity, block-size, replacement-policy, and skipped-line-report
   options. These options support measurements without changing ordinary defaults.
3. **Sensitivity experiment command:** `run_experiments.py` runs the complete
   experiment design and saves timestamped results to a CSV file. See
   [Running the Experiments](#running-the-experiments).

## Python Environment Setup

A virtual environment is recommended to isolate this project from other Python
work. The simulator has **no third-party dependencies**, so the environment
does not need downloaded packages. Create a separate environment on each
computer because operating systems, executable locations, and installation
paths differ.

### Step 1. Verify the Python Version

The Fox servers run Python 3.4.3, so every file in this project is written to
run on Python 3.4.3 and on newer versions. Python 3.14.10 was used for recent
laptop development. Features added after Python 3.4, such as f-strings,
`subprocess.run()`, and `dataclasses`, are deliberately not used; the small
helpers in `py34_compat.py` stand in for them in the supporting tools and
tests, and `test_compat.py` fails if a newer feature is added by mistake.
The submitted simulator files do not import `py34_compat.py`.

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

**Linux**

```bash
source .venv/bin/activate
```

**Git Bash on Windows**

```bash
source .venv/Scripts/activate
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
./run_sim.sh ls.trace.txt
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
python cache_sim.py ls.trace.txt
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
| `cache.py` | Implements geometry validation, address splitting, exact LRU, FIFO, and MRU replacement, write-back dirty state, and unrounded miss-rate arithmetic. |
| `run_tests.py` | Timed unittest launcher. Appends test count, environment, elapsed seconds, and outcome to `change_log.md`. |
| `test_parser.py` | Six parser tests covering valid input, malformed records, whitespace, and the unvalidated PC field. |
| `test_cache.py` | Fifty-four cache tests covering address arithmetic, geometry, associativity, LRU, FIFO, MRU, dirty state, and write-back behavior. |
| `test_sim.py` | Twenty-eight trace-loop and command-line tests covering processing order, errors, rates, defaults, the policy option, paths, and exact output. |
| `test_wrapper.py` | Five Bash integration tests covering arguments, paths, direct execution, working directories, and default cache behavior. |
| `run_references.py` | Sequential comparison of five supplied traces with provided reference rates, including exact output and per-trace timing. |
| `test_references.py` | Nine tests of reference settings, comparisons, failures, timing, selection, paths, and logging. |
| `diagnose_trace.py` | Multi-line diagnostic showing exact counts, unrounded rates, denominator alternatives, and rounding boundaries. |
| `test_diagnose.py` | Six tests comparing the diagnostic with independently calculated results and unchanged simulator stdout. |
| `run_experiments.py` | One-factor-at-a-time sensitivity runner for every replacement policy, with exact-count CSV output, block and set counts, an assumed timing model (average memory access time), and per-configuration simulator timing. |
| `test_experiments.py` | Twenty-seven tests of sweep values for every policy, fixed factors, invalid geometry, exact counts, block and set counts, the assumed timing model, per-configuration timing, CSV appending and timestamps, and simulator-output isolation. |
| `test_runner.py` | Seven tests of timing, counts, append-only history, skips, failures, empty suites, and log errors. |
| `py34_compat.py` | Standard-library helpers that replace features newer than Python 3.4 in the supporting tools and tests. Not imported by the submitted simulator files. |
| `test_compat.py` | Nine tests of those helpers plus a scan that fails when any Python file uses a feature newer than Python 3.4. |
| `.gitattributes` | Requires LF line endings for shell scripts. It does not set executable permission. |
| `.gitignore` | Excludes generated Python files, local environments, editor state, and other non-source artifacts. |
| `change_log.md` | Append-only project history containing decisions, edits, and verification records. |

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
                       [--block-size N] [--policy {LRU,FIFO,MRU}]
                       [--show-skipped]
```

| Option | Meaning | Default |
| --- | --- | --- |
| `--size-kb N` | Total cache capacity in KB | 1024 KB |
| `--ways N` | Number of lines per set | 16 |
| `--block-size N` | Bytes per block | 64 |
| `--policy {LRU,FIFO,MRU}` | Replacement policy; lowercase input is accepted | LRU |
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

### MRU Replacement

`--policy MRU` keeps the same recency order as LRU (a hit moves its tag to the
most recent end) but evicts from the opposite end: the block used most
recently is replaced. For the same A, B, C, D, E, B, F sequence in a four-line
set, E evicts D, the B hit makes B most recent, and F evicts B. The final
order is A, C, E, F. In a direct-mapped cache all three policies choose the
same victim.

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
| `test_cache.py` | 54 | Address math, geometry, associativity, LRU, FIFO, MRU, dirty state, and write-back |
| `test_sim.py` | 29 | Trace order, skips, exception boundaries, rates, defaults, CLI, policy option, and output |
| `test_wrapper.py` | 5 | Bash arguments, spaced paths, working directories, direct execution, and defaults |
| `test_diagnose.py` | 6 | Exact diagnostic counts, rates, rounding, reports, and failures |
| `test_experiments.py` | 27 | Sweep design for every policy, fixed factors, batches, invalid rows, block counts, timing model, CSV appending, and timestamps |
| `test_compat.py` | 9 | Python 3.4 helper behavior, newer-feature source scan, and submission independence |
| `test_references.py` | 9 | Reference runner comparisons, timing, selection, failures, logs, and the full `4MB_4B` trace regression check |
| `test_runner.py` | 7 | Timed-runner measurements, statuses, history, skips, and failures |

The seven default groups contain 136 tests. `test_references` and `test_runner`
are selectable additional groups containing 16 more tests, for a total of 152.
To run all 152 tests using standard unittest discovery:

```bash
python3 -m unittest discover
```

In Windows PowerShell, use `python -m unittest discover`.

### Timed Test Runner

This section describes a separate tool for repeatable test execution and
historical timing. `run_tests.py` does not import or modify the simulator's
entry point. It uses the actual `unittest.TestResult`, not terminal-text
parsing, to determine counts and outcomes.

Run the default 136-test suite:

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

The following rates come from the provided reference examples, with the
professor-confirmed 50.25% rate for `naive_dgemm.trace.txt`. The listed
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
| `naive_dgemm.trace.txt` | 256 KB, 16-way, 64 B blocks | 50.25% | Match |
| `naive_dgemm_full.trace.txt` | 256 KB, 16-way, 64 B blocks | 49.37% | Match |
| `openblas_dgemm.trace.txt` | 256 KB, 16-way, 64 B blocks | 8.30% | Match |
| `openblas_dgemm_full.trace.txt` | 256 KB, 16-way, 64 B blocks | 7.50% | Match |

### Full-Trace Regression Test

`test_references.py` includes one test that replays the complete `4MB_4B`
trace with a 4096 KB (4 MB) cache, 16 ways, and 64-byte blocks, and requires
the exact line `Cache miss rate: 2.08%` (65,536 misses in 3,145,728 accesses).
The same trace gives 6.25% at the 1 MiB default, so the test detects a cache
size conversion mistake.

```bash
python3 run_tests.py test_references
```

The trace is not stored in Git. The test looks for `4MB_4B` (or `4MB_4`) beside
the code, or in the folder named by the `CACHE_TRACE_DIR` environment variable.
When the file is absent the test is skipped and the runner reports
`PASS WITH SKIPS`, which is not a verification of the 2.08% result.
When the file is found, the test prints a line such as
`4MB trace file tested: /path/to/4MB_4B (81,788,928 bytes)` showing the exact
copy it ran.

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
passes.

## Diagnostic Reports

`diagnose_trace.py` explains the values behind a rate without changing the
simulator. It reuses the same parser, `run_trace()` loop, and `Cache` class.

```bash
python3 diagnose_trace.py naive_dgemm.trace.txt --size-kb 256 --ways 16 \
  --block-size 64 --expected 50.25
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

## Running the Experiments

`run_experiments.py` automates the sensitivity experiments using the same
`Cache` implementation and trace parser as the ordinary simulator. It does
not change the default 1 MiB, 16-way, 64-byte, LRU grading configuration.

### Step 1. Prepare the Memory Traces

Extract the instructor-provided `memory_traces.zip`, then decompress
`ls.trace.txt.gz` and `gcc.trace.txt`. Use the complete, uncompressed text
files. The default command expects these two files beside `run_experiments.py`:

```text
project root/
    cache.py
    cache_sim.py
    trace_parser.py
    run_experiments.py
    ls.trace.txt
    gcc.trace.txt
```

The trace files are supplied separately and are not included in the source
archive. If they are stored elsewhere, use the explicit trace options below.

### Step 2. Run the Sensitivity Experiments

Open a terminal in the project root and activate the virtual environment as
described in [Python Environment Setup](#python-environment-setup), if using one.

**Linux or Git Bash**

```bash
python3 run_experiments.py
```

**Windows PowerShell**

```powershell
python run_experiments.py
```

**VS Code**

Select **Terminal -> New Terminal**. Use the command appropriate to the
terminal's shell. The selected Python interpreter must be able to run the
project's standard-library Python code.

The default run evaluates both `ls.trace.txt` and `gcc.trace.txt`, producing
60 result rows per trace (120 data rows total): 20 configurations for each
of the three replacement policies (LRU, FIFO, MRU). The script prints a completion
message for each trace, a final message reporting the CSV destination,
number of rows written or appended, and run timestamp, and one line stating
the assumed hit time and miss penalty.

### Step 3. Select Other Traces or an Output File (Optional)

Repeat `--trace` to specify multiple input files. Explicit trace selections
replace the default pair; they do not add to it. Use `--output` to select a
CSV destination. The destination's parent folder must already exist.

No option is required: with no options the script reads `ls.trace.txt` and
`gcc.trace.txt` beside it and appends to `experiment_results.csv`. Add
`--output` only to keep a separate results file, or when
`experiment_results.csv` was made by an earlier version of the script (see
Step 4). For example, to run the default traces into a separate file:

```bash
python3 run_experiments.py --output experiment_results_mru.csv
```

Add `--trace` only for traces other than the default pair or stored elsewhere.
For example, if the decompressed traces are in a `memory_traces` subfolder:

**Linux or Git Bash**

```bash
python3 run_experiments.py --trace memory_traces/ls.trace.txt --trace memory_traces/gcc.trace.txt --output experiment_results.csv
```

**Windows PowerShell**

```powershell
python run_experiments.py --trace memory_traces/ls.trace.txt --trace memory_traces/gcc.trace.txt --output experiment_results.csv
```

**VS Code**

Use the corresponding Linux/Git Bash or PowerShell command in the integrated
terminal. Quote paths that contain spaces. Explicit relative paths are
resolved from the terminal's current working directory.

### Step 4. Locate and Open the Results

By default, the script writes **`experiment_results.csv`** beside
`run_experiments.py`, regardless of the terminal's working directory. Open
that file in VS Code, Excel, or another CSV-compatible application. If
`--output` was specified, open the file at that location instead.

Each successful default run appends 120 data rows to the CSV. Earlier rows are
kept, never overwritten. A new or empty
file receives a header first. The first column, `run_timestamp`, records the
local start time of the run (`YYYY-MM-DD HH:MM:SS`). All rows from the same
invocation share that timestamp. Filter or group by the timestamp to separate
runs rather than treating accumulated rows as one experiment.

The script writes 30 columns, including a `run_timestamp` column. A CSV made
by an earlier version of the script has fewer columns, so the script will not
append to it and leaves it unchanged. Rename or delete the older file, or
choose another `--output` path.

### Step 5. Change the Timing Assumptions (Optional)

The assignment gives no hit time or miss penalty, so the script assumes
**1 ns per hit** and a **100 ns miss penalty**. These are assumptions, not
measurements. To use other values:

```bash
python3 run_experiments.py --hit-ns 2 --miss-penalty-ns 60
```

In Windows PowerShell, use `python` in place of `python3`. The values used
are written in every row (`hit_time_ns`, `miss_penalty_ns`), so each result
shows which assumptions produced it.

## Experiment Methodology

### Experimental Design

The sensitivity study uses a one-factor-at-a-time (OFAT) design around a
**32 KB, 8-way, 64-byte** baseline. Every sweep is repeated for every
replacement policy the simulator supports (currently LRU, FIFO, and MRU), so each
policy can be compared across every parameter. Write-back and write
allocation remain constant throughout the study. Cache capacities use
1 KB = 1024 bytes.

| Sweep | Values | Fixed settings | Rows per policy |
| --- | --- | --- | ---: |
| Cache size (number of blocks) | 1, 4, 16, 32, 64, 256, 1024, 8192, 32768 KB | 8 ways, 64 B blocks | 9 |
| Associativity | 1, 2, 4, 8, 16, fully associative | 32 KB, 64 B blocks | 6 |
| Block size | 16, 32, 64, 128, 256 B | 32 KB, 8 ways | 5 |
| **Total per policy** | | | **20** |
| **Total per trace (3 policies)** | | | **60** |

The cache-size sweep is also the number-of-blocks sweep. Block size and ways
stay fixed, so only the block count changes: from 16 blocks at 1 KB to
524,288 blocks at 32,768 KB. The `total_blocks` and `num_sets` columns record
both values directly. The block-size sweep also changes the block count, but
it changes block size at the same time, so its results cannot be attributed
to block count alone.

The fully associative configuration has one set with all 512 cache lines
(32 × 1024 / 64). The baseline occurs once in each sweep of each policy, so
60 result rows do not mean 60 unique parameter combinations. The `sweep`
column identifies the experimental category. To compare policies, match rows
with the same trace, cache size, ways, and block size. All three policies
must produce identical results in a direct-mapped cache because each set contains
only one possible victim.

### Memory Trace Processing

For each selected memory trace, the experiment runner:

1. Creates an independent, initially empty `Cache` object for each valid
   experimental configuration, with separate geometry, replacement order,
   dirty bits, and counters.
2. Opens the uncompressed trace and reads it sequentially, one line at a time.
3. Parses each record once with `trace_parser.parse_line()`. The operation
   and data memory address are extracted; the PC field is not interpreted.
   Malformed records, including negative memory addresses, are counted and
   skipped before any cache access occurs.
4. Sends each valid access to every cache object in its original trace order.
   Accesses are handed over in groups of 50,000 so that the time each cache
   spends can be measured separately. Each object independently determines the block, set, tag, hit or miss,
   replacement order, dirty state, and write-back events. All configurations
   process the same access sequence, but their outcomes may differ.
5. Collects exact hit, miss, write-back, and skipped-record counts after the
   end of the trace, calculates miss rates, and creates one CSV row per
   requested configuration.
6. Repeats the process with a new collection of empty caches for the next
   trace. Cache contents and counters never carry over between traces.

This lockstep approach reads and parses each trace once instead of rereading
it for every configuration. The cache objects are updated sequentially, not
by parallel threads. Memory usage depends on the cache objects held in memory,
not on retaining the entire trace. Invalid custom geometries are reported as
`skipped_invalid` rows with explanatory reasons.

### Measurement and Results

The primary performance metric is the cache miss rate:

```text
valid accesses = hits + misses
miss rate (%)  = misses / valid accesses * 100
```

Skipped records and write-back events are excluded from the denominator.
The simulator uses a documented zero-rate convention for empty traces. CSV
miss rates retain the available floating-point precision; exact integer
counts remain the authoritative measurements. Write-backs count dirty
blocks evicted during the simulation, not dirty blocks left resident at
trace completion.

### Timing Model and Timing Measurements

A memory trace records which addresses were accessed, not how long each
access took. The timing columns therefore fall into two groups.

**Assumed model (not measured).** The assignment gives no hit time or miss
penalty. The script assumes a 1 ns hit time and a 100 ns miss penalty unless
`--hit-ns` and `--miss-penalty-ns` say otherwise:

```text
AMAT (ns)             = hit time + miss rate * miss penalty
estimated memory time = accesses * AMAT
                      = accesses * hit time + misses * miss penalty
```

`amat_ns` is the average memory access time and `estimated_memory_ms` is the
total in milliseconds. Both follow directly from the miss counts and the two
assumed numbers, so they rank configurations exactly as the miss rate does
for one trace. They estimate time spent on memory accesses only. They are
not real program execution time: a trace has no information about
instruction execution, and the model ignores write-back cost and any
difference in hit time between cache geometries. Both columns are blank when
a trace has no valid accesses.

**Measured simulator time.** `config_seconds` is the time the Python
simulator spent in the cache access calls of that one configuration,
excluding file reading and parsing. It can show whether one policy or
geometry is more work for the simulator. It does not describe the traced
program or real cache hardware, and it varies with the computer and with
other programs running at the time, so compare values only within one run.

`run_seconds` measures the entire batch for one trace, including cache
construction, file reading, parsing, and simulation. The same time is
repeated in all rows for that batch. Do not add these repeated values or
interpret them as timings for individual configurations. CSV writing is
outside that measured interval.

### CSV Result Columns

| Column | Description |
| --- | --- |
| `run_timestamp` | Local start date and time shared by all rows in one run |
| `trace_file` | Input trace filename |
| `sweep` | Experimental factor |
| `cache_size_kb` | Cache capacity in KB |
| `cache_size_bytes` | Cache capacity in bytes |
| `ways` | Number of cache lines per set |
| `associativity` | Human-readable associativity label |
| `block_size_bytes` | Bytes per cache line |
| `total_blocks` | Number of cache lines (cache size / block size) |
| `num_sets` | Number of sets (total blocks / ways) |
| `replacement_policy` | LRU, FIFO, or MRU |
| `write_policy` | Write-back, write-allocate |
| `status` | `ok` or `skipped_invalid` |
| `accesses` | Number of valid memory accesses |
| `hits` | Number of cache hits |
| `misses` | Number of cache misses |
| `miss_rate_percent` | Miss rate as a percentage, without two-decimal formatting |
| `writebacks` | Number of dirty-line evictions |
| `skipped_lines` | Number of malformed records |
| `hit_time_ns` | Assumed time for a hit, in nanoseconds |
| `miss_penalty_ns` | Assumed extra time for a miss, in nanoseconds |
| `amat_ns` | Average memory access time under those assumptions |
| `estimated_memory_ms` | Accesses × AMAT, in milliseconds; an estimate of memory time only |
| `timing_model_note` | Reminder that the model values are assumed |
| `config_seconds` | Measured simulator time in this configuration's cache access calls |
| `config_timing_scope` | Description of what `config_seconds` covers |
| `run_seconds` | Elapsed time for the entire trace batch |
| `timing_scope` | Description of the shared timing interval |
| `batch_configurations` | Number of requested configurations in the batch |
| `skip_reason` | Explanation of invalid geometry, if applicable |

### Interpretation and Limitations

Compare miss rates within the same trace and sweep to isolate the effect of
the tested factor. The lowest observed miss rate identifies the best
configuration among those tested, not a globally optimal cache. Miss rates
and dirty-line evictions do not directly measure actual CPU execution time,
cache latency, hardware cost, or energy consumption. The `amat_ns` and
`estimated_memory_ms` columns are estimates from assumed values, and
`config_seconds` times the simulator itself; none of them is a measurement
of the traced program.

Memory trace records do not specify access sizes. The simulator treats each
valid record as a single access to the cache line containing its address,
including in the block-size sweep. This is consistent with the assignment's
single-line-access assumption, but smaller experimental blocks could span
an actual access whose size is unknown. The experiment does not model such
cross-line accesses.

The experiment tool's summaries and CSV output remain separate from the
required single-line output of `cache_sim.py` and `run_sim.sh`.

## Repository and Packaging Notes

- Keep memory traces in the project root when running the documented commands;
  no `memory_traces` directory is required. Explicit trace paths may be used
  instead.
- `.gitattributes` preserves LF endings for `*.sh`. It does not set executable
  permission. Git must record `run_sim.sh` as mode `100755` for direct Linux
  execution after checkout.
- `.venv`, `__pycache__`, editor settings, and generated artifacts are local
  files rather than simulator source.
- `experiment_results.csv` is generated by experiment runs and accumulates
  every run's rows. Its presence is not evidence by itself that the default
  trace measurements have completed; check `run_timestamp` for the runs it
  contains.
