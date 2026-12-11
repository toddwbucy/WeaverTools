"""What kind the SPU is and, for a Python SPU, what runs it: its
interpreter, the lock its prefix is held to and the prefix's digest.

A module of the harness, which `confirm_cells.py` presents as one module.
It reaches another part's names through that part's module, never a
copied name, so a replacement a test sets on `confirm_cells` is the one
every caller meets.
"""
import os
import re
import sys

from . import shell, weights_and_binaries


def _said_or_unreadable(result, what):
    """A command's output, or a note saying why there is none.

    The readers below all carry their reason rather than a bare empty value,
    and the fields that predate them must too now that `sh` answers instead
    of raising.
    """
    if result.returncode != 0:
        # A command can fail silently, and `exit 1: ` names no failure - the
        # absence this file keeps removing, one call site at a time.
        said = result.stderr.strip()[:200] or "no stderr"
        return {"unreadable": f"{what} exit {result.returncode}: {said}"}
    said = result.stdout.strip()
    return said if said else {"unreadable": f"{what} said nothing"}


def _stat_spu(path):
    """The SPU binary's presence and its kind, the interpreter it names or None.

    Presence by `os.stat`: FileNotFoundError where nothing stands, another
    OSError where something stands and may not be looked at. Kind by its first
    line: a file opening `#!` is a Python SPU, the zipapp python-spu-Spec
    section 2 ships, whose first line names its pinned interpreter by absolute
    path, and that interpreter is the answer. Anything else is a binary the
    loader runs, answered None. One function, so a test fixing the SPU's
    presence and kind replaces this and not `os.stat` or `open` for the whole
    process."""
    os.stat(path)
    with open(path, "rb") as fh:
        head = fh.readline(4096)
    if not head.startswith(b"#!"):
        return None
    return _interpreter(head, path)


def _interpreter(head, path):
    """The interpreter a zipapp's first line names, held to the form the
    build writes: `#!` and one absolute path in a prefix's `bin`, nothing
    else on the line. Any other first line is refused by raising ValueError,
    never read for the path it most likely meant, since the prefix the
    readers digest is derived from it."""
    if not head.endswith(b"\n"):
        raise ValueError(f"{path}'s first line runs past 4096 bytes or the file ends in it")
    try:
        named = head[2:-1].decode("ascii")
    except UnicodeDecodeError:
        raise ValueError(f"{path}'s first line is not ASCII") from None
    if not named or any(c.isspace() for c in named) or not os.path.isabs(named):
        raise ValueError(f"{path}'s first line names no interpreter by one bare absolute"
                         f" path: {named[:120]!r}")
    if os.path.basename(os.path.dirname(named)) != "bin" or os.path.normpath(named) != named:
        raise ValueError(f"{path}'s interpreter {named} does not stand in a prefix's bin")
    return named


def _python_spu_files(cfg):
    """The lock and the two readers python-spu carries, in the repository the
    config names, or None where it names none. The lock states what the prefix
    should hold, `installed_set.py` holds the prefix to it and `tree_digest.py`
    digests the prefix, each per python-spu-Spec section 8."""
    repo = cfg.get("repo")
    if not repo:
        return None
    root = os.path.join(repo, "python-spu")
    return {"lock": os.path.join(root, "requirements.lock"),
            "installed_set": os.path.join(root, "scripts", "installed_set.py"),
            "tree_digest": os.path.join(root, "scripts", "tree_digest.py")}


def _installed_lock(files, interpreter):
    """The lock's sha256, recorded only where the installed set is the lock's.

    **A lock states what should be installed, not what is**, so its hash alone
    would name a build the prefix may not hold. `installed_set.py`, run by the
    SPU's own interpreter, isolated, holds every installed distribution to the
    lock's pins, and a difference is unreadable naming what it said. The lock
    is hashed before and after, so a lock that moved while it was held is
    refused rather than recorded under bytes the check never read."""
    lock = files["lock"]
    try:
        before = weights_and_binaries._sha256(lock)
    except OSError as e:
        return {"path": lock, "sha256": None, "unreadable": shell._why(e)}
    held = shell.sh([interpreter, "-I", "-B", files["installed_set"], lock])
    if held.returncode != 0:
        said = (held.stdout + held.stderr).strip()[:300] or "nothing said"
        return {"path": lock, "sha256": None,
                "unreadable": f"the installed set is not held to the lock,"
                              f" installed_set exit {held.returncode}: {said}"}
    try:
        after = weights_and_binaries._sha256(lock)
    except OSError as e:
        return {"path": lock, "sha256": None, "unreadable": shell._why(e)}
    if after != before:
        return {"path": lock, "sha256": None,
                "unreadable": "the lock changed while the installed set was held to it"}
    return {"path": lock, "sha256": before}


TREE_DIGEST = re.compile(r"([0-9a-f]{64})  (.+)")


def _prefix_digest(files, prefix):
    """The interpreter's prefix, digested whole by python-spu's own
    `tree_digest.py`: the interpreter, its standard library, every installed
    package and the CUDA libraries PyTorch brings, which are the Python SPU's
    kernel stack. The script exits non-zero on any error in its walk and on an
    empty tree, and its one line must name the prefix asked for, so a digest is
    never of nothing and never of another tree."""
    r = shell.sh([sys.executable, files["tree_digest"], prefix])
    if r.returncode != 0:
        said = r.stderr.strip()[:300] or "no stderr"
        return {"path": prefix, "sha256": None,
                "unreadable": f"tree_digest exit {r.returncode}: {said}"}
    lines = r.stdout.strip().splitlines()
    m = TREE_DIGEST.fullmatch(lines[0]) if len(lines) == 1 else None
    if m is None or m.group(2) != prefix:
        return {"path": prefix, "sha256": None,
                "unreadable": f"tree_digest said what this reader cannot hold to {prefix}:"
                              f" {r.stdout.strip()[:200]!r}"}
    return {"path": prefix, "sha256": m.group(1)}


def _python_engine(cfg, spu, interpreter):
    """A Python SPU's engine libraries: the zipapp, the lock the prefix is held
    to, and the prefix's digest.

    `ldd` names nothing a Python engine computes with, PyTorch opening its
    kernels at run time, and the loaded process's mappings are closed to this
    reader by the dumpable flag both SPUs clear (weaver-spu-Spec section 2).
    The prefix holds every library the process can map, so its digest covers
    them, and python-spu-Spec section 8 faults the process on code mapped from
    outside it."""
    files = _python_spu_files(cfg)
    if files is None:
        return {"unreadable": "the config names no repo, so the Python SPU's lock"
                              " and readers are unknown"}
    out = {}
    try:
        out["zipapp"] = {"path": spu, "sha256": weights_and_binaries._sha256(spu)}
    except OSError as e:
        out["zipapp"] = {"path": spu, "sha256": None, "unreadable": shell._why(e)}
    out["requirements.lock"] = _installed_lock(files, interpreter)
    out["prefix"] = _prefix_digest(files, os.path.dirname(os.path.dirname(interpreter)))
    return out


def _spu_runtime(cfg, path):
    """What runs the SPU: a binary, built by the `rustc` beside this entry, or
    a Python SPU's interpreter, by its own version and the lock's sha256
    (python-spu-Spec section 5). A Python SPU's interpreter that does not
    answer, or a lock that does not read, is unreadable, never the rustc
    reading standing alone for a toolchain that did not build the SPU."""
    if path is None:
        return {"unreadable": "the SPU did not resolve, so what runs it is unknown"}
    try:
        interpreter = _stat_spu(path)
    except (OSError, ValueError) as e:
        return {"unreadable": f"the SPU at {path}: {shell._why(e)}"}
    if interpreter is None:
        return {"kind": "binary"}
    files = _python_spu_files(cfg)
    version = shell.sh([interpreter, "-I", "-c", "import sys; print(sys.version)"])
    said = _said_or_unreadable(version, f"{interpreter} -I")
    if isinstance(said, dict):
        return said
    try:
        lock = weights_and_binaries._sha256(files["lock"])
    except OSError as e:
        return {"unreadable": f"the lock: {shell._why(e)}"}
    return {"kind": "python", "interpreter": interpreter, "version": said,
            "lock_sha256": lock}
