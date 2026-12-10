"""
test_wrapper.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Dec 7, 2026

Integration tests for run_sim.sh and the default cache configuration reached
through that wrapper. The suite launches the actual Bash script with temporary
trace files, then verifies argument validation, path preservation, working
directory independence, direct execution, exact stdout, and default LRU
behavior. Temporary files are removed or left only in the system temporary
area when Windows file locking prevents reliable cleanup.

Two launch styles answer different questions. "bash run_sim.sh" asks Bash to
read the script and can succeed even without Unix execute permission.
"./run_sim.sh" asks the operating system to execute the file directly, thereby
checking its shebang and execute mode on Linux. Git Bash can exercise command
behavior on Windows, but a fresh Linux extraction is required to verify that
an archive preserved Unix permissions.

Run from the project folder in Git Bash:
    python3 test_wrapper.py -v

The suite is skipped when the Bash executable is unavailable. A skip indicates
that wrapper behavior was not verified in that environment.
"""

from pathlib import Path
import shutil
import tempfile
import unittest

from py34_compat import run_process, write_text


@unittest.skipUnless(shutil.which("bash"), "Bash is required for wrapper tests")
class TestWrapper(unittest.TestCase):
    """Verify that exactly one trace argument reaches Python 3 unchanged."""

    def make_folder(self):
        """
        Purpose:
            Copy the four entry files into an isolated folder and create a
            separate working directory for wrapper invocation.

        Returns:
            The temporary working directory. The caller can create traces in
            it and refer to the wrapper as ../run_sim.sh.

        Rationale:
            A relative wrapper path avoids disagreement between Git Bash and
            native Windows Python about absolute drive-letter paths. Copies
            preserve the actual wrapper, parser, main program, and cache code;
            no test implementation substitutes their behavior.

            shutil.rmtree(..., ignore_errors=True) is registered for cleanup
            because Windows can retain a temporary directory handle briefly
            after Bash exits. Ignoring only that cleanup failure prevents a
            secondary PermissionError from replacing the actual test result.
        """
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, str(root), True)
        source = Path(__file__).resolve().parent
        for name in ("run_sim.sh", "cache_sim.py", "cache.py", "trace_parser.py"):
            shutil.copy2(str(source / name), str(root / name))
        folder = root / "working folder"
        folder.mkdir()
        return folder

    def run_wrapper(self, folder, *arguments):
        """
        Purpose:
            Launch the copied wrapper through Bash from another directory.

        Rationale:
            Both Bash and native Windows Python interpret ../run_sim.sh from
            the staged working folder without requiring conversion of an
            absolute Windows path. Argument lists preserve each trace path as
            a distinct subprocess argument rather than relying on shell text.
        """
        return run_process(
            ["bash", "../run_sim.sh"] + list(arguments), cwd=folder
        )

    def test_one_trace_path_with_spaces_from_another_folder(self):
        """
        Verify argument boundaries and script-location independence.

        In shell syntax, quoting protects the trace path from word splitting.
        Without quoting, "memory trace.txt" could become two arguments,
        "memory" and "trace.txt". The wrapper would then reject the argument
        count or try to open the wrong filename. Quoting "$1" preserves the
        entire path as one argument so Python opens the intended file. The
        script's resolved directory separately ensures that changing the
        caller's working directory does not change where cache_sim.py is found.
        """
        folder = self.make_folder()
        trace = Path(folder) / "memory trace.txt"
        write_text(trace, 
            "0x1000: R 0x00\n0x1004: R 0x00\n0x1008: W 0x40\n",
            encoding="utf-8",
        )
        result = self.run_wrapper(folder, trace.name)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Cache miss rate: 66.67%\n")
        self.assertEqual(result.stderr, "")

    def test_missing_trace_argument_is_rejected(self):
        """A missing argument must not become an empty filename for Python."""
        folder = self.make_folder()
        result = self.run_wrapper(folder)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "Usage: run_sim.sh TRACE_FILE\n")

    def test_direct_invocation_uses_shebang_and_execute_permission(self):
        """
        Execute the wrapper directly instead of asking Bash to read it.

        The test does not run chmod because repairing permission first would
        conceal a nonexecutable delivered file. copy2 preserves the source
        mode on Linux. Windows confirms behavior in Git Bash but cannot
        establish that Unix mode bits survived later copying or packaging.

        A temporary LF command file contains the direct invocation. This
        avoids Windows subprocess and bash -c argument-loss behavior observed
        with shell text containing "$1". Bash reads the command file, while
        the wrapper inside it is still launched as ./run_sim.sh.
        """
        folder = self.make_folder()
        trace = folder / "direct trace.txt"
        write_text(trace, 
            "0x1000: R 0x00\n0x1004: R 0x00\n0x1008: W 0x40\n",
            encoding="utf-8",
        )
        runner = folder.parent / "check_direct.sh"
        with runner.open("wb") as raw:
            raw.write(
                b'#!/bin/bash\nexec ./run_sim.sh '
                b'"working folder/direct trace.txt"\n'
            )
        result = run_process(
            ["bash", runner.name],
            cwd=folder.parent
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Cache miss rate: 66.67%\n")
        self.assertEqual(result.stderr, "")

    def test_extra_arguments_are_rejected(self):
        """
        Reject additional arguments instead of ignoring them or permitting
        them to override the wrapper's fixed default cache configuration.
        """
        folder = self.make_folder()
        trace = Path(folder) / "trace.txt"
        write_text(trace, "0x1000: R 0x00\n", encoding="utf-8")
        for extras in (("extra",), ("--size-kb", "32")):
            with self.subTest(extras=extras):
                result = self.run_wrapper(folder, trace.name, *extras)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertEqual(result.stderr, "Usage: run_sim.sh TRACE_FILE\n")

    def test_wrapper_uses_default_set_capacity_and_hit_promotion(self):
        """
        Verify the default 16-line set with 18 misses in 20 accesses.

        The 65,536-byte address stride equals 1024 sets times 64 bytes, so
        every tag maps to set 0 in the default 1 MiB, 16-way cache. Reusing
        tag 0 promotes it and makes tag 1 the next LRU victim. The final
        accesses to tags 0 and 1 therefore produce one hit and one miss.

        Constructor arguments and dirty counters are inspected separately in
        test_sim.py because the wrapper must print only the miss-rate line.
        """
        folder = self.make_folder()
        trace = Path(folder) / "default configuration trace.txt"
        accesses = [("R", tag) for tag in range(16)]
        accesses += [("W", 0), ("R", 16), ("R", 0), ("R", 1)]
        write_text(trace, 
            "".join("0x1000: {} 0x{:x}\n".format(op, tag * 65536) for op, tag in accesses),
            encoding="utf-8",
        )
        result = self.run_wrapper(folder, trace.name)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Cache miss rate: 90.00%\n")
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
