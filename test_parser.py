"""
test_parser.py - unit tests for trace_parser.py.

Protects these parsing rules:
  * a well-formed "0xPC: R|W 0xADDRESS" line yields the operation and the
    memory address, never the PC;
  * exactly three fields, an R/W operation, and a hexadecimal address are
    required, while the unused PC is not validated;
  * malformed lines raise ValueError so run_trace() can skip them.

Run with:  python3 test_parser.py -v
"""

import unittest

from trace_parser import parse_line


class TestParser(unittest.TestCase):
    """Valid records, malformed records, and the unused PC field."""

    def test_read(self):
        # Trailing newline is included because that is how lines arrive
        # when a file is iterated.
        self.assertEqual(parse_line("0x10: R 0x40\n"), ("R", 64))

    def test_write(self):
        # A real line from a trace: the result must be the memory address,
        # not the PC, since only the data address is simulated.
        self.assertEqual(parse_line("0x7f53a8cb3c23: W 0x7ffffa80977a8"),
                         ("W", 0x7ffffa80977a8))

    def test_pc_is_not_validated(self):
        # REQ-007 lists only three checks, none for the unused PC. Rejecting
        # these lines would discard otherwise usable accesses and could alter
        # the miss rate; REQ-027 will re-evaluate this choice against Table 1.
        self.assertEqual(parse_line("0x10 R 0x40"), ("R", 64))
        self.assertEqual(parse_line("not-a-PC W 0x80"), ("W", 128))

    def test_bad_lines_raise_value_error(self):
        # Each case mirrors a broken line seen in real traces or one of the
        # three checks required by REQ-007.
        bad_lines = [
            "",                                     # empty string
            "\n",                                   # blank line
            "garbage",                              # line fragment
            "0x10: X 0x40",                         # op is not R or W
            "0x10: R zz",                           # address is not hex
            "0x10: R",                              # address cut off
            "0x10: R 0x40 extra",                   # two records glued together
            "#PC address: #R/W #Memory Addresses",  # header line in traces
            "#eof",                                 # Pin end-of-file marker
        ]
        for bad in bad_lines:
            # subTest identifies the exact bad line if one case fails.
            with self.subTest(line=bad):
                with self.assertRaises(ValueError):
                    parse_line(bad)


if __name__ == "__main__":
    unittest.main()
