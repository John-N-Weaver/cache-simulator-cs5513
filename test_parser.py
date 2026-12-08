"""
test_parser.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Dec 7, 2026

Unit tests for trace_parser.py. The suite verifies that a well-formed
"0xPC: R|W 0xADDRESS" record returns the operation and data memory address,
never the program-counter field. It also verifies the three-field requirement,
R/W operation validation, hexadecimal conversion, tolerance of whitespace, and
rejection of malformed records with ValueError so run_trace() can skip them.

The PC field is intentionally not validated because it does not participate in
cache placement. Representative malformed fixtures cover empty text, fragments,
unsupported operations, invalid addresses, missing or extra fields, and common
trace metadata markers. Expected values are derived from the documented input
format rather than from the implementation's output.

Run with: python3 test_parser.py -v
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
        # The PC is a structural field but not an input to cache placement.
        # These records confirm that unusual PC text does not discard an
        # otherwise valid operation and data address or alter the miss rate.
        self.assertEqual(parse_line("0x10 R 0x40"), ("R", 64))
        self.assertEqual(parse_line("not-a-PC W 0x80"), ("W", 128))

    def test_negative_memory_addresses_raise_value_error(self):
        """Signed hexadecimal converts in Python but is not a valid address."""
        for text in ('-0x1', '-0X40', '-40', '-1'):
            for op in ('R', 'W'):
                with self.subTest(text=text, op=op):
                    with self.assertRaises(ValueError):
                        parse_line("PC {} {}".format(op, text))

    def test_zero_address_remains_valid(self):
        """Zero is the lower valid boundary, not a malformed negative value."""
        self.assertEqual(parse_line('PC R 0x0'), ('R', 0))

    def test_bad_lines_raise_value_error(self):
        # Each case represents a malformed record observed in supplied traces
        # or a distinct violation of the three documented validation checks.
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
