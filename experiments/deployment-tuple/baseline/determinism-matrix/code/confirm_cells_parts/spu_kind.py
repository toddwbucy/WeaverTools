"""What kind of file the SPU is. The SPU is a binary, and a script is refused
by name.

A module of the harness, which `confirm_cells.py` presents as one module.
It reaches another part's names through that part's module, never a
copied name, so a replacement a test sets on `confirm_cells` is the one
every caller meets.
"""
import os

from . import shell


def _stat_spu(path):
    """Holds the SPU to a binary that stands, or raises.

    Presence by `os.stat`: FileNotFoundError where nothing stands, another
    OSError where something stands and may not be looked at. A file opening `#!`
    raises ValueError: what it computes with is its interpreter's, which no reader
    here reads. The Python SPU was such a file, and it retired on 2026-10-20. One
    function, so a test fixing the SPU's presence and kind replaces this and not
    `os.stat` or `open` for the whole process."""
    os.stat(path)
    with open(path, "rb") as fh:
        if fh.read(2) == b"#!":
            raise ValueError(f"{path} is a script, and this harness reads a binary SPU alone")


def _spu_runtime(path):
    """What runs the SPU: a binary, built by the `rustc` beside this entry. One
    that does not resolve, does not read or is a script is unreadable."""
    if path is None:
        return {"unreadable": "the SPU did not resolve, so what runs it is unknown"}
    try:
        _stat_spu(path)
    except (OSError, ValueError) as e:
        return {"unreadable": f"the SPU at {path}: {shell._why(e)}"}
    return {"kind": "binary"}
