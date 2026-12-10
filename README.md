# README.md

Course:      CS 5513 - Computer Architecture - Team 1

Project:      Cache Simulator

Authors:      John N. Weaver and Diego Enriquez

GitHub:       <https://github.com/John-N-Weaver/cache-simulator-cs5513>

Created:      Nov 27, 2026

Last updated: Dec 8, 2026

This document covers the simulator's purpose, Python environment, files,
command-line interfaces, cache model, tests, reference comparisons,
experiment tools, and a summary of the experiment results.

## Project Overview

The Cache Simulator reads a memory trace and models a set-associative data
cache with configurable capacity, associativity, block size, and replacement
policy.  It uses exact Least Recently Used (LRU) replacement by default and
also offers First-In, First-Out (FIFO) and Most Recently Used (MRU)
replacement for experiments.  The cache is write-back with dirty bits and
allocates a block on a write miss.  Each valid trace record produces one cache
access.  Malformed records are skipped and left out of the hit/miss count.

By default, the simulator models a 1 MiB (1,048,576-byte), 16-way cache with
64-byte blocks.  On success, it prints exactly one line:

```text
Cache miss rate: XX.XX%
```

The simulator uses only the Python 3 standard library.  Its main files work
together as follows:

```text
run_sim.sh TRACE -> cache_sim.py -> run_trace()                (one line at a time)
                                 |-> trace_parser.parse_line() (validates one entry)
                                 |-> cache.Cache.access()      (hit/miss, LRU, dirty bits)
                                 `-> prints the miss rate
```

There are three ways to run the project:

1. **`run_sim.sh` (default command):** accepts exactly one trace path and uses
   the default configuration.
2. **`cache_sim.py` (configurable simulator):** also accepts cache size,
   associativity, block size, replacement policy, and a skipped-line report.
   The defaults stay the same when these options are omitted.
3. **`run_experiments.py` (experiment runner):** runs the full experiment
   design and saves timestamped results to a CSV file.  See
   [Running the Experiments](#running-the-experiments).

## Assignment Submission Deliverables

Package the four simulator files and `report.pdf` together in `cache_sim.zip`,
with every file at the root of the ZIP, as required by the assignment.

| Deliverable | Role |
| --- | --- |
| `cache.py` | Cache implementation: geometry, replacement policies, and write-back behavior. |
| `cache_sim.py` | Simulator entry point: command-line arguments, trace processing, and the required miss-rate output. |
| `trace_parser.py` | Trace-record parser used by `cache_sim.py`. |
| `run_sim.sh` | Bash wrapper providing the required `./run_sim.sh TRACE_FILE` interface. |
| `report.pdf` | The report: implementation, experiment methodology, results, and analysis. |

`cache_sim.py` imports both `cache.py` and `trace_parser.py`, so the simulator
needs all four files to run.

The simulator files use only the Python standard library and have passed local
verification on Python 3.4.3, the version used by the Fox servers. Diego's
verification on an actual Fox server remains pending.  The submission consists of the four simulator files and
the report. `py34_compat.py`, the test files, and the experiment and diagnostic
tools support development in the repository. CSV files, memory traces, and
the virtual environment remain local to each computer.

The graded defaults are **1024 KB (1 MiB), 16 ways, 64-byte blocks, LRU, and
write-back**, and the output is exactly `Cache miss rate: XX.XX%` followed by
a newline.  Keep LF line endings and Linux executable permission on
`run_sim.sh`.

## Python Environment Setup

A virtual environment keeps this project separate from other Python work.  The
project uses only the standard library, so the environment needs no package
downloads.  Create a separate environment on each computer, because operating
systems and installation paths differ.

### Step 1. Verify the Python Version

The Fox servers run Python 3.4.3. Every Python file in this project is written
for Python 3.4.3 and newer versions, with local verification on Python 3.4.3
and Python 3.13.18.  The code avoids features added after Python 3.4, such as f-strings,
`subprocess.run()`, and `dataclasses`.  The supporting tools and tests use
small replacements from `py34_compat.py`, and `test_compat.py` fails if a
newer feature is added by mistake.  The four simulator files use the standard library directly.

**Linux or Git Bash**

```bash
python3 --version
```

**Windows PowerShell**

```powershell
python --version
```

In VS Code, select **Terminal -> New Terminal**, then run the command for your
shell.  If Python is missing, install Python 3 from
[python.org](https://www.python.org/downloads/), reopen the terminal, and run
the check again.  Older Python installations can stay installed.

### Step 2. Create a Virtual Environment

Run the command for your shell from the project root.  `-m venv` runs
Python's built-in environment module, and `.venv` is the name of the
environment folder.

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

The prompt should now begin with `(.venv)`.  To confirm which interpreter is
active:

```shell
python -c "import sys; print(sys.executable)"
```

The path should point inside the project's `.venv` folder.  In VS Code,
**Python: Select Interpreter** sets the interpreter for the editor, and
activating the environment in a terminal sets it for terminal commands.

### Step 4. Confirm Project Dependencies

The simulator and all supporting tools import only standard-library modules,
so Python supplies the dependencies directly.
With the source files and required traces in place, the selected interpreter
is ready to run the project.

### Step 5. Run the Cache Simulator

**Linux or Git Bash**

```bash
./run_sim.sh ls.trace.txt
```

This uses the default 1 MiB, 16-way, 64-byte-block configuration and prints
only the miss-rate line.  `run_sim.sh` needs LF line endings and executable
permission on Linux.  If copying the file removed the permission, restore it
with:

```bash
chmod +x run_sim.sh
```

**Windows PowerShell**

PowerShell cannot run Bash scripts directly, so call the Python entry point
instead:

```powershell
python cache_sim.py ls.trace.txt
```

### Step 6. Deactivate the Virtual Environment

To switch to another project in the same terminal, run:

```shell
deactivate
```

Deactivating changes only the active interpreter.  The environment, project
files, and results stay in place.  Closing the terminal also deactivates the
environment.

### Step 7. Resume Work Later

The `.venv` folder stays available after you close VS Code or restart the
computer.  Activate it again with Step 3.  Recreate it only if it was deleted
or stopped working.  Checking `sys.executable` is more reliable than checking
the version number, because a global installation and a virtual environment
can report the same version.

## File Map

| File | Purpose |
| --- | --- |
| `run_sim.sh` | Single-argument Bash wrapper.  Finds `cache_sim.py` in its own folder, passes the trace path as one argument, and runs the default configuration. |
| `cache_sim.py` | Command-line entry point and the streaming `run_trace()` loop.  Prints the one-line result and accepts optional experiment settings. |
| `trace_parser.py` | Converts one trace record into `(operation, address)` and raises `ValueError` for malformed input.  The PC field is ignored. |
| `cache.py` | Geometry validation, address splitting, exact LRU, FIFO, and MRU replacement, write-back dirty state, and unrounded miss-rate arithmetic. |
| `run_tests.py` | Timed unittest launcher.  Appends the test count, environment, elapsed seconds, and outcome to `change_log.md`. |
| `test_parser.py` | Six parser tests covering valid input, malformed records, whitespace, and the PC field. |
| `test_cache.py` | Fifty-four cache tests covering address arithmetic, geometry, associativity, LRU, FIFO, MRU, dirty state, and write-back behavior. |
| `test_sim.py` | Twenty-nine trace-loop and command-line tests covering processing order, errors, rates, defaults, the policy option, paths, and exact output. |
| `test_wrapper.py` | Five Bash integration tests covering arguments, paths, direct execution, working directories, and default cache behavior. |
| `run_references.py` | Checks five supplied traces against their reference rates, one at a time, with exact output comparison and per-trace timing. |
| `test_references.py` | Nine tests of reference settings, comparisons, failures, timing, selection, paths, and logging, including a full replay of the `4MB_4B` trace. |
| `diagnose_trace.py` | Multi-line report of exact counts, unrounded rates, denominator alternatives, and rounding boundaries. |
| `test_diagnose.py` | Six tests comparing the diagnostic report with hand-calculated results and confirming the simulator's output is unchanged. |
| `run_experiments.py` | One-factor-at-a-time experiment runner for every replacement policy.  Writes exact counts, block and set counts, an assumed timing model (average memory access time), and per-configuration simulator timing to a CSV file. |
| `test_experiments.py` | Twenty-seven tests of sweep values for every policy, fixed factors, invalid geometry, exact counts, block and set counts, the timing model, per-configuration timing, CSV appending and timestamps, and simulator-output isolation. |
| `test_runner.py` | Seven tests of timing, counts, append-only history, skips, failures, empty suites, and log errors. |
| `py34_compat.py` | Standard-library helpers that stand in for features newer than Python 3.4 in the supporting tools and tests.  The simulator files use the standard library directly. |
| `test_compat.py` | Nine tests of those helpers, plus a scan that fails when any Python file uses a feature newer than Python 3.4. |
| `.gitattributes` | Requires LF line endings for shell scripts.  Executable permission is set separately in Git. |
| `.gitignore` | Excludes generated Python files, local environments, editor state, and other generated files. |
| `change_log.md` | Append-only project history of decisions, edits, and verification records. |

## Running the Simulator

### Graded Command

From the project folder in Linux or Git Bash:

```bash
./run_sim.sh TRACE_FILE
```

The wrapper accepts exactly one argument.  With a missing or extra argument,
it exits with status 2, prints nothing to stdout, and prints this message to
stderr:

```text
Usage: run_sim.sh TRACE_FILE
```

The wrapper quotes the trace path, so a path with spaces stays one argument.
It finds `cache_sim.py` in its own folder, so it works from any working
directory.  `exec` hands control to Python, so Python's output and exit status
reach the user directly.

### Configurable Simulator Command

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
| `--show-skipped` | Print the malformed-line count to stderr after success | Off |

Example with a 32 KB cache and the skipped-line report:

```bash
python3 cache_sim.py ls.trace.txt --size-kb 32 --show-skipped
```

The miss-rate line stays the only line on stdout, and the `Skipped lines: N`
message goes to stderr.  To save it to a file:

```bash
python3 cache_sim.py ls.trace.txt --show-skipped 2> skipped.txt
```

`--show-skipped` only reports the count.  The simulated records and the miss
rate stay the same.

Example comparing replacement policies on the same 32 KB cache:

```bash
python3 cache_sim.py gcc.trace.txt --size-kb 32 --ways 8
python3 cache_sim.py gcc.trace.txt --size-kb 32 --ways 8 --policy FIFO
python3 cache_sim.py gcc.trace.txt --size-kb 32 --ways 8 --policy MRU
```

`run_sim.sh` passes no options, so the graded command always uses LRU.

## Trace Format and Error Handling

### Record Format

A valid record has three fields separated by whitespace:

```text
0x7f53a8cb3c23: W 0x7fffa80977a8
```

The first field is the program counter (PC), the second is `R` or `W`, and the
third is the data memory address.  Only the data address determines where a
block goes in the cache; the PC is ignored.  Addresses may include or omit the
`0x` prefix, because the supplied traces use both forms.

`parse_line()` checks four conditions:

1. The record has exactly three fields.
2. The operation is `R` or `W`.
3. The memory address converts from hexadecimal to an integer.
4. The address is zero or greater.  A negative address raises `ValueError`
   and is counted as malformed and skipped by both the simulator and the
   experiment runner.

`split()` with no arguments accepts repeated spaces, tabs, and a trailing
newline.  Empty records, fragments, unsupported operations, invalid addresses,
missing or extra fields, and trace metadata markers raise `ValueError`.

### Exception Handling

`run_trace()` wraps only the `parse_line()` call in its exception handler.  It
catches `ValueError` and `IndexError`, adds one to `skipped_lines`, and moves
to the next line.  File reading and `cache.access()` sit outside that handler.

| Condition | Behavior |
| --- | --- |
| Malformed record | Counted and skipped; the cache is not accessed. |
| Missing trace | `FileNotFoundError` stops the program with a traceback and exit status 1. |
| Permission or read failure | `PermissionError` or another `OSError` stops the program. |
| Text decoding failure | `UnicodeDecodeError` stops the program with a traceback. |
| Unexpected programming error | The exception stops the program and is reported. |
| Missing argument or invalid integer option | `argparse` prints usage to stderr and exits with status 2. |
| Invalid cache geometry | `ValueError` from cache construction stops the program. |

`UnicodeDecodeError` is a subclass of `ValueError`, but it occurs while the
file is being read, outside the parser's handler, so it stops the program.  File, decoding, geometry, and unexpected programming errors print a Python
traceback and exit with a nonzero status. Argument errors use argparse usage
messages and exit status 2. The miss-rate line is printed after successful
processing.  The
`with open(...)` statement closes the file whether the run succeeds or fails.

### Skipped Lines and the Miss-Rate Denominator

Malformed records have no hit or miss outcome, so they are left out of the
denominator.  We also compared two alternatives against the supplied traces:
stricter PC validation, and adding skipped lines to the denominator.  Neither
improved agreement with the two-decimal reference rates.  Strict PC validation
rejected one more `bw_mem` record without changing its printed rate.  The
current rule keeps every usable data access and counts only those accesses in
the miss rate.

## Cache Model

### Geometry and Address Mapping

The numbers of blocks and sets are:

```text
number of blocks = cache size / block size
number of sets   = number of blocks / ways
```

A one-way cache is direct-mapped.  A cache with a single set holding every line
is fully associative.  All other configurations are set-associative.  Capacity
and ways can be any positive values that divide evenly: the capacity must hold
a whole number of blocks, and the ways must split those blocks into equal
sets.  The block size must be a positive power of two.  The number of sets can
be any positive integer.

For 64-byte blocks:

| Capacity | Ways | Sets |
| --- | ---: | ---: |
| 96 KB | 3 | 512 |
| 48 KB | 6 | 128 |
| 192 KB | 12 | 256 |
| 48 KB | 8 | 96 |

Each address maps to a set and tag as follows:

```text
block     = address // block_size
set index = block % number_of_sets
tag       = block // number_of_sets
```

With 64-byte blocks, the six low address bits are the byte offset.  When the
number of sets is a power of two, bit masks and shifts give the same result.
For example, with 1024 sets, address `0x10040` (65600) is block 1025, which
maps to set 1 with tag 1.  With 96 sets, block 96 wraps to set 0 with tag 1;
the quotient and remainder handle set counts that have no fixed number of
index bits.

`Cache` validates the geometry and computes the offset bits, index bits, and
set mask once, when the cache is created.  `access()` reuses those values on
every access.  `split_address()` keeps its own validation for code that calls
it directly.

### Exact LRU Replacement

Each set is an `OrderedDict` whose keys are tags and whose values are dirty
bits.  Entries run from least to most recently used.  Every read or write hit
moves its tag to the most-recent end, and every miss inserts the new tag
there.  When a set is full, its first entry is evicted.  Activity in one set
never changes the order in another.

The seven-access sequence A, B, C, D, E, B, F in one four-line set shows this
behavior.  A through D fill the set, E evicts A, B hits and becomes the most
recent, and F evicts C.  The final order from least to most recent is D, E, B,
F.  FIFO would evict B at the last step, so this sequence tells the two
policies apart.

### FIFO Replacement

`--policy FIFO` uses the same `OrderedDict` and the same eviction step.  A hit
leaves its tag in place, so entries stay in arrival order and the first entry
is always the oldest block.  A write hit still sets the dirty bit.

For the same A, B, C, D, E, B, F sequence, E evicts A, the B hit leaves B in
its arrival position, and F evicts B.  The final order is C, D, E, F.  In a
direct-mapped cache, each set holds one line, so FIFO and LRU always choose
the same victim and produce identical results.

### MRU Replacement

`--policy MRU` keeps the same recency order as LRU, with each hit moving its
tag to the most-recent end, and evicts from the opposite end: the most
recently used block is replaced.  MRU is based on Diego Enriquez's non-LRU
design.  For the same A, B, C, D, E, B, F sequence in
a four-line set, E evicts D, the B hit makes B the most recent, and F evicts
B.  The final order is A, C, E, F.  In a direct-mapped cache, all three
policies choose the same victim.

### Write-Back and Dirty State

Reads leave the dirty bit as it is.  A write hit sets it, and a write miss
loads the block already dirty.  A read miss loads a clean block.  When any
policy evicts a dirty block, `writebacks` increases by one, representing the
delayed write to memory.  Evicting a clean block leaves the counter unchanged.

Eviction writes a dirty block's update to memory and removes the block from
the cache at the same time.  If the block returns later, a read miss loads it
clean and a write miss loads it dirty.  Several writes to a block while it is
in the cache still produce one write-back when it is evicted.  Write-back counts cover dirty evictions during the trace; dirty blocks
remaining at trace end stay resident.

Traces supply operation types and addresses. The simulator tracks each
pending update as a Boolean dirty bit and counts write-back events.

### Miss-Rate Arithmetic

```text
miss rate = misses / (hits + misses)
```

Reads and writes define the access count. Skipped records and write-back
events have separate counters.  The cache stores the unrounded fraction, and only the final output step
multiplies by 100 and rounds to two decimal places.  A trace with zero valid
accesses has an undefined miss rate, so the program reports 0.0 in that case
to avoid dividing by zero.

## Automated Tests

The tests use small, hand-calculated examples.  Unit tests check the parser,
cache, and reporting functions one at a time.  Integration tests run the whole
path: real text files, argument parsing, trace reading, cache access,
subprocesses, and the Bash wrapper.  The temporary files the tests create are
discarded afterward.

| Test module | Test methods | Coverage |
| --- | ---: | --- |
| `test_parser.py` | 6 | Record structure, operations, addresses, malformed records, and PC handling |
| `test_cache.py` | 54 | Address math, geometry, associativity, LRU, FIFO, MRU, dirty state, and write-back |
| `test_sim.py` | 29 | Trace order, skips, exception handling, rates, defaults, command line, policy option, and output |
| `test_wrapper.py` | 5 | Bash arguments, paths with spaces, working directories, direct execution, and defaults |
| `test_diagnose.py` | 6 | Exact diagnostic counts, rates, rounding, reports, and failures |
| `test_experiments.py` | 27 | Sweep design for every policy, fixed factors, batches, invalid rows, block counts, timing model, CSV appending, and timestamps |
| `test_compat.py` | 9 | Python 3.4 helpers, newer-feature source scan, and submission independence |
| `test_references.py` | 9 | Reference comparisons, timing, selection, failures, logs, and the full `4MB_4B` trace check |
| `test_runner.py` | 7 | Test-runner timing, statuses, history, skips, and failures |

The seven default groups contain 136 tests.  `test_references` and
`test_runner` are optional groups with 16 more tests, for 152 in total.  To
run all 152 with standard unittest discovery:

```bash
python3 -m unittest discover
```

In Windows PowerShell, use `python -m unittest discover`.

### Timed Test Runner

`run_tests.py` runs the tests and records their timing over time.  It reads
counts and outcomes directly from `unittest.TestResult` and leaves the
simulator untouched.

Run the default 136-test suite:

```bash
python3 run_tests.py
```

Run one group or a combination:

```bash
python3 run_tests.py test_runner
python3 run_tests.py test_references
python3 run_tests.py test_parser test_cache
```

Each run appends the UTC date and time, selected groups, operating system,
Python version, test count, elapsed seconds, and outcome counts to
`change_log.md`.  The timing covers loading and running the tests and
excludes writing the log.  Each run adds a new record and keeps the earlier
ones.

A failed or empty suite returns exit status 1.  A run with skipped tests
reports `PASS WITH SKIPS`, meaning some tests did not run.  If the log cannot
be written, the error is shown.  `--log PATH` writes to another log file, and
its folder must already exist.  Timings from different computers or different
test groups should be compared with caution.

### Testing the Wrapper on Different Systems

`test_wrapper.py` requires Bash and skips its tests when Bash is missing.
Running `bash run_sim.sh` works even without execute permission, so one test
runs `./run_sim.sh` directly to confirm the permission is set.  Git Bash
checks the command's behavior on Windows, and a fresh Linux extraction checks
the archive's permissions and the script's first line (`#!/bin/bash`).

## Reference Example Validation

The expected rates below come from the provided reference examples.  The
professor confirmed 50.25% for `naive_dgemm.trace.txt`.  Each row uses its own
listed cache settings, which may differ from the 1 MiB default.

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

### Full-Trace Check

One test in `test_references.py` replays the complete `4MB_4B` trace through a
4096 KB (4 MB), 16-way cache with 64-byte blocks and requires the exact line
`Cache miss rate: 2.08%` (65,536 misses in 3,145,728 accesses).  The same trace
gives 6.25% at the 1 MiB default, so this test catches a mistake in converting
cache sizes.

```bash
python3 run_tests.py test_references
```

The trace is kept out of Git.  The test looks for `4MB_4B` (or `4MB_4`) in the
project folder or in the folder named by the `CACHE_TRACE_DIR` environment
variable.  When the file is absent, the test is skipped and the runner reports
`PASS WITH SKIPS`. Verification of the 2.08% result requires a passing replay
with the full trace available.  When the file is
found, the test prints a line such as
`4MB trace file tested: /path/to/4MB_4B (81,788,928 bytes)` naming the copy it
used.

### Reference Comparison Command

```bash
python3 run_references.py
```

This command checks `bw_mem`, `naive_dgemm`, `naive_dgemm_full`,
`openblas_dgemm`, and `openblas_dgemm_full` one at a time.  It runs
`cache_sim.py` through its command-line interface (CLI), compares the complete
output exactly, and logs one record and the elapsed time for each trace.

To check one trace or use other locations:

```bash
python3 run_references.py bw_mem
python3 run_references.py bw_mem --trace-dir PATH --log PATH
```

Trace names are case-sensitive.  The traces must already be uncompressed, and
by default the command looks for them in its own folder.  A missing file, a
traceback, a wrong rate, extra output, any stderr text, or a nonzero exit
status fails that check.  The remaining checks still run, and the command
exits with status zero only when every selected check passes.

## Diagnostic Reports

`diagnose_trace.py` shows the numbers behind a miss rate.  It uses the same
parser, `run_trace()` loop, and `Cache` class as the simulator.

```bash
python3 diagnose_trace.py naive_dgemm.trace.txt --size-kb 256 --ways 16 \
  --block-size 64 --expected 50.25
```

The report includes:

- valid accesses, hits, misses, skipped records, and write-backs;
- the unrounded miss rate and the simulator's two-decimal result;
- the rate if skipped lines were added to the denominator;
- the displayed rates with one fewer and one more miss;
- an optional expected value, its rounding boundary, and a `MATCH` or
  `DIFFERS` result.

These values show whether a difference comes from rounding, a different
denominator, or a different reading of the trace.  The report comes only from
this diagnostic command; the simulator's output stays one line.

## Running the Experiments

`run_experiments.py` runs the experiments with the same `Cache` class and
trace parser as the simulator.  The graded default configuration (1 MiB,
16-way, 64-byte blocks, LRU) stays the same.

### Step 1. Prepare the Memory Traces

Extract the instructor-provided `memory_traces.zip`, then decompress
`ls.trace.txt.gz` and `gcc.trace.txt.gz`.  Use the complete, uncompressed text
files.  By default, the script looks for these two files in its own folder:

```text
project root/
    cache.py
    cache_sim.py
    trace_parser.py
    run_experiments.py
    ls.trace.txt
    gcc.trace.txt
```

The trace files come from the instructor and are kept out of the repository.
If they are stored elsewhere, use the `--trace` option described in Step 3.

### Step 2. Run the Experiments

Open a terminal in the project root.  If you use a virtual environment,
activate it first (see [Python Environment Setup](#python-environment-setup)).

**Linux or Git Bash**

```bash
python3 run_experiments.py
```

**Windows PowerShell**

```powershell
python run_experiments.py
```

**VS Code**

Select **Terminal -> New Terminal** and use the command for that terminal's
shell.

The default run uses both `ls.trace.txt` and `gcc.trace.txt` and produces 60
rows per trace (120 rows total): 20 configurations for each of the three
replacement policies (LRU, FIFO, and MRU).  The script prints a message as
each trace finishes, then the CSV location, the number of rows written or
appended, and the run timestamp, and finally the assumed hit time and miss
penalty.

### Step 3. Choose Other Traces or an Output File (Optional)

With no options, the script reads `ls.trace.txt` and `gcc.trace.txt` from its
own folder and appends to `experiment_results.csv`.

Use `--output` to keep results in a separate file, or when
`experiment_results.csv` came from an earlier version of the script (see
Step 4).  The output file's folder must already exist.  For example:

```bash
python3 run_experiments.py --output experiment_results_mru.csv
```

Use `--trace` for other traces or traces stored elsewhere, and repeat it for
each file.  Any `--trace` option replaces the default pair.  For example, to select a different trace from the project root:

**Linux or Git Bash**

```bash
python3 run_experiments.py --trace naive_dgemm.trace.txt --output experiment_results_naive.csv
```

**Windows PowerShell**

```powershell
python run_experiments.py --trace naive_dgemm.trace.txt --output experiment_results_naive.csv
```

**VS Code**

Use the Linux/Git Bash or PowerShell command in the integrated terminal.  Put
quotes around paths that contain spaces.  Relative paths start from the
terminal's current folder.

### Step 4. Find and Open the Results

By default, the script writes **`experiment_results.csv`** in the same folder
as `run_experiments.py`, whichever folder the terminal is in.  Open it in VS
Code, Excel, or another program that reads CSV files.  If you used `--output`,
open that file instead.

Each default run adds 120 rows to the end of the CSV and keeps all earlier
rows.  A new or empty file gets a header row first.  The first column,
`run_timestamp`, records the local start time of the run
(`YYYY-MM-DD HH:MM:SS`), and every row from the same run shares it.  Filter or
group by `run_timestamp` to separate runs.

The script writes 30 columns and requires the exact current header in the
same order before appending. A header mismatch, including an older layout,
stops the run before simulation and preserves the existing file.  Rename or delete the older file, or choose another `--output`
path.

### Step 5. Change the Timing Assumptions (Optional)

The assignment gives no hit time or miss penalty, so the script assumes
**1 ns per hit** and a **100 ns miss penalty**.  These are assumed values.  To
use different ones:

```bash
python3 run_experiments.py --hit-ns 2 --miss-penalty-ns 60
```

In Windows PowerShell, use `python` in place of `python3`.  Every row records
the values used (`hit_time_ns` and `miss_penalty_ns`), so each result shows
which assumptions produced it.

## Experiment Methodology

### Experimental Design

The experiments change one factor at a time (OFAT, one-factor-at-a-time)
around a **32 KB, 8-way, 64-byte** baseline.  Every sweep runs once for each
replacement policy the simulator supports (currently LRU, FIFO, and MRU), so
the policies can be compared across every parameter.  Every configuration is
write-back with write allocation.  Cache capacities use 1 KB = 1024 bytes.

| Sweep | Values | Fixed settings | Rows per policy |
| --- | --- | --- | ---: |
| Cache size (number of blocks) | 1, 4, 16, 32, 64, 256, 1024, 8192, 32768 KB | 8 ways, 64 B blocks | 9 |
| Associativity | 1, 2, 4, 8, 16, fully associative | 32 KB, 64 B blocks | 6 |
| Block size | 16, 32, 64, 128, 256 B | 32 KB, 8 ways | 5 |
| **Total per policy** | | | **20** |
| **Total per trace (3 policies)** | | | **60** |

The cache-size sweep also varies the number of blocks.  Block size and ways
stay fixed, so only the block count changes, from 16 blocks at 1 KB to 524,288
blocks at 32,768 KB.  The `total_blocks` and `num_sets` columns record both
values.  The block-size sweep also changes the block count, but it changes
the block size at the same time, so its results reflect both changes
together.

The fully associative configuration has one set with all 512 cache lines
(32 × 1024 / 64).  The baseline appears once in each sweep for each policy,
so the 60 rows include repeated configurations; the `sweep` column shows which
experiment each row belongs to.  To compare policies, match rows with the same
trace, cache size, ways, and block size.  In a direct-mapped cache, all three
policies must give identical results, because each set has only one possible
victim.

### Memory Trace Processing

For each memory trace, the experiment runner:

1. Creates a separate, empty `Cache` object for each valid configuration, each
   with its own geometry, replacement order, dirty bits, and counters.
2. Opens the uncompressed trace and reads it one line at a time.
3. Parses each record once with `trace_parser.parse_line()`, extracting the
   operation and data address.  Malformed records, including negative
   addresses, are counted and skipped before any cache access.
4. Sends each valid access to every cache object in the original trace order.
   Accesses are passed along in groups of 50,000 so that each cache's time can
   be measured separately.  Each cache works out its own block, set, tag, hit
   or miss, replacement order, dirty state, and write-backs.  Every cache sees
   the same accesses, and their results can differ.
5. After the trace ends, collects the exact hit, miss, write-back, and skipped
   counts, calculates the miss rates, and writes one CSV row per
   configuration.
6. Starts the next trace with a new set of empty caches, so contents and
   counters start fresh for every trace.

Reading and parsing each trace once for all configurations saves rereading it
for every cache.  The caches are updated one after another in a single
thread.  Memory use depends on the cache objects and the current parsed-record chunk
(of up to 50,000 valid accesses).  Invalid custom geometries appear as `skipped_invalid`
rows with an explanation.

### Measurements

The main performance measure is the cache miss rate:

```text
valid accesses = hits + misses
miss rate (%)  = misses / valid accesses * 100
```

Skipped records and write-backs are left out of the denominator.  An empty
trace reports a miss rate of zero.  CSV miss rates keep full floating-point
precision, and the exact integer counts are the authoritative measurements.
Write-backs count dirty blocks evicted during the run; dirty blocks still in
the cache when the trace ends are left out.

### Timing Model and Timing Measurements

A memory trace records operation types and accessed addresses. Timing
information comes from explicit assumptions and measurements of the simulator.  The timing columns fall into two groups.

**Assumed model.** The assignment gives no hit time or miss penalty.  The
script assumes a 1 ns hit time and a 100 ns miss penalty unless `--hit-ns` and
`--miss-penalty-ns` set other values:

```text
AMAT (ns)             = hit time + miss rate * miss penalty
estimated memory time = accesses * AMAT
                      = accesses * hit time + misses * miss penalty
```

`amat_ns` is the average memory access time, and `estimated_memory_ms` is the
total in milliseconds.  Both come directly from the miss counts and the two
assumed values. For one trace with fixed assumptions and a positive miss
penalty, they rank configurations in the same order as the miss rate. A zero
miss penalty gives every configuration the same modeled memory time.  They estimate time spent on memory accesses only.
The model uses a constant hit time and miss penalty. Full program timing
requires instruction timing, write-back costs, and geometry-dependent
latencies beyond this model.  Both columns are
blank for a trace with no valid accesses.

**Measured simulator time.** `config_seconds` is the time the Python simulator
spent in one configuration's cache access calls, excluding file reading and
parsing.  It shows how much work each policy or geometry takes for the
simulator.  It describes the simulator itself, and it varies with the computer
and whatever else is running, so compare these values only within one run.

`run_seconds` is the total time for one trace's batch, including cache
creation, file reading, parsing, and simulation.  Every row in that batch
repeats the same value, so it describes the batch as a whole.  Writing the
CSV happens after the timed interval.

### CSV Result Columns

| Column | Description |
| --- | --- |
| `run_timestamp` | Local start date and time shared by all rows in one run |
| `trace_file` | Input trace filename |
| `sweep` | Experiment the row belongs to |
| `cache_size_kb` | Cache capacity in KB |
| `cache_size_bytes` | Cache capacity in bytes |
| `ways` | Number of cache lines per set |
| `associativity` | Readable associativity label |
| `block_size_bytes` | Bytes per cache line |
| `total_blocks` | Number of cache lines (cache size / block size) |
| `num_sets` | Number of sets (total blocks / ways) |
| `replacement_policy` | LRU, FIFO, or MRU |
| `write_policy` | Write-back, write-allocate |
| `status` | `ok` or `skipped_invalid` |
| `accesses` | Number of valid memory accesses |
| `hits` | Number of cache hits |
| `misses` | Number of cache misses |
| `miss_rate_percent` | Miss rate as a percentage, at full precision |
| `writebacks` | Number of dirty-line evictions |
| `skipped_lines` | Number of malformed records |
| `hit_time_ns` | Assumed hit time, in nanoseconds |
| `miss_penalty_ns` | Assumed extra time for a miss, in nanoseconds |
| `amat_ns` | Average memory access time under those assumptions |
| `estimated_memory_ms` | Accesses × AMAT, in milliseconds; an estimate of memory time only |
| `timing_model_note` | Reminder that the model values are assumed |
| `config_seconds` | Measured simulator time in this configuration's cache access calls |
| `config_timing_scope` | What `config_seconds` covers |
| `run_seconds` | Elapsed time for the whole trace batch |
| `timing_scope` | What `run_seconds` covers |
| `batch_configurations` | Number of configurations in the batch |
| `skip_reason` | Explanation of invalid geometry, if any |

### Interpretation and Limitations

Compare miss rates within the same trace and sweep to see the effect of the
factor being tested.  The lowest miss rate found identifies the best
configuration among those tested.  Miss rates and write-back counts leave out
CPU execution time, cache latency, hardware cost, and energy use.  The
`amat_ns` and `estimated_memory_ms` columns are estimates built on assumed
values, and `config_seconds` times the simulator itself.  Their scope is modeled memory-access time or measured simulator time.

Trace records supply an operation and an address for each access.  The simulator treats each valid
record as one access to the cache line that contains its address, including in
the block-size sweep.  This matches the assignment's assumption that each
access stays within one cache line.  With small experimental blocks, a real
access might span two lines. Modeling that case would require access-size
information beyond the supplied record format.

The experiment runner's summaries and CSV output are separate from the
one-line output of `cache_sim.py` and `run_sim.sh`.

## Experiment Results Summary

John reported 600 data rows plus one header in his local
`experiment_results.csv` after five default runs of 120 rows each. The four
uploaded runs have identical hit, miss, and write-back counts, matching a
fresh local verification with the current code. The fifth run is confirmed
by his reported line count; its measurements await independent inspection.  The traces contain
254,651 valid accesses (`ls`, 1 skipped line) and 371,307 valid accesses
(`gcc`, 13 skipped lines).

Miss rates (%) at the 32 KB, 8-way, 64-byte baseline:

| Trace | LRU | FIFO | MRU |
| --- | ---: | ---: | ---: |
| `ls.trace.txt` | 2.19 | 2.41 | 9.48 |
| `gcc.trace.txt` | 1.91 | 2.07 | 7.95 |

Main results:

- **Cache size.**  Under LRU, the miss rate falls from 15.97% (`ls`) and
  11.46% (`gcc`) at 1 KB to 1.60% and 1.30% at 256 KB.  From 1024 KB on, it
  stays at 1.59% and 1.29% for all three policies.  These remaining misses
  are first accesses to each block.
- **Associativity.**  Under LRU, moving from direct-mapped to 2-way gives the
  largest gain (3.16% to 2.52% for `ls`, 2.90% to 2.06% for `gcc`).  Past
  8 ways, the rate changes by less than 0.05 percentage points.  MRU rises
  with associativity, to 53.73% and 54.91% when fully associative.
- **Block size.**  Under LRU, larger blocks lower the miss rate across the
  whole tested range, from 6.34% at 16 bytes to 1.16% at 256 bytes (`ls`)
  and from 5.56% to 0.93% (`gcc`).
- **Replacement policy.**  At the baseline, FIFO misses about 10% more often
  than LRU on `ls` and 8% more often on `gcc`.  MRU misses about 4 times as
  often as LRU on both traces.
- **Write-backs.**  Under LRU, dirty evictions fall from 11,623 (`ls`) and
  12,875 (`gcc`) at 1 KB to zero at 1024 KB and above.
- **Best configuration tested.**  32 KB, 8-way, 256-byte blocks, LRU: 1.16%
  for `ls` and 0.93% for `gcc`.  The study changes one factor at a time, so
  this is the best configuration among those tested.

## Repository and Packaging Notes

- Keep memory traces in the project root when running the documented
  commands, or give explicit trace paths.
- `.gitattributes` keeps LF line endings for `*.sh` files.  Executable
  permission is set separately: Git must record `run_sim.sh` as mode `100755`
  so it runs directly on Linux after checkout.
- `.venv`, `__pycache__`, editor settings, and other generated files stay
  local to each computer.
- `experiment_results.csv` is created by experiment runs and collects every
  run's rows.  Check its `run_timestamp` values to see which runs it contains.
- Keep `experiment_results.csv` closed in Excel while experiments run, and
  build tables and charts in a separate `.xlsx` file.  Saving the CSV from
  Excel can change timestamp formatting and numerical precision. In the
  uploaded first run, `2026-12-07 21:44:55` became `12/7/2026 21:44`, and
  some rates were shortened to eight decimal places. Appending remains
  possible when the exact current header is preserved, but timestamps can
  then contain mixed formats. View the CSV without saving changes, and
  prepare tables and charts in a separate workbook.
