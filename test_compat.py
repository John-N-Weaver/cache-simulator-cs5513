"""
test_compat.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Dec 7, 2026
Last updated: Dec 7, 2026

Tests py34_compat.py and guards Python 3.4.3 compatibility, the version on
the Fox servers.

The helper tests check each replacement against the behavior of the newer
standard-library feature it stands in for. The source-scan tests read every
Python file in this folder and fail when a feature newer than Python 3.4
appears, such as an f-string. A newer laptop Python accepts those features
without complaint, so without this scan a mistake would only show up later
on the server. The scan is a guard, not proof: the real check is running
run_tests.py on the server itself.

Run with: python3 test_compat.py -v
"""

import ast
import io
from pathlib import Path
import re
import sys
import tempfile
import tokenize
import unittest

import py34_compat as compat

FOLDER = Path(__file__).resolve().parent
SUBMITTED = ("cache.py", "cache_sim.py", "trace_parser.py")

# Syntax added after Python 3.4, named by the node type ast reports.
NEWER_SYNTAX = {
    "JoinedStr": "f-string (3.6)",
    "AnnAssign": "variable annotation (3.6)",
    "NamedExpr": "assignment expression := (3.8)",
    "AsyncFunctionDef": "async def (3.5)",
    "Await": "await (3.5)",
    "Match": "match statement (3.10)",
}
# Standard-library names added after Python 3.4.
NEWER_NAMES = {
    "read_text": "Path.read_text (3.5)",
    "write_text": "Path.write_text (3.5)",
    "read_bytes": "Path.read_bytes (3.5)",
    "write_bytes": "Path.write_bytes (3.5)",
    "CompletedProcess": "subprocess.CompletedProcess (3.5)",
    "dataclass": "dataclasses (3.7)",
}


def newer_features(path):
    """
    Purpose:
        List the features newer than Python 3.4 found in one source file.

    Returns:
        A list of "line N: description" strings; empty when none are found.
        When this Python cannot parse the file at all, that is reported as
        one finding.
    """
    with path.open(encoding="utf-8") as stream:
        source = stream.read()
    found = []

    def report(node, description):
        found.append("line {}: {}".format(node.lineno, description))

    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        # Python 3.4 itself rejects newer syntax, which is also a finding.
        return ["line {}: not valid syntax on this Python".format(
            error.lineno)]
    for node in ast.walk(tree):
        kind = type(node).__name__
        if kind in NEWER_SYNTAX:
            report(node, NEWER_SYNTAX[kind])
        elif isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            # [*items, extra] needs 3.5; "first, *rest = items" does not.
            if isinstance(getattr(node, "ctx", ast.Load()), ast.Load) and any(
                    isinstance(item, ast.Starred) for item in node.elts):
                report(node, "unpacking inside a list, tuple, or set (3.5)")
        elif isinstance(node, ast.Dict):
            if any(key is None for key in node.keys):
                report(node, "** unpacking inside a dictionary (3.5)")
        elif isinstance(node, ast.Call):
            starred = [index for index, item in enumerate(node.args)
                       if isinstance(item, ast.Starred)]
            if starred and starred[0] != len(node.args) - 1:
                report(node, "arguments after *args in a call (3.5)")
            if (isinstance(node.func, ast.Attribute)
                    and node.func.attr == "run"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "subprocess"):
                report(node, "subprocess.run (3.5)")
            for keyword in node.keywords:
                if keyword.arg in ("capture_output", "timespec"):
                    report(node, "{} argument (3.6 or newer)".format(
                        keyword.arg))
        elif isinstance(node, ast.Attribute) and node.attr in NEWER_NAMES:
            # This module's own helpers are plain functions, not attributes
            # of a Path, unless reached through the compat module itself.
            if not (isinstance(node.value, ast.Name)
                    and node.value.id == "compat"):
                report(node, NEWER_NAMES[node.attr])
        elif isinstance(node, ast.ImportFrom) and node.module == "contextlib":
            if any(alias.name == "redirect_stderr" for alias in node.names):
                report(node, "contextlib.redirect_stderr (3.5)")
        elif isinstance(node, ast.ImportFrom) and node.module == "dataclasses":
            report(node, "dataclasses (3.7)")

    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.NUMBER and "_" in token.string:
            found.append("line {}: underscore in a number (3.6)".format(
                token.start[0]))
    return found


class TestHelpers(unittest.TestCase):
    """Verify each helper matches the newer feature it replaces."""

    def test_run_process_captures_output_status_and_accepts_paths(self):
        """Expected: stdout "out\\n", stderr "err\\n", and exit status 3."""
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "child script.py"
            compat.write_text(
                script,
                "import sys\nprint('out')\nprint('err', file=sys.stderr)\n"
                "sys.exit(3)\n", encoding="utf-8")
            # A Path for both the argument and cwd must be accepted.
            result = compat.run_process([sys.executable, script],
                                        cwd=Path(folder))
        self.assertEqual(result.returncode, 3)
        self.assertEqual(result.stdout, "out\n")
        self.assertEqual(result.stderr, "err\n")
        self.assertEqual(result.args, [sys.executable, str(script)])

    def test_run_process_reports_a_program_that_cannot_start(self):
        """A missing program must raise OSError, not return a result."""
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(OSError):
                compat.run_process([str(Path(folder) / "no such program")])

    def test_write_text_then_read_text_returns_the_same_text(self):
        """write_text replaces earlier content rather than appending."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "note.txt"
            compat.write_text(path, "first\n", encoding="utf-8")
            count = compat.write_text(path, "second line\n", encoding="utf-8")
            text = compat.read_text(path, encoding="utf-8")
        self.assertEqual(text, "second line\n")
        self.assertEqual(count, len("second line\n"))

    def test_redirect_stderr_captures_then_restores(self):
        """sys.stderr must return to the original stream, even on error."""
        original = sys.stderr
        captured = io.StringIO()
        with self.assertRaises(RuntimeError):
            with compat.redirect_stderr(captured):
                print("message", file=sys.stderr)
                raise RuntimeError("stop")
        self.assertIs(sys.stderr, original)
        self.assertEqual(captured.getvalue(), "message\n")

    def test_utc_stamp_is_whole_seconds_with_utc_offset(self):
        """Expected layout: 2026-12-07T19:40:00+00:00."""
        self.assertTrue(re.match(
            r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+00:00$",
            compat.utc_stamp()))

    def test_absolute_path_accepts_a_missing_path(self):
        """A path that does not exist must not raise FileNotFoundError."""
        with tempfile.TemporaryDirectory() as folder:
            missing = Path(folder) / "absent" / "trace.txt"
            result = compat.absolute_path(missing)
        self.assertTrue(result.is_absolute())
        self.assertEqual(result.name, "trace.txt")


class TestSourceCompatibility(unittest.TestCase):
    """Guard the project's Python files against features newer than 3.4."""

    def test_no_source_file_uses_features_newer_than_python_3_4(self):
        """Every .py file in this folder must be clean."""
        problems = {}
        for path in sorted(FOLDER.glob("*.py")):
            found = newer_features(path)
            if found:
                problems[path.name] = found
        self.assertEqual(problems, {})

    def test_scan_detects_newer_features(self):
        """The scan itself must flag known examples, so it cannot pass idly."""
        examples = (
            "x = 1\nprint(f'{x}')\n",
            "n = 50_000\n",
            "a = [*range(3), 4]\n",
            "d = {**{}, 'k': 1}\n",
            "import subprocess\nsubprocess.run(['x'])\n",
            "from dataclasses import dataclass\n",
            "p = None\np.read_text()\n",
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "example.py"
            for source in examples:
                with self.subTest(source=source):
                    compat.write_text(path, source, encoding="utf-8")
                    self.assertTrue(newer_features(path))

    def test_submitted_files_do_not_import_the_compat_module(self):
        """The submission must run without py34_compat.py beside it."""
        for name in SUBMITTED:
            with self.subTest(name=name):
                with (FOLDER / name).open(encoding="utf-8") as stream:
                    self.assertNotIn("py34_compat", stream.read())


if __name__ == "__main__":
    unittest.main()
