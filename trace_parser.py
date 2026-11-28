"""
trace_parser.py - turns one line of a memory trace into usable data.

A good trace line looks like this:

    0x7f53a8cb3c23: W 0x7fffa80977a8
    ^^^^^^^^^^^^^^^ ^ ^^^^^^^^^^^^^^
    PC (ignored)    | memory address (the one we simulate)
                    R = read, W = write

parse_line() performs exactly the three checks in REQ-007: the line has
three fields, the operation is R or W, and the memory address is valid
hexadecimal. REQ-027 confirmed this choice against every Table 1 trace.
The PC is not validated because it is never used for cache lookup or
placement. Strict PC validation rejected one additional bw_mem record but
changed no hit/miss count or printed reference rate, so extra rejection has
no calibration benefit and could discard an otherwise usable access.

A malformed line raises ValueError. cache_sim.run_trace() catches that
error, counts the skipped line, and continues with the next line.
"""


def parse_line(line):
    """
    Return (op, address), for example ('R', 64), for one trace line.

    op is 'R' or 'W' and address is an integer. Raise ValueError if the
    line does not have exactly three fields, the operation is not R or W,
    or the memory address cannot be converted from hexadecimal.
    """
    # No-argument split() tolerates tabs, repeated spaces and the trailing
    # newline, so harmless spacing differences don't reject a good line.
    parts = line.split()

    # Exactly three fields rejects fragments and two lines glued together.
    if len(parts) != 3:
        raise ValueError("trace line must contain exactly three fields")

    _, op, address_text = parts

    # Reject unknown operations rather than silently treating them as reads.
    if op not in ("R", "W"):
        raise ValueError("trace operation must be R or W")

    # int(..., 16) accepts hexadecimal with or without "0x". The latter is
    # needed because the 4MB_4B and 32MB_4B traces omit the prefix. A bad
    # address naturally raises ValueError for run_trace() to catch.
    return op, int(address_text, 16)
