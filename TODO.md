## 1. Group Formation (p. 1, §2.1)

- [x] Form a group of 2–3 students, or obtain instructor permission to work individually
- [x] Sign up through **Canvas → People → Groups**. **Due November 15, 2026.**

## 2. Input and Trace Processing (pp. 1–3, §§2.3–2.4)

- [x] Accept a command-line argument specifying the path to a memory trace file
- [x] Open the specified trace file and process its memory accesses in order
- [x] Parse trace entries in the supplied format: `PC_ADDRESS: R|W MEMORY_ADDRESS`
- [x] Extract the hexadecimal memory address used for each access
- [x] Recognize read (`R`) and write (`W`) operations
- [x] Use the supplied virtual addresses for cache tag and placement calculations
- [x] Skip malformed or incorrect trace entries without crashing
- [x] Decompress the provided `.gz` traces and test using the extracted text files
- [x] Process trace files one line at a time

**Final REQ-027 review:**
- [x] Re-evaluated REQ-005 and the REQ-007 choice to leave the unused PC unvalidated against all ten Table 1 traces. Retained the three parser checks, skipped malformed entries, and excluded them from the valid-access denominator. Strict PC validation and counting skipped lines as accesses produced no better printed match.

Example trace entries:

```text
0x7f53a8cb3c23: W 0x7fffa80977a8
0x7f53a8cb4860: W 0x7fffa80977a0
0x7f53a8cb4864: W 0x7fffa8097798
```

## 3. Development Environment (p. 1, §2.2)

- [ ] Implement the simulator **only in Python3**
- [ ] Confirm access to the CS department's **fox servers**, the grading environment
- [ ] Verify that the simulator runs correctly on a fox server
- [ ] Use Python 3 and standard packages

## 4. Cache Simulator Implementation (pp. 2–3, §2.4)

- [x] Implement set-associative cache simulation
- [x] Support a range of cache capacities
- [x] Support a range of associativities (numbers of ways)
- [x] Support a direct-mapped cache (1-way associative)
- [x] Support a fully associative cache
- [x] Correctly identify cache lines and calculate placement (set index and tag)
- [x] Correctly detect hits and misses
- [x] Implement **true Least Recently Used (LRU)** replacement, not an approximate LRU policy (REQ-014 confirmed by John's 28 passing tests)
- [x] Implement a **write-back** cache policy (REQ-015 confirmed by John's 31 passing tests)
- [x] Handle cache misses as accesses served by main memory
- [x] Track the number of memory accesses and cache misses
- [x] Calculate the cache miss rate correctly (REQ-016 confirmed by John's 14 passing tests)
- [x] REQ-023 setup: use **64-byte blocks** for all distinct reference cache
  configurations; actual Table 1 comparisons are complete with one approved exception
- [x] Make cache size and associativity configurable
- [x] Make block size configurable for experiments, with a 64-byte default

## 5. Required Output Format (p. 3, §2.5)

- [x] Print the final cache miss rate to **standard output (stdout)** (REQ-019 confirmed by John's 19 passing tests)
- [x] Match the specified output format exactly, for example:

  ```text
  Cache miss rate: 66.67%
  ```

- [x] Ensure the submitted program prints **only this one line** to stdout (REQ-019 confirmed by John's 19 passing tests)

## 6. Testing and Validation (pp. 2–3, §§2.3 and 3)

- [x] Write short synthetic traces to test **cache-line identification** (REQ-017: same-block offsets checked through text traces)
- [x] Write short synthetic traces to test **placement** (REQ-017: direct-mapped and fully associative text traces)
- [x] Write short synthetic traces to test **replacement**, especially true LRU (REQ-017: Week 13 direct and integration checks; confirmed by John's 18 passing tests)
- [x] Test different cache sizes and associativities
- [x] Test larger, regular **synthetic** traces (REQ-024: 1KB_64B 50.00%, 4MB_4 2.08%, 32MB_4B 6.25%, all user-confirmed)
- [x] Test irregular **real application** traces (all seven run; six match exactly, and John approved the investigated `naive_dgemm` reference-data exception)
- [x] Compare simulator results to the supplied reference miss rates (9 of 10 match exactly; both our simulator and the available CMP$im-derived C++ source print 50.25% for `naive_dgemm`, against the table's 50.24%, and John approved that sole exception)
- [x] Run `python3 run_references.py` to check the five remaining REQ-025 traces sequentially and log each elapsed duration (John completed these runs; the command remains available for reruns)
- [x] Test empty or invalid traces (REQ-016 and REQ-018 tests cover empty, all-invalid, and malformed traces)
- [x] Record expected and observed miss rates (change_log.md records each run with its duration)

### Phase 2/3 small-group review status

- [x] REQ-013: each valid entry reaches the cache exactly once in trace order,
  with an exact hand-checked hit/miss sequence through the parser and loop.
- [x] REQ-014: exact per-set LRU order, read/write hit promotion, newest
  insertion, repeated least-recent evictions, and independent sets verified
  locally and confirmed by John's 28 passing tests.
- [x] REQ-015: deferred writes, read-preserved dirty bits, exact dirty-victim
  write-back counts, fresh replacement dirty bits, and interaction with LRU
  verified locally and confirmed by John's 31 passing tests.
- [x] REQ-016: unrounded misses / valid accesses, excluding skipped lines
  and write-backs; all misses, repeated hits, and the existing zero-access
  convention verified locally and confirmed by John's 14 passing tests.
- [x] REQ-018 acceptance checks: all three exact corner configurations run
  through real text traces with hand-checked address/hit/miss sequences and
  final contents; confirmed by John's 17 passing tests. Its REQ-017 dependency
  is now satisfied, confirmed by his passing Week 13 integration test.
- [x] REQ-017: identification, placement, and replacement evidence reviewed;
  Week 13 A/B/C/D/E/B/F text trace checks every hit/miss and recency order.
  Confirmed complete by John's 18 passing simulation tests.

### Reference trace validation (p. 2, Table 1)

The expected percentages below apply to the listed **test** cache configurations, not the final submission configuration.

| Verified | Trace | Reference cache | Reference miss rate |
|:---:|---|---|---:|
| [x] | `1KB 64B` | 1KB, 16-way | 50.00% |
| [x] | `4MB 4B` | 4MB, 16-way | 2.08% |
| [x] | `32MB 4B` | 4MB, 16-way | 6.25% |
| [x] | `bw mem` | 4MB, 16-way | 1.56% |
| [x] | `ls` | 32KB, 16-way | 2.17% |
| [x] | `gcc` | 32KB, 16-way | 1.89% |
| [x] | `naive dgemm` | 256KB, 16-way | 50.24% reference; 50.25% approved exception |
| [x] | `naive dgemm full` | 256KB, 16-way | 49.37% |
| [x] | `openblas dgemm` | 256KB, 16-way | 8.30% |
| [x] | `openblas dgemm full` | 256KB, 16-way | 7.50% |

John approved `naive_dgemm` as a reference-data exception on 28 Nov 2026 after
both our simulator and the available CMP$im-derived source produced 50.25%.

## 7. Required Experiments (p. 3, §3, Step 4)

- [x] Select a **first real application** memory trace: `ls.trace.txt`
- [ ] Run the first trace across **different cache sizes**
- [ ] Run the first trace across **different associativities**
- [ ] Identify the lowest miss rate among the tested configurations for the first trace
- [x] Select **at least one additional real application** memory trace: `gcc.trace.txt`
- [ ] Repeat the cache-size and associativity comparisons for the additional trace
- [ ] Identify the lowest miss rate among the tested configurations for the additional trace
- [ ] Evaluate **at least one additional performance factor** beyond the provided sizes, ways, and traces. The assignment suggests a non-LRU replacement policy, a non-write-back write policy, or a trace from another real application
- [ ] Prepare figures and/or tables summarizing experimental results

### Phase 5 automation status
- [x] REQ-028 design: exact 9-value size, 6-value associativity and 5-value block sweeps use the 32 KB, 8-way, 64 B baseline, producing 20 rows per trace; impossible custom geometries are recorded as skipped rows.
- [x] REQ-029 automation: `run_experiments.py` defaults to ls and gcc, reads each trace once for all 20 configurations, and writes exact-count CSV separately from graded stdout.
- [x] Focused verification: 10 experiment tests pass locally, including exact sweep values, hand-counted results, CSV output, invalid rows and unchanged simulator output; John's confirmation is pending.
- [ ] Run the actual ls/gcc sensitivity batches and identify the lowest-miss-rate configurations (REQ-030/REQ-031).

## 8. Report (pp. 3–4, §3, Step 5)

- [ ] Create a **cover page** with all group members' names
- [ ] Include the **class name**, **report title**, and **date** on the cover page
- [ ] Briefly describe the **simulator implementation**
- [ ] Describe the **experiments conducted**
- [ ] Present the **experiment results**, including figures and/or tables
- [ ] Include an **individual contribution summary**
- [ ] Export the report as a single PDF named **`report.pdf`**

## 9. Wrapper Script and Final Configuration (p. 4, §4)

- [x] Create a Bash wrapper script named **`run_sim.sh`** (REQ-020 confirmed by John's three passing tests)
- [x] Make the wrapper accept **one command-line parameter**, the memory trace file path (REQ-020 confirmed by John's three passing tests)
- [x] Make the wrapper launch the Python simulator using that file (REQ-020 confirmed by John's three passing tests)
- [x] REQ-021: direct execution, shebang, LF, and archive mode 755 verified
  locally, including fresh Linux unzip without chmod; John's manual direct
  invocation passed at 1.59%; corrected four-test run confirmed by John.
- [ ] Verify the execute bit in John's separate Git repository before final
  submission; the repository is not accessible here.
- [x] Configure the submitted simulator to use a **1 MB cache** (REQ-022 confirmed by John's 29 passing simulation/wrapper tests)
- [x] Configure the submitted simulator to use **16-way associativity** (REQ-022 confirmed by John's 29 passing simulation/wrapper tests)
- [x] Configure the submitted simulator to use **true LRU** replacement (REQ-022 graded-default trace verified locally)
- [x] Configure the submitted simulator to use the **write-back** policy (REQ-022 graded-default dirty eviction verified locally)
- [x] Test the required invocation:

  ```bash
  ./run_sim.sh a_mem_trace.txt
  ```

- [x] Verify output contains **only** the miss-rate line in the specified format

## 10. Packaging and Canvas Submission (p. 4, §4)

- [ ] Include **all required Python simulator files**
- [ ] Include **`run_sim.sh`**
- [ ] Include **`report.pdf`**
- [ ] Create one archive named exactly **`cache_sim.zip`**
- [ ] Ensure **all files are at the ZIP root**, with **no directories** inside the archive
- [ ] Verify required filenames and case sensitivity
- [ ] Confirm the archive includes everything needed to run the simulator
- [ ] Upload **`cache_sim.zip`** to **Canvas by December 9, 2026, 11:59 p.m.**

## Submission Warning (p. 4, §4)

**Warning:** Incorrect filenames, execution errors, or improper output formatting may result in a 20% penalty or a zero grade.  Filenames are case-sensitive.



