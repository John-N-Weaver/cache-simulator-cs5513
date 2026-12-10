# change_log.md

Course:      CS 5513 - Computer Architecture - Team 1

Project:      Cache Simulator

Authors:      John N. Weaver and Diego Enriquez

GitHub:       <https://github.com/John-N-Weaver/cache-simulator-cs5513>

Created:      Nov 27, 2026

Last updated: Dec 1, 2026

This append-only record preserves project decisions, file changes, and
verification evidence. Earlier entries remain historical records; current
source documentation follows the professional terminology and file-header
conventions introduced on Nov 29, 2026.

# Cache Simulator - Running Change Log

## Change Set 1 (REQ-001 and REQ-002), 27 Nov 2026

### Decisions

- Teaching explanations stay in chat; code comments explain the "why".
- README documentation is marked ongoing and will be updated as requirements are completed.

### REQ-001: Write the simulator in Python 3

- Deleted the empty file `cache_sim.py`.
- Renamed `cachesim.py` to `cache_sim.py`.
- Updated every `cachesim.py` reference to `cache_sim.py` (docstring, usage line, `run_sim.sh` comments and command).

### REQ-002: Document the code thoroughly

- README: added a documentation-status note (ongoing), a Project Overview with a flow diagram, and a File Map table; marked Step 5 placeholder as ongoing.
- `cache_sim.py`: full module docstring (usage, why defaults matter for grading, exit behaviour); named constants for default size and ways; why-comments for KB units, line-by-line reading, skipping bad lines and the exact output format; removed the "what" comment on `if __name__ == "__main__"`.
- `test_parser.py`: header explains which handout rules are protected; each test and each bad-line case is commented with why it is included; reformatted with blank lines.
- `test_cache.py`: header maps each test group to its requirement and explains the tiny test caches; class docstrings and a why-comment on every test.
- `trace_parser.py` and `cache.py`: replaced "what" comments (split(), int(x, 16), counters, hit/miss banners) with "why" comments (spacing tolerance, try/except per handout, optional 0x prefix, OrderedDict for true LRU, write-allocate confirmed by reference miss rates).
- `run_sim.sh`: added why only "$1" is forwarded, why the script locates itself, and why `exec` is used.

### Verification

- test_parser.py: 3 tests OK. test_cache.py: 15 tests OK.
- 1KB_64B at 1 KB = 50.00%; ls at 32 KB = 2.17%; gcc at 32 KB = 1.89% (all match handout).
- run_sim.sh: ls = 1.59%, 1KB_64B = 50.00%; no Windows line endings.

### Open items noted

- README still recommends Python 3.14.10 and has a requirements.txt step (not changed in this set).

## Change Set 2 (REQ-003 through REQ-007), 28 Nov 2026

### Decisions and explanations

- REQ-003 keeps the existing loud-failure behaviour: file and configuration errors stop the program with a nonzero exit status and no miss-rate line. A shorter one-line error was discussed but not implemented.
- REQ-005 has a reminder in `TODO.md`, the parser documentation, and the README to re-evaluate parsing and PC validation when REQ-027 is reviewed.
- REQ-007 now uses only its three specified checks: exactly three fields, `R` or `W`, and a hexadecimal memory address. The unused PC is no longer checked for a colon or valid hexadecimal, because rejecting an otherwise usable access could change the access count and miss rate.

### REQ-006: Identify reads and writes

- Clarified in `cache.py`, `test_cache.py`, and the README that writes mark blocks dirty, while reads never set or clear dirty bits.
- Added a test proving that a read hit preserves an existing dirty bit so a pending write-back is not lost.

### REQ-007: Skip incorrect trace entries

- `trace_parser.py`: malformed records now raise `ValueError` instead of returning `None`.
- `cache_sim.py`: added `run_trace()`, which processes one line at a time, catches only `ValueError` and `IndexError`, skips malformed entries without simulating them, and returns a skipped-line count.
- The skipped-line count remains available for tests and debugging but is not printed, preserving the exact required stdout.
- Unexpected exceptions still stop the simulator so genuine bugs are not hidden as bad trace input.
- Added `test_sim.py` with tests for valid/skipped counts, the required `IndexError` path, and propagation of unexpected errors.
- Updated parser tests for raised exceptions and the decision not to validate the PC.

### Documentation

- Updated module docstrings and why-comments in `trace_parser.py`, `cache_sim.py`, and `cache.py`.
- Updated the README overview, flow diagram, file map, dirty-bit explanation, and trace error-handling section.
- Added the REQ-027 review reminder to `TODO.md`.

### Verification

- All 23 unit tests pass: 4 parser tests, 16 cache tests, and 3 trace-loop tests.
- Reference results remain unchanged: 1KB_64B at 1 KB = 50.00%; ls at 32 KB = 2.17%; gcc at 32 KB = 1.89%.
- `run_sim.sh` with the default 1 MB, 16-way cache on ls still prints only `Cache miss rate: 1.59%`.
- A missing trace exits with status 1, produces zero stdout bytes, and ends with `FileNotFoundError`, confirming loud failure.

## Change Set 3 (error documentation and optional skipped-line output), 28 Nov 2026

- README: added detailed handling for malformed lines, missing files, permissions/read failures, decoding problems, programming errors, invalid arguments, and invalid cache configurations.
- Clarified that the catch surrounds only parsing; file iteration and cache access are outside it. Parser bugs raising ValueError or IndexError can still be caught as malformed input.
- Preserved existing fatal-error tracebacks and nonzero exits, with no miss-rate result on failure.
- Added --show-skipped to cache_sim.py. After a successful run, it prints Skipped lines: N to stderr, keeping stdout exactly the miss-rate line. The count remains hidden by default.
- Updated module documentation and why-comments; documented the shorter command and optional diagnostic redirection in README. README remains ongoing.
- Added four tests: default count hidden, optional count on stderr, missing-file traceback unchanged, and decoding failure propagation.
- Verification: all 27 tests pass (4 parser, 16 cache, 7 simulation tests). Reference results remain 50.00%, 2.17%, and 1.89%. Optional counts for those traces are 0, 1, and 13 respectively. No changes to run_sim.sh or parsing/cache rules.

## Change Set 4 (submission packaging), 28 Nov 2026

### Problem found

- The zip that was being delivered stored `run_sim.sh` with mode `-rw-r--r--` (not executable). A grader on Linux who unzips it and runs `./run_sim.sh TRACE` would get `Permission denied` unless they run `chmod +x run_sim.sh` first.

### Fix

- `run_sim.sh` is now stored inside the submission zip with executable permissions (mode 755), so `./run_sim.sh TRACE` works straight after unzipping with no `chmod` step.
- No code changed: file contents, LF line endings, file names, and the flat no-directory layout are all unchanged.

### Verification

- Unzipping the zip into a fresh folder and running `./run_sim.sh ls.trace.txt` prints `Cache miss rate: 1.59%` with no `chmod` run first.
- All 27 tests still pass (4 parser, 16 cache, 7 simulation). Reference results remain 50.00%, 2.17%, and 1.89%.

## Change Set 5 (run instructions and exec-bit documentation), 28 Nov 2026

### Documentation

- README Step 5 "Run the Cache Simulator": replaced the placeholder with the real commands. Linux and Git Bash use the grading command `./run_sim.sh TRACE`; PowerShell cannot run `.sh` files, so it uses the direct `python3 cache_sim.py TRACE` command; VS Code notes a Git Bash terminal for the grading command.
- README file map: noted that `run_sim.sh` is stored with executable permissions (mode 755) in the submission zip, and that a "Permission denied" message means the bit was lost and `chmod +x run_sim.sh` restores it.
- README file map: added the missing `change_log.md` row.
- No code, test, or TODO changes; simulator behavior is unchanged.

### Verification

- All 27 tests pass (4 parser, 16 cache, 7 simulation). Reference results remain 50.00%, 2.17%, and 1.89%.
- `./run_sim.sh ls.trace.txt` prints only `Cache miss rate: 1.59%`; `run_sim.sh` keeps mode 755 and LF line endings inside the zip.

## Change Set 6 (Phase 2/3 Group 1: REQ-008 through REQ-010 and the Week 13 LRU test), 28 Nov 2026

### Scope

- Reviewed only the first small group: configurable cache size and associativity, direct-mapped and fully associative caches, and the Week 13 LRU example from REQ-017. Configurable block size, corner cases, and the remaining Phase 2/3 checks stay in later groups.
- No production code changed: `cache.py`, `cache_sim.py`, `trace_parser.py`, and `run_sim.sh` retain their behavior.

### Requirement review

- REQ-008: the existing `Cache(cache_size, ways)` configuration, set-count calculation, and per-set `OrderedDict` support the required power-of-two configurations. Configurations with more ways than lines are rejected.
- REQ-009: added a hand-checked direct-mapped sequence (`M, M, H, M, M`) and a fully associative sequence proving that four distinct blocks share one set without conflict.
- REQ-010: retained `--size-kb` and `--ways`; `run_sim.sh` still supplies only the trace path and therefore keeps the required defaults.
- REQ-017 (partial): added the Week 13 A, B, C, D, E, B, F test. It checks `M, M, M, M, M, H, M`, final contents E/B/F/D, and recency F/B/E/D from most to least recent. The implementation does not assign permanent physical way numbers; it stores exact set contents and recency, which determine all later evictions.

### Tests and documentation

- `test_cache.py`: added `TestAssociativity` and `TestLectureLRU`, with hand-worked addresses, outcomes, counts, and final LRU order in why-comments.
- README: expanded the `test_cache.py` file-map entry to describe the new associativity and lecture tests.
- TODO: marked cache-capacity, associativity, direct-mapped, fully associative, size/ways configuration, and associativity-testing items complete.
- README remains ongoing; later Phase 2/3 groups remain open.

### Verification

- All 30 tests pass: 4 parser, 19 cache, and 7 simulation tests.
- Reference results remain 1KB_64B at 1 KB = 50.00%, ls at 32 KB = 2.17%, and gcc at 32 KB = 1.89%.
- `./run_sim.sh ls.trace.txt` still prints only `Cache miss rate: 1.59%`.
- Importing `cache_sim` produces zero stdout and stderr bytes, confirming import safety for the future experiments entry point.

## Change Set 7 (Phase 2/3 Group 2: REQ-011, REQ-012, and REQ-018), 28 Nov 2026

### Scope

- Added configurable block size and its address-math tests, then tested all three required tiny corner configurations. Later trace-order, replacement, write-back, and miss-rate reviews remain in their own groups.

### REQ-011: Make block size configurable

- `Cache` now accepts `Cache(cache_size, ways, block_size=64)` so experiment code can set bytes directly without editing source.
- `cache_sim.py` now accepts `--block-size N`, defaulting to 64 bytes. The grading wrapper passes only the trace path, so its configuration and output are unchanged.
- `count_sets()` and `split_address()` accept the selected block size, and `Cache.access()` uses the instance's configured value rather than a fixed global value.

### REQ-012: Split addresses into tag, set index, and block offset

- Address splitting now follows the required bit formulas: `offset_bits = log2(block_size)`, `index_bits = log2(sets)`, `set_index = (address >> offset_bits) & (sets - 1)`, and `tag = address >> (offset_bits + index_bits)`.
- Block-offset bits identify a byte within a block and are intentionally discarded because the whole block shares one cache line. The returned set and tag identify that line.
- Cache size, ways, and block size must be positive powers of two. Invalid values raise `ValueError` instead of producing misleading bit-mask results; configurations with more ways than lines remain rejected.

### REQ-018: Run corner-case configurations

- Added 64 B, 1-way, 16 B blocks: four sets, hand-worked sequence `M, M, H, M, M, H`.
- Added 128 B, 8-way, 16 B blocks: one set and zero index bits, including an LRU check proving that reuse of block 0 makes block 1 the victim when block 8 arrives.
- Added 64 B, 1-way, 64 B block: one total line, hand-worked sequence `M, H, M, M, M`.
- Added a command-line test proving `--block-size 128` groups addresses 0x00 and 0x40 into one line and produces `Cache miss rate: 33.33%` for the test trace.

### Documentation

- Updated module docstrings and why-comments in `cache.py`, `cache_sim.py`, and `test_cache.py`.
- README now documents configurable blocks, power-of-two validation, the constructor signature, the new flag, and the corner-case tests.
- TODO marks address placement and configurable block size complete. README remains ongoing.

### Verification

- All 37 tests pass: 4 parser, 25 cache, and 8 simulation tests.
- Reference results remain 1KB_64B at 1 KB = 50.00%, ls at 32 KB = 2.17%, and gcc at 32 KB = 1.89%.
- `./run_sim.sh ls.trace.txt` still prints only `Cache miss rate: 1.59%`.
- Importing `cache_sim` still produces zero stdout and stderr bytes.

## Change Set 8 (Phase 2/3 Group 3: REQ-013 trace order), 28 Nov 2026

### Scope and requirement review

- REQ-013: Simulate each access in trace order and record hits and misses.
- The existing trace loop already processes valid entries once, in order,
  and `Cache.access()` records exactly one hit or miss for each entry.
- No production code changed. REQ-014, REQ-015, REQ-016, and the remaining
  REQ-017 review are reserved for later small groups.

### Test and documentation

- Added one hand-checked short text trace in `test_sim.py`, using a 128 B,
  2-way cache with 64 B blocks. The real parser and cache run unchanged;
  a test-only subclass records every address, operation, and hit/miss result.
- Expected A, B, A, C, B outcomes: M, M, H, M, M. Two malformed entries
  interleaved in the trace must not simulate an access or change recency.
- Checks exactly 5 accesses, 1 hit, 4 misses, 2 skips, 1 dirty write-back,
  and final LRU-to-MRU contents C, B. Distinct PCs and offsets within A
  also guard against using the PC or treating each byte as a separate line.
- Updated test documentation, README with the hand-worked table, and TODO
  for trace order, hit/miss detection, and access/miss counting.
- README remains ongoing.

### Group 3 verification

- All 38 tests pass: 4 parser, 25 cache, and 9 simulation tests.
- Reference results remain 1KB_64B at 1 KB = 50.00%, ls at 32 KB =
  2.17%, and gcc at 32 KB = 1.89%.
- The grading wrapper on ls still produces only `Cache miss rate: 1.59%`
  on stdout, with empty stderr and exit status 0.
- Importing `cache_sim` still produces no stdout or stderr output.

## Change Set 9 (Phase 2/3 Group 4: REQ-014 true LRU), 28 Nov 2026

### Scope and finding

- Reviewed REQ-014 only. Existing cache logic already implements exact LRU
  with one OrderedDict per set; no production behavior needed changing.
- Read and write hits promote the accessed tag to most recent, new blocks
  enter at the most-recent end, and full sets evict the least-recent tag.
- Each set has independent recency. No approximate LRU or FIFO is used.

### Tests and documentation

- Added three tests in TestLRU: read/write hit promotion (two subcases),
  newest insertion with repeated evictions and exact order after every
  access, and independent recency/evictions in two different sets.
- The two-way A, B, A, C case explicitly distinguishes LRU from FIFO:
  B must be evicted, leaving A, C in LRU-to-MRU order.
- The four-way A, B, C, D, A, E, F case evicts B then C and ends in
  LRU-to-MRU order D, A, E, F.
- Added why-comments to cache.py explaining hit promotion, newest insertion,
  and why one set's activity must not change another set's recency.
- Updated README with the hand-checked cases and the next single test
  command; marked REQ-014 locally verified in TODO, awaiting John's results.
- README remains ongoing. REQ-015, REQ-016, and the remaining REQ-017
  review stay in later groups; unrelated older TODO items were not changed.

### Verification

- All 41 tests pass: 4 parser, 28 cache, and 9 simulation tests.
- Existing Week 13 LRU example continues passing.
- Reference results remain 1KB_64B at 1 KB = 50.00%, ls at 32 KB = 2.17%,
  and gcc at 32 KB = 1.89%.
- The wrapper on ls prints exactly Cache miss rate: 1.59% followed by a
  newline, with empty stderr and exit status 0. Importing cache_sim is silent.
- Download archive keeps a flat layout, LF script endings, and script mode
  755; no trace files, bytecode, or repository metadata are included.
- Local verification is complete; John's test confirmation is pending.

## Change Set 10 (Phase 2/3 Group 5: REQ-015 write-back), 28 Nov 2026

### Previous-group confirmation

- John ran all 28 cache tests successfully, including the three new LRU
  tests. REQ-014 is now confirmed complete; its README and TODO status
  no longer say that his results are pending.

### Scope and finding

- Reviewed REQ-015 only. Existing write-back logic needed no behavior
  changes: writes mark lines dirty, reads preserve resident dirty bits,
  and a dirty LRU eviction counts exactly one write-back.
- Write misses allocate a dirty incoming line. A write miss may write back
  a dirty victim, but it does not immediately write back the incoming line.
- Traces contain no data values; dirty flags and write-back counts model
  the policy rather than storing actual memory contents. No end-of-trace
  flush was added; resident dirty lines are not eviction events.

### Tests and documentation

- Added three TestWriteBack tests: repeated write hits defer one write-back
  until eviction, a write miss evicts a dirty victim and loads a fresh dirty
  line, and write-back depends only on the LRU victim's dirty bit.
- Strengthened existing write-hit/write-miss tests to assert zero immediate
  write-backs, and the dirty-eviction test to verify the read-loaded
  replacement is clean and the dirty victim is removed.
- Hand-checked two-way R A, W A, W A, R A, R B, R C: M/H/H/H/M/M,
  cumulative write-backs 0/0/0/0/0/1, with clean B/C remaining.
- Hand-checked one-line W A, W B, W B, R C: M/M/H/M, cumulative
  write-backs 0/1/1/2, ending with clean C.
- Hand-checked two-way W A, R B, R A, R C, R D: M/M/H/M/M,
  cumulative write-backs 0/0/0/0/1. Clean B is evicted before dirty A.
- Updated cache.py why-comments, test documentation, README, and the
  REQ-015 checklist status. README remains ongoing. REQ-016 and the
  remaining REQ-017 review stay in later groups; unrelated TODO items
  were not reconciled in this change set.

### Verification

- All 44 tests pass: 4 parser, 31 cache, and 9 simulation tests.
- A real six-line text trace through run_trace and the parser gives
  3 hits, 3 misses, 1 write-back, 0 skips, and clean B/C replacements.
- Reference results remain 1KB_64B at 1 KB = 50.00%, ls at 32 KB = 2.17%,
  and gcc at 32 KB = 1.89%.
- The wrapper on ls still prints exactly Cache miss rate: 1.59% plus
  newline, with empty stderr and exit status 0. Importing cache_sim is silent.
- The download keeps its flat layout, script mode 755, and LF script
  endings; traces, bytecode, and repository metadata are excluded.
- REQ-015 is verified locally; John's test confirmation is pending.

## Change Set 11 (Phase 2/3 Group 6: REQ-016 miss rate), 28 Nov 2026

### Previous-group confirmation

- John ran all 31 cache tests successfully, including the new write-back
  tests. REQ-015 is now confirmed complete; README and TODO reflect this.

### Scope and finding

- Reviewed REQ-016 only. Existing calculation needed no behavior changes:
  miss_rate returns misses / (hits + misses) as an unrounded fraction.
- Read and write accesses both count. Skipped lines and write-back events
  are not accesses and must not enter the denominator.
- Only the command-line entry point converts the fraction to a percentage
  and rounds to two decimals, preserving precision for later experiments.
- The mathematical zero-access ratio is undefined. Preserved the existing
  0.0 convention without treating it as a new assignment requirement.

### Tests and documentation

- Added five TestMissRate tests in test_sim.py using the real parser,
  trace loop, and cache: mixed reads/writes with a dirty write-back,
  skipped-line exclusion, all misses, repeated accesses within one block,
  and zero accesses (empty/all-invalid trace subcases).
- Hand-checked W A, R A, W B in a single-line cache: 1 hit, 2 misses,
  1 write-back, rate 2/3, not 2/4 or a prematurely rounded fraction.
- Two valid accesses with three malformed lines give 1/2, not 1/5.
- Three distinct misses give 1.0; four accesses within one block give
  1 initial miss and 3 hits, rate 0.25. Zero valid accesses return 0.0.
- Expanded the miss_rate docstring with why the denominator excludes
  skipped entries/write-backs and why rounding is left to output.
- Updated test documentation, README with hand-checked rates, and TODO
  with locally verified REQ-016 status. README remains ongoing.
- The remaining REQ-017 review stays in a later group. The REQ-027
  parsing/counting reminder remains; unrelated TODO items were not changed.

### Verification

- All 49 tests pass: 4 parser, 31 cache, and 14 simulation tests.
- A real three-access CLI trace prints exactly Cache miss rate: 66.67%
  plus newline, with empty stderr and exit status 0.
- Reference results remain 1KB_64B at 1 KB = 50.00%, ls at 32 KB = 2.17%,
  and gcc at 32 KB = 1.89%.
- The wrapper on ls prints exactly Cache miss rate: 1.59% plus newline,
  with empty stderr and exit status 0. Importing cache_sim stays silent.
- The download keeps its flat layout, script mode 755, and LF script
  endings; traces, bytecode, and repository metadata are excluded.
- REQ-016 is verified locally; John's test confirmation is pending.

## Change Set 12 (Phase 2/3 Group 7: REQ-018 corner configurations), 28 Nov 2026

### Previous-group confirmation

- John ran all 14 simulation tests successfully, confirming REQ-016.
  README and TODO now show his confirmation instead of pending results.

### Scope and finding

- Reviewed REQ-018 only. Its three direct cache tests were already present
  from Change Set 7. No production code or configuration defaults changed.
- Added real-text-trace checks to confirm each exact configuration works
  through file iteration, parsing, and simulation, not just direct calls.
- REQ-018 acceptance checks pass locally. Its REQ-017 dependency remains
  partially reviewed, so the complete Phase 3 review and performance-data
  collection must still wait for the remaining REQ-017 review.

### Tests and documentation

- Added TestCornerCaseTraces with three tests in test_sim.py, one per
  configuration. A test-only Cache subclass records real addresses and
  hit/miss outcomes without altering cache behavior; temporary text files
  are removed automatically.
- 64 B cache, 1-way, 16 B blocks: addresses 00/10/00/40/00/10 yield
  M/M/H/M/M/H. Four sets, 2 hits, 4 misses; sets 0/1 each hold tag 0,
  and sets 2/3 remain empty.
- 128 B cache, 8-way, 16 B blocks: fill blocks 0..7, reuse 0, insert 8,
  reuse 0. Eight misses then H/M/H, 2 hits and 9 misses. One set, zero
  index bits; final LRU-to-MRU tags 2/3/4/5/6/7/8/0, with tag 1 evicted.
- 64 B cache, 1-way, 64 B block: addresses 00/3f/40/00/40 yield M/H/M/M/M.
  One set and one line, 1 hit, 4 misses; final tag 1.
- All three traces contain only reads, with zero skips and write-backs.
- Updated test documentation, README with hand-checked sequences/final
  states, and TODO with REQ-018 acceptance status and its open dependency.
  README remains ongoing; unrelated older TODO checkboxes were not changed.

### Verification

- All 52 tests pass: 4 parser, 31 cache, and 17 simulation tests.
- Exact input addresses, per-access outcomes, set counts, final contents,
  and hit/miss/write-back totals pass for all three text traces.
- Reference results remain 1KB_64B at 1 KB = 50.00%, ls at 32 KB = 2.17%,
  and gcc at 32 KB = 1.89%.
- The wrapper on ls prints exactly Cache miss rate: 1.59% plus newline,
  with empty stderr and exit status 0.
- Download keeps its flat layout, script mode 755, and LF script endings;
  traces, bytecode, and repository metadata are excluded.
- John's confirmation of the new REQ-018 text-trace tests is pending.

## Change Set 13 (Phase 2/3 Group 8: REQ-017 Week 13 integration test), 28 Nov 2026

### Previous-group confirmation

- John ran all 17 simulation tests successfully, confirming REQ-018's
  three text-trace acceptance checks. Its dependency review was still open.

### Scope and finding

- Added the requested Week 13 integration test only; simulator logic and
  required defaults are unchanged.
- Existing tests already cover line identification, direct-mapped and fully
  associative placement, and true LRU. This test strengthens the replacement
  evidence by passing the lecture example through text parsing and run_trace.

### Test and documentation

- Added test_week_13_lru_example_through_text_trace in TestRunTrace.
- A temporary UTF-8 text file contains the seven reads A/B/C/D/E/B/F,
  mapped to addresses 0x000/0x040/0x080/0x0c0/0x100/0x040/0x140.
- A test-only Cache subclass uses the unchanged access method and records
  exact addresses, hit/miss results, and a copied LRU order after each access.
- Checks M/M/M/M/M/H/M; B's hit protects it and F evicts C. Checks every
  intermediate recency order and final tags 3/4/1/5, meaning D/E/B/F from
  least to most recent (lecture order F/B/E/D from most to least recent).
- Also checks one set, 1 hit, 6 misses, zero skipped lines, and zero
  write-backs. Temporary trace files are automatically removed.
- Updated README with the hand-checked sequence and requirement evidence.
  Updated relevant identification/placement/replacement TODO entries and
  the REQ-017/REQ-018 dependency status, without changing unrelated items.
- REQ-017 and REQ-018's dependency are now verified locally; John's
  confirmation of the additional integration test is pending. Later trace
  validation and experiment requirements are not marked complete.

### Verification

- All 53 tests pass: 4 parser, 31 cache, and 18 simulation tests.
- The new test passes through a real temporary text file, parser, trace loop,
  and cache, with the exact expected seven results and final LRU order.
- Reference results remain 1KB_64B at 1 KB = 50.00%, ls at 32 KB = 2.17%,
  and gcc at 32 KB = 1.89%.
- The wrapper on ls prints exactly Cache miss rate: 1.59% plus newline,
  with empty stderr and exit status 0. Importing cache_sim remains silent.
- Download keeps its flat layout, script mode 755, and LF script endings;
  traces, bytecode, and repository metadata are excluded. README is ongoing.

## Change Set 14 (Phase 4 Group 1: REQ-019 exact output), 28 Nov 2026

### Previous-group confirmation

- John ran all 18 simulation tests successfully, confirming REQ-017 and
  satisfying REQ-018's dependency. README and TODO now reflect this.
- Reviewed both uploaded Week 13 lecture PDFs. Replacement and Write
  Strategies slides 6 through 13 confirm the sequence and final order.
  Slide 12 names the wrong way for B; slide 13 names A instead of C's slot.
  The test follows the correct tables and queue, not those prose typos.

### Scope and finding

- Reviewed REQ-019 only: exactly one stdout line with two decimal places.
- Existing output logic already satisfies the requirement; no simulator,
  parser, cache, wrapper, or configuration behavior changed.

### Test and documentation

- Added test_required_output_is_one_line_with_two_decimal_places to
  TestCommandLine in test_sim.py. A real temporary text trace runs through
  the actual CLI, parser, loop, and cache with no optional flags.
- R 0x00, R 0x00, W 0x40 gives miss/hit/miss: 2/3 becomes 66.67%.
- Exact stdout equality checks Cache miss rate: 66.67% plus one newline,
  rejecting extra text or wrong decimal formatting. Also checks empty
  stderr and exit status 0. Temporary traces are automatically removed.
- Updated test documentation, README, and output checklist. README remains
  ongoing. REQ-020 through REQ-027 remain separate later review groups.

### Verification

- All 54 tests pass: 4 parser, 31 cache, and 19 simulation tests.
- The new CLI test confirms exact output with no extra diagnostics.
- Production files are byte-for-byte unchanged from Phase 2 Group 8.
- Archive has a flat layout, run_sim.sh mode 755, and LF script endings;
  no traces, bytecode, dependencies, or repository metadata are included.
- REQ-019 is verified locally; awaiting John's test confirmation.

## Change Set 15 (Phase 4 Group 2: REQ-020 bash wrapper), 28 Nov 2026

### Previous-group confirmation

- John's 19 simulation tests passed; REQ-019 is confirmed complete.

### Scope and change

- Reviewed REQ-020 only. The wrapper already launches python3, quotes the
  trace path, locates the module beside itself, and forwards output via exec.
- Found that missing arguments became an empty filename and extras were
  silently ignored. Added an exact one-argument check: invalid argument
  counts exit 2, print usage to stderr, and leave stdout empty.
- Successful grader invocations and Python fatal-error tracebacks remain
  unchanged. No cache, parser, simulator, or configuration behavior changed.

### Tests and documentation

- Added test_wrapper.py with three real bash-wrapper tests: a path containing
  spaces from another working directory produces exactly 66.67%; missing
  arguments are rejected; extra arguments, including size flags, are rejected.
- Tests use bash explicitly; direct executable-bit review remains REQ-021.
  Bash must be installed; skipped tests do not count as confirmation.
- Added why-comments, README review and test instructions, and TODO status.
  README remains ongoing; REQ-021 through REQ-027 remain later groups.

### Verification

- All 57 tests pass: 4 parser, 31 cache, 19 simulation, 3 wrapper tests.
- Successful wrapper test gives exactly Cache miss rate: 66.67% plus newline,
  empty stderr, and exit 0. Invalid argument counts give exit 2 and no rate.
- Archive keeps flat layout, LF script endings, and script mode 755, excluding
  traces, bytecode, dependencies, and repository metadata.
- REQ-020 is verified locally; awaiting John's wrapper-test confirmation.

## Change Set 16 (Phase 4 Group 2 fix: wrapper tests on Windows), 28 Nov 2026

### Previous-group confirmation

- John ran the wrapper tests in Git Bash: 3 tests, 2 failures and 3 errors.
  The shell choice was correct; the test file was not Windows-safe.

### Scope and change

- Reviewed the failure output only. Two separate Windows problems, neither
  in the wrapper, the parser, the cache, or the simulator.
- Exit 127 instead of 2: the test handed bash a backslashed Windows path
  (D:\dir\run_sim.sh). Bash treats backslashes as escapes, so the path is
  mangled and bash reports "command not found" without ever starting the
  wrapper. Fixed by passing Path(...).as_posix(), which gives bash
  D:/dir/run_sim.sh. Forward slashes read correctly on Windows and are
  identical on Linux.
- PermissionError on cleanup: tempfile.TemporaryDirectory tried to delete
  its folder while the bash run that had used it as its working directory
  still held it open, so the error replaced the test's real result. Fixed
  by creating the folder with tempfile.mkdtemp() and removing it through
  self.addCleanup(shutil.rmtree, folder, True). A folder left behind in the
  system temp area is harmless.
- run_sim.sh, cache_sim.py, cache.py, trace_parser.py, and the other test
  files are unchanged. No argument handling, output, or cache behavior
  changed.

### Tests and documentation

- test_wrapper.py docstring, make_folder(), and run_wrapper() now explain
  why bash is named explicitly, why cleanup ignores errors, and why the
  path uses forward slashes.
- README: the REQ-020 section now says to run the command in Git Bash rather
  than PowerShell and records both Windows fixes; the File Map gained the
  missing test_wrapper.py row. TODO status is unchanged (still awaiting
  John's confirmation).

### Verification

- All 57 tests pass in Linux bash: 4 parser, 31 cache, 19 simulation, and
  3 wrapper tests, with no skips.
- Reference rates unchanged: ls at 32 KB is 2.17% and gcc at 32 KB is 1.89%.
  ./run_sim.sh ls.trace.txt prints exactly Cache miss rate: 1.59% with
  exit 0. The 1KB_64B sample trace is not in this sandbox, so its 50.00%
  figure was not re-checked this round.
- Archive keeps a flat layout, LF script endings, and script mode 755,
  excluding traces, bytecode, dependencies, and repository metadata.
- REQ-020 remains verified locally; awaiting John's Windows wrapper-test
  confirmation.

## Change Set 17 (REQ-020: relative-path wrapper tests), 28 Nov 2026

### Confirmed diagnosis and correction

- John's Group 3 run still failed all three tests (four failing cases)
  with exit 127. The forward-slash fix in Change Set 16 was insufficient.
- Python found Git Bash at C:\Program Files\Git\usr\bin\bash.EXE.
  Its stderr said the D:/Git/.../run_sim.sh file did not exist.
- John's relative-path diagnostic reached the real wrapper: exit 2 and
  Usage: run_sim.sh TRACE_FILE. This confirms the missing-argument behavior
  works when the script path is understood; it does not confirm all tests.
- The earlier explanation about backslashes being eaten was not established
  by the evidence. The confirmed issue is incompatible absolute path syntax
  for this Bash launch, not a cache or argument-checking failure.

### Tests and documentation

- Stage unchanged copies of the four production entry files in a temporary
  folder, then run bash ../run_sim.sh from its separate working subfolder.
  This avoids drive-letter paths and cross-drive relative-path problems.
- Preserve the three real-wrapper checks: exact 66.67% output with a spaced
  trace filename from another folder, missing argument rejection, and extra
  argument rejection. Failed exit-status assertions now include stderr.
- Corrected the README's current path explanation. Cleanup stays best-effort
  on Windows. No production files, defaults, or simulator rules changed.
- REQ-020 remains awaiting John's full Windows test confirmation.

### Verification

- All 57 tests passed on Linux with no skips: 4 parser, 31 cache,
  19 simulation, and 3 wrapper tests. The wrapper checks exercise real
  unchanged production files from a separate working folder.
- John's relative-path diagnostic passed on Windows. The revised full
  Windows test suite remains unverified until he runs this download.

## Change Set 18 (REQ-021: executable wrapper), 28 Nov 2026

### Previous-group confirmation

- John ran all three wrapper tests successfully in Git Bash on Windows.
  REQ-020 is complete; README and TODO now record that confirmation.

### Scope and finding

- Review REQ-021 only. Existing run_sim.sh has #!/bin/bash, LF line endings,
  and mode 755 in the supplied zip. Existing .gitattributes already has
  *.sh text eol=lf. No production file or default configuration changed.

### Test and documentation

- Added one test executing ./run_sim.sh from Bash, rather than feeding
  the script to Bash as an interpreter. It checks a real trace's exact
  66.67% stdout line, empty stderr, and exit 0. No chmod occurs in the test.
- On Linux, copy2 preserves the delivered script's mode; direct execution
  checks its shebang and permission. Windows Git Bash tests command behavior,
  not whether Unix permissions survive a subsequent copy or repackaging.
- Documented preserved archive permissions, LF versus execute-bit roles,
  and the separate Git execute-bit check still needed in John's repository.
- README remains ongoing; REQ-022 through REQ-027 remain separate groups.

### REQ-021 verification

- All 58 tests passed locally with no skips: 4 parser, 31 cache,
  19 simulation, and 4 wrapper tests.
- Fresh Linux unzip preserved mode 755. Without chmod, direct execution
  printed exactly Cache miss rate: 66.67% plus newline, with empty stderr
  and exit 0. Removing execute permission in that disposable extraction
  caused exit 126, confirming the direct check detects permission loss.
- Production files and .gitattributes are unchanged. REQ-021 is verified
  locally; awaiting John's new four-test run. His separate Git repository's
  recorded execute bit and the eventual final submission need rechecking.

## Change Set 19 (REQ-021: direct-test argument handling), 28 Nov 2026

### User verification and finding

- John's first four-test run passed the three REQ-020 tests but failed
  the new direct test: Python received an empty trace argument.
- His manual ./run_sim.sh ls.trace.txt succeeded with exactly
  Cache miss rate: 1.59%. The wrapper can be executed directly on his
  computer; the new test launcher did not preserve its trace argument.
- The exact Windows launch-layer cause is not established; the confirmed
  symptom is argument loss in the bash -c path, not permission denial.

### Test-only change

- Replace bash -c and its positional-argument forwarding with a temporary
  LF command file containing the direct invocation and quoted trace path.
  Bash interprets the helper, but directly executes ./run_sim.sh inside it.
- No chmod is used in the test; the wrapper's actual shebang and permission
  are still exercised on Linux. The helper is temporary and not packaged.
- Updated test why-comments, README, and TODO. Production files and their
  defaults remain unchanged. John's corrected full test run is pending.

### Requested sibling-path audit

- Rule: every launch must preserve the user's trace filename, including
  spaces, until Python opens the file.
- Read run_sim.sh: "$1" is quoted; compliant and unchanged.
- Read cache_sim.py main(): argparse supplies args.trace directly to open;
  compliant and unchanged. run_trace() receives a file stream, not a path.
- Read test_wrapper.py: the three older argument-list launches are
  compliant and user-confirmed; only the direct bash -c launcher lost its
  argument. The temporary command-file correction applies to that path.
- Read test_sim.py: native Python launch uses a subprocess argument list;
  file-based Week 13, corner-case, and decoding tests open Path objects.
  These do not share the faulty shell-code forwarding. Added a native
  Python regression for a spaced folder and filename.
- Read trace_parser.py and cache.py: neither handles trace filenames.
- Searched every Python and shell file in the package for launch/open
  sites. No other implementation paths were found. No screens, background
  jobs, database functions, or implemented experiment runner exist here.
- No production permission, setting, example trace, or existing result was
  changed. The separate repository execute-bit check remains pending.

### Verification of the correction

- All 59 tests pass locally with no skips: 4 parser, 31 cache,
  20 simulation, and 4 wrapper tests. The corrected direct test and
  native Python spaced-path regression both pass through the real simulator.
- John's manual direct wrapper invocation already passed at 1.59%.
  The corrected four-test Windows run still awaits his confirmation.

## Change Set 20 (REQ-022 and REQ-023: graded configuration), 28 Nov 2026

### Previous-group confirmation

- John ran all four wrapper tests successfully. REQ-021's direct-execution
  check is confirmed on his computer. The separate repository execute-bit
  check remains for final packaging; README and TODO reflect this.

### Scope and finding

- REQ-022 requires 1 MiB (1048576 bytes), 16 ways, true LRU, write-back.
  REQ-023 requires 64-byte blocks for Table 1 reference comparisons.
- Existing defaults and policy implementation already satisfy these rules.
  No production file or behavior changed. Large trace comparisons are not
  included in this small group.

### Tests and documentation

- Added four TestGradedConfiguration tests in test_sim.py. They exercise
  main(), the real parser and loop, and the real Cache, with a test-only
  constructor observer for values intentionally hidden from stdout.
- Assert exact default construction (1048576, 16, 64), 1024 sets, default
  hit promotion and LRU eviction, and deferred dirty-victim write-back.
- Reference setup test uses each distinct Table 1 size (1, 4096, 32, 256 KB)
  with 16 ways and explicit 64-byte blocks. A 0x00/0x3f/0x40 trace gives
  miss/hit/miss, confirming the 64-byte boundary. It does not claim any
  large reference trace has been compared.
- Added a wrapper test with 20 colliding accesses and no flags; expected
  output is exactly 90.00%, with empty stderr and exit 0.
- Updated README and TODO. REQ-024 through REQ-027 remain pending.

### Verification

- All 64 tests pass locally with no skips: 4 parser, 31 cache,
  24 simulation, and 5 wrapper tests. The five new tests pass.
- The actual wrapper's graded-configuration trace prints exactly
  Cache miss rate: 90.00% plus newline, with empty stderr and exit 0.
- REQ-022 and REQ-023 configuration checks are verified locally; awaiting
  John's 29-test combined simulation/wrapper run. Actual Table 1 reference
  results are not completed by this group.

## Change Set 21 (test-run timing records), 28 Nov 2026

### Recording policy

- Record every test run, including failures and reruns, with its requirement, command or test group, outcome, test count, and reported duration in seconds.
- Use durations from John's pasted output for his runs. Label any local verification separately; never substitute local timings for John's timings.
- Mark missing durations or counts as "not recorded" rather than estimating them. A trace check is one trace run, not a unit-test count.
- No simulator, wrapper, test, or configuration code changed. No tests were run for this documentation-only change.

### Previously reported durations available in the conversation

| Requirement / run | Environment | Test count | Duration (seconds) | Result |
| --- | --- | ---: | ---: | --- |
| REQ-020, corrected wrapper tests (Group 4) | John's Git Bash | 3 | 2.825 | OK |
| REQ-021, corrected wrapper tests (Group 6) | John's Git Bash | 4 | 3.382 | OK |

### Recent confirmations without reported timings

| Requirement / run | Environment | Test count | Duration (seconds) | Result |
| --- | --- | --- | --- | --- |
| REQ-022 and REQ-023, combined simulation/wrapper tests (Group 7) | John's computer | 29 | not recorded | OK |
| REQ-024, 1KB_64B, 1 KB, 16 ways, 64-byte blocks | John's Git Bash | not applicable (one trace) | not recorded | 50.00%, matches reference |
| REQ-024, attempted 4MB_4B filename | John's Git Bash | not applicable (one trace attempt) | not recorded | FileNotFoundError; filename corrected in next run |
| REQ-024, 4MB_4, 4096 KB, 16 ways, 64-byte blocks | John's Git Bash | not applicable (one trace) | not recorded | 2.08%, matches reference |
| REQ-024, 32MB_4B, 4096 KB, 16 ways, 64-byte blocks | John's Git Bash | not applicable (one trace) | not recorded | 6.25%, matches reference |

### Status

- All three REQ-024 synthetic reference checks are user-confirmed.
- REQ-025's ls check at 32 KB is user-confirmed at 2.17%; its elapsed duration was not recorded. Other REQ-025 reference comparisons remain pending.
- Earlier entries remain intact. These tables are not a complete timing history of every earlier run; timings absent from the available output are not reconstructed.

### Additional user confirmation (28 Nov 2026, 04:19 UTC)

- Requirement: REQ-025, first real-trace reference comparison.
- Command: `python3 cache_sim.py ls.trace.txt --size-kb 32 --ways 16 --block-size 64`.
- Environment: John's Git Bash on Windows.
- Result: `Cache miss rate: 2.17%`, matches the expected reference.
- Run count: one trace run (not a unit-test suite).
- Elapsed runtime: not recorded in the pasted output. It cannot be recovered from that output or the message timestamp.
- Next small step: rerun this same command with Bash timing enabled and record the reported elapsed seconds as a separate run.
- Timing convention for subsequent trace runs: elapsed wall-clock seconds for the whole command. Timing is reported by the shell, not added to the simulator's required stdout.

### Timed user rerun (28 Nov 2026, 04:20 UTC)

- Requirement: REQ-025, ls real-trace reference comparison.
- Command: `TIMEFORMAT='Elapsed: %3R seconds'; time python3 cache_sim.py ls.trace.txt --size-kb 32 --ways 16 --block-size 64`.
- Environment: John's Git Bash on Windows.
- Configuration: 32 KB cache, 16 ways, 64-byte blocks.
- Run count: one trace run (not a unit-test suite).
- Result: `Cache miss rate: 2.17%`, matches the expected reference.
- Elapsed wall-clock runtime: **0.600 seconds**, reported by Bash for the whole command.
- This is a separate rerun; the earlier untimed run remains recorded without an estimated duration.
- REQ-025's ls reference check and its timed rerun are confirmed. Other REQ-025 comparisons remain pending.
- No simulator, wrapper, or test code changed.

## Change Set 22 (small timed test runner), 28 Nov 2026

### Scope and requirements

- Added run_tests.py as a separate Python 3 standard-library tool (REQ-001).
- Documented why timing is kept separate from graded output (REQ-002, REQ-019, REQ-020).
- No simulator, parser, cache, wrapper, or configuration behavior changed.
- Each runner invocation appends its actual test count, measured elapsed wall-clock seconds, selected groups, UTC timestamp, operating system, Python version, and outcomes.
- Failing runs and reruns remain in history. Skips are explicit; empty suites return nonzero. Log-write errors remain visible.
- Added seven runner checks and README documentation. The default simulator suite remains 64 tests; the runner's seven checks are selected separately.
- Earlier REQ-025 ls result remains 2.17% with a separately measured 0.600-second user rerun. Other reference comparisons remain pending.

### Local verification runs

The automated records below this heading, before delivery, are sandbox Linux verification, not John's Windows timings. Future invocations on John's computer append their own environment and measurements.

### Automated test run (2026-11-28T04:22:46+00:00)

- Test groups: test_runner
- Environment: Linux, Python 3.13.18
- Tests run: 7
- Elapsed wall-clock seconds: 0.172
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated test run (2026-11-28T04:22:46+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper
- Environment: Linux, Python 3.13.18
- Tests run: 64
- Elapsed wall-clock seconds: 0.407
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### User confirmation of timed runner (28 Nov 2026, 04:24 UTC)

- Command: `python3 run_tests.py test_runner`.
- Environment: John's Git Bash on Windows; Python version not included in pasted output.
- Tests run: 7.
- Result: PASS, no failures, errors, or skips reported.
- Elapsed wall-clock seconds recorded by the runner: **0.367** (test loading and execution, excluding log writing).
- unittest's separate test-execution duration: **0.291 seconds**. This narrower measurement is not interchangeable with the runner's elapsed interval.
- The runner reported that it appended the seven-test, 0.367-second record to John's local change_log.md.
- This shared-log entry transcribes John's pasted output, not a separate test execution. His local automated record should not be counted twice.
- The seven runner checks are user-confirmed. The full 64-test simulator suite remains locally verified only for this delivery.
- No code changed during this confirmation.

### Timed user run (28 Nov 2026, 04:26 UTC)

- Requirement: REQ-025, second real-trace reference comparison.
- Command: `TIMEFORMAT='Elapsed: %3R seconds'; time python3 cache_sim.py gcc.trace.txt --size-kb 32 --ways 16 --block-size 64`.
- Environment: John's Git Bash on Windows.
- Configuration: 32 KB cache, 16 ways, 64-byte blocks.
- Run count: one trace run (not a unit-test suite).
- Result: `Cache miss rate: 1.89%`, matches the expected reference.
- Elapsed wall-clock runtime: **0.703 seconds**, reported by Bash for the whole command.
- REQ-025 progress: ls and gcc are user-confirmed at their reference rates. Remaining: bw_mem (4 MB, 1.56%), naive_dgemm (256 KB, 50.24%), naive_dgemm_full (256 KB, 49.37%), openblas_dgemm (256 KB, 8.30%), openblas_dgemm_full (256 KB, 7.50%).
- No simulator, wrapper, or test code changed.

## Change Set 23 (remaining reference-check command), 28 Nov 2026

- Requirements: REQ-025 real traces, REQ-026 exact two-decimal comparisons, REQ-023 reference blocks, REQ-001 standard library, and REQ-002 documentation.
- Confirmed John's exact filename is `bw_mem.traces.txt`; filename listing was not a simulation run and has no test duration.
- Added `run_references.py`: defaults to the five remaining real traces, runs sequentially through the unchanged simulator CLI, compares exact stdout with Table 1, and reports per-trace PASS/FAIL plus an overall summary.
- Each trace attempt appends one check count, measured elapsed seconds, configuration, expected/observed output, exit status, stderr, environment and UTC timestamp. Failures and reruns remain in history.
- Added eight runner tests, including a real subprocess through the parser/cache using a hand-calculated fixture, missing-file traceback, spaced paths and history preservation. Fixtures are not Table 1 evidence.
- Existing simulator, parser, cache, wrapper and default test groups unchanged. No changes to graded stdout or fatal traceback behavior.
- Updated README, checklist and architecture rules. Delivery ZIP excludes change_log.md to preserve John's local timing history when replacing files.
- John's remaining checks are pending until he runs the new command. Local verification below is never substituted for his timings.

### Local verification (sandbox Linux, not John's timings)

### Automated test run (2026-11-28T04:29:03+00:00)

- Test groups: test_references, test_runner, test_parser, test_cache, test_sim, test_wrapper
- Environment: Linux, Python 3.13.18
- Tests run: 79
- Elapsed wall-clock seconds: 0.560
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated REQ-025 reference check (2026-11-28T04:29:33+00:00)

- Trace: bw_mem.traces.txt
- Trace directory: /tmp/req025-traces
- Environment: Linux, Python 3.13.18
- Configuration: 4096 KB, 16 ways, 64-byte blocks
- Tests run: 1 reference trace check (not a unittest method)
- Expected miss rate: 1.56%
- Observed stdout: Cache miss rate: 1.56%
- Result: PASS
- Exit status: 0
- Elapsed wall-clock seconds: 0.923
- Timing scope: simulator process startup and execution, excluding log writing.
- stderr: (empty)

### Automated REQ-025 reference check (2026-11-28T04:29:34+00:00)

- Trace: naive_dgemm.trace.txt
- Trace directory: /tmp/req025-traces
- Environment: Linux, Python 3.13.18
- Configuration: 256 KB, 16 ways, 64-byte blocks
- Tests run: 1 reference trace check (not a unittest method)
- Expected miss rate: 50.24%
- Observed stdout: Cache miss rate: 50.25%
- Result: FAIL
- Exit status: 0
- Elapsed wall-clock seconds: 0.835
- Timing scope: simulator process startup and execution, excluding log writing.
- stderr: (empty)

### Automated REQ-025 reference check (2026-11-28T04:30:02+00:00)

- Trace: naive_dgemm_full.trace.txt
- Trace directory: /tmp/req025-traces
- Environment: Linux, Python 3.13.18
- Configuration: 256 KB, 16 ways, 64-byte blocks
- Tests run: 1 reference trace check (not a unittest method)
- Expected miss rate: 49.37%
- Observed stdout: Cache miss rate: 49.37%
- Result: PASS
- Exit status: 0
- Elapsed wall-clock seconds: 27.951
- Timing scope: simulator process startup and execution, excluding log writing.
- stderr: (empty)

### Automated REQ-025 reference check (2026-11-28T04:30:02+00:00)

- Trace: openblas_dgemm.trace.txt
- Trace directory: /tmp/req025-traces
- Environment: Linux, Python 3.13.18
- Configuration: 256 KB, 16 ways, 64-byte blocks
- Tests run: 1 reference trace check (not a unittest method)
- Expected miss rate: 8.30%
- Observed stdout: Cache miss rate: 8.30%
- Result: PASS
- Exit status: 0
- Elapsed wall-clock seconds: 0.785
- Timing scope: simulator process startup and execution, excluding log writing.
- stderr: (empty)

### Automated REQ-025 reference check (2026-11-28T04:30:20+00:00)

- Trace: openblas_dgemm_full.trace.txt
- Trace directory: /tmp/req025-traces
- Environment: Linux, Python 3.13.18
- Configuration: 256 KB, 16 ways, 64-byte blocks
- Tests run: 1 reference trace check (not a unittest method)
- Expected miss rate: 7.50%
- Observed stdout: Cache miss rate: 7.50%
- Result: PASS
- Exit status: 0
- Elapsed wall-clock seconds: 17.600
- Timing scope: simulator process startup and execution, excluding log writing.
- stderr: (empty)

### Reference-command verification finding

- Local actual uploaded traces: 4 of 5 PASS. `naive_dgemm.trace.txt` produced 50.25%, not the required 50.24%, so the command correctly reported FAIL and exited 1 after continuing through all five traces.
- Per-trace count and elapsed seconds are in the five automated records above, measured on sandbox Linux, not John's computer.
- REQ-025/REQ-026 are not complete. Investigation of the 0.01-percentage-point mismatch is a later small step, potentially involving the pending REQ-027 review. No parser or expected value was changed to hide the mismatch.
- New and existing tests: 79 tests PASS, 0.560 seconds loading/execution; unittest's narrower execution interval was 0.518 seconds. The automated record above is the same run, not another run.

### User reference-command run (28 Nov 2026, 04:33 UTC)

- Command: `python3 run_references.py`.
- Environment: John's Git Bash on Windows; Python version not recorded.
- Test count: 5 reference trace attempts, 3 PASS and 2 FAIL.
- Timing scope: simulator process startup and execution, excluding log writing. Total elapsed duration not reported, not recorded.

| Trace | Cache KB | Expected | Observed | Result | Elapsed seconds |
| --- | ---: | ---: | ---: | --- | ---: |
| bw_mem.traces.txt | 4096 | 1.56% | 1.56% | PASS | 1.179 |
| naive_dgemm.trace.txt | 256 | 50.24% | 50.25% | FAIL (rate mismatch) | 1.198 |
| naive_dgemm_full.trace.txt | 256 | 49.37% | 49.37% | PASS | 42.325 |
| openblas_dgemm.trace.txt | 256 | 8.30% | 8.30% | PASS | 1.372 |
| openblas_dgemm_full.trace.txt | 256 | 7.50% | no stdout | FAIL (FileNotFoundError) | 0.161 |

- Each row counts one actual trace attempt, including the missing-file failure; no test duration estimated.
- The runner already appended these results to John's local change_log.md. This entry transcribes his pasted output for the shared record, not a second execution.
- Previously confirmed ls and gcc plus these three new passes give 5 of 7 real traces confirmed for REQ-025. REQ-025/REQ-026 remain open.
- Next small step: list `*openblas*` in John's project root to identify whether the full trace has another filename or still needs extraction. Resolve the missing file before investigating the separate naive_dgemm rate mismatch under the pending REQ-027 review.
- No simulator, parser, wrapper, test code or expected reference rate changed.

### Automated test run (2026-11-28T04:41:06+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper
- Environment: Linux, Python 3.13.18
- Tests run: 64
- Elapsed wall-clock seconds: 0.440
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated test run (2026-11-28T04:41:10+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose
- Environment: Linux, Python 3.13.18
- Tests run: 70
- Elapsed wall-clock seconds: 0.341
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

## Change Set 25 (rate diagnostic and recorded reference runs), 28 Nov 2026

### User reference-command run (28 Nov 2026, 04:40 UTC, single trace)

- Command: `python3 run_references.py openblas_dgemm_full`
- Environment: John's Git Bash on Windows; Python version not recorded.
- Tests run: 1 reference trace check (not a unittest method).
- Result: PASS. openblas_dgemm_full.trace.txt, expected 7.50%, observed `Cache miss rate: 7.50%`.
- Elapsed wall-clock seconds: 25.268
- Timing scope: simulator process startup and execution, excluding log writing.
- The reference command appended this record to John's local change_log.md automatically.

### User reference-command run (28 Nov 2026, 04:40 UTC, full rerun)

- Command: `python3 run_references.py`
- Environment: John's Git Bash on Windows; Python version not recorded.
- Tests run: 5 reference trace checks, 4 PASS and 1 FAIL.
- Timing scope: simulator process startup and execution, excluding log writing. Total elapsed duration not reported, not recorded.

| Trace | Cache KB | Expected | Observed | Result | Elapsed seconds |
| --- | ---: | ---: | ---: | --- | ---: |
| bw_mem.traces.txt | 4096 | 1.56% | 1.56% | PASS | 1.137 |
| naive_dgemm.trace.txt | 256 | 50.24% | 50.25% | FAIL (rate mismatch) | 1.089 |
| naive_dgemm_full.trace.txt | 256 | 49.37% | 49.37% | PASS | 46.989 |
| openblas_dgemm.trace.txt | 256 | 8.30% | 8.30% | PASS | 1.388 |
| openblas_dgemm_full.trace.txt | 256 | 7.50% | 7.50% | PASS | 29.199 |

- Each row counts one actual trace attempt; no duration estimated or substituted.
- This entry transcribes John's pasted output for the shared record. The runner
  already appended the same records to his local change_log.md, so the local
  history stays the authority for his machine.
- With openblas_dgemm_full now confirmed, 6 of 7 real Table 1 traces match:
  ls 2.17%, gcc 1.89%, bw_mem 1.56%, naive_dgemm_full 49.37%,
  openblas_dgemm 8.30%, openblas_dgemm_full 7.50%. Only naive_dgemm differs,
  printing 50.25% against the expected 50.24%.

### New diagnostic tool (no simulator change)

- Added `diagnose_trace.py`: a standard-library report for one trace that
  imports the unchanged parser, `run_trace()` loop and `Cache`, then prints
  valid accesses with hits and misses, skipped lines, write-backs, the
  unrounded rate to eight decimals, the value the simulator actually prints,
  the rate if skipped lines also counted as accesses, and what one fewer or
  one more miss would print. `--expected XX.XX` adds the rounding boundary
  between the expected value and its neighbour plus a MATCH/DIFFERS line.
- Why: a 0.01-percentage-point gap is usually one access in tens of thousands
  or a denominator choice. The counts decide which, without changing any
  graded behavior. The tool's own stdout is a report, never the required
  one-line result.
- Added `test_diagnose.py` with six checks: hand-counted trace totals and both
  denominators, the report's unrounded value and neighbour rows, MATCH/DIFFERS
  against an expected rate, a missing trace raising FileNotFoundError, the
  command-line report, and a real `cache_sim.py` run still printing exactly
  `Cache miss rate: 66.67%` plus one newline with empty stderr.
- `run_tests.py` default groups now include `test_diagnose`, so the normal
  suite covers the new tool.
- Production files unchanged: `cache.py`, `cache_sim.py`, `trace_parser.py`
  and `run_sim.sh` were not edited.
- README gained a file-map row for each new file and an "Explaining a Rate
  Difference" section; TODO now records 6 of 7 real traces matching with
  naive_dgemm open; roadmap records the missing-trace resolution and the
  open mismatch.

### Local verification (sandbox Linux, not John's timings)

- `python3 test_diagnose.py -v`: 6 tests, OK, 0.060 seconds.
- `python3 run_tests.py`: 70 tests, OK, unittest interval 0.313 seconds,
  recorded by the runner as 0.341 seconds.
- Wrapper on a three-access trace printed exactly `Cache miss rate: 66.67%`
  plus one newline; a missing trace still produced a traceback and no stdout.

### Next small step

- John runs `python3 diagnose_trace.py naive_dgemm.trace.txt --size-kb 256
  --ways 16 --block-size 64 --expected 50.24` and pastes the report, so the
  counts decide whether the 50.25% result is a rounding boundary, a
  denominator choice, or a genuine behavior difference. REQ-027 stays the
  place where the skipped-line rule is confirmed against Table 1.

## Change Set 26 (naive_dgemm diagnostic findings), 28 Nov 2026

### John's diagnostic run (04:43 UTC)

- Command: `python3 diagnose_trace.py naive_dgemm.trace.txt --size-kb 256 --ways 16 --block-size 64 --expected 50.24`.
- Tests run: 1 diagnostic trace check, not a unittest method. Result: DIFFERS. Elapsed seconds: not recorded.
- Exact counts: 1,000,001 valid accesses, 497,514 hits, 502,487 misses, 0 skipped lines and 2,157 write-backs.
- Unrounded miss rate: 50.24864975%, which correctly renders as 50.25%. Including skipped lines cannot change the result because there are none.
- The 50.245% rounding boundary is 502,450.502 misses. At most 502,450 misses would render as 50.24%, so the actual count is 37 misses above that boundary. A one-access difference cannot explain the mismatch.

### Local investigative checks (sandbox Linux, not John's timings)

- An independent set/LRU calculation reproduced the same 497,514 hits, 502,487 misses and 50.24864975% rate.
- Five completed policy comparisons, with elapsed seconds not recorded: standard LRU 50.25%; ignore writes 50.23%; no write allocation 50.42%; no LRU promotion on write hits 50.25%; FIFO 50.25%. None is a justified fix or reproduces 50.24%.
- The trace has 1,000,001 well-formed three-field records: 996,111 reads and 3,890 writes. Therefore REQ-027's malformed-entry choices cannot explain this particular gap.
- Normal rounding is required by other table entries: ls is 2.16845801% and rounds to the listed 2.17%, while openblas_dgemm is 8.29689170% and rounds to 8.30%. Truncating every result to force naive_dgemm to 50.24% would incorrectly change those to 2.16% and 8.29%.
- The partial naive trace is not the literal prefix of the full naive trace; their first three records already differ because the full trace begins with initialization records. No trace data was changed.

### Status and next decision

- Evidence supports either a Table 1/reference discrepancy or an unspecified CPMSim behavior difference; it does not justify changing the parser, cache policy or output rounding to hide the mismatch.
- No production code, tests, reference expectations or simulator output changed. REQ-025 and REQ-026 remain open, and REQ-027 cannot close until this conflict is resolved or explicitly accepted as an exception.
- Next small step: John chooses whether to document the unresolved reference discrepancy and continue, or investigate CPMSim's exact behavior further.

## Change Set 27 (direct CMP$im source comparison), 28 Nov 2026

### Decision and source review

- John chose to investigate CMP$im further before moving on. The handout's `CPM$im` text refers to CMP$im, the Pin-based cache simulator.
- Reviewed the available CMP$im-derived Cache Replacement Championship source mirror at `https://github.com/ramyadhadidi/CRC`, especially `src/LLCsim/crc_cache.cpp`, `crc_cache.h`, `replacement_state.cpp` and `crc_cache_defs.h`.
- Its address formulas discard six block-offset bits and use the next eight bits for 256 sets. Loads and stores both allocate and update recency. True LRU promotes every hit and insertion to stack position zero and selects stack position 15 as the victim. These rules match our implementation.

### Direct local CMP$im verification (sandbox Linux, not John's timing)

- Tests run: 1 direct C++ reference trace check. Result: DIFFERS from Table 1 but MATCHES our simulator exactly. Elapsed seconds: not recorded.
- Compiled the source mirror's unchanged `CRC_CACHE` and LRU replacement classes with a temporary trace-reading driver, then supplied the uploaded `naive_dgemm.trace.txt` at 256 KB, 16 ways and 64-byte blocks.
- CMP$im source output: 1,000,001 lookups, 497,514 hits, 502,487 misses, unrounded rate 50.24864975%, rendered `Cache miss rate: 50.25%`.
- This independently reproduces every count from John's Python diagnostic. The supplied trace plus the available CMP$im implementation therefore does not reproduce Table 1's 50.24%. A table, trace-version or CMP$im-version inconsistency remains possible; the exact historical version used for the table is not available.
- The temporary C++ driver and downloaded source stayed outside the project and submission. No simulator, parser, wrapper, tests or expected reference value changed.

### Documentation and status

- README now records the direct-source result and warns against changing correct cache behavior or globally truncating output to force one match.
- TODO now reflects that all seven real traces ran, six match, and the five-command reference checks are complete; the comparison requirement remains open only for the naive_dgemm conflict.
- REQ-025 and REQ-026 remain open. Next decision: document this as a reference-data exception and proceed carefully, or seek the original reference trace/CMP$im version used to generate Table 1.

### Automated test run (2026-11-28T04:54:02+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose
- Environment: Linux, Python 3.13.18
- Tests run: 70
- Elapsed wall-clock seconds: 0.452
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

## Change Set 28 (approved reference exception and final REQ-027 calibration), 28 Nov 2026

### John-approved exception

- John directed us to document `naive_dgemm` as a reference-data exception and proceed.
- REQ-025 and REQ-026 are now recorded as complete with 9 of 10 Table 1 rates matching exactly and one disclosed exception: observed 50.25% versus the table's 50.24%. The expected value was not changed, and no cache behavior or output rounding was altered to hide the difference.

### REQ-027 local calibration (sandbox Linux, not John's timings)

- Tests run: 10 actual trace calibration checks. Outcome: 9 exact expected matches and 1 John-approved exception. Each row used the real parser and Cache with 16 ways and 64-byte blocks.
- Compared three choices: current malformed-entry handling, adding skipped lines to the denominator, and additional strict hexadecimal-PC-with-colon validation.

| Trace | Skipped | Extra PC-only rejections | Current | Skipped in denominator | Strict PC | Elapsed seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1KB_64B | 0 | 0 | 50.00% | 50.00% | 50.00% | 0.061 |
| 4MB_4B | 0 | 0 | 2.08% | 2.08% | 2.08% | 4.618 |
| 32MB_4B | 0 | 0 | 6.25% | 6.25% | 6.25% | 34.863 |
| bw_mem | 3 | 1 | 1.56% | 1.56% | 1.56% | 2.130 |
| ls | 1 | 0 | 2.17% | 2.17% | 2.17% | 0.574 |
| gcc | 13 | 0 | 1.89% | 1.89% | 1.89% | 0.781 |
| naive_dgemm | 0 | 0 | 50.25% | 50.25% | 50.25% | 2.070 |
| naive_dgemm_full | 1 | 0 | 49.37% | 49.37% | 49.37% | 72.460 |
| openblas_dgemm | 0 | 0 | 8.30% | 8.30% | 8.30% | 2.058 |
| openblas_dgemm_full | 1 | 0 | 7.50% | 7.50% | 7.50% | 47.694 |

- Counting skipped lines as accesses changed no printed two-decimal rate, but was rejected because malformed records are not valid accesses and have no hit/miss outcome.
- Strict PC checks rejected one additional bw_mem record but changed no misses or printed rate. They cannot explain naive_dgemm, which has zero skipped and zero PC-only rejected records.
- Final rule retained: require three fields, R/W and a hexadecimal memory address; skip malformed entries; exclude them from the denominator; leave the unused PC unvalidated.

### Documentation and verification

- `trace_parser.py` and `cache_sim.py` docstrings now record the final REQ-027 rationale. Their executable behavior is unchanged.
- README includes the full calibration table, final parsing rule and John-approved naive_dgemm exception. Stale pending statements were updated.
- TODO reconciles the completed input/cache/reference checks, marks all ten reference rows verified with the one exception noted, and leaves experiments, report, packaging and John's separate-Git execute-bit check for their proper later stages.
- `python3 run_tests.py`: 70 tests PASS, unittest interval 0.389 seconds, runner wall clock 0.452 seconds, 0 failures/errors/skips. The automated record above is this same run.
- No parser, cache, simulator, wrapper, test or reference-comparison behavior changed.

### Next small step

- John replaces the updated files and runs `python3 run_tests.py`; expected 70 tests and OK. Phase 4 is then confirmed complete with the documented naive_dgemm exception. The execute-bit check in John's separate Git repository remains a final-packaging leftover.

## Change Set 29 (John confirms Phase 4), 28 Nov 2026

### User verification (04:55 UTC)

- Command: `python3 run_tests.py` in John's Git Bash on Windows.
- Tests run: 70. Result: PASS, with 0 failures, errors or skips reported.
- unittest elapsed: 5.241 seconds. Timed-runner wall clock: 5.324 seconds, including test loading/execution and excluding log writing.
- John's runner automatically appended the result to his local `change_log.md`; this entry transcribes the pasted output for the shared record and does not represent another execution.
- REQ-027 is confirmed with the final malformed-entry, valid-access-denominator and unused-PC rules. Phase 4 is confirmed complete with 9 of 10 exact Table 1 matches and the John-approved naive_dgemm reference-data exception.
- No simulator, parser, wrapper, test, reference expectation or documentation behavior changed in this confirmation entry.

### Remaining separate leftover

- Before final packaging, verify the `run_sim.sh` execute bit in John's separate Git repository (REQ-021). Experiments, report and final submission belong to later phases.

### Automated test run (2026-11-28T04:59:53+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments
- Environment: Linux, Python 3.13.18
- Tests run: 80
- Elapsed wall-clock seconds: 0.430
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

## Change Set 30 (Phase 5 Group 1: REQ-028 and REQ-029 automation), 28 Nov 2026

### Scope and design decision

- Built only the sensitivity automation group. Actual ls/gcc experiment batches, lowest-rate identification, additional factors and report figures remain later groups.
- Followed the mandatory one-factor-at-a-time design rather than the optional 270-run Cartesian grid. Baseline: 32 KB, 8 ways and 64-byte blocks.
- Selected `ls.trace.txt` and `gcc.trace.txt` as the two real traces. Synthetic traces do not substitute for these selections.

### New experiment entry point

- Added `run_experiments.py`, standard library only and separate from the grading entry point.
- Exact sweeps: 9 cache sizes (1, 4, 16, 32, 64, 256, 1024, 8192, 32768 KB), 6 associativities (1, 2, 4, 8, 16, fully associative) and 5 block sizes (16, 32, 64, 128, 256 B).
- Fully associative resolves to all 512 lines in one set at the baseline. Each sweep holds the other two parameters fixed.
- Produces 20 rows per trace. The common baseline intentionally occurs once in each sweep and is distinguished by the `sweep` column.
- Default command `python3 run_experiments.py` selects ls and gcc and writes `experiment_results.csv`; optional repeated `--trace` and `--output` select other paths.
- Reads each trace once and sends every valid parsed access to all 20 cache objects in order. Uses the unchanged `parse_line()` and `Cache`; cache errors remain outside the parser catch.
- Invalid custom geometries remain visible as `skipped_invalid` CSV rows with a reason rather than disappearing.
- CSV records trace, sweep, all cache settings, policies, status, exact accesses/hits/misses, unrounded miss rate, write-backs, skipped lines, elapsed batch seconds and explicit timing scope.
- One shared interval times one trace across all 20 configurations, including construction, reading and simulation. No per-configuration duration is estimated; CSV writing is excluded.
- Experiment summaries and CSV are separate from `cache_sim.py` and `run_sim.sh`, whose required one-line stdout is unchanged.

### Tests and documentation

- Added `test_experiments.py` with 10 focused checks: exact size/way/block values, baseline holding, full-associative resolution, 20-row design, real-trace defaults, invalid geometry rows, hand-counted batch counts/rates, CSV round trip, real one-command execution and exact graded stdout.
- `run_tests.py` default groups now include `test_experiments`; default total is 80 tests.
- README file map, timed-runner count and Experiment Automation section document the design, command, CSV fields and timing scope. TODO records selected traces and completed automation while actual experiment runs remain pending.
- Root AGENTS.md records the architecture rule that experiment reporting stays separate from graded stdout.
- No existing simulator, parser, cache, wrapper or reference-check behavior changed.

### Local verification (sandbox Linux, not John's timings)

- `python3 test_experiments.py -v`: 10 tests PASS, 0.089 seconds.
- `python3 run_tests.py`: 80 tests PASS, unittest interval 0.399 seconds, runner wall clock 0.430 seconds, 0 failures/errors/skips. The automated record above is the same full run.
- The real CLI test produced 20 CSV rows from a tiny three-access trace and the real unchanged simulator still printed exactly `Cache miss rate: 66.67%` plus one newline with empty stderr.
- No actual ls/gcc experiment result is claimed yet.

### Next small step

- John replaces the updated files and runs `python3 run_tests.py`; expected 80 tests and OK. After his confirmation, the next group runs the actual ls sensitivity batch and identifies its lowest-miss-rate tested configuration.

## John's uploaded Phase 5 test confirmation, 28 Nov 2026

- Tests run: 80. Outcome: PASS (OK).
- unittest duration: 6.096 seconds. Runner elapsed wall-clock interval: 6.179 seconds.
- These are John's pasted timings, not local timings. His runner already appended the local record; this entry transcribes it without claiming an additional execution.

## John's latest requirement confirmation, 28 Nov 2026, 05:25 UTC

- Uploaded output: `python3 run_tests.py` in John's Git Bash on Windows.
- Tests run: 80. Outcome: PASS (OK); every listed test passed.
- unittest test-execution duration: 5.680 seconds.
- Runner elapsed interval: 5.782 seconds, as printed in John's output.
- The runner reported appending this run to John's local change_log.md. This entry transcribes the same run, not an additional execution. No local tests were rerun for this confirmation.
- Confirms the implemented work through REQ-029, including the ten experiment automation tests, subject to the documented naive_dgemm reference-data exception and outstanding final environment/submission checks. REQ-002 documentation remains ongoing.
- Actual ls/gcc experiment sweeps and minimum-rate findings (REQ-030/REQ-031), the additional-factor experiment (REQ-032), report and remaining submission requirements are not established by this test output.
- John's Git execute-bit check and a run on the course fox servers remain unverified.
- Updated TODO to remove the stale pending user confirmation for the experiment tests and stale Python implementation checkboxes; updated roadmap with this run's timings. No simulator behavior changed.

## File-purpose Word guide, 28 Nov 2026

- Created a downloadable ten-page Word guide describing all 21 current simulator ZIP files, supplementary project documents, generated items, and historical non-trace downloads. Memory traces and trace-only archives are excluded.
- Distinguished the required cache.py implementation from cache_sim.py, and identified the older standalone cachesim.py still present in Files. Corrected the earlier statement that no saved legacy copy existed. The legacy program expects parser None results and is incompatible with the current parser's malformed-line ValueError behavior.
- Compared the latest saved simulator ZIP with the working folder: program/test files match; TODO.md and change_log.md have newer working documentation/history entries.
- No source files were deleted, renamed or changed. No simulator tests were rerun: test count and elapsed test duration for this documentation-only request are not recorded.
- Document verification: Word package validation passed; all ten rendered pages were visually reviewed, and first-page references were corrected. No simulator timing was inferred from document generation.

## John's test confirmation after removing the legacy cachesim.py, 28 Nov 2026, 05:54 UTC

- Uploaded output: `python3 run_tests.py` in John's Git Bash on Windows, run after deleting the legacy standalone `cachesim.py`.
- Tests run: 80. Outcome: PASS (OK); every listed test passed.
- unittest test-execution duration: 4.824 seconds.
- Runner elapsed interval: 4.890 seconds, as printed in John's output.
- Confirms the deletion changed nothing: the simulator still imports only `cache.py`, `trace_parser.py` and `cache_sim.py`.
- No source files were changed for this confirmation and no local tests were rerun.
- The follow-up line-count question was answered from a read-only count of project files; no files were modified.

## GitHub push guide, 28 Nov 2026

- Created a downloadable step-by-step guide for pushing the simulator folder from Git Bash on Windows to a GitHub repository: create an empty repository, detect an existing repository, stage and verify the 21 files, restore the execute bit on run_sim.sh, commit with the prepared message file, rename the branch to main, add the HTTPS remote, push, and verify the result.
- Recorded the Windows-specific permission risk: NTFS has no execute bit, so a plain commit records run_sim.sh as 100644 instead of the required 755. The guide's check is `git ls-files -s run_sim.sh` showing 100755.
- Flagged a commit-message correction: the quoted timings (6.096 / 6.179 seconds) predate the newest run (4.824 / 4.890 seconds).
- Confirmed the repository state before the guide: working tree clean, branch main, all 21 simulator files already tracked, and traces, **pycache** and .venv excluded by the simulator .gitignore.
- No simulator source files were changed. No tests were rerun: test count and elapsed test duration for this documentation-only request are not recorded.

## jnw-test published to GitHub, 28 Nov 2026, 06:10 UTC

- John's `git push --force-with-lease origin jnw-test` reported `+ d7de0a6...3cc14a3 jnw-test -> jnw-test (forced update)`, so the remote `jnw-test` branch now equals the local commit `3cc14a3`.
- That commit contains 20 files with 4151 insertions and 212 deletions, deletes the legacy `cachesim.py`, creates `change_log.md`, `diagnose_trace.py`, `run_experiments.py`, `run_references.py`, `run_tests.py` and the five new test files, and changes `run_sim.sh` from mode 100644 to 100755.
- The replaced remote commit `d7de0a6` "Added small memory traces" held only `1KB_64B`, `gcc.trace.txt` and `ls.trace.txt`. John confirmed those were his own uploads through the GitHub web editor and are not wanted in the repository, so dropping that commit was the intended outcome.
- The three trace files remain on John's machine as untracked working files; nothing was deleted locally. They are still visible in `git status` because the simulator `.gitignore` covers `traces/` and `memory_traces/` folders, not these loose filenames.
- No simulator source files were changed for this publication step. No tests were rerun: test count and elapsed test duration are not recorded.

## Remote branch verified and trace-file Git decision, 28 Nov 2026, 06:11 UTC

- John's `git ls-remote origin jnw-test` reported `3cc14a31c56e472851827fdfb783a060ba81a5ba  refs/heads/jnw-test`, confirming the remote branch tip is exactly the local simulator commit.
- John chose to leave `.gitignore` unchanged, so `1KB_64B`, `gcc.trace.txt` and `ls.trace.txt` stay untracked working files that `git status` lists but `git add` of the named simulator files never stages.
- REQ-021 execute-bit verification is now closed: John's `git ls-files --stage -- run_sim.sh` showed `100755`, the commit recorded `mode change 100644 => 100755 run_sim.sh`, and the push carried that mode to GitHub.
- Roadmap updated to record the publication, the verification, the trace-file decision, and the remaining pull-request step.
- No simulator source files were changed. No tests were rerun: test count and elapsed test duration are not recorded.

## Next-session note added, 28 Nov 2026, 06:12 UTC

- John signed off for the night and asked that the real experiment sweeps be explained when he logs back in, rather than run now.
- Added a roadmap item that holds that explanation: what `python3 run_experiments.py` does, the 32 KB / 8-way / 64 B baseline, the three one-factor-at-a-time sweeps, the 20 rows per trace for `ls.trace.txt` and `gcc.trace.txt`, the exact-count CSV at `experiment_results.csv`, the unchanged graded stdout, and how the results feed REQ-030, REQ-031 and REQ-032.
- No sweep was executed and no CSV was produced. No simulator source files were changed. No tests were rerun: test count and elapsed test duration are not recorded.

## Experiment-sweep explanation hold, 29 Nov 2026, 08:57 UTC

- John asked that the pending "explain the experiment sweeps before running anything" item be held until after 2:00 PM local time today, which is 20:00 UTC on 29 Nov 2026 (his clock reads UTC-6).
- The roadmap item now carries that hold explicitly, so the explanation and any sweep run wait until the time has passed.
- No sweep was executed and no CSV was produced. No simulator source files were changed. No tests were rerun: test count and elapsed test duration are not recorded.

### Automated test run (2026-11-29T09:01:37+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments
- Environment: Linux, Python 3.13.18
- Tests run: 80
- Elapsed wall-clock seconds: 0.452
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated test run (2026-11-29T09:01:38+00:00)

- Test groups: test_runner, test_references
- Environment: Linux, Python 3.13.18
- Tests run: 15
- Elapsed wall-clock seconds: 0.229
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

## Professional documentation revision, 29 Nov 2026

- Revised the current Python programs, all eight test modules, the Bash wrapper, README.md, TODO.md, .gitattributes, and the Word file guide using the supplied documentation examples and issue list.
- Added the standard file title, course, project, authors, GitHub, creation date, update date, and detailed overview header to current source and documentation files. The platform-managed .gitignore rules were left unchanged.
- Adopted professional technical wording, removed requirement identifiers, development-stage labels, direct lecture references, outdated review-status statements, and user-facing grader terminology from current source documentation. Earlier change-log entries remain unchanged as historical evidence.
- Clarified the two cache_sim.py interfaces, dirty-block cleaning at eviction, the log2(block_size) offset calculation, the default read operation, command-line interface terminology, independently calculated test expectations, equivalence partitioning, actual file iteration, shell argument boundaries, the diagnostic utility, and missing-Bash skips.
- Reorganized README.md so Python Environment Setup follows Project Overview. Confirmed that requirements.txt does not exist and is unnecessary because every module belongs to the Python standard library. Removed the dependency placeholder and warning and gave Timed Test Runner its own explanatory section.
- Replaced the former LRU example label with the descriptive seven-access fully associative A/B/C/D/E/B/F sequence and explained the behavior it verifies.
- Created cache_simulator_file_guide_v2.docx with Purpose, Description, Notes in that order. Removed the deleted legacy main-program section and excluded memory traces. All seven rendered pages were visually inspected after layout adjustment; no clipping, overflow, missing text, or blank pages remained.
- Local verification on Linux with Python 3.13.18: 80 default tests passed in 0.452 seconds, followed by 15 supporting-tool tests passed in 0.229 seconds. Zero failures, errors, or skips occurred in either invocation. These are local measurements, not user-reported timings.
- Python syntax compilation and the current-source terminology audit passed. run_sim.sh remained mode 755. No full reference trace or sensitivity experiment was run for this documentation revision.

## Documentation package verification, 29 Nov 2026

- Created cache-simulator-cs5513-documentation-v2.zip with exactly 21 flat files, including hidden Git configuration files and excluding memory traces, repository metadata, virtual environments, and Python bytecode.
- Verified that the archive stores run_sim.sh as mode 755. A fresh Linux extraction preserved mode 755 without a chmod repair.
- Local archive smoke check: 1 direct execution, PASS, 0.032 seconds. The three-access fixture produced exactly `Cache miss rate: 66.67%\n`, empty stderr, and exit status 0. This is a locally measured archive check, not a user-reported timing.
- The standalone change log retains this post-package verification entry; the ZIP contains the source and documentation snapshot assembled for that check.
- Repeated final-archive verification after Markdown whitespace cleanup: 1 direct execution, PASS, 0.032 seconds. The final 21-file ZIP again preserved mode 755 and produced exactly `Cache miss rate: 66.67%\n`, empty stderr, and exit status 0 after fresh Linux extraction. This repeat is retained separately rather than replacing the first measurement.

## test_cache.py documentation, 30 Nov 2026

- Added to the module docstring where the tests came from (cache rules, example-trace settings, corner cases, common mistakes) and a plain explanation of "hand-calculated" with a worked table for test_tiny_direct_mapped_high_conflict.
- Added a Purpose and Source paragraph to each of the seven test-group docstrings. No test logic or expected values changed.
- Local verification on Linux with Python 3.13.18: 31 test_cache.py tests, PASS, 0.017 seconds. Zero failures, errors, or skips. Local measurement, not a user-reported timing.

## User-reported test run, 30 Nov 2026

- Command: python3 run_tests.py, run by John in D:\Git\cache-simulator-cs5513\cache-simulator-cs5513.
- Environment: Windows; Python version not recorded.
- Tests run: 92
- unittest elapsed seconds: 5.453; run_tests.py recorded elapsed seconds: 5.617
- Result: PASS (OK). Failures, errors, and skips: not recorded individually; OK reports none failed.
- Note: the current project default suite has 80 tests. The 92-test count indicates this folder's test files differ from the current project copy; not yet investigated.
- Preceding run in the same session: ./run_sim.sh ls.trace.txt printed `Cache miss rate: 1.59%`.

## Imported uploaded history, 1 Dec 2026

The following entries are preserved from John's uploaded change log. They
are prior records, not verification performed in this integration session.
The Windows 92-test, 5.617-second entry corresponds to the previously pasted
run retained above; both source records are preserved, not two distinct runs.
Imported reference/policy checks did not report durations (not recorded).
Mutation-check counts and durations were not recorded.

### Automated test run (2026-11-30T17:35:40+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments
- Environment: Linux, Python 3.13.18
- Tests run: 80
- Elapsed wall-clock seconds: 0.484
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

## FIFO replacement option and geometry rule revision, 30 Nov 2026

### Decisions

- Added FIFO as the additional replacement policy because it is deterministic, so its tests use hand-traced expected values in the same way as the LRU tests. Random replacement was not added.
- LRU remains the default. `run_sim.sh` passes no options, so the graded command is unchanged.
- The guidance document requires caches "of any sizes and any associativities/ways." Capacity and associativity no longer need to be powers of two. Only the block size and the resulting set count must be powers of two, because `split_address()` uses bit shifts and masks.

### FIFO replacement

- `cache.py`: added `POLICIES` and a `policy` constructor argument ("LRU" default, "FIFO"). Under FIFO, a hit leaves the tag at its arrival position; eviction still removes the first entry. A write hit sets the dirty bit without moving the tag. Unknown policy names raise `ValueError`.
- `cache_sim.py`: added `--policy {LRU,FIFO}`; lowercase input is accepted and other values exit with status 2.
- `run_experiments.py`: added a `policy` field to `Configuration` and a `replacement_policy` sweep pairing LRU and FIFO at 1, 2, 4, 8, 16 ways and fully associative. Each trace now produces 32 rows. The `replacement_policy` CSV column records each row's policy.
- Tests: `TestFIFO` in `test_cache.py` (five tests), two command-line tests in `test_sim.py`, and three new tests in `test_experiments.py` (one existing row-count test was revised). The `test_sim.py` constructor observer now accepts the policy argument.

### Geometry rule revision

- `count_sets()` now requires a positive capacity and way count, a power-of-two block size, a capacity that holds a whole number of blocks, a block count divisible by the way count, and a power-of-two set count.
- `test_cache.py`: replaced the power-of-two rejection test with tests that accept a 48 KB, 12-way cache (64 sets) and a 192-byte, 3-way cache, and reject six invalid geometries.

### Documentation

- Updated module docstrings, README.md (overview, file map, command options, geometry rules, FIFO section, test counts, sensitivity design), TODO.md, and run_tests.py.

### Verification

- Mutation checks: promoting tags on FIFO hits failed three FIFO tests, and removing the set-count check failed the geometry rejection test.

### Automated test run (2026-11-30T20:03:49+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments
- Environment: Linux, Python 3.13.18
- Tests run: 92
- Elapsed wall-clock seconds: 0.589
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated test run (2026-11-30T20:03:49+00:00)

- Test groups: test_references, test_runner
- Environment: Linux, Python 3.13.18
- Tests run: 15
- Elapsed wall-clock seconds: 0.237
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Post-change reference and policy check, 30 Nov 2026

- All ten supplied traces at their reference configurations reproduced the earlier results: nine exact matches and the documented `naive_dgemm` 50.25% exception.
- LRU and FIFO at 32 KB, 8 ways, 64 B blocks: gcc 1.91% and 2.07%; ls 2.19% and 2.41%. These are sanity checks, not the final sensitivity measurements.
- A 48 KB, 12-way run on gcc completed (1.69%), confirming that geometry which is not a power of two is accepted end to end.

### Automated test run (2026-11-30T21:00:35+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments
- Environment: Windows, Python 3.14.10
- Tests run: 92
- Elapsed wall-clock seconds: 5.617
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

## Reviewed simulator integration, 1 Dec 2026

- Delivered the unchanged 21-file simulator backup before inspecting uploads.
- Reviewed and integrated the uploaded FIFO implementation, optional CLI policy, 32-row policy-aware CSV writer, updated tests, README and TODO.
- The uploaded version already accepts 96 KB/3-way (512 sets), 48 KB/6-way (128 sets), and 192 KB/12-way (256 sets). It still rejected a 48 KB/8-way cache (96 sets), accepted negative trace addresses, and repeated validation and bit-width calculations on each access.
- Removed the power-of-two set-count restriction. Whole blocks, complete equal sets, positive capacity/ways, and power-of-two blocks remain required. Generic quotient/remainder placement handles other set counts.
- Cache construction now prepares constant geometry and address arithmetic once. The standalone splitter retains direct-call validation.
- Negative addresses now raise ValueError in parse_line and are skipped by both existing parser-only exception boundaries; cache/file failures remain visible. Direct negative cache calls are rejected before mutation.
- Preserved the readable hand-calculated example and all previous group-purpose explanations, added FIFO and extension-group purposes, and explicit purpose docstrings for every cache test.
- Preserved both histories rather than replacing the project's log with the shorter upload. The default test count now reflects the integrated regression tests.
- Python CSV labels now match the selected execution policy.
- No real reference traces or report experiment sweeps ran in this session; full-trace regression remains unverified here because traces are not in the project.

### Local pre-integration uploaded-version verification

- Environment: Linux, Python 3.13.18.
- Tests run: 92; result: PASS; unittest elapsed: 0.551 seconds; runner elapsed: 0.610 seconds.
- Failures: 0; errors: 0; skips: 0. This is a new local measurement, not John's Windows timing.

### Automated test run (2026-12-01T00:34:08+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments
- Environment: Linux, Python 3.13.18
- Tests run: 104
- Elapsed wall-clock seconds: 0.667
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated test run (2026-12-01T00:34:20+00:00)

- Test groups: test_references, test_runner
- Environment: Linux, Python 3.13.18
- Tests run: 15
- Elapsed wall-clock seconds: 0.218
- Result: FAIL
- Failures: 1; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated test run (2026-12-01T00:34:56+00:00)

- Test groups: test_references, test_runner
- Environment: Linux, Python 3.13.18
- Tests run: 15
- Elapsed wall-clock seconds: 0.221
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Supporting-test correction

- The 15-test supporting run failed one assertion because test_runner.py still expected four parser tests. The parser now has six, including negative-address rejection and the zero-address boundary.
- The failed run remains recorded: unittest 0.188 seconds, runner 0.218 seconds; one failure, no errors or skips.
- Updated that concrete count to six, without changing runner behavior.
- Supporting rerun: 15 tests PASS; unittest 0.193 seconds, runner 0.221 seconds; no failures, errors, or skips.
- Default integration run: 104 tests PASS; unittest 0.620 seconds, runner 0.667 seconds; no failures, errors, or skips.
- All timings in this section are local Linux measurements, not John's Windows timings.

## Reviewed ZIP verification, 1 Dec 2026

- Fresh Linux extraction of the reviewed ZIP: 119 Python tests PASS, unittest 0.779 seconds, runner 0.827 seconds; no failures, errors, or skips.
- Fresh Linux extraction direct wrapper smoke: 1 check PASS, 0.040 seconds; exact stdout Cache miss rate: 66.67%, empty stderr, exit 0, execute permission preserved without chmod.
- These timings are local Linux measurements, separate from John's Windows measurements.

## Review follow-up: test_cache.py fixes and documentation cleanup, 1 Dec 2026

### Resolution of earlier open notes

- The "User-reported test run, 30 Nov 2026" entry recorded 92 tests where the project then had 80, marked "not yet investigated." The 92 tests came from the FIFO and geometry changes (v3). No further investigation is needed.
- The "test_cache.py documentation, 30 Nov 2026" entry cites 31 test_cache.py tests. That count predates v3; test_cache.py now has 45.
- The "Reviewed simulator integration" entry states that full-trace regression remained unverified. All ten supplied traces were rerun at their reference configurations on the reviewed version: nine exact matches and the documented naive_dgemm 50.25% result, with skipped-line counts unchanged from v3.
- Non-power-of-two set counts were cross-checked against a separately written minimal simulator on gcc.trace.txt for 48 KB/8-way, 96 KB/3-way, and 40 KB/5-way under LRU and FIFO. All six results matched exactly.
- Some earlier entries appear out of date order. Entries are left in place because this log is append-only.

### test_cache.py

- Replaced the `op == "W" or hit` dirty-bit check with an explicit expected_dirty_a list. The old expression matched this sequence by coincidence; a read hit on a clean line would have made it expect a dirty bit.
- Corrected the TestWriteBack comment that described LRU eviction as evicting "the oldest block."
- test_same_block_same_place now checks both addresses against (0, 0) instead of comparing two outputs of split_address with each other.
- Added test_48_bit_trace_address with a hand-calculated set and tag for 0x7FFF5FBFF040.
- Removed two assertions already implied by the following list check, and a comment about an order the test never checked.
- Standardized on "hand-calculated" for expected values worked out from the cache rules.
- Reworded "prevents a later edit from silently regressing it" and "cannot silently break it": tests detect regressions.
- Rewrote the TestGeometryExtensions docstring so it describes the geometries instead of a person, and gave its tests summary lines that state what they verify.
- Wrapped or shortened every line longer than 79 characters.
- Mutation check: making a read hit clear the dirty bit failed four tests, including the rewritten dirty-bit test.

### Documentation

- Updated test counts: test_cache.py 45, default suite 105.
- Fixed this file's "Last updated" header, which had moved backward to Nov 29.

### Automated test run (2026-12-01T01:53:06+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments
- Environment: Linux, Python 3.13.18
- Tests run: 105
- Elapsed wall-clock seconds: 0.696
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated test run (2026-12-01T01:53:06+00:00)

- Test groups: test_references, test_runner
- Environment: Linux, Python 3.13.18
- Tests run: 15
- Elapsed wall-clock seconds: 0.227
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

## Experiment CSV appends with run timestamps, 1 Dec 2026

### Decisions

- run_experiments.py now appends to the destination CSV instead of overwriting it, so earlier runs are kept.
- Added run_timestamp as the first CSV column. It records the run's start in local time as YYYY-MM-DD HH:MM:SS, a format Excel reads as a date and time. All rows from one run share the value.
- A CSV whose header differs from the current columns is rejected before any simulation runs, and the file is left unchanged. This keeps rows with different column layouts out of one file. A header saved by Excel with a byte-order mark is accepted, and a missing final newline is repaired before appending.

### Changes

- run_experiments.py: added check_output(), TIMESTAMP_FORMAT, and the run_timestamp field; write_csv() appends, writes the header only for a new or empty file, and reports whether it started a new file. The completion message reads "Wrote N rows" for a new file and "Appended N rows" otherwise, followed by the run timestamp.
- test_experiments.py: five new tests covering header-once appends, a shared Excel-readable timestamp, rejection of a mismatched header without changing the file, an Excel-saved header, and two command-line runs followed by an early exit on a mismatched file.
- README.md: new "Where Results Are Saved" section; updated test counts (test_experiments.py 20, default suite 110). Also updated run_tests.py and TODO.md.

### Verification

- Two real runs of ls.trace.txt into one file produced 64 rows under one header with two distinct run timestamps. Direct-mapped LRU and FIFO rows matched (3.1596%), and 8-way rows gave 2.19% (LRU) and 2.41% (FIFO).
- Mutation check: restoring overwrite mode failed three of the new tests.

### Automated test run (2026-12-01T02:55:44+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments
- Environment: Linux, Python 3.13.18
- Tests run: 110
- Elapsed wall-clock seconds: 0.817
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated test run (2026-12-01T02:55:44+00:00)

- Test groups: test_references, test_runner
- Environment: Linux, Python 3.13.18
- Tests run: 15
- Elapsed wall-clock seconds: 0.222
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

## Documentation scope cleanup, 1 Dec 2026

- Removed references to a separate web project from README.md and change_log.md, and deleted its notes file. Entries about that project were removed; simulator test confirmations and verification records that shared those entries were kept under their own headings.
- No simulator, wrapper, or test behavior changed.

### Automated test run (2026-12-01T03:18:32+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments
- Environment: Linux, Python 3.13.18
- Tests run: 110
- Elapsed wall-clock seconds: 0.862
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated test run (2026-12-01T03:18:32+00:00)

- Test groups: test_references, test_runner
- Environment: Linux, Python 3.13.18
- Tests run: 15
- Elapsed wall-clock seconds: 0.206
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

## TODO.md removed, 1 Dec 2026

- Deleted TODO.md and removed its README.md file-map row and the packaging note that pointed to it. Earlier change log entries that mention TODO.md are kept as history.
- No simulator, wrapper, or test behavior changed.

### Automated test run (2026-12-01T03:19:06+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments
- Environment: Linux, Python 3.13.18
- Tests run: 110
- Elapsed wall-clock seconds: 0.842
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated test run (2026-12-01T03:19:06+00:00)

- Test groups: test_references, test_runner
- Environment: Linux, Python 3.13.18
- Tests run: 15
- Elapsed wall-clock seconds: 0.206
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated test run (2026-12-01T03:22:12+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments
- Environment: Windows, Python 3.14.10
- Tests run: 110
- Elapsed wall-clock seconds: 5.874
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated test run (2026-12-01T03:23:22+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments
- Environment: Windows, Python 3.14.10
- Tests run: 110
- Elapsed wall-clock seconds: 4.573
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated test run (2026-12-01T03:34:09+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments
- Environment: Windows, Python 3.14.10
- Tests run: 110
- Elapsed wall-clock seconds: 5.717
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated test run (2026-12-01T03:34:34+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments
- Environment: Windows, Python 3.14.10
- Tests run: 110
- Elapsed wall-clock seconds: 3.998
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated test run (2026-12-01T19:47:37+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments
- Environment: Windows, Python 3.13.14
- Tests run: 110
- Elapsed wall-clock seconds: 5.036
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated test run (2026-12-08T01:50:55+00:00)

- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments, test_compat
- Environment: Windows, Python 3.14.10
- Tests run: 126
- Elapsed wall-clock seconds: 9.365
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.

### Automated test run (2026-12-08T02:14:12+00:00)

- Test groups: test_references, test_diagnose, test_compat
- Environment: Windows, Python 3.14.10
- Tests run: 23
- Elapsed wall-clock seconds: 1.015
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.


### Automated test run (2026-12-08T02:36:29+00:00)
- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments, test_compat
- Environment: Windows, Python 3.14.10
- Tests run: 126
- Elapsed wall-clock seconds: 6.605
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.


### Automated test run (2026-12-08T03:01:36+00:00)
- Test groups: test_cache, test_compat
- Environment: Windows, Python 3.14.10
- Tests run: 63
- Elapsed wall-clock seconds: 0.213
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.


### Automated test run (2026-12-08T03:02:57+00:00)
- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments, test_compat
- Environment: Windows, Python 3.14.10
- Tests run: 135
- Elapsed wall-clock seconds: 6.640
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.


### Automated test run (2026-12-08T03:06:11+00:00)
- Test groups: test_sim, test_experiments, test_compat
- Environment: Windows, Python 3.14.10
- Tests run: 65
- Elapsed wall-clock seconds: 3.403
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.


### Automated test run (2026-12-08T03:07:45+00:00)
- Test groups: test_parser, test_cache, test_sim, test_wrapper, test_diagnose, test_experiments, test_compat
- Environment: Windows, Python 3.14.10
- Tests run: 136
- Elapsed wall-clock seconds: 8.010
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.


### Automated test run (2026-12-08T04:13:02+00:00)
- Test groups: test_references
- Environment: Windows, Python 3.14.10
- Tests run: 8
- Elapsed wall-clock seconds: 0.720
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.


### Automated test run (2026-12-08T04:15:22+00:00)
- Test groups: test_references
- Environment: Windows, Python 3.14.10
- Tests run: 8
- Elapsed wall-clock seconds: 0.762
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.


### Automated test run (2026-12-08T04:34:21+00:00)
- Test groups: test_references
- Environment: Windows, Python 3.14.10
- Tests run: 9
- Elapsed wall-clock seconds: 3.196
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.


### Automated test run (2026-12-08T04:37:14+00:00)
- Test groups: test_references
- Environment: Windows, Python 3.14.10
- Tests run: 9
- Elapsed wall-clock seconds: 3.045
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.


### Automated test run (2026-12-08T04:50:21+00:00)
- Test groups: test_references
- Environment: Windows, Python 3.14.10
- Tests run: 9
- Elapsed wall-clock seconds: 3.056
- Result: PASS
- Failures: 0; errors: 0; skipped: 0; expected failures: 0; unexpected successes: 0
- Timing scope: test loading and execution, excluding log writing.
