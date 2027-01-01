"""The weights and the weaver binaries, read by sha256: each artifact, a
file or a directory, and the worker, SPU and gate that admin's
configuration names.

A module of the harness, which `confirm_cells.py` presents as one module.
It reaches another part's names through that part's module, never a
copied name, so a replacement a test sets on `confirm_cells` is the one
every caller meets.
"""
import hashlib
import os
import stat

from . import admin_config, shell


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class LinkInArtifact(OSError):
    """A symbolic link inside a directory artifact, which the digest refuses."""


def _directory_sha256(path):
    """A directory artifact's digest, by this reader's own rule
    (determinism-matrix-Spec section 5): every regular file beneath it, by its path relative to the directory in
    sorted order, each contributing that path and its own sha256, and the whole
    hashed once more. **A symbolic link anywhere refuses**, since which bytes a link
    names is a fact of the moment it is followed and not of the artifact; so does
    anything but a directory or a regular file. Dot-entries are read like any
    other entry: the reader states what stands, and a model copy the operator made
    plain carries none."""
    root = os.path.abspath(path)
    entries = []
    def unreadable(error):
        raise error
    # A directory the walk cannot read is raised, never skipped as absent.
    for directory, subdirs, files in os.walk(root, followlinks=False, onerror=unreadable):
        for name in sorted(subdirs):
            if os.path.islink(os.path.join(directory, name)):
                raise LinkInArtifact(f"a symbolic link in the artifact: {os.path.join(directory, name)}")
        for name in files:
            full = os.path.join(directory, name)
            mode = os.lstat(full).st_mode
            if stat.S_ISLNK(mode):
                raise LinkInArtifact(f"a symbolic link in the artifact: {full}")
            if not stat.S_ISREG(mode):
                raise LinkInArtifact(f"neither a directory nor a regular file in the artifact: {full}")
            # **A name is its bytes.** Linux names need not be UTF-8, and
            # `os.walk` carries such bytes as surrogate escapes that
            # `.encode()` refuses, so a legal name would have raised past the
            # reader's `OSError` catch rather than being read.
            entries.append((os.fsencode(os.path.relpath(full, root)), _sha256(full)))
    h = hashlib.sha256()
    for relative, digest in sorted(entries):
        h.update(relative + b"\0" + digest.encode() + b"\n")
    return h.hexdigest(), len(entries)


def weights(paths):
    """A provenance reader for the weights field: each artifact by sha256, or
    a note saying why it could not be read, read at the two ends of the
    run's window. One path is keyed `artifact`, as every earlier summary
    keys it, and a mapping keys each artifact by its name, a cells run by
    the cell's. **A directory artifact**, a safetensors export, is read by
    `_directory_sha256`, and the reading says it is a directory and how many
    files it covers; a link at the artifact's own path refuses as a link
    inside it does."""
    named = {"artifact": paths} if isinstance(paths, str) else dict(paths)

    def read(cfg):
        out = {}
        for key, path in named.items():
            try:
                if os.path.islink(path):
                    raise LinkInArtifact(f"the artifact's path is a symbolic link: {path}")
                if os.path.isdir(path):
                    digest, files = _directory_sha256(path)
                    out[key] = {"path": path, "sha256": digest, "directory": files}
                else:
                    out[key] = {"path": path, "sha256": _sha256(path)}
            except OSError as e:
                out[key] = {"path": path, "unreadable": shell._why(e)}
        return out
    return read


def weaver_binaries(cfg, spu=None):
    """sha256 of the organ binaries this box will run.

    **The field that answers "are the two boxes on the same build".** A
    commit is not that answer: Rust and CUDA embed absolute paths and build
    state, so two boxes compiling one commit produce different bytes, and
    `commit` alone cannot distinguish a shared build from two local ones.
    The hashes can, and they are what a build-once-and-distribute
    arrangement is verified by.

    Olympus carried these in a hand-written `binary-shas.txt` beside its
    2026-08-27 deposit, which is the same sidecar the serving device and the
    engine libraries were carried in before issue #370's third ask. Read
    from the admin config, which already names all three, so the report
    names what the runtime is configured to launch rather than what
    a config file for this script believed.
    """
    out = {}
    for key in ("worker-binary", "spu-binary", "gate-binary"):
        # **The SPU goes through its own resolver**, which reads the admin
        # configuration and falls back beside `admin_bin` only where none is
        # named, a guess preflight refuses.
        # Reading it straight from the config here would let one report hash
        # a real SPU under `engine_libraries` while recording `unreadable`
        # for the same binary under this key - two fields disagreeing about
        # which build was measured, on exactly the boxes whose provisioning
        # differs, which is what this field exists to compare.
        source = None
        if key == "spu-binary":
            path, source = spu if spu is not None else admin_config._resolve_spu(cfg)
            if path is None:
                out[key] = {"path": None, "sha256": None, "unreadable": source}
                continue
        else:
            # The agent's root, as `_resolve_spu` reads it.
            directory, why = admin_config._admin_root(cfg)
            if why is not None:
                # Not a bare relative name read against this process's cwd:
                # `_resolve_spu` and `toolchain` both refuse rather than
                # guessing when their directory is unnamed, and three readers
                # in one file may not disagree about that.
                out[key] = {"path": None, "sha256": None, "unreadable": why}
                continue
            stated = os.path.join(directory, key)
            text, why = admin_config._read_admin(directory, key)
            if why is not None or text is None:
                out[key] = {"path": None, "sha256": None,
                            "unreadable": why or f"{stated}: absent"}
                continue
            path = admin_config._trim(text)
            # An empty config file is an unset value, not a binary at the
            # empty path, and `_sha256("")` would report it as a missing file.
            if not path:
                out[key] = {"path": None, "sha256": None,
                            "unreadable": f"{stated}: names no path"}
                continue
            # The admin launches this path, and a relative one resolves
            # against its unit's directory, not this process's (#716 round
            # ten).
            if not os.path.isabs(path):
                out[key] = {"path": path, "sha256": None,
                            "unreadable": f"{stated}: names a relative path"}
                continue
        try:
            out[key] = {"path": path, "sha256": _sha256(path)}
        except OSError as e:
            out[key] = {"path": path, "sha256": None, "unreadable": str(e)}
        # Recorded only where it is not the plain reading, so a report says
        # "guessed" exactly when it guessed.
        if source and not source.startswith("admin config"):
            out[key]["resolved_by"] = source
    return out
