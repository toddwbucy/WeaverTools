"""The provenance close: whether a reader came back with a reading, and how
a reading at the close relates to the reading at the start.

A module of the harness, which `confirm_cells.py` presents as one module.
It reaches another part's names through that part's module, never a
copied name, so a replacement a test sets on `confirm_cells` is the one
every caller meets.
"""
from . import admin_config, shell


def is_reading(value):
    """True where a reader came back with a reading rather than a note.

    **These readers report failure by returning, not by raising**, so a
    caller that only guards against exceptions has not guarded at all. A
    closing re-read that failed would otherwise compare unequal to a good
    opening read and be recorded as `varied` - a positive claim that the
    build changed mid-run, made out of a transient failure to look.

    `weaver_binaries` and `engine_libraries` report per entry rather than as a
    whole, so any unreadable entry makes the set unsafe to compare: two sides
    differing only in which entry could not be read say nothing about the
    build.

    **Every reader in this file marks failure with `unreadable` and with no
    other key**, which is what makes this test total rather than a list of
    the failure shapes its author knew. An earlier form knew one of three -
    `engine_libraries` also wrote `unresolved` and `error` - so a library that
    resolved and failed to hash passed as a reading and was then reported as
    a changed build. A test that enumerates failure keys falls behind the next
    reader; one failure key cannot.
    """
    if not isinstance(value, dict) or not value or "unreadable" in value:
        return False
    return not any(
        isinstance(entry, dict) and "unreadable" in entry
        for entry in value.values()
    )


def close_hashes(reading):
    """The sha256 of each entry, which is what a build comparison is about.
    `path` and `resolved_by` can differ while the bytes agree."""
    return {name: entry.get("sha256")
            for name, entry in reading.items() if isinstance(entry, dict)}


def close_whole(reading):
    """The reading itself, for a reader whose values are not hashes -
    `close_hashes` would answer `{}` for the toolchain and two different
    toolchains would compare equal."""
    return reading


def close_resolution(reading):
    """Which files a reading looked at, as against what it found in them."""
    return {name: (entry.get("path"), entry.get("resolved_by"))
            for name, entry in reading.items() if isinstance(entry, dict)}


def closing_resolution(cfg):
    """The close's shared SPU resolution, or the note a failed one becomes.

    The resolution is the one step of the close that ran outside
    `provenance_close`'s catch, so a raise there - a second interrupt
    landing in the window the matrix documents, or an unanticipated
    failure - lost the entire close, and in the matrix the summary with
    it. Resolved once so the two collectors cannot disagree about which
    SPU they measured, and a failure becomes the reading both collectors
    return, closing as `at_close_unreadable` instead of as a lost run. An
    interrupt is not caught here: it reaches the caller's guarded close,
    which marks the run interrupted (#716, after the fold).
    """
    try:
        return admin_config._resolve_spu(cfg), None
    except Exception as e:  # noqa: BLE001
        return None, {"unreadable": f"the SPU resolution raised: {shell._why(e)}"}


def provenance_close(cfg, reader, at_start, what, essence=None):
    """Read again at the close and say how the two readings relate.

    Lifted from the matrix driver per #379: `close()` and its helpers were
    local to `determinism_matrix.main` while this file's own driver, folded
    into the matrix since, compared with a raw
    `!=`, so the two drivers answered one question differently - the matrix
    would not claim a change it could not support and this driver would.
    One implementation, every driver a caller.

    **One envelope on every branch.** `status` says which case it is and the
    readings sit in named fields beside it, so a consumer reads the status
    rather than testing which keys are present.

    **Resolution is compared before content.** Two readings that looked at
    different files say nothing about whether a build moved, so `varied` is
    claimed only where both readings looked at the same places.
    """
    essence = close_hashes if essence is None else essence
    # An ordinary failure degrades to a note. An interrupt is not caught
    # here: it reaches the caller's guarded close, which marks the run
    # interrupted (#716, after the fold).
    try:
        at_close = reader(cfg)
    except Exception as e:  # noqa: BLE001
        at_close = {"unreadable": f"{what}: {shell._why(e)}"}
    if not is_reading(at_close):
        return {"status": "at_close_unreadable",
                "at_start": at_start, "note": at_close}
    if not is_reading(at_start):
        return {"status": "at_start_unreadable",
                "at_close": at_close, "note": at_start}
    if close_resolution(at_close) != close_resolution(at_start):
        return {"status": "resolved_differently",
                "at_start": at_start, "at_close": at_close}
    if essence(at_close) != essence(at_start):
        return {"status": "varied",
                "at_start": at_start, "at_close": at_close}
    return {"status": "unchanged", "reading": at_start}
