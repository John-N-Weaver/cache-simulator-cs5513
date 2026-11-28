# Cache Simulator

**Authors:** John N. Weaver and Diego Enriquez

---

> [!NOTE]
> **Documentation status: ongoing.** This README is updated as each requirement is completed. Sections marked PLACEHOLDER are not final.

## Project Overview

The Cache Simulator reads a memory trace (one access per line, `0xPC: R|W 0xADDRESS`) and simulates a set-associative cache with configurable blocks (64 bytes by default), true LRU replacement and a write-back policy with dirty bits (write-allocate on write misses). Writes mark blocks dirty; reads never set or clear dirty bits. Malformed trace lines are skipped and counted for debugging, but the count is hidden unless `--show-skipped` is requested. The simulator uses only the Python 3 standard library and prints exactly one line:

```text
Cache miss rate: XX.XX%
```

The required submission configuration is a 1 MB (1,048,576 byte), 16-way cache. Cache size and associativity can be changed with optional flags for experiments.

How the files work together:

```text
run_sim.sh TRACE ──> cache_sim.py ──> run_trace()                (one line at a time)
                                  ├─> trace_parser.parse_line()  (validates one entry)
                                  ├─> cache.Cache.access()       (hit/miss, LRU, dirty bits)
                                  └─> prints "Cache miss rate: XX.XX%"
```

## File Map

| File | Purpose |
|------|---------|
| `run_sim.sh` | Grading wrapper. Takes one argument (the trace path) and runs `cache_sim.py` with the default 1 MB, 16-way cache. Stored with executable permissions (mode 755) in the submission zip so `./run_sim.sh` runs straight after unzipping on Linux. If it ever reports "Permission denied", the bit was lost while copying; restore it once with `chmod +x run_sim.sh`. |
| `cache_sim.py` | Main program and `run_trace()` loop. Reads one line at a time, skips and counts malformed entries, feeds valid accesses to the cache, and prints only the miss rate. Optional `--size-kb`, `--ways`, `--block-size`, and `--show-skipped` flags. |
| `trace_parser.py` | Turns one trace line into `(op, address)`. Raises `ValueError` if the field count, operation, or hexadecimal address is invalid. The unused PC is not validated. |
| `cache.py` | Configurable address math (block offset, set index, tag) and the `Cache` class (true LRU, write-back, dirty bits). `Cache(cache_size, ways, block_size)` accepts byte counts directly for experiments; all three must be positive powers of two. The default block size is 64 B. Writes set dirty bits; reads leave them unchanged. |
| `test_parser.py` | Unit tests for valid records, the three required checks, and the unvalidated PC. |
| `test_cache.py` | Unit tests for address math, configurable size/ways/block size, direct-mapped and fully associative caches, all three REQ-018 corner configurations, the hand-worked Week 13 LRU example, dirty bits, and write-back. Expected hit/miss sequences and final LRU contents are recorded beside the tests. |
| `test_sim.py` | Unit tests for line-by-line processing, exact once-only trace order and hit/miss outcomes (REQ-013), skipped-line counting, and the limited `ValueError`/`IndexError` exception handling. |
| `test_wrapper.py` | Tests for `run_sim.sh`: exactly one trace path reaches Python, a path with spaces from another folder works, and missing or extra arguments are rejected with exit 2. Runs in Git Bash; skipped when bash is unavailable, which is not confirmation. |
| `run_tests.py` | Separate standard-library test runner. Measures each invocation and appends test count, elapsed seconds, environment, and outcomes to the adjacent change log. Does not change grader output. |
| `test_runner.py` | Seven focused checks for measured intervals, append-only history, failures/errors, visible skips, zero tests, log-write errors, and real command-line execution. |
| `run_references.py` | Sequential REQ-025 checks of the five remaining Table 1 traces, exact expected rates, per-trace timing and append-only logging. |
| `test_references.py` | Eight checks for reference configurations, comparisons, timing, failures, selection, real CLI paths, and append-only logs. |
| `diagnose_trace.py` | Diagnostic report for one trace: exact hits, misses, skipped lines, write-backs, the unrounded rate, the alternative denominator, and the rounding boundary. Imports the unchanged parser, `run_trace()` and `Cache`; it never replaces the graded one-line stdout. |
| `test_diagnose.py` | Six checks that the report's counts and rates match hand-calculated traces, that a missing trace stops loudly, and that the real simulator output stays exactly one line. |
| `run_experiments.py` | Separate REQ-028/029 sensitivity runner. Reads each selected trace once for all 20 baseline-held configurations and writes exact counts, full settings and shared batch timing to CSV. Defaults to ls and gcc. |
| `test_experiments.py` | Ten checks for every sweep value, baseline holding, fully associative resolution, invalid rows, hand-counted batch results, CSV round trips, the one-command CLI and unchanged graded stdout. |
| `.gitattributes` | Keeps `run_sim.sh` in Unix (LF) line endings so it runs on Linux. |
| `TODO.md` | Checklist of the handout's requirements. |
| `change_log.md` | Running change log: one dated entry per change set, recording decisions, edits, and verification. |

## Timed Test Runner

Run one small group in Git Bash:

```bash
python3 run_tests.py test_runner
```

This checks the runner itself (seven tests) and appends one record to
`change_log.md` beside `run_tests.py`. No extra installation or Bash timing
prefix is needed. After this small group is confirmed, `python3 run_tests.py`
runs the six default simulator/experiment groups (80 tests). You can select any
existing group, such as `python3 run_tests.py test_wrapper`.

Each invocation records UTC date/time, selected groups, operating system,
Python version, tests run, elapsed wall-clock seconds, and failure/error/skip
counts. It uses the actual unittest result, not parsed terminal text. Counts
refer to test methods, not individual assertions or subtests. Timing includes
test loading and execution but excludes log writing. Different computers and
different groups should not be treated as directly comparable timings.

Records are appended, so failures and reruns do not erase earlier history.
Failed or empty suites return exit status 1. Skips are labelled
`PASS WITH SKIPS`, not full confirmation. A log-write problem raises a visible
error rather than claiming the measurement was saved. `--log PATH` selects a
different log if desired; its parent folder must already exist.

Unit-test runs launched through `run_tests.py` are logged automatically. This runner
does not time large reference traces; use `run_references.py` below. `run_sim.sh` and the simulator's required
one-line stdout are unchanged. README remains ongoing.

## Experiment Automation (REQ-028 and REQ-029)

The mandatory design is one-factor-at-a-time sensitivity analysis, not the
optional 270-run full Cartesian grid. Two parameters stay at the **32 KB,
8-way, 64-byte-block** baseline while the third varies. Fully associative is
resolved to all 512 lines in one set at that baseline.

| Sweep | Values | Fixed parameters |
|---|---|---|
| Cache size | 1, 4, 16, 32, 64, 256, 1024, 8192 and 32768 KB | 8 ways, 64 B blocks |
| Associativity | 1, 2, 4, 8, 16 and fully associative (512 ways) | 32 KB, 64 B blocks |
| Block size | 16, 32, 64, 128 and 256 B | 32 KB, 8 ways |

There are **20 rows per trace**. The baseline appears three times, once per
sweep, and the `sweep` CSV column distinguishes those rows. The default real
traces are `ls.trace.txt` and `gcc.trace.txt`; `1KB_64B`, `4MB_4B` and
`32MB_4B` are synthetic and are not substituted for them.

After this automation group is confirmed, the full default run is:

```bash
python3 run_experiments.py
```

It writes `experiment_results.csv` beside the script, normally with 40 rows
for the two traces. `--trace PATH` selects another trace and can be repeated;
`--output PATH` selects the CSV destination. Each selected trace is read once
and every valid access is sent to all 20 cache objects in trace order. Exact
hits, misses, write-backs and unrounded rates come directly from the caches,
not from rounded simulator output. Invalid custom geometries remain visible
as `skipped_invalid` rows with a reason.

`run_seconds` is the shared elapsed interval for one trace across all 20
configurations, including cache construction, file reading and simulation.
`timing_scope` and `batch_configurations` make that scope explicit; the script
does not invent per-configuration timings. CSV writing is outside the measured
interval. The experiment script prints its own completion summary, while
`cache_sim.py` and `run_sim.sh` retain the required single-line stdout.

Run the ten focused automation checks with
`python3 run_tests.py test_experiments`. Actual ls/gcc sweep results and their
lowest-miss-rate configurations remain later REQ-030/REQ-031 steps.

## Real Reference Checks (REQ-025 and REQ-026)

Current status: 6 of 7 real traces match Table 1. The exception is
`naive_dgemm.trace.txt`: the unchanged Python simulator and a direct local run
of the available CMP$im-derived CRC cache/replacement C++ source both report
1,000,001 accesses, 497,514 hits, 502,487 misses and 50.24864975%, which rounds
to 50.25%, not the table's 50.24%. This is evidence of a reference table,
trace-version or CMP$im-version inconsistency, not a reason to alter correct
cache behavior or truncate output. John approved this as a documented
reference-data exception on 28 Nov 2026. REQ-025 and REQ-026 are therefore
complete with 9 of 10 rates matching exactly and this single disclosed exception.

From Git Bash, rerun the five checks covered by `run_references.py` with one
command:

```bash
python3 run_references.py
```

It runs sequentially: `bw_mem.traces.txt` (4096 KB, 1.56%),
`naive_dgemm.trace.txt` (256 KB, 50.24%), `naive_dgemm_full.trace.txt`
(256 KB, 49.37%), `openblas_dgemm.trace.txt` (256 KB, 8.30%), and
`openblas_dgemm_full.trace.txt` (256 KB, 7.50%). All use 16 ways and
64-byte blocks. Previously confirmed ls and gcc are not rerun.

Each check launches the actual unchanged `cache_sim.py` with Python, prints
REQ-025 PASS or FAIL with expected/observed output and elapsed seconds, and
immediately appends one trace-check count and its measured duration to the
adjacent `change_log.md`. Timing includes process startup and simulation,
not log writing. The final summary counts passes and failures; exit status
is 0 only if every selected check passes. Missing files, tracebacks, wrong
rates, extra output, or nonzero exits fail without hiding stderr. Later
checks continue after a simulation failure. Log-write errors stop visibly.

To keep a small group, select one reference: `python3 run_references.py bw_mem`.
Trace files default to the folder beside the script, not a memory_traces folder.
`--trace-dir PATH` and `--log PATH` allow other locations; log parents must exist.
Names are case-sensitive and compressed files must already be extracted.
Run the eight runner tests separately with `python3 run_tests.py test_references`.
Tiny test fixtures verify the runner, not the actual Table 1 trace results.

## Explaining a Rate Difference (diagnose_trace.py)

Table 1 rates are two decimals, so a 0.01-percentage difference can come from
one access in tens of thousands, or from a denominator choice such as whether
skipped lines count. `diagnose_trace.py` prints the numbers behind a rate
instead of guessing:

```bash
python3 diagnose_trace.py naive_dgemm.trace.txt --size-kb 256 --ways 16 \
  --block-size 64 --expected 50.24
```

The report lists valid accesses with hits and misses, skipped lines,
write-backs, the unrounded rate to eight decimals, the value the simulator
actually prints, the rate if skipped lines also counted as accesses, and what
one fewer or one more miss would print. With `--expected`, it also shows the
rounding boundary between the expected value and its neighbour and reports
MATCH or DIFFERS.

This tool reads the trace with the same parser, the same `run_trace()` loop and
the same `Cache` the grader runs, but it is a separate program: `run_sim.sh`,
`cache_sim.py`, `cache.py` and `trace_parser.py` are untouched, and the
simulator's required single-line stdout is unchanged. Run its six checks with
`python3 run_tests.py test_diagnose`.

The reference-check update ZIP intentionally omits `change_log.md` so replacing
the supplied files preserves your local automatic timing history. The separate
versioned log is a shared record, not a replacement for your local log.
No timing or reference-report code is imported by the grading entry point.

## Trace Parsing and Error Handling

`run_trace()` passes each line to `parse_line()` inside a `try` block. The parser checks exactly three things from REQ-007: there are three fields, the second field is `R` or `W`, and the third field is a hexadecimal integer. **REQ-027 confirmed this final rule against all ten Table 1 traces.** The PC remains unvalidated because it has no role in cache lookup or placement, and stricter validation produced no better reference match.

The loop catches only `ValueError` and `IndexError` raised by `parse_line()`. It increments `skipped_lines` and continues without sending that entry to the cache. `run_trace()` returns the count, and `main()` prints it only when `--show-skipped` is supplied.

### How Errors Are Handled

| Error | Handling |
|-------|----------|
| Malformed line | Parsing `ValueError` or `IndexError` is caught; the line is counted and skipped. |
| Missing trace | `FileNotFoundError` stops the program with a traceback and exit status 1. No miss rate is printed. |
| File permissions or read failure | `PermissionError` or another `OSError` propagates with a traceback. No miss rate is printed. |
| Decoding problem | `UnicodeDecodeError` stops processing with a traceback. The file uses the platform's default text encoding and strict decoding, not replacement or ignored bytes. |
| Programming error | Unexpected exceptions propagate with a traceback rather than being hidden as malformed input. |
| Missing command-line argument or invalid integer flag | `argparse` prints usage and an error to stderr, then exits with status 2. |
| Invalid cache configuration | `ValueError` from cache construction propagates with a traceback. |

The catch surrounds only parsing. Reading the next line and `cache.access()` are outside it. Therefore, even though `UnicodeDecodeError` inherits from `ValueError`, a decoding failure is not counted as a skipped line. A programming bug that raises `ValueError` or `IndexError` inside the parser would still be caught, so this boundary cannot distinguish every possible parser bug from malformed input.

Fatal simulation errors retain Python's existing traceback behavior, exit nonzero, and produce neither a miss rate nor a successful skipped-line report. The file is closed by the `with open(...)` block when processing finishes or an exception leaves the block.

### Final Incorrect-Entry Calibration (REQ-027)

Three handling choices were compared through the real parser and cache on all
seven real traces: the current rules, adding skipped lines to the denominator,
and additionally requiring a hexadecimal PC with a trailing colon. The three
synthetic traces were also checked and contain no malformed records or
PC-only rejections.

| Real trace | Malformed lines skipped | Extra records rejected by strict PC checks | Printed rate under all three choices |
|---|---:|---:|---:|
| bw_mem | 3 | 1 | 1.56% |
| ls | 1 | 0 | 2.17% |
| gcc | 13 | 0 | 1.89% |
| naive_dgemm | 0 | 0 | 50.25% (approved exception) |
| naive_dgemm_full | 1 | 0 | 49.37% |
| openblas_dgemm | 0 | 0 | 8.30% |
| openblas_dgemm_full | 1 | 0 | 7.50% |

Including skipped lines in the denominator changed no printed two-decimal
rate, but that alternative was not selected: a malformed record is not a valid
memory access and has no hit/miss outcome. Strict PC validation rejected one
extra bw_mem record but changed neither misses nor the printed rate. It cannot
explain the naive_dgemm exception, which has zero skipped lines and zero
PC-only rejections. The final rule is therefore to skip malformed entries,
exclude them from the denominator, and leave the unused PC unvalidated. This
preserves every non-exception Table 1 result and the logical REQ-016 definition.

### Optional Skipped-Line Report

From the project folder, where the trace files also live:

```powershell
python3 cache_sim.py ls.trace.txt --size-kb 32 --show-skipped
```

The miss rate is still the only stdout line. The additional `Skipped lines: N` message is written to stderr (the diagnostic output stream). Both normally appear in the terminal. Without `--show-skipped`, no count is printed. `run_sim.sh` remains unchanged and uses only the trace path and default settings for grading.

To save the count separately:

```powershell
python3 cache_sim.py ls.trace.txt --show-skipped 2> skipped.txt
```

`skipped.txt` receives diagnostics, including any traceback if the run fails. This option never changes which accesses are simulated or the calculated miss rate.

## Small Trace-Order Check (REQ-013)

`test_each_valid_entry_runs_once_in_trace_order` in `test_sim.py` sends a short
text trace through the real parser, trace loop, and cache. An observation log
records each memory address, operation, and hit/miss result without changing
the cache's behavior or printing anything during simulation.

Configuration: 128 B cache, 2-way, 64 B blocks, one set. A is block 0, B is
block 1, and C is block 2. The trace includes two malformed lines between
valid entries; they are skipped without affecting contents or recency.

| Valid entry | Operation and address | Hand-checked result | Reason |
|---|---|---|---|
| 1 | R 0x01 (A) | Miss | Empty cache |
| 2 | W 0x40 (B) | Miss | B fills the second line and becomes dirty |
| 3 | R 0x3f (A) | Hit | Same block as 0x01; A becomes most recent |
| 4 | R 0x80 (C) | Miss | B is least recent and is evicted |
| 5 | R 0x40 (B) | Miss | B must be loaded again; A is evicted |

Expected: exactly 5 accesses, 1 hit, 4 misses, 2 skipped lines, and 1
write-back. Final LRU-to-MRU order is C, B. The test checks the entire
address/operation/result sequence, not just totals, so dropped, duplicated,
or reordered accesses cannot pass unnoticed.

Run from the project folder in bash:

```bash
python3 test_sim.py -v
```

This group reviews REQ-013 only. The full REQ-014, REQ-015, REQ-016, and
remaining REQ-017 reviews stay in later small groups. README remains ongoing.

## True LRU Review (REQ-014)

**Review status: complete, confirmed by John's 28 passing tests.** No cache
logic changed. Every set stores all its cached tags in exact LRU-to-MRU
order (least to most recently used), rather than an approximate ranking.
Both read hits and write hits move the accessed tag to the newest end.
A missed block is inserted at the newest end after evicting the oldest
tag only if that set is full. Other sets keep their own recency unchanged.

The following hand-checked cases are protected in `TestLRU`:

| Case | Expected result | Why it matters |
|---|---|---|
| Two ways: A, B, A, C | Miss, miss, hit, miss; final order A, C | Reusing A protects it, so B is evicted. FIFO would evict A. Checked separately for a read hit and a write hit on A. |
| Four ways: A, B, C, D, A, E, F | Miss, miss, miss, miss, hit, miss, miss; final order D, A, E, F | Each inserted block is newest; successive misses evict B then C. The test checks order after every access. |
| Two sets: fill A/B in set 0 and X/Y in set 1; reuse A and X, then insert C and Z | B is evicted only from set 0; Y only from set 1 | Hits and evictions must not affect another set's contents or recency. |

The existing Week 13 A, B, C, D, E, B, F test also passes, ending in
LRU-to-MRU order D, E, B, F. No permanent physical way numbers are needed:
the tags and exact recency order determine the correct replacement victim.

Run from the project folder in bash:

```bash
python3 test_cache.py -v
```

Expected: 28 tests and `OK`. REQ-015, REQ-016, and the remaining REQ-017
review remain separate later groups. Documentation remains ongoing.

## Write-Back Review (REQ-015)

**Review status: complete, confirmed by John's 31 passing tests.** Existing
write-back logic needed no behavior changes. A write hit marks the cached
line dirty; a write miss loads a dirty line (write-allocate). Neither writes
back that incoming line immediately. A read never sets or clears a resident
line's dirty bit. When LRU evicts a dirty line, `writebacks` increases once;
evicting a clean line does not increase it. Replacement lines get their own
dirty bit, so a read-loaded line does not inherit its victim's dirty state.

The trace provides no data values. The simulator therefore models pending
modifications with dirty bits and memory-write events with a counter, not
actual memory contents. Several writes to the same resident line result in
one write-back when it is evicted. There is no added end-of-trace flush:
dirty lines still resident are not counted as evictions.

`TestWriteBack` includes these hand-checked cases (A/B/C/D are consecutive
64-byte blocks):

| Configuration and sequence | Hits/misses | Cumulative write-backs after each access |
|---|---|---|
| Two ways: R A, W A, W A, R A, R B, R C | M, H, H, H, M, M | 0, 0, 0, 0, 0, 1 |
| One line: W A, W B, W B, R C | M, M, H, M | 0, 1, 1, 2 |
| Two ways: W A, R B, R A, R C, R D | M, M, H, M, M | 0, 0, 0, 0, 1 |

The last case verifies that dirty A is not written back while clean B is
the LRU victim. A is written back only when the next miss actually evicts it.
Existing tests separately protect write-miss dirty marking, write-hit dirty
marking, clean reads, preservation of dirty bits on reads, and dirty versus
clean eviction.

Run from the project folder in bash:

```bash
python3 test_cache.py -v
```

Expected: 31 tests and `OK`. REQ-016 and the remaining REQ-017 review stay
in later groups. The required one-line output and defaults remain unchanged.

## Miss-Rate Review (REQ-016)

**Review status: complete, confirmed by John's 14 passing tests.** Existing
calculation needed no behavior changes. `Cache.miss_rate()` returns
`misses / (hits + misses)` as an unrounded fraction. Both reads and writes
are simulated accesses. Skipped lines and write-back events are not extra
accesses and therefore do not enter the denominator. The command-line
entry point alone multiplies the fraction by 100 and prints two decimals.

Five tests in `TestMissRate` run short traces through the actual parser,
trace loop, and cache:

| Case | Access counts | Fraction | Percentage shown |
|---|---|---|---|
| One line: W A, R A, W B, with one dirty eviction | 1 hit, 2 misses | 2/3, unrounded | 66.67% |
| R A, W A, plus three malformed lines | 1 hit, 1 miss | 1/2 | 50.00% |
| One line: R A, R B, R C | 0 hits, 3 misses | 1 | 100.00% |
| Four accesses within A, including a write | 3 hits, 1 initial miss | 1/4 | 25.00% |
| Empty trace or entirely malformed trace | 0 hits, 0 misses | Existing convention: 0.0 | 0.00% |

A cold cache's first valid access misses, so repeated accesses to one block
are not an all-hit trace. For zero valid accesses the mathematical ratio
is undefined (0/0). The simulator already returns 0.0 in that case to avoid
division by zero; this review preserves and documents that convention,
rather than introducing a new assignment requirement.

Run from the project folder in bash:

```bash
python3 test_sim.py -v
```

Expected: 14 tests and `OK`. REQ-017 is now complete, and REQ-027 has confirmed
this denominator choice against all Table 1 traces. README remains ongoing;
required defaults and one-line output are unchanged.

## Corner-Case Configuration Review (REQ-018)

**Test status: confirmed by John's 17 passing tests.** The three
required configurations already had direct cache tests in `test_cache.py`.
Three additional `TestCornerCaseTraces` tests in `test_sim.py` now feed each
case through an actual temporary text file, the real parser, `run_trace()`,
and the unchanged cache. A test-only recorder checks every address and
hit/miss result, rather than just final counts. Temporary traces are removed
automatically and are not included in the download.

All accesses below are reads. M means miss and H means hit. Final tag order
is least to most recently used.

| Cache / ways / block | Memory addresses (hex) | Hand-checked outcomes | Final state |
|---|---|---|---|
| 64 B / 1 / 16 B | 00, 10, 00, 40, 00, 10 | M, M, H, M, M, H | Four sets; set 0 tag 0, set 1 tag 0; sets 2/3 empty. 2 hits, 4 misses. |
| 128 B / 8 / 16 B | 00, 10, 20, 30, 40, 50, 60, 70, 00, 80, 00 | Eight M, H, M, H | One set, zero index bits; tags 2, 3, 4, 5, 6, 7, 8, 0. 2 hits, 9 misses. |
| 64 B / 1 / 64 B | 00, 3f, 40, 00, 40 | M, H, M, M, M | One set, zero index bits, one line; tag 1. 1 hit, 4 misses. |

Each trace has zero skips and zero write-backs. The first case exposes set
conflicts, the second tests pure tag comparison and LRU with no index bits,
and the third checks offsets within one block and single-line replacement.
No production code or required defaults changed.

Run from the project folder in bash:

```bash
python3 test_sim.py -v
```

John confirmed this group with 17 passing tests. The additional REQ-017
integration check and its current status are documented below. README
remains ongoing.

## Week 13 Integration Check (REQ-017)

**Review status: complete, confirmed by John's 18 passing tests.** Existing
tests already cover block identification, direct-mapped/fully associative
placement, and exact LRU replacement. One additional test,
`test_week_13_lru_example_through_text_trace`, checks the lecture example
through a temporary text file, the actual parser, `run_trace()`, and the
unchanged cache. It records each address, hit/miss result, and recency order.

Configuration: 256 B cache, four ways, 64 B blocks, one set. All operations
are reads. The PC values differ and are not used for cache placement.

| Access | Memory address | Result | LRU-to-MRU contents |
|---|---|---|---|
| A | 0x000 | Miss | A |
| B | 0x040 | Miss | A, B |
| C | 0x080 | Miss | A, B, C |
| D | 0x0c0 | Miss | A, B, C, D |
| E | 0x100 | Miss | B, C, D, E |
| B | 0x040 | Hit | C, D, E, B |
| F | 0x140 | Miss | D, E, B, F |

Expected: 1 hit, 6 misses, zero skips and zero write-backs. Final tag order
is 3, 4, 1, 5, corresponding to D, E, B, F (least to most recent). Reversed,
this is the lecture's F, B, E, D order. The simulator stores set contents
and recency rather than permanent physical way numbers. The new test checks
every intermediate order as well as the final one.

REQ-017 evidence now includes identification/placement tests, the direct
Week 13 replacement test, and its text-trace counterpart. REQ-018's
dependency is therefore satisfied, confirmed by John's passing integration
test. This does not complete later large-trace or experiment
requirements. No production code or output behavior changed.

Run from the project folder in bash:

```bash
python3 test_sim.py -v
```

Expected: 18 tests and `OK`. README remains ongoing.

## Exact Output Review (REQ-019)

**Review status: complete, confirmed by John's 19 passing tests.** The
existing simulator output already satisfies REQ-019; no production code,
wrapper behavior, defaults, or parsing rules changed.

`test_required_output_is_one_line_with_two_decimal_places` runs the actual
Python command-line program with a temporary trace and no optional flags.
Reads at 0x00, 0x00, then a write at 0x40 produce miss, hit, miss: two misses
in three valid accesses. The unrounded fraction 2/3 becomes 66.67% only at
output. Exact stdout equality requires:

```text
Cache miss rate: 66.67%
```

The test also requires one terminating newline, no extra stdout text,
empty stderr, and exit status 0. The final period in prose examples is not
part of the required output. Existing tests continue checking 50.00% and
33.33%, hidden skipped counts, and optional diagnostics on stderr. Fatal
error handling remains unchanged. This group does not review REQ-020
through REQ-027 or collect large-trace results.

Run from the project folder in bash:

```bash
python3 test_sim.py -v
```

Expected: 19 tests and `OK`. README remains ongoing.

## Grading Wrapper Review (REQ-020)

**Review status: complete, confirmed by John's three passing wrapper tests.**
`run_sim.sh` runs `python3` with exactly one trace path and no configuration
flags. Its existing quoting preserves spaces in the path; it locates the
Python module beside the script even when called from another folder.
`exec` passes Python's output and exit status through unchanged.

Previously, extra arguments were silently ignored and a missing argument
became an empty filename. REQ-020 says the wrapper accepts only one
parameter, so it now rejects both cases with exit status 2, empty stdout,
and `Usage: run_sim.sh TRACE_FILE` on stderr. Successful runs still print
only the required miss-rate line. Simulator error tracebacks are unchanged.

`test_wrapper.py` contains three tests: a trace path with spaces from
another working folder produces exactly 66.67%; no argument is rejected;
and extra arguments, including size flags, are rejected. The tests invoke
bash explicitly so executable-permission review remains in REQ-021.
If Bash is unavailable, the tests are skipped, which is not confirmation.

Run this one command from the project folder in **Git Bash**, not PowerShell:

```bash
python3 test_wrapper.py -v
```

Bash is required because the tests launch the real Bash wrapper. Stay in
Git Bash for our tests; PowerShell can launch Python, but does not directly
execute `.sh` files as Bash scripts.

John's diagnostics showed that Git Bash was found correctly, but could
not open `D:/Git/.../run_sim.sh`. Merely changing backslashes to forward
slashes did not fix that path. Running `bash ./run_sim.sh` through Python
did reach the wrapper and correctly returned exit 2 and its usage message.

The tests now copy the four unchanged entry files (`run_sim.sh`,
`cache_sim.py`, `cache.py`, and `trace_parser.py`) to a temporary folder.
They launch `bash ../run_sim.sh` from a separate `working folder` inside
it. This avoids absolute drive-letter paths while preserving the check
that the wrapper finds its Python module from another working folder.
The trace filename still contains spaces. The cleanup remains best-effort
on Windows; a locked temporary folder may be left in the system temp area.
Exit-status assertion failures now include stderr so a launch error is
visible rather than just showing exit 127. John confirmed all three tests
passed on Windows in Git Bash.

The REQ-020 group had three tests. REQ-021 adds the direct-execution check
below, bringing the current wrapper suite to four tests.

## Executable Wrapper Review (REQ-021)

**Review status: direct execution confirmed by John's four passing tests.**
The separate Git execute-bit check remains for final packaging.
The existing wrapper already starts with `#!/bin/bash`, uses LF line
endings, and is stored in the download with Unix mode 755. The existing
`.gitattributes` rule `*.sh text eol=lf` preserves LF during Git checkout;
it does not set execute permissions. No production code changed.

The new test executes `./run_sim.sh` through a Bash command, not
`bash run_sim.sh`. It uses unchanged copies of the actual entry files and
does not run chmod to repair them. A real three-access trace must produce
exactly `Cache miss rate: 66.67%` plus newline, empty stderr, and exit 0.
On Linux, this exercises both execute permission and the shebang.

John's initial new-test run reached Python but supplied an empty trace
argument; the previous three tests still passed. His manual command
`./run_sim.sh ls.trace.txt` then succeeded with 1.59%, confirming direct
execution works on his computer. The test now writes a temporary LF command
file containing `exec ./run_sim.sh "working folder/direct trace.txt"`.
Bash reads that command file instead of receiving quoted code via `-c`.
This avoids the argument loss while still executing the actual wrapper
directly. The helper exists only in the temporary test area, not the zip.

Filename-handling audit: the filename must reach the simulator unchanged.
The wrapper quotes "$1"; Python's command-line parser passes the filename
directly to open(); native Python tests use an argument list; the existing
wrapper tests pass separate arguments; and file-based integration tests
open Path objects without a shell. All these code paths were read. The
parser and cache receive lines and memory addresses, not trace filenames.
Only the new direct-test launch showed the empty-argument problem and was
changed. A native Python test now also checks a spaced folder and filename.
There are no screens, background jobs, or database functions in this
simulator package. run_experiments.py is a future file, not implemented yet.

The download is also checked after a fresh Linux unzip with no chmod:
mode 755 must survive extraction and direct invocation must succeed.
Git Bash on Windows confirms that the command works there, but does not
prove Unix permissions will survive a later Windows copy or repackaging.
Use this supplied zip's preserved permissions; Windows built-in compression
must not be relied on for the final Unix execute bit.

For John's separate repository, Git's recorded execute bit has not been
verified here. When committing from Windows, the requirement's command
`git update-index --chmod=+x run_sim.sh` records it in Git before committing.
On Linux, `chmod +x run_sim.sh` restores a lost filesystem execute bit.
Neither command activates a Python virtual environment.

Run this one command from the project folder in Git Bash:

```bash
python3 test_wrapper.py -v
```

The REQ-021 group had four tests. REQ-022 adds one wrapper configuration
check, bringing the wrapper suite to five tests. README remains ongoing.

## Graded Configuration and Reference Blocks (REQ-022 and REQ-023)

**Review status: verified locally; awaiting John's test results.**
The existing code already uses the required configuration. No production
file, default, parser rule, cache policy, or wrapper behavior changed.

| Setting | Graded value | Evidence |
|---|---|---|
| Capacity | 1 MiB = 1,048,576 bytes | main() constructs the real cache with 1024 KB times 1024 |
| Associativity | 16 ways | Constructor observation and a full 16-line set |
| Replacement | True LRU | Reusing tag 0 protects it; the next miss evicts tag 1 |
| Write policy | Write-back | Dirty resident tag 0 has zero write-backs until eviction, then exactly one |
| Block size | 64 bytes | Byte 0x3f shares block 0; byte 0x40 starts block 1 |

Four tests in `TestGradedConfiguration` exercise the actual command-line
entry point, parser, trace loop, and real Cache. A test-only observer records
the constructor arguments and resulting cache so these details need not be
printed. It does not replace the cache logic. No flags are used for the
graded-default checks.

A fifth new test exercises the actual wrapper with 20 colliding accesses,
no flags, and a spaced trace filename. It checks 18 misses and two hits via
the exact output `Cache miss rate: 90.00%`, empty stderr, and exit 0.

For REQ-023, the short boundary trace runs with each distinct Table 1
capacity: 1 KB, 4 MB (4096 KB), 32 KB, and 256 KB. Reference commands
explicitly use `--ways 16 --block-size 64`; experimental block sizes remain
available but must not be used for Table 1 comparisons. Reference sizes
are supplied through Python, not the single-argument grading wrapper.

These checks verify configuration independently of the large reference runs.
REQ-024 through REQ-027 are now complete: all ten Table 1 traces ran, nine
rates match exactly, and naive_dgemm is John-approved as the sole reference-data
exception.

After downloading and replacing files, run this one command in Git Bash:

```bash
python3 -m unittest test_sim test_wrapper -v
```

Expected: 29 tests and `OK`, none skipped (24 simulation and five wrapper).
README remains ongoing.

## Python Environment Setup

Run the Cache Simulator in a Python virtual environment to keep its dependencies separate from other projects to prevent possible package conflicts.  
Create a separate virtual environment on each computer.  Due to  differences in operating systems, configurations, and installation paths, virtual environments may be incompatible between computers.


### Step 1. Verify the Python Version

Confirm that Python is installed and that the version is appropriate for the project.  The recommended development version is **Python 3.14.10**.

**Linux**

```bash
python3 --version
```

**Windows (PowerShell)**

```powershell
python --version
```

**VS Code (Linux or Windows)**

1. Open VS Code.
2. Select **Terminal → New Terminal**.
3. Run the Linux or Windows command above for your operating system.

**If Python is not installed or an older version is reported:**

1. Download Python 3.14 for your operating system from the [official Python downloads page](https://www.python.org/downloads/) and install it.
2. Close and reopen the terminal.
3. Repeat the version-check command to verify the installation.

> [!NOTE]
> You do not need to uninstall older versions of Python.

### Step 2. Create a Virtual Environment

From the project's root directory, create a virtual environment in a folder named `.venv`.  In this command, `-m venv` runs Python's built-in virtual environment module, and `.venv` names the folder that will hold the project's own Python interpreter and installed packages.

**Linux**

```bash
python3 -m venv .venv
```

**Windows (PowerShell)**

```powershell
python -m venv .venv
```

**VS Code (Linux or Windows)**

1. Select **File → Open Folder** and open the Cache Simulator project folder.
2. Select **Terminal → New Terminal**.  The terminal opens in the project's root directory.
3. Run the Linux or Windows command above for your operating system.

### Step 3. Activate the Virtual Environment

From the project's root directory, activate the virtual environment.  Activation tells the terminal to use the project's Python interpreter and installed packages.

**Linux**

```bash
source .venv/bin/activate
```

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\Activate.ps1
```

**VS Code (Linux or Windows)**

1. Press `Ctrl + Shift + P` to open the Command Palette.
2. Select **Python: Select Interpreter**.
3. Choose the interpreter located in the project's `.venv` folder.
4. Select **Terminal → New Terminal**.
5. If the new terminal prompt does not begin with `(.venv)`, run the Linux or Windows activation command above.

> [!NOTE]
> Selecting an interpreter and activating a terminal are separate actions.  VS Code activates the selected environment in new terminals automatically when the Python extension is installed and terminal environment activation is enabled.

#### Verify Activation

**Linux**

Confirm that the terminal prompt begins with `(.venv)`.

```text
(.venv) user@computer:~/cache-simulator-cs5513$
```

Check the Python version.

```bash
python --version
```

Check the interpreter's location.  The reported path should point to the project's `.venv` directory.

```bash
python -c "import sys; print(sys.executable)"
```

**Windows (PowerShell)**

Confirm that the terminal prompt begins with `(.venv)`.

```text
(.venv) PS C:\Projects\cache-simulator-cs5513>
```

Check the Python version.

```powershell
python --version
```

Check the interpreter's location.  The reported path should point to the project's `.venv` directory.

```powershell
python -c "import sys; print(sys.executable)"
```

**VS Code (Linux or Windows)**

1. Select the integrated terminal opened during activation.
2. Confirm that the terminal prompt begins with `(.venv)`.
3. Run the Linux or Windows commands above for your operating system.



### Step 4. Install Project Dependencies

> [!IMPORTANT]
> **PLACEHOLDER:** This section will be updated when the Cache Simulator's required Python packages have been finalized.

> [!NOTE]
> Required external Python packages will be listed in the `requirements.txt` file in the project's root directory. 
> The command is the same on Linux and Windows.

**Linux or Windows (PowerShell)**
```shell
python -m pip install -r requirements.txt
```

**VS Code (Linux or Windows)**

1. Select **Terminal → New Terminal**.
2. Confirm that the terminal prompt begins with `(.venv)`.
3. Run the command above.

> [!WARNING]
> Wait to run this command until a `requirements.txt` file has been added to the repository.  If the Cache Simulator uses only Python's standard library, this step will be unnecessary.

### Step 5. Run the Cache Simulator

**Linux (grading environment)**

From the project folder, where the trace files also live:

```bash
./run_sim.sh ls.trace.txt
```

This is the exact command the grader runs. It uses the required configuration: 1 MB, 16-way, true LRU, write-back. The output is a single line, for example `Cache miss rate: 1.59%`.

If `./run_sim.sh` reports "Permission denied", the executable bit was lost while the files were being copied. Restore it once with `chmod +x run_sim.sh`.

**Windows (PowerShell)**

PowerShell cannot run `.sh` files. Run the simulator directly, which is exactly what the wrapper does:

```powershell
python3 cache_sim.py ls.trace.txt
```

**VS Code (Linux or Windows)**

Open a Git Bash terminal (choose it from the dropdown next to the **+** in the Terminal panel) and run the grading command:

```bash
./run_sim.sh ls.trace.txt
```

In a PowerShell terminal, use the direct `python3 cache_sim.py` command above instead.

### Step 6. Deactivate the Virtual Environment

In the terminal where the virtual environment is active, deactivate it.  The command is the same on Linux and Windows, and the `(.venv)` prefix disappears from the terminal prompt afterward.

**Linux or Windows**
```shell
deactivate
```

**VS Code (Linux or Windows)**

1. Select the integrated terminal whose prompt begins with `(.venv)`.
2. Run the command above.

> [!NOTE]
> Deactivation returns the terminal to the computer's default Python installation, which helps prevent accidentally installing another project's packages into the Cache Simulator's environment.  The virtual environment, its installed packages, and all project files remain in place for future use.

> Deactivation is optional.  It is recommended when switching between projects in the same terminal and unnecessary when closing the terminal or exiting VS Code.

### Step 7. Resuming Work in the Virtual Environment

The virtual environment remains in the project's `.venv` folder after closing the terminal, exiting VS Code, or shutting down the computer.  It does not need to be recreated unless it is deleted, becomes unusable, or must be rebuilt, and previously installed packages remain available.

When returning to the project, activate the virtual environment again.

**Linux**

Open a terminal in the project's root directory and enter:

```bash
source .venv/bin/activate
```

**Windows (PowerShell)**

Open PowerShell in the project's root directory and enter:

```powershell
.\.venv\Scripts\Activate.ps1
```

**VS Code (Windows or Linux)**

1. Open the Cache Simulator project in VS Code.
2. Select **Terminal → New Terminal**.
3. Check whether the terminal prompt begins with `(.venv)`.
4. If the environment is not active, use the appropriate Linux or Windows activation command from Step 3.

> [!NOTE]
> **Verifying the Active Environment**
>
> To verify which Python interpreter is being used, enter:
>
> ```shell
> python -c "import sys; print(sys.executable)"
> ```
>
> The reported executable path should point to the project's `.venv` directory.  Checking `python --version` alone does not confirm that the virtual environment is active because the global and virtual environments may use the same Python version.
---
