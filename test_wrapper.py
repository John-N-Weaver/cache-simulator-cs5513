"""REQ-020/REQ-021/REQ-022: exercise the real wrapper and graded cache path.

Run with python3 test_wrapper.py -v from the project folder in Git Bash.
REQ-020 tests name bash as the script interpreter. REQ-021 asks a shell
to execute ./run_sim.sh instead, so Linux checks its mode and shebang.
Only Python standard-library modules are used. Temporary traces are removed.

Why the distinction matters: bash run_sim.sh can read a nonexecutable script,
so it cannot establish direct-execution permission. Git Bash on Windows
does not prove Unix mode preservation; a fresh Linux unzip is checked too.
"""

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


@unittest.skipUnless(shutil.which("bash"), "Bash is required for wrapper tests")
class TestWrapper(unittest.TestCase):
    """Exactly one trace argument reaches Python 3 without wrapper output."""

    def make_folder(self):
        """Copy the real entry files beside a separate working folder.

        Why stage unchanged files on the same drive: Git Bash on John's
        computer cannot open the drive-letter path D:/.../run_sim.sh.
        A relative ../run_sim.sh avoids Windows-to-Bash path conversion
        while still checking that the wrapper locates Python from another
        working folder. Copying files does not substitute wrapper logic.

        Why shutil.rmtree with ignore_errors instead of TemporaryDirectory's
        own cleanup: on Windows a folder cannot be deleted while the bash run
        that just finished still has it open, and that cleanup error would
        replace the real result with a PermissionError. A folder left behind
        in the system temp area is harmless.
        """
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
        source = Path(__file__).resolve().parent
        for name in ("run_sim.sh", "cache_sim.py", "cache.py", "trace_parser.py"):
            shutil.copy2(source / name, root / name)
        folder = root / "working folder"
        folder.mkdir()
        return folder

    def run_wrapper(self, folder, *arguments):
        """Run the real wrapper with its cwd set to another folder.

        Why a relative path: Bash and native Windows Python can disagree
        about absolute path syntax. Both understand ../run_sim.sh from
        the staged working folder, even when the original project and
        system temporary folder are on different drives.
        """
        return subprocess.run(
            ["bash", "../run_sim.sh", *arguments], cwd=folder,
            capture_output=True, text=True, check=False,
        )

    def test_one_trace_path_with_spaces_from_another_folder(self):
        """Quoting protects spaces; locating the script protects another cwd."""
        folder = self.make_folder()
        trace = Path(folder) / "memory trace.txt"
        trace.write_text(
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
        """REQ-021: execute the script, rather than pass it to an interpreter.

        Why no chmod here: a test that repairs the permission first would
        conceal a broken delivered file. copy2 preserves its existing mode
        on Linux. Windows confirms the command works in Git Bash, but not
        that Unix permissions survive later copying or packaging.

        Why a temporary command file: passing shell code containing "$1"
        through Windows subprocess and bash -c lost the trace argument on
        John's computer. Reading an LF command file lets Bash handle the
        quoting itself. The helper names Bash explicitly, but the wrapper
        inside it is still executed directly, not read by an interpreter.
        """
        folder = self.make_folder()
        trace = folder / "direct trace.txt"
        trace.write_text(
            "0x1000: R 0x00\n0x1004: R 0x00\n0x1008: W 0x40\n",
            encoding="utf-8",
        )
        runner = folder.parent / "check_direct.sh"
        runner.write_bytes(
            b'#!/bin/bash\nexec ./run_sim.sh "working folder/direct trace.txt"\n'
        )
        result = subprocess.run(
            ["bash", runner.name],
            cwd=folder.parent, capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Cache miss rate: 66.67%\n")
        self.assertEqual(result.stderr, "")

    def test_extra_arguments_are_rejected(self):
        """A second argument cannot be ignored or override graded defaults."""
        folder = self.make_folder()
        trace = Path(folder) / "trace.txt"
        trace.write_text("0x1000: R 0x00\n", encoding="utf-8")
        for extras in (("extra",), ("--size-kb", "32")):
            with self.subTest(extras=extras):
                result = self.run_wrapper(folder, trace.name, *extras)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertEqual(result.stderr, "Usage: run_sim.sh TRACE_FILE\n")

    def test_wrapper_uses_graded_set_capacity_and_hit_promotion(self):
        """REQ-022: a default 16-line set must give 18 misses in 20 accesses.

        Why 65536-byte spacing: it maps all addresses to one set in the
        required 1 MiB, 16-way, 64-byte-block cache. Reusing tag 0 protects
        it, so tag 1 is absent when accessed again. No flags are supplied.
        Configuration and dirty counters are inspected separately in
        test_sim.py, because the wrapper must print only the miss rate.
        """
        folder = self.make_folder()
        trace = folder / "graded configuration trace.txt"
        accesses = [("R", tag) for tag in range(16)]
        accesses += [("W", 0), ("R", 16), ("R", 0), ("R", 1)]
        trace.write_text(
            "".join(f"0x1000: {op} 0x{tag * 65536:x}\n" for op, tag in accesses),
            encoding="utf-8",
        )
        result = self.run_wrapper(folder, trace.name)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Cache miss rate: 90.00%\n")
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
