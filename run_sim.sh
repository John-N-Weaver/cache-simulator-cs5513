#!/bin/bash
# run_sim.sh - wrapper used for grading.
#
# Usage:  ./run_sim.sh TRACE_FILE
#
# Takes exactly one argument (the trace file path) and runs the simulator
# with the required configuration: 1 MB, 16-way, LRU, write-back
# (these are the defaults in cachesim.py).

# Find the folder this script lives in, so cachesim.py is found even when
# the grader runs the script from a different folder.
DIR="$(cd "$(dirname "$0")" && pwd)"

# exec replaces this script with python3; "$1" is the trace file path.
exec python3 "$DIR/cachesim.py" "$1"
