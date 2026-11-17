## 1. Group Formation (p. 1, §2.1)

- [x] Form a group of 2–3 students, or obtain instructor permission to work individually
- [x] Sign up through **Canvas → People → Groups**. **Due November 15, 2026.**

## 2. Input and Trace Processing (pp. 1–3, §§2.3–2.4)

- [ ] Accept a command-line argument specifying the path to a memory trace file
- [ ] Open the specified trace file and process its memory accesses in order
- [ ] Parse trace entries in the supplied format: `PC_ADDRESS: R|W MEMORY_ADDRESS`
- [ ] Extract the hexadecimal memory address used for each access
- [ ] Recognize read (`R`) and write (`W`) operations
- [ ] Use the supplied virtual addresses for cache tag and placement calculations
- [ ] Skip malformed or incorrect trace entries without crashing
- [ ] Decompress the provided `.gz` traces and test using the extracted text files
- [ ] Process trace files one line at a time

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

- [ ] Implement set-associative cache simulation
- [ ] Support a range of cache capacities
- [ ] Support a range of associativities (numbers of ways)
- [ ] Support a direct-mapped cache (1-way associative)
- [ ] Support a fully associative cache
- [ ] Correctly identify cache lines and calculate placement (set index and tag)
- [ ] Correctly detect hits and misses
- [ ] Implement **true Least Recently Used (LRU)** replacement, not an approximate LRU policy
- [ ] Implement a **write-back** cache policy
- [ ] Handle cache misses as accesses served by main memory
- [ ] Track the number of memory accesses and cache misses
- [ ] Calculate the cache miss rate correctly
- [ ] Use a **64-byte cache-line size** when validating against the supplied reference results
- [ ] Make cache size and associativity configurable

## 5. Required Output Format (p. 3, §2.5)

- [ ] Print the final cache miss rate to **standard output (stdout)**
- [ ] Match the specified output format exactly, for example:

  ```text
  Cache miss rate: 66.67%
  ```

- [ ] Ensure the submitted program prints **only this one line** to stdout

## 6. Testing and Validation (pp. 2–3, §§2.3 and 3)

- [ ] Write short synthetic traces to test **cache-line identification**
- [ ] Write short synthetic traces to test **placement**
- [ ] Write short synthetic traces to test **replacement**, especially true LRU
- [ ] Test different cache sizes and associativities
- [ ] Test larger, regular **synthetic** traces
- [ ] Test irregular **real application** traces
- [ ] Compare simulator results to the supplied reference miss rates (table below)
- [ ] Test empty or invalid traces
- [ ] Record expected and observed miss rates

### Reference trace validation (p. 2, Table 1)

The expected percentages below apply to the listed **test** cache configurations, not the final submission configuration.

| Verified | Trace | Reference cache | Reference miss rate |
|:---:|---|---|---:|
| [ ] | `1KB 64B` | 1KB, 16-way | 50.00% |
| [ ] | `4MB 4B` | 4MB, 16-way | 2.08% |
| [ ] | `32MB 4B` | 4MB, 16-way | 6.25% |
| [ ] | `bw mem` | 4MB, 16-way | 1.56% |
| [ ] | `ls` | 32KB, 16-way | 2.17% |
| [ ] | `gcc` | 32KB, 16-way | 1.89% |
| [ ] | `native dgemm` | 256KB, 16-way | 50.24% |
| [ ] | `native dgemm full` | 256KB, 16-way | 49.37% |
| [ ] | `openblas dgemm` | 256KB, 16-way | 8.30% |
| [ ] | `openblas dgemm full` | 256KB, 16-way | 7.50% |

## 7. Required Experiments (p. 3, §3, Step 4)

- [ ] Select a **first real application** memory trace
- [ ] Run the first trace across **different cache sizes**
- [ ] Run the first trace across **different associativities**
- [ ] Identify the lowest miss rate among the tested configurations for the first trace
- [ ] Select **at least one additional real application** memory trace
- [ ] Repeat the cache-size and associativity comparisons for the additional trace
- [ ] Identify the lowest miss rate among the tested configurations for the additional trace
- [ ] Evaluate **at least one additional performance factor** beyond the provided sizes, ways, and traces. The assignment suggests a non-LRU replacement policy, a non-write-back write policy, or a trace from another real application
- [ ] Prepare figures and/or tables summarizing experimental results

## 8. Report (pp. 3–4, §3, Step 5)

- [ ] Create a **cover page** with all group members' names
- [ ] Include the **class name**, **report title**, and **date** on the cover page
- [ ] Briefly describe the **simulator implementation**
- [ ] Describe the **experiments conducted**
- [ ] Present the **experiment results**, including figures and/or tables
- [ ] Include an **individual contribution summary**
- [ ] Export the report as a single PDF named **`report.pdf`**

## 9. Wrapper Script and Final Configuration (p. 4, §4)

- [ ] Create a Bash wrapper script named **`run_sim.sh`**
- [ ] Make the wrapper accept **one command-line parameter**, the memory trace file path
- [ ] Make the wrapper launch the Python simulator using that file
- [ ] Configure the submitted simulator to use a **1 MB cache**
- [ ] Configure the submitted simulator to use **16-way associativity**
- [ ] Configure the submitted simulator to use **true LRU** replacement
- [ ] Configure the submitted simulator to use the **write-back** policy
- [ ] Test the required invocation:

  ```bash
  ./run_sim.sh a_mem_trace.txt
  ```

- [ ] Verify output contains **only** the miss-rate line in the specified format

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



