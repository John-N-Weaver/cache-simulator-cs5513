"""
test_parser.py - unit tests for trace_parser.py.

Run with:  python3 test_parser.py -v
"""
import unittest
from trace_parser import parse_line
class TestParser(unittest.TestCase):
    def test_read(self):
        self.assertEqual(parse_line("0x10: R 0x40\n"), ("R", 64))
    def test_write(self):
        self.assertEqual(parse_line("0x7f53a8cb3c23: W 0x7ffffa80977a8"), ("W", 0x7ffffa80977a8))
    def test_bad_lines(self):
        for bad in ["", "\n", "garbage", "0x10: X 0x40", "0x10 R 0x40", "0x10: R zz", "0x10: R", "#PC address: #R/W #Memory Addresses"]:
            self.assertIsNone(parse_line(bad), bad)
if __name__ == "__main__":
    unittest.main()
