"""Admin's configuration, read as admin reads it: the agent's root beneath
`admin_config`, judged whole, each file by admin's class for it, and the
SPU the root names.

A module of the harness, which `confirm_cells.py` presents as one module.
It reaches another part's names through that part's module, never a
copied name, so a replacement a test sets on `confirm_cells` is the one
every caller meets.
"""
import math
import os
import re
import time

from . import shell


def spu_binary(cfg):
    """The SPU binary path, from the authority that already holds it.

    `weaver-admin` reads `spu-binary` from the agent's root of its
    configuration, `<admin_config>/<agent>/`, required rather than defaulted, on the stated ground that a missing one refuses
    and names itself rather than being searched for
    (`weaver-admin/src/main.rs`, per Spec section 9). Guessing it beside
    `admin_bin` would re-introduce the search that rule exists to forbid,
    and the crate's own default is `/usr/libexec/weaver-spu` while the
    deploy material uses `/usr/local/libexec/weaver/`, so the two are not
    reliably co-located. The admin configuration is the one source, the
    config's own `spu_bin` override being refused (#716, the pass on
    90b9a8a), and the sibling guess stands only where the config names no
    admin configuration at all, which preflight refuses too.
    """
    return _resolve_spu(cfg)[0]


def _resolve_spu(cfg):
    """The SPU path and how it was arrived at.

    **The source travels because the last resort is a guess.** With no admin
    configuration named, the other two binaries record `unreadable` naming its
    absence, while this one falls back beside `admin_bin` - and a stale binary
    from an older deploy sitting there would be hashed confidently under the
    field whose whole purpose is to say whether two boxes run one build. With
    one named, nothing falls back: `spu-binary` is required there as admin
    requires it.
    """
    # **Skipped rather than joined against nothing.** `os.path.join("", name)`
    # is a bare relative name read against the launch directory, so a file
    # called `spu-binary` sitting there would be taken for the admin config
    # and reported as an authoritative reading - a cwd artifact wearing the
    # source that the `resolved_by` marker suppresses.
    if cfg.get("admin_config"):
        # **The agent's own root, judged whole first**, per weaver-admin-Spec
        # section 9: admin reads `<admin_config>/<agent>/` and nothing shared
        # (WeaverAgent #45, which retired the allow-list and the SPU map), and
        # refuses every verb on a root missing a required file or naming two
        # binaries under one file name (its `validate` and `load` alone where
        # the file is `roles.toml`). A root this reader cannot follow is
        # reported rather than passed over.
        directory, why = _admin_root(cfg)
        if why is None:
            why = _judge_root(directory)
        if why is not None:
            return None, why
        stated = os.path.join(directory, "spu-binary")
        text, why = _read_admin(directory, "spu-binary")
        # **Nothing falls through to the guess once the directory is named.**
        # `spu-binary` is required, so its absence is admin refusing every
        # verb, and a file that stands and does not read, or names no path, is
        # an unreadable resolution the exit gates, never the guess beside
        # `admin_bin` standing in for what admin launches.
        if why is not None:
            return None, why
        named = _trim(text)
        if not named:
            return None, f"{stated} names no path"
        # A relative path is refused rather than resolved here, the stack
        # resolving it against another directory (#716 round ten).
        if not os.path.isabs(named):
            return None, f"{stated} names a relative path {named!r}"
        return named, "admin config spu-binary"
    admin_bin = cfg.get("admin_bin")
    if not admin_bin:
        # `.get`, as `toolchain` uses beside it: a config omitting this raised
        # `KeyError` here, and this reader runs before the `try` that restores
        # the operator's declaration.
        return None, "the config names neither admin_config nor admin_bin"
    return (
        os.path.join(os.path.dirname(admin_bin), "weaver-spu"),
        "guessed beside admin_bin, the admin config naming none",
    )


# **Admin's class of every file this module reads**, as `load_service_config_from`
# in `crates/weaver-admin/src/main.rs` classes it: required ones through its
# `read`, whose absence refuses every verb, and optional ones through its
# `optional`, whose absence stands a default. `roles.toml`, the boundary file,
# is read apart and required at `validate` and `load` alone, so `unload`,
# `stop` and `show` still run without it; every session loads, so the run
# requires it as it requires the rest. A name in neither is refused by
# `_read_admin`, so a new reader classes its file before it can read it.
_ADMIN_REQUIRED = ("worker-binary", "spu-binary", "gate-binary", "coordination-root",
                   "territory", "operator", "roles.toml")
_ADMIN_OPTIONAL = ("headroom-bytes", "library-path", "load-bound-seconds", "shell-binary")

# **Admin's rule for an agent's name**, `well_formed` in
# `crates/weaver-admin/src/main.rs`, judged before admin builds the root's path
# (weaver-admin-Spec section 4): ASCII letters, digits, `-` and `_`; no name
# ending in a suffix the agent's derived accounts and groups append; and
# neither of the box's two connector accounts, which an agent of that name
# would own. A cell's name keeps `SAFE_NAME`, being the run's own.
_ADMIN_NAME = re.compile(r"[A-Za-z0-9_-]+")
_ADMIN_RESERVED_SUFFIXES = ("-state", "-trace", "-relay", "-admin", "-admincon")
_ADMIN_CONNECTOR_NAMES = ("gatecon", "admincon")


def admin_admits(agent):
    """Whether admin admits `agent` as an agent's name, by its `well_formed`."""
    return (isinstance(agent, str) and _ADMIN_NAME.fullmatch(agent) is not None
            and not agent.endswith(_ADMIN_RESERVED_SUFFIXES)
            and agent not in _ADMIN_CONNECTOR_NAMES)


def _admin_root(cfg):
    """The agent's root of admin's configuration, `<admin_config>/<agent>/`,
    as `(path, None)` or `(None, why)`. `admin_config` names the base, which
    the run passes to admin as `WEAVER_ADMIN_CONFIG`, and admin reads the
    root named for the agent beneath it and nothing shared (WeaverAgent #45,
    weaver-admin-Spec section 9). The agent's name is judged first by admin's
    rule, `admin_admits`, so the root is one directory beneath the base, never
    another path, and never a root standing under a name admin refuses before
    it reads any root (CodeRabbit's pass on WeaverTools #22)."""
    base = cfg.get("admin_config")
    if not base:
        return None, "the config names no admin_config"
    agent = cfg.get("agent")
    if not admin_admits(agent):
        return None, (f"the config's agent {agent!r} is not a plain name admin admits:"
                      " ASCII letters, digits, '-' and '_', ending in no derived account's"
                      " suffix and naming neither connector account. Admin judges the name"
                      " before it reads the root named for it beneath admin_config")
    return os.path.join(base, agent), None


def _read_admin(directory, name):
    """A value of admin's configuration, as `(text, None)`, `(None, None)` where
    an optional file is absent, or `(None, why)` where something stands and does
    not read or a required file is absent, per weaver-admin-Spec section 9.

    **A required file's absence is a failure, never an absence**, admin's loader
    refusing every verb without it (`validate` and `load` alone without
    `roles.toml`, the load every session makes): reading it as absent passed a
    preflight on a configuration admin launches nothing on (#734, the pass on
    9d1853a).

    **Presence is `lstat`'s answer and nothing else's.** Only nothing at the path
    is absence: a dangling link, a directory, a file this process may not read,
    or bytes that are not UTF-8 stand there and fail, since reading any of them as
    absent would stand a default admin does not launch. `os.path.exists` is not
    used, Python 3.14 answering False for a path it may not look at.
    """
    if name not in _ADMIN_REQUIRED + _ADMIN_OPTIONAL:
        raise ValueError(f"{name} is not classed as admin's loader classes it")
    path = os.path.join(directory, name)
    try:
        os.lstat(path)
    except FileNotFoundError:
        if name in _ADMIN_REQUIRED:
            return None, f"{path}: absent, and admin requires it"
        return None, None
    except OSError as e:
        return None, f"{path}: {shell._why(e)}"
    try:
        with open(path, encoding="utf-8") as f:
            return f.read(), None
    except (OSError, UnicodeDecodeError) as e:
        return None, f"{path}: {shell._why(e)}"


_WS = "\t\n\x0b\x0c\r \x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000"
_EDGES = re.compile(f"^[{_WS}]+|[{_WS}]+$")


def _trim(text):
    """`str::trim`."""
    return _EDGES.sub("", text)


def _judge_root(directory):
    """Admin's judgment of the agent's root, as None or the refusal, step for
    step in the order of admin's loader (`load_service_config_from`,
    `crates/weaver-admin/src/main.rs`): `worker-binary`, `spu-binary` and
    `gate-binary`, each read and absolute; the four binaries the stack records
    by file name, the worker, the state member beside it, the gate and the
    SPU, differing pairwise (`crates/weaver-admin/src/stack.rs`), since the
    load event keys its `stack` digests by file name; `operator` a uid;
    `load-bound-seconds`, where it names one, a positive count that forms a
    deadline; `coordination-root` absolute; `headroom-bytes` read;
    `library-path` and `shell-binary`, where they name a path, absolute;
    `territory` absolute; and `roles.toml` read. An optional file that stands
    and does not read refuses as a required one does.

    **Judged whole on every call**, as admin judges it before any verb: a
    root admin would refuse is an unreadable resolution here, since admin
    launches nothing on it. Not judged here, and refused by admin at the
    verb, where the session then faults: the grammar of `roles.toml`, and the
    territory's ownership and modes.
    """
    def value(name):
        text, why = _read_admin(directory, name)
        if why is not None:
            raise _Refusal(why)
        return None if text is None else _trim(text)

    def absolute(name, text):
        stated = os.path.join(directory, name)
        if not text:
            raise _Refusal(f"{stated} names no path")
        if not os.path.isabs(text):
            raise _Refusal(f"{stated} names a relative path {text!r}")
        return text

    def count(text, bound):
        # Rust's `parse::<u32>` and `parse::<u64>`: digits, one leading `+`
        # allowed, within the type.
        if re.fullmatch(r"\+?[0-9]+", text) is None or int(text) > bound:
            return None
        return int(text)

    try:
        worker = absolute("worker-binary", value("worker-binary"))
        spu = absolute("spu-binary", value("spu-binary"))
        gate = absolute("gate-binary", value("gate-binary"))
        named = [("the worker", _file_name(worker)), ("the state member", "weaver-state"),
                 ("the gate", _file_name(gate)), ("the SPU", _file_name(spu))]
        for i, (one, name) in enumerate(named):
            for other, other_name in named[i + 1:]:
                if name == other_name:
                    raise _Refusal(f"{one} and {other} share the file name {name!r},"
                                   " which the stack keys by")
        if count(value("operator"), 2**32 - 1) is None:
            raise _Refusal(f"{os.path.join(directory, 'operator')} is not a uid")
        bound = value("load-bound-seconds")
        if bound:
            # Admin adds the count to the monotonic clock, whose seconds are
            # an i64, and refuses a sum that does not form.
            seconds = count(bound, 2**64 - 1)
            if not seconds or seconds > 2**63 - 1 - math.ceil(time.monotonic()):
                raise _Refusal(f"{os.path.join(directory, 'load-bound-seconds')}"
                               " is not a positive count of seconds")
        absolute("coordination-root", value("coordination-root"))
        value("headroom-bytes")
        for name in ("library-path", "shell-binary"):
            text = value(name)
            if text:
                absolute(name, text)
        absolute("territory", value("territory"))
        value("roles.toml")
    except _Refusal as refusal:
        return str(refusal)
    return None


class _Refusal(Exception):
    """A refusal `_judge_root` met, carried to its one return."""


def _file_name(path):
    """A path's file name as Rust's `Path::file_name` answers it, the empty
    string where that answers None: the last component after separators
    repeated or trailing and `.` components are dropped, and none where it is
    `..` or the root. `os.path.basename` answers "" for a trailing separator,
    where admin keys the stack by the name before it."""
    parts = [p for p in path.split("/") if p not in ("", ".")]
    return parts[-1] if parts and parts[-1] != ".." else ""
