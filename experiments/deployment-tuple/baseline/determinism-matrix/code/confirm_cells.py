#!/usr/bin/env python3
"""The replay harness the determinism matrix imports.

It holds what every session and every run shares: the one session
verification, `verify_session`, which serves a session's turns, unloads
fully, reloads, reissues them byte-exact from the record and compares the
two runs field by field, the readers of the stack and the device, the
preflight checks, and the run-wide verdict, `run_verdict`. Stdlib only, so
any box with the runtime can run it unchanged.

**It has no entry point of its own** (#716, on the operator's ruling of
2026-09-27). The cross-precision protocol it once ran standalone, one
artifact at one precision per cell, is the matrix's `--cells` mode, with
one main, one session loop and one exit, and the matrix's README gives the
config.

**Its code stands in one-job files**, the parts in `confirm_cells_parts/`,
which this file runs in order into its own namespace, `PARTS` naming them
(2026-12-11). This file holds only the imports the parts share and the
loop that runs them.
"""
import copy
import hashlib
import json
import math
import os
import re
import socket
import stat
import subprocess
import sys
import time
import tomllib

# **The parts run in this module's namespace and are not imported as modules
# of their own.** A test replaces a function on this module, `base.sh` or
# `base.admin`, and every function of the harness must then call the
# replacement. A function defined in a module of its own finds its
# neighbours in that module's globals, where a replacement set here never
# lands, and a test could pass on a fake that nothing called. Run here, every
# function's globals are this module's, as when the harness was one file,
# which `test_one_entry_point.py` holds part by part. `PARTS` keeps the
# order of that file.
PARTS = (
    "compare.py",
    "shell.py",
    "devices.py",
    "declaration.py",
    "config.py",
    "admin_config.py",
    "provenance_close.py",
    "weights_and_binaries.py",
    "toolchain.py",
    "python_spu.py",
    "engine_libraries.py",
    "admin_driving.py",
    "trace.py",
    "load_holds.py",
    "session.py",
    "run_verdict.py",
)
_doc = __doc__
for _part in PARTS:
    _path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "confirm_cells_parts", _part)
    with open(_path, encoding="utf-8") as _fh:
        exec(compile(_fh.read(), _path, "exec"), globals())
# A part's docstring stands as this module's when the part runs, so the
# module's own is put back.
__doc__ = _doc
del _doc, _part, _path, _fh
