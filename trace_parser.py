"""
trace_parser.py

Course:      CS 5513 - Computer Architecture - Team 1
Project:      Cache Simulator
Authors:      John N. Weaver and Diego Enriquez
GitHub:       https://github.com/John-N-Weaver/cache-simulator-cs5513
Created:      Nov 27, 2026
Last updated: Dec 1, 2026

Converts one textual memory-trace record into an operation and an integer
memory address. The expected record layout is:

    0x7f53a8cb3c23: W 0x7fffa80977a8
    ^^^^^^^^^^^^^^^ ^ ^^^^^^^^^^^^^^
    PC field        | data memory address
                    R = read, W = write

The program-counter field is retained only as the first whitespace-delimited
field; it is not interpreted because instruction location does not determine
data-cache placement. The third field supplies the address used by the cache.

Validation requires exactly three fields, an operation of R or W, and a
nonnegative memory address that Python can parse as hexadecimal. A malformed
record raises ValueError. cache_sim.run_trace() catches parsing ValueError or IndexError,
increments its skipped-line count, and continues with the next record. The
unused PC is deliberately not subjected to additional validation, avoiding
rejection of an otherwise usable data access.
"""


def parse_line(line):
    """
    Purpose:
        Parse and validate one memory-trace record.

    Inputs:
        line - Text containing a PC field, an R/W field, and a hexadecimal
               data-address field.

    Outputs:
        No file or cache state is modified.

    Returns:
        An (op, address) tuple such as ("R", 64).

    Errors:
        Raises ValueError when the field count is not three, the operation is
        not R or W, or the address is not nonnegative hexadecimal.

    Rationale:
        No-argument split() handles repeated spaces, tabs, and the trailing
        newline uniformly. Accepting hexadecimal with or without a 0x prefix
        supports both formats present in the supplied trace files.
    """
    parts = line.split()

    if len(parts) != 3:
        raise ValueError("trace line must contain exactly three fields")

    _, op, address_text = parts

    # Section: Reject unsupported operations explicitly
    # Treating an unknown operation as a read would change both hit/miss
    # behavior and dirty-block accounting without notifying the user.
    if op not in ("R", "W"):
        raise ValueError("trace operation must be R or W")

    # Section: Convert only the data-address field
    # Base 16 accepts both prefixed and unprefixed hexadecimal. Conversion
    # errors propagate to run_trace(), which classifies the line as malformed.
    address = int(address_text, 16)
    # Python accepts signed hexadecimal, but negative memory addresses are
    # malformed records. Raise here so both trace loops count and skip them.
    if address < 0:
        raise ValueError("memory address must be nonnegative")
    return op, address
