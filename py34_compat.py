"""
py34_compat.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Dec 7, 2026
Last updated: Dec 7, 2026

Small helpers that let the supporting tools and tests run on Python 3.4.3,
the version installed on the Fox servers, as well as on newer laptop Python
versions. Each helper replaces a standard-library feature that was added
after Python 3.4:

    run_process()      replaces subprocess.run()            (added in 3.5)
    read_text()        replaces Path.read_text()            (added in 3.5)
    write_text()       replaces Path.write_text()           (added in 3.5)
    redirect_stderr()  replaces contextlib.redirect_stderr  (added in 3.5)
    utc_stamp()        replaces isoformat(timespec=...)     (added in 3.6)
    absolute_path()    replaces non-strict Path.resolve()   (changed in 3.6)

Only the Python standard library is used. The submitted simulator files
(cache.py, cache_sim.py, trace_parser.py, and run_sim.sh) do not import this
module, so the submission does not depend on it.
"""

from collections import namedtuple
from contextlib import contextmanager
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import sys

# The same four values subprocess.CompletedProcess provides on newer Python.
ProcessResult = namedtuple("ProcessResult", "args returncode stdout stderr")


def run_process(command, cwd=None):
    """
    Purpose:
        Run a command to completion and capture its text output.

    Inputs:
        command - Program and arguments; each item is converted to text so
                  Path objects are accepted on every Python version.
        cwd     - Optional folder to run the command in.

    Returns:
        A ProcessResult with args, returncode, stdout, and stderr. A nonzero
        exit status is returned, not raised. A command that cannot be started
        raises OSError, exactly as subprocess does.
    """
    arguments = [str(item) for item in command]
    process = subprocess.Popen(
        arguments, cwd=None if cwd is None else str(cwd),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        universal_newlines=True)
    stdout, stderr = process.communicate()
    return ProcessResult(arguments, process.returncode, stdout, stderr)


def read_text(path, encoding=None):
    """Return the whole text of the file at path."""
    with Path(str(path)).open(encoding=encoding) as stream:
        return stream.read()


def write_text(path, text, encoding=None):
    """Replace the file at path with text and return the character count."""
    with Path(str(path)).open("w", encoding=encoding) as stream:
        return stream.write(text)


@contextmanager
def redirect_stderr(target):
    """Send sys.stderr to target inside a with block, then restore it."""
    original = sys.stderr
    sys.stderr = target
    try:
        yield target
    finally:
        sys.stderr = original


def utc_stamp():
    """
    Return the current UTC time to the second, for example
    2026-12-07T19:40:00+00:00. This is the same text newer Python produces
    with isoformat(timespec="seconds").
    """
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def absolute_path(path):
    """
    Return path as an absolute Path without requiring it to exist.

    Python 3.4's Path.resolve() raises FileNotFoundError for a missing path,
    while newer versions do not. This helper behaves the same on both.
    """
    return Path(os.path.abspath(str(path)))
