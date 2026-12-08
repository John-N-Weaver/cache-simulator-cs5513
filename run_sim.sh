#!/bin/bash
# run_sim.sh
#
# Course:      CS 5513 - Computer Architecture - Team 1
# Project:      Cache Simulator
# Authors:      John N. Weaver and Diego Enriquez
# GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
# Created:      Nov 27, 2026
# Last updated: Nov 29, 2026
#
# Provides the single-argument user interface for the cache simulator. The
# script validates its argument count, locates cache_sim.py beside itself, and
# launches Python 3 with the default 1 MiB, 16-way, 64-byte-block cache. Exact
# LRU replacement and write-back behavior are implemented by the Python code.
#
# Usage: ./run_sim.sh TRACE_FILE
#
# Standard output contains only the simulator's miss-rate line on success.
# Missing or extra arguments produce a usage message on standard error and
# exit status 2, preventing an accidental path or experiment setting from
# being silently ignored.

if [ "$#" -lt 1 ]; then
    printf 'Usage: run_sim.sh TRACE_FILE\n' >&2
    exit 2
fi

# Section: Resolve the program location independently of the caller's folder
# The trace path remains relative to the caller, while cache_sim.py is found
# relative to this script. This permits invocation from another directory.
DIR="$(cd "$(dirname "$0")" && pwd)"

# Section: Transfer execution to Python
# Quoting "$1" preserves the complete trace path as one argument even when it
# contains spaces. exec replaces the shell process, so Python's output and
# exit status reach the user without an additional wrapper message.
exec python3 "$DIR/cache_sim.py" --trace "$1" --size-kb "$2" --ways "$3" --block-size "$4" --policy "$5"
# example: ./run_sim.sh memory_traces/naive_dgemm_full.trace.txt/naive_dgemm_full.trace.txt 256 16 64 LRU