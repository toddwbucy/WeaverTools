"""The comparison of a source turn with its replay: the eight pinned
`CHECKS`, each read through a sentinel so that absence is never a value,
and a turn's wall time.

A module of the harness, which `confirm_cells.py` presents as one module.
It reaches another part's names through that part's module, never a
copied name, so a replacement a test sets on `confirm_cells` is the one
every caller meets.
"""
from . import declaration


# Pinned across every box and every cell. Do not edit per box.
CHECKS = [
    ("rendered prompt", "model.request", "/rendered"),
    ("derived generation seed", "model.request", "/sampling/generation_seed"),
    ("effective sampling knobs", "model.request", "/sampling"),
    ("emission bytes", "model.output", "/emission"),
    ("finish kind", "model.output", "/finish"),
    ("resident count", "model.output", "/resident"),
    ("input token ids", "model.measurement", "/input_tokens"),
    ("per-token entropies", "model.measurement", "/entropies"),
]


# **Absence is its own answer and never a value** (#716 round three). A
# field missing from both records compared equal as None and passed as a
# match, so the comparator reads through a sentinel and names the side that
# carries nothing, and a caller refuses the session rather than reading it.
ABSENT = object()


def pointer(value, ptr, absent=None):
    cur = value
    for part in ptr.strip("/").split("/"):
        if not isinstance(cur, dict) or part not in cur:
            return absent
        cur = cur[part]
    return cur


def compare_turn(src, rep):
    """Each of the eight CHECKS on one turn, compared as canonical JSON, so
    a value of another type is not a match (#716 round nine). A check a side
    carries no value for, missing or null, is never a match and names the
    side under `absent`, which is an apparatus fault for the caller, not a
    verdict."""
    out = []
    for name, kind, ptr in CHECKS:
        a = pointer(src["payload"][kind], ptr, ABSENT)
        b = pointer(rep["payload"][kind], ptr, ABSENT)
        absent = [side for side, v in (("source", a), ("replay", b))
                  if v is ABSENT or v is None]
        check = {"check": name, "match": not absent and declaration.canonical(a) == declaration.canonical(b)}
        if absent:
            check["absent"] = absent
        out.append(check)
    return out


def unobserved(checks):
    """The first check a turn's comparison could not observe, or None."""
    for c in checks:
        if c.get("absent"):
            return f"{c['check']} absent from the {' and '.join(c['absent'])} record"
    return None


def whole_ms(t):
    a, b = t["wall"]["turn.started"], t["wall"]["turn.closed"]
    return (b - a) if a is not None and b is not None else None
