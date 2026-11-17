"""
trace_parser.py - turns one line of a memory trace into usable data.

A good trace line looks like this:

    0x7f53a8cb3c23: W 0x7fffa80977a8
    ^^^^^^^^^^^^^^^ ^ ^^^^^^^^^^^^^^
    PC (ignored)    | memory address (the one we simulate)
                    R = read, W = write

Real traces contain broken lines: pieces of lines, two lines glued
together, or markers like "#eof". The assignment says to skip those,
so parse_line() returns None for anything that doesn't look right.
"""


def parse_line(line):
    """
    Parse one trace line.

    Returns a tuple (op, address), for example ('R', 64), where op is
    'R' or 'W' and address is an int. Returns None if the line is
    malformed, so the caller can skip it.
    """
    # split() with no argument splits on any whitespace and also drops
    # the newline at the end, so "0x10: R 0x40\n" -> ['0x10:', 'R', '0x40']
    parts = line.split()

    # A good line has exactly 3 pieces. Glued-together lines have more,
    # fragments have fewer.
    if len(parts) != 3:
        return None

    pc, op, addr = parts

    # The first piece is the PC followed by a colon, like "0x7f53a8cb3c23:".
    if not pc.endswith(":"):
        return None

    # The second piece must be exactly R or W.
    if op not in ("R", "W"):
        return None

    try:
        # int(text, 16) reads hexadecimal. It raises ValueError on bad
        # text like "zz". We check the PC is real hex (pc[:-1] drops the
        # colon) but don't keep it: only the memory address matters.
        int(pc[:-1], 16)
        return (op, int(addr, 16))
    except ValueError:
        return None
