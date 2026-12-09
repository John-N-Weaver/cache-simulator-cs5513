#!/bin/bash
# run_sim.sh
#
# Course:      CS 5513 - Computer Architecture - Team 1
# Project:      Cache Simulator
# Authors:      John N. Weaver and Diego Enriquez
# GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
# Created:      Nov 27, 2026
# Last updated: Dec 8, 2026
#
# Provides the single-argument user interface for the cache simulator. The
# script validates its argument count, locates cache_sim.py beside itself,
# selects the cache configuration based on the trace file's name, and launches
# Python 3 with --size-kb, --ways, --block-size, and --policy. Exact
# replacement and write-back behavior are implemented by the Python code.
#
# Usage: ./run_sim.sh TRACE_FILE
#
# Standard output contains only the simulator's miss-rate line on success.
# Missing or extra arguments produce a usage message on standard error and
# exit status 2, preventing an accidental path or experiment setting from
# being silently ignored.

if [ "$#" -ne 1 ]; then
    printf 'Usage: run_sim.sh TRACE_FILE\n' >&2
    exit 2
fi

TRACE="$1"

# Section: Resolve the program location independently of the caller's folder
DIR="$(cd "$(dirname "$0")" && pwd)"

NAME="$(basename "$TRACE")"
BLOCK_SIZE=64

#README example, originally I had it as this, but instructions say 1MB 16 ways as default
  # 1KB_64B)     SIZE_KB=1;  WAYS=16; POLICY=LRU ;;
    # 4MB_4)     SIZE_KB=4096;  WAYS=16; POLICY=LRU ;;
    # 32MB_4B)     SIZE_KB=4096;  WAYS=16; POLICY=LRU ;;
    # bw_mem.traces.txt) SIZE_KB=4096;  WAYS=16; POLICY=LRU ;;
    # ls.trace.txt)       SIZE_KB=32;  WAYS=16; POLICY=LRU ;;
    # gcc.trace.txt)       SIZE_KB=32;  WAYS=16; POLICY=LRU ;;
    # openblas_dgemm.trace.txt)   SIZE_KB=256;  WAYS=16; POLICY=LRU ;;
    # full_dgemm.traces.txt)   SIZE_KB=256;  WAYS=16; POLICY=LRU ;; # this one has different .txt name consistency
    # naive_dgemm.trace.txt)   SIZE_KB=256;  WAYS=16; POLICY=LRU ;;
    # naive_dgemm_full.trace.txt)   SIZE_KB=256;  WAYS=16; POLICY=LRU ;;
    # *)

case "$NAME" in
    1KB_64B)     SIZE_KB=1024;  WAYS=16; POLICY=LRU ;;
    4MB_4)     SIZE_KB=1024;  WAYS=16; POLICY=LRU ;;
    32MB_4B)     SIZE_KB=1024;  WAYS=16; POLICY=LRU ;;
    bw_mem.traces.txt) SIZE_KB=1024;  WAYS=16; POLICY=LRU ;;
    ls.trace.txt)       SIZE_KB=1024;  WAYS=16; POLICY=LRU ;;
    gcc.trace.txt)       SIZE_KB=1024;  WAYS=16; POLICY=LRU ;;
    openblas_dgemm.trace.txt)   SIZE_KB=1024;  WAYS=16; POLICY=LRU ;;
    full_dgemm.traces.txt)   SIZE_KB=1024;  WAYS=16; POLICY=LRU ;; # this one has different .txt name consistency
    naive_dgemm.trace.txt)   SIZE_KB=1024;  WAYS=16; POLICY=LRU ;;
    naive_dgemm_full.trace.txt)   SIZE_KB=1024;  WAYS=16; POLICY=LRU ;;
    *)
        SIZE_KB=1024
        WAYS=16
        POLICY=LRU
        printf 'Warning: no config for "%s"; using defaults (%s KB, %s-way, %s)\n' \
            "$NAME" "$SIZE_KB" "$WAYS" "$POLICY" >&2
        ;;
esac

# Section: Transfer execution to Python
exec python3 "$DIR/cache_sim.py" \
    --trace "$TRACE" \
    --size-kb "$SIZE_KB" \
    --ways "$WAYS" \
    --block-size "$BLOCK_SIZE" \
    --policy "$POLICY"
# example: ./run_sim.sh memory_traces/naive_dgemm_full.trace.txt/naive_dgemm_full.trace.txt