"""The engine libraries the SPU computes with, by sha256: the libraries
`ldd` names for a binary SPU, and the Python SPU's prefix for a zipapp.

A module of the harness, which `confirm_cells.py` presents as one module.
It reaches another part's names through that part's module, never a
copied name, so a replacement a test sets on `confirm_cells` is the one
every caller meets.
"""
import hashlib
import re

from . import admin_config, python_spu, shell


# **The libraries the decode math runs in**: llama.cpp's, and the CUDA
# runtime, cuBLAS, cuBLASLt, cuRAND, NVRTC and the driver a Rust SPU built
# with `cuda` links, each `DT_NEEDED` and so named by `ldd`. A Rust SPU's
# matmuls are cuBLAS's, so a run that left them out could not tell two
# CUDA releases apart on one card.
ENGINE_LIBRARY = r"ggml[\w-]*|llama|cudart|cublas(?:Lt)?|curand|nvrtc[\w-]*|cudnn[\w-]*|cuda"


def engine_libraries(cfg, spu=None):
    """sha256 of the libraries the serving binary actually links.

    Read through `ldd` rather than from a configured list, so the answer is
    what the loader resolves rather than what an operator believed. **The SPU
    is resolved once by the caller and passed**, both collectors having
    resolved it independently until 2026-08-28: a config read blipping between
    the two calls put a guessed path under one field and a stated path under
    the other, two fields in one report disagreeing about which binary they
    measured. The
    decode math lives in `libggml-cuda` and `libllama`, and issue #370
    established that a Blackwell figure cannot be attributed while these
    are unrecorded: a cross-box divergence is silicon, libraries, or both,
    and a report that omits them cannot say which.

    **Every failure says which failure it was.** A bare empty result would
    read as "recorded, nothing to record", which is the same silent absence
    the `device` retirement exists to end.
    """
    spu = (spu[0] if spu is not None else admin_config.spu_binary(cfg))
    if spu is None:
        return {"unreadable": "the config names no route to the SPU binary"}
    # `os.stat` and not `os.path.exists`, which reads a path this process may not
    # look at as absent on Python 3.14: nothing there and there-but-unreadable
    # are two findings and each names itself.
    try:
        interpreter = python_spu._stat_spu(spu)
    except FileNotFoundError:
        return {"unreadable": f"no SPU binary at {spu}"}
    except OSError as e:
        return {"unreadable": f"the SPU binary at {spu} does not stat: {shell._why(e)}"}
    except ValueError as e:
        return {"unreadable": shell._why(e)}
    if interpreter is not None:
        return python_spu._python_engine(cfg, spu, interpreter)
    r = shell.sh(["ldd", spu])
    if r.returncode != 0:
        return {"unreadable": f"ldd exit {r.returncode} on {spu}: "
                              f"{r.stderr.strip()[:200]}"}
    out = {}
    for line in r.stdout.splitlines():
        # The path runs to ldd's load address, not to the first space, so a
        # path holding a space is read whole rather than cut (#716 round five).
        m = re.search(rf"(lib(?:{ENGINE_LIBRARY})\.so[\w.]*)\s+=>\s+(.+?)(?:\s+\(0x[0-9a-fA-F]+\))?\s*$", line)
        if not m:
            # A line naming an engine library that this pattern cannot read
            # is unreadable evidence, kept as such (#716 round three).
            if re.search(rf"lib(?:{ENGINE_LIBRARY})\b", line):
                out[f"unparsed: {line.strip()[:120]}"] = {
                    "path": None, "sha256": None,
                    "unreadable": "ldd named an engine library this reader cannot parse"}
            continue
        name, path = m.group(1), m.group(2)
        # `ldd` prints `=> not found` for an unresolved library, whose
        # second field is the bare word `not`. Recorded as unresolved
        # rather than hashed as a path, and any other path that is not
        # absolute is unreadable too, never resolved against this process's
        # directory (#716 round ten).
        if not path.startswith("/"):
            out[name] = {"path": None, "sha256": None,
                         "unreadable": "ldd reports it not found" if path.startswith("not found")
                         else f"ldd names a path that is not absolute: {path}"}
            continue
        try:
            h = hashlib.sha256()
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    h.update(chunk)
            out[name] = {"path": path, "sha256": h.hexdigest()}
        except OSError as e:
            out[name] = {"path": path, "sha256": None, "unreadable": shell._why(e)}
    if not out:
        return {"unreadable": f"{spu} links no ggml, llama or CUDA library"}
    return out
