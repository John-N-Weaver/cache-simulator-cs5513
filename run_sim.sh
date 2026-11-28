#!/bin/bash
# run_sim.sh - wrapper the grader runs.
#
# Usage:  ./run_sim.sh TRACE_FILE
#
# Runs cache_sim.py with its defaults: 1 MB, 16-way, true LRU, write-back.
#
# Why only "$1" is passed: the handout says the grader gives exactly one
# argument (the trace path) and expects the required configuration.
# Rejecting missing or extra arguments prevents silently ignoring a mistake
# or allowing experiment settings onto the graded path.
if [ "$#" -ne 1 ]; then
    printf 'Usage: run_sim.sh TRACE_FILE\n' >&2
    exit 2
fi
#
# Why the script locates itself: the grader may run it from another
# folder, so cache_sim.py is found relative to this script, not to the
# current working directory.
DIR="$(cd "$(dirname "$0")" && pwd)"

# exec replaces the shell with python3, so the grader sees Python's exit
# status and output directly, with no extra shell process in between.
exec python3 "$DIR/cache_sim.py" "$1"
