"""Running a command and naming a failure: `sh`, which always comes back
with a result, and `_why`, an exception's reason.

A module of the harness, which `confirm_cells.py` presents as one module.
It reaches another part's names through that part's module, never a
copied name, so a replacement a test sets on `confirm_cells` is the one
every caller meets.
"""
import subprocess


def sh(args, **kw):
    """Run a command and always come back with a result.

    **A metadata reader must not be the reason a run does not happen.**
    `subprocess.run` raises when the binary is absent or `cwd` does not
    exist, and the provenance readers below call it for `rustup`, `ldd`, and
    `git` - none of which a box is obliged to carry. Raising there aborts
    the run at its preflight with a traceback rather than a refusal naming
    the reading. That is the rule `device_bindings` and
    `engine_libraries` already state, applied to the primitive they share:
    these facts exist to make a deposit worth trusting, so none may be the
    reason there is no deposit.

    An absent command comes back as exit 127 with the reason on stderr, the
    shell's own convention, so a caller reads a failure rather than catching
    one and the account still says which failure it was.

    **Output that is not UTF-8 is carried, never raised.** A path or a line a
    command prints need not be UTF-8, and a strict decode raised
    `UnicodeDecodeError` past the `OSError` catch below, so the bytes are kept
    as surrogate escapes and the reader judges them as it judges any text.
    """
    try:
        return subprocess.run(args, capture_output=True, text=True, errors="surrogateescape", **kw)
    except OSError as error:
        return subprocess.CompletedProcess(args, 127, "", str(error))


def _why(error):
    """An exception's reason, or its name where it carries none.

    `str(KeyboardInterrupt())` is empty, so a record templated straight over
    it reads `engine_libraries: ` - a failure naming no failure, which is the
    absence this file keeps removing.
    """
    said = str(error).strip()
    return said if said else type(error).__name__
