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

**Its code stands in one-job modules**, the package `confirm_cells_parts/`
(2026-12-11), and this module presents them as one. Every name a part
defines reads and sets here as if it stood here: a read answers the part's
current object, and a write rebinds the name in the part, so a replacement
a test sets here is the one every caller meets.
"""
import copy
import hashlib
import importlib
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
import types

# The parts, in the order of the one file they were split from, kept only in
# this tuple: a part bound here under its own name would stand in front of the
# function of that name, `toolchain` or `run_verdict`.
PARTS = tuple(importlib.import_module(f"confirm_cells_parts.{name}") for name in (
    "compare",
    "shell",
    "devices",
    "declaration",
    "config",
    "admin_config",
    "provenance_close",
    "weights_and_binaries",
    "toolchain",
    "python_spu",
    "engine_libraries",
    "admin_driving",
    "trace",
    "load_holds",
    "session",
    "run_verdict",
))

# **Each name a part defines, and the part that defines it**, every name but
# the modules a part imports. A part reaches another's names through its
# module, so a name two parts bind is a copy, which no replacement set here
# would reach, and it is refused at import by name.
_HOME = {}
for _part in PARTS:
    for _name, _value in vars(_part).items():
        if _name.startswith("__") or isinstance(_value, types.ModuleType):
            continue
        if _name in _HOME:
            raise ImportError(f"{_name} is bound by both {_HOME[_name].__name__} and {_part.__name__}")
        _HOME[_name] = _part
del _part, _name, _value


class _Front(types.ModuleType):
    """This module, passing every name a part defines through to the part.

    **A read answers the part's current binding, and a write rebinds it in
    the part**, so `base.admin = fake` replaces `admin_driving.admin` and
    every caller, in that part or another, meets the fake. A name no part
    defines reads and sets on this module itself, as any module's does: the
    stdlib modules imported above, and a name a caller adds."""

    def __getattr__(self, name):
        # Reached only for a name this module does not bind itself, which
        # every part's name is.
        home = _HOME.get(name)
        if home is None:
            raise AttributeError(f"module {self.__name__!r} has no attribute {name!r}")
        return getattr(home, name)

    def __setattr__(self, name, value):
        home = _HOME.get(name)
        if home is None:
            super().__setattr__(name, value)
        else:
            setattr(home, name, value)

    def __dir__(self):
        return sorted(set(super().__dir__()) | set(_HOME))


sys.modules[__name__].__class__ = _Front
