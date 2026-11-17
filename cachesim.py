"""
cachesim.py - main program for the cache simulator.

Usage:
    python3 cachesim.py TRACE_FILE [--size-kb N] [--ways N]

Defaults are the required submission configuration: 1024 KB (1 MB),
16-way, LRU, write-back. The only output is one line:

    Cache miss rate: XX.XX%
"""

import argparse

from cache import Cache
from trace_parser import parse_line


def main():
    # Read settings from the command line. Only the trace path is
    # required; size and ways are optional for experiments.
    parser = argparse.ArgumentParser(description="LRU write-back cache simulator")
    parser.add_argument("trace", help="path to a memory trace text file")
    parser.add_argument("--size-kb", type=int, default=1024,
                        help="cache size in KB (default 1024 = 1 MB)")
    parser.add_argument("--ways", type=int, default=16,
                        help="associativity (default 16)")
    args = parser.parse_args()

    cache = Cache(args.size_kb * 1024, args.ways)   # KB -> bytes

    # "for line in f" reads ONE line at a time, so even the 1 GB traces
    # never have to fit in memory all at once.
    with open(args.trace) as f:
        for line in f:
            parsed = parse_line(line)
            if parsed is None:           # malformed line: skip it
                continue
            op, address = parsed
            cache.access(address, op)

    # :.2f means "2 digits after the decimal point". The grader expects
    # exactly this one line, so we print nothing else.
    print(f"Cache miss rate: {cache.miss_rate() * 100:.2f}%")


# This runs main() only when the file is run directly, not when another
# file imports it.
if __name__ == "__main__":
    main()
