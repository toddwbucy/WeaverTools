"""The run's config and its preflight: the keys a run reads and the keys it
refuses, the cells, every file the run opens and the stack's opening
readings, each checked before the run writes anything, and the outputs
already standing in an outdir.

A module of the harness, which `confirm_cells.py` presents as one module.
It reaches another part's names through that part's module, never a
copied name, so a replacement a test sets on `confirm_cells` is the one
every caller meets.
"""
import hashlib
import json
import os
import re
import stat

from . import (admin_config, declaration, engine_libraries, provenance_close, run_verdict,
               shell, toolchain, weights_and_binaries)


# The config keys a run reads, and the optional ones. A key is a value or
# absent: an empty string reads as neither, and a test of its truth would
# take it for absent and guess in its place (#716 round eight). A cells run
# also reads `cells`, checked by `cells_values`.
CONFIG_KEYS = ("agent", "declaration", "gate_socket", "trace", "admin_bin", "admin_config", "repo")
OPTIONAL_KEYS = ("loop_sha256", "build_flags")
# Keys a config may not carry, each with why. `spu_bin` named an SPU for the
# harness to hash while the admin launches the one its configuration names,
# so the two could differ and the run hash the one that did not serve
# (#716, the pass on 90b9a8a).
REFUSED_KEYS = {"spu_bin": "the admin launches the SPU its configuration names,"
                           " <admin_config>/<agent>/spu-binary, and the run reads it there",
                "held_spu": "the run reads the SPU it holds every load to at preflight,"
                            " from the binary the admin names"}
# **A path the stack resolves is absolute** (#716 round ten). The worker and
# the admin's units resolve a relative path against their own working
# directory and this harness against its launch directory, so one spelling
# names two files, and the run records the bytes of the one it opened while
# the stack serves the other. These keys name what the stack reads or
# writes: its trace, its gate socket and the admin's configuration.
STACK_PATH_KEYS = ("trace", "gate_socket", "admin_config")


def config_values(cfg, required=CONFIG_KEYS):
    """Every required key a non-empty string, every optional key, where
    present, the same, and no refused key present, refused by name at
    preflight."""
    for key, why in REFUSED_KEYS.items():
        if key in cfg:
            raise ValueError(f"the config's {key} is refused: {why}")
    for key in required:
        if not isinstance(cfg.get(key), str) or not cfg[key]:
            raise ValueError(f"the config's {key} {cfg.get(key)!r} is not a non-empty string")
    for key in OPTIONAL_KEYS:
        if key in cfg and (not isinstance(cfg[key], str) or not cfg[key]):
            raise ValueError(f"the config's optional {key} {cfg[key]!r} is present and empty or not a string")
    for key in STACK_PATH_KEYS:
        if key in cfg:
            declaration.stack_path(cfg[key], f"config's {key}")
    return cfg


def loop_digest(cfg):
    """The config's `loop_sha256`, absent or 64 lowercase hex digits: a
    digest of another shape can match no load, and every session would be
    refused at its first load."""
    declared = cfg.get("loop_sha256")
    if declared is not None and (not isinstance(declared, str)
                                 or re.fullmatch(r"[0-9a-f]{64}", declared) is None):
        raise ValueError(f"the config's loop_sha256 {declared!r} is not 64 lowercase hex digits")
    return declared


# **Every file a run opens is opened at preflight** (#716 round nine), as
# every value is checked there, so an unreadable file is refused before the
# outdir stands rather than at its first use after it, which could be every
# session of a seven-hour run.
def read_config(path):
    """The config, a JSON object, or the refusal naming why not."""
    try:
        with open(path) as f:
            cfg = json.load(f)
    except (OSError, ValueError) as e:
        raise ValueError(f"the config {path} cannot be read: {shell._why(e)}") from None
    if not isinstance(cfg, dict):
        raise ValueError(f"the config {path} is not a JSON object")
    return cfg


def cell_values(cell):
    """A cell as the run reads it, its name, precision and artifact each a
    non-empty string, or the refusal naming the key."""
    if not isinstance(cell, dict):
        raise ValueError(f"the config's cell {cell!r} is not an object")
    for key in ("name", "precision", "artifact"):
        if not isinstance(cell.get(key), str) or not cell[key]:
            raise ValueError(f"the cell's {key} {cell.get(key)!r} is not a non-empty string")
    return cell


def cells_values(cfg):
    """A cells run's `cells`: a non-empty list of cells, each checked by
    `cell_values`, whose names are labels a record and the weights reading
    carry, so each is a plain name and none repeats (#716 rounds seven and
    ten)."""
    cells = cfg.get("cells")
    if not isinstance(cells, list) or not cells:
        raise ValueError(f"the config's cells {cells!r} is not a non-empty list")
    for c in cells:
        cell_values(c)
        if declaration.SAFE_NAME.fullmatch(c["name"]) is None:
            raise ValueError(f"the cell name {c['name']!r} is not a plain name")
    names = [c["name"] for c in cells]
    repeated = sorted({n for n in names if names.count(n) > 1})
    if repeated:
        raise ValueError(f"the cell names {repeated} repeat, and each cell's record and"
                         " weights reading carry its name")
    return cells


def openable(path, what, mode="rb"):
    """`path` opened as the run will open it and closed again, nothing read
    or written, or the refusal naming why it cannot be."""
    try:
        with open(path, mode):
            pass
    except OSError as e:
        raise ValueError(f"the {what} {path} cannot be opened: {shell._why(e)}") from None


def run_files(cfg, rewrites):
    """The files a run opens outside its provenance readings, each checked
    as the run will use it, and the declaration's text. The declaration is
    read, and where the run rewrites it, opened for writing with its
    backup's directory writable. The admin binary is a regular file with an
    execute bit, since it runs under `sudo`, and the repository is a
    directory. The trace and the gate socket stand only once a load has, and
    each is awaited where it is read. Answers the declaration's bytes, which
    the run keeps and holds the disk to."""
    decl = cfg["declaration"]
    openable(decl, "declaration", "r+b" if rewrites else "rb")
    directory = os.path.dirname(os.path.abspath(decl))
    if rewrites and not os.access(directory, os.W_OK | os.X_OK):
        raise ValueError(f"the declaration's directory {directory} is not writable,"
                         " and the run keeps its backup there")
    try:
        st = os.stat(cfg["admin_bin"])
    except OSError as e:
        raise ValueError(f"the config's admin_bin {cfg['admin_bin']} cannot be read: {shell._why(e)}") from None
    if not stat.S_ISREG(st.st_mode) or not st.st_mode & 0o111:
        raise ValueError(f"the config's admin_bin {cfg['admin_bin']} is not an executable file")
    if not os.path.isdir(cfg["repo"]):
        raise ValueError(f"the config's repo {cfg['repo']} is not a directory")
    with open(decl, "rb") as f:
        held = f.read()
    declaration.declaration_document(held.decode("utf-8", "replace"), f"declaration {decl}")
    return held


def held_declaration(cfg, held):
    """The declaration on disk is still the bytes the run read at preflight,
    or the refusal (#716 round eleven). The run keeps what it read and holds
    the disk to it, never re-reading and trusting the file."""
    if weights_and_binaries._sha256(cfg["declaration"]) != hashlib.sha256(held).hexdigest():
        raise ValueError(f"the declaration {cfg['declaration']} changed on disk after the"
                         " run read it at preflight")


def opening_readings(cfg):
    """The stack as the run opens, read at preflight:
    the SPU resolved once for both collectors, the engine libraries, the
    binaries and the toolchain. Every file the run reads for provenance is
    opened here, the admin configuration's entries, the binaries they name,
    the SPU and each library it links. A reading the exit could never count
    held, one that is not a reading or that resolved a binary by a guess, is
    refused by name."""
    spu = admin_config._resolve_spu(cfg)
    readings = {"engine_libraries": engine_libraries.engine_libraries(cfg, spu),
                "weaver_binaries": weights_and_binaries.weaver_binaries(cfg, spu),
                "toolchain": toolchain.toolchain(cfg, spu)}
    for field, reading in readings.items():
        if not provenance_close.is_reading(reading):
            raise ValueError(f"the opening {field} is not a reading: {json.dumps(reading)}")
        if run_verdict.guessed(reading):
            raise ValueError(f"the opening {field} resolved a binary by a guess,"
                             f" which the exit never counts held: {json.dumps(reading)}")
    return readings


def stale_outputs(outdir, names):
    """The outputs a run writes that already stand in `outdir`: a run
    writes into a deposit no earlier run has written, so its record and its
    summary are of one invocation (#716 round five)."""
    return [n for n in names if os.path.lexists(os.path.join(outdir, n))]
