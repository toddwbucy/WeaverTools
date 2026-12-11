"""The devices a load bound: the cards the agent's scope holds, read from
the driver under the scope's invocation, and the engine's device lines in
the worker's log, the cross-check.

A module of the harness, which `confirm_cells.py` presents as one module.
It reaches another part's names through that part's module, never a
copied name, so a replacement a test sets on `confirm_cells` is the one
every caller meets.
"""
import json
import os
import re
import time

from . import admin_config, shell


DEVICE_LINE = re.compile(
    r"using device CUDA(\d+) \(([^)]*)\) \(([0-9a-fA-F:.]+)\)")
# One per load, printed ahead of the device block, so it marks the boundary
# that keeping only the matched lines would otherwise destroy.
LOAD_BOUNDARY = re.compile(r"ggml_cuda_init: found \d+ CUDA device")
# The line the engine prints once its device block has ended: at the pinned
# rev `ecce255`, `llama_model_load_from_file_impl` names every device it
# binds and then constructs `llama_model_loader`, which logs this first
# (#716, after round twelve). A block is complete only once it is seen.
LOAD_COMPLETE = re.compile(r"llama_model_loader: loaded meta data")
# The engine's lines the device read keeps, the three above, matched in the
# worker's log before they are grouped. The log holds every line the worker
# and its organs print, and llama.cpp is verbose.
ENGINE_LINES = re.compile(r"ggml_cuda_init: found|using device CUDA|llama_model_loader: loaded meta data")


def agent_scope(cfg):
    """The systemd unit a load of the agent stands in: the transient scope
    `weaver-<agent>.scope` in `weaver.slice`, which admin's start step asks
    PID1 for, one per load. The agent left systemd's service units with
    WeaverAgent #72, and the scope per load is #166, by #518 and #524
    (`crates/weaver-admin/src/scope.rs`). A scope is a unit: it has an
    InvocationID and a control group, and both are read here as the worker
    unit's were."""
    return f"weaver-{cfg['agent']}.scope"


def unit_invocation(cfg):
    """The InvocationID of the agent's scope as it stands now, the identity
    a device read is bound to (#716 round five). A time window is not an
    identity: a fast reload or a log trailing its writer leaves the previous
    load inside any slack. Empty while no load stands, and anything but 32
    hex digits is refused by name."""
    unit = agent_scope(cfg)
    r = shell.sh(["systemctl", "show", "-p", "InvocationID", "--value", unit])
    said = r.stdout.strip()
    if r.returncode != 0 or re.fullmatch(r"[0-9a-f]{32}", said) is None:
        return {"unreadable": f"the unit's invocation id reads {said!r}"
                              f" (systemctl exit {r.returncode})"}
    return said


def serving_device(cfg, since, invocation=None):
    """The devices that actually answered, read from the worker's own load:
    the engine's lines in the worker's log after the byte `since`, the log's
    size before the load's verb. `invocation`, where given, names the load
    the read is for, and the read is then one load's.

    `nvidia-smi` reports the machine, not the run. On a box holding more
    than one card its output names every device and the one that served
    appears nowhere, which is how the first olympus Ada arm ran to
    completion on an A6000 and reported REPRODUCED - the error was caught
    by reading the journal and by nothing in the record.

    **The engine logs one line per device it bound, not one per load.** At
    the pinned rev `ecce255`, `llama.cpp:1081` is
    `for (const auto & dev : model->devices)` around the `using device`
    line, and `ResidentModel::load` sets `LlamaSplitMode::Layer` with
    `with_devices` whenever admission binds more than one GPU. So a paired
    binding emits two lines in one load and a single scalar answer would
    name a device that never served alone. Every line of the most recent
    load is kept, and the most recent load is the last contiguous run of
    them: the engine emits the block from one loop with nothing
    interleaved.

    **An unreadable log is not an absent device.** A log this run may not
    open, one shorter than the offset the read began at, or an offset that is
    not one is unreadable, never "no CUDA device", which would hide the
    wrong-device defect this reader exists to catch. A log read whole that
    holds no device line after the offset is an engine that printed none.
    """
    groups = _device_groups(cfg, since)
    if "unreadable" in groups:
        return groups
    found = groups["groups"]
    # Bound to one load, the read is that load's, and a second load after
    # the offset is not a shape this reader can attribute.
    if invocation is not None and len(found) > 1:
        return {"unreadable": f"the worker log after byte {since} holds {len(found)} loads,"
                              f" read for the load under invocation {invocation}"}
    if found:
        # A device this reader could not parse is no device at all, and two
        # of them would otherwise compare equal across the halves.
        if any("unreadable" in d for d in found[-1]):
            return {"unreadable": f"the load named a device this reader cannot parse: {found[-1]}"}
        return {"devices": found[-1], "complete": groups["complete"][-1]}
    return {"devices": [], "note": "the engine printed no device line"}


# The cgroup v2 hierarchy, where a unit's processes are listed. A module
# constant so a test can stand a hierarchy of its own.
CGROUP_ROOT = "/sys/fs/cgroup"


def _bus_id(said):
    """A PCI bus id in llama.cpp's spelling, a four-digit domain, so the
    driver's eight-digit `00000000:01:00.0` and the engine's `0000:01:00.0`
    name one card alike. Anything not a bus id raises ValueError."""
    m = re.fullmatch(r"([0-9a-fA-F]{4,8}):([0-9a-fA-F]{2}:[0-9a-fA-F]{2}\.[0-7])", said.strip())
    if m is None:
        raise ValueError(f"{said.strip()[:40]!r} is not a PCI bus id")
    return f"{int(m.group(1), 16):04x}:{m.group(2).lower()}"


def _csv(result, what, width):
    """nvidia-smi's `--format=csv,noheader` rows, each split into `width`
    fields, or ValueError naming what could not be read. No rows is an
    empty list, the answer for a card no process holds."""
    if result.returncode != 0:
        raise ValueError(f"{what} exit {result.returncode}: {result.stderr.strip()[:200] or 'no stderr'}")
    rows = []
    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        fields = [f.strip() for f in line.split(",")]
        if len(fields) != width or not all(fields):
            raise ValueError(f"{what} printed a row this reader cannot read: {line.strip()[:200]!r}")
        rows.append(fields)
    return rows


def _unit_pids(group):
    """Every process in the unit's control group and the groups beneath it,
    by `cgroup.procs`. A walk error raises rather than skipping a group, so
    a process this reader could not list is never read as absent."""
    def unreadable(error):
        raise error
    root = os.path.join(CGROUP_ROOT, group.lstrip("/"))
    if not os.path.isdir(root):
        raise ValueError(f"the unit's control group {group} does not stand under {CGROUP_ROOT}")
    pids = set()
    for directory, _, files in os.walk(root, onerror=unreadable):
        if "cgroup.procs" in files:
            with open(os.path.join(directory, "cgroup.procs")) as fh:
                pids.update(int(line) for line in fh.read().split())
    return pids


def unit_devices(cfg, invocation):
    """The devices the agent's scope holds, read from the processes it
    runs, under the one invocation `invocation`.

    **Read from the driver, not from what an engine chose to print.** The
    log's `using device` lines are llama.cpp's, and the native backend
    and `python-spu` print none, so a run of either recorded no device. The
    scope's control group lists every process of the load, the agent's
    cgroup beneath it with the SPU the harness forks, and `nvidia-smi` lists
    each process holding a CUDA context with the card it holds. A card held
    by a process of the scope is a card the load bound.

    **The read is bound to its invocation.** The unit's InvocationID is read
    before and after, and must be `invocation` both times, so the processes
    listed are this load's and not a restart's. A unit holding no process,
    no process of it on a card, a card the driver lists twice, or any read
    that fails is unreadable, never an empty binding."""
    def held_to(when):
        now = unit_invocation(cfg)
        if now != invocation:
            raise ValueError(f"the unit's invocation {when} the device read was {now!r},"
                             f" not {invocation}")
    unit = agent_scope(cfg)
    try:
        held_to("before")
        r = shell.sh(["systemctl", "show", "-p", "ControlGroup", "--value", unit])
        group = r.stdout.strip()
        if r.returncode != 0 or not group.startswith("/"):
            raise ValueError(f"the unit's control group reads {group!r} (systemctl exit {r.returncode})")
        pids = _unit_pids(group)
        if not pids:
            raise ValueError(f"the unit's control group {group} holds no process")
        cards = {}
        for uuid, name, bus in _csv(shell.sh(["nvidia-smi", "--query-gpu=uuid,name,pci.bus_id",
                                        "--format=csv,noheader"]), "nvidia-smi --query-gpu", 3):
            if uuid in cards:
                raise ValueError(f"nvidia-smi lists the card {uuid} twice")
            cards[uuid] = {"uuid": uuid, "name": name, "pci_bus_id": _bus_id(bus)}
        apps = _csv(shell.sh(["nvidia-smi", "--query-compute-apps=pid,gpu_uuid,gpu_bus_id",
                        "--format=csv,noheader"]), "nvidia-smi --query-compute-apps", 3)
        held = {}
        for pid, uuid, bus in apps:
            if not pid.isdigit() or int(pid) not in pids:
                continue
            card = cards.get(uuid)
            if card is None or card["pci_bus_id"] != _bus_id(bus):
                raise ValueError(f"process {pid} holds {uuid} at {bus.strip()}, which --query-gpu"
                                 " does not list there")
            held[uuid] = card
        if not held:
            raise ValueError(f"no process of the unit holds a CUDA device: {len(pids)} processes,"
                             f" {len(apps)} compute processes on the box")
        held_to("after")
    except (OSError, ValueError) as e:
        return {"unreadable": shell._why(e)}
    return {"devices": sorted(held.values(), key=lambda d: d["pci_bus_id"])}


def load_devices(cfg, tries=15, pause=0.2, *, since=None):
    """The devices the load that now stands bound, read by its unit's
    invocation, and that invocation (#716 round five).

    **The binding is the unit's processes' cards**, `unit_devices`, which
    every engine answers. **The engine's own lines are its cross-check**
    where it prints them, read from the worker's log after `since`, the
    log's size `log_offset` read before the load's verb: retried briefly,
    since the engine can still be writing the load it records, and accepted
    only once the block is complete, the engine's next line seen after it,
    since a block of several cards can reach the log a line at a time. A
    block that names other cards than the processes hold, one that never
    completes, or a log read that fails is unreadable. An engine that
    printed no device line is recorded so, and the binding stands on the
    driver's read. Answers the reading, the `devices` list with the log's
    read beside it under `journal`, the key the earlier deposits carry, or
    an `unreadable` note, and the invocation or None."""
    invocation = unit_invocation(cfg)
    if not isinstance(invocation, str):
        return invocation, None
    held = unit_devices(cfg, invocation)
    if not (isinstance(held, dict) and held.get("devices")):
        return held, invocation
    seen = None
    for _ in range(tries):
        seen = serving_device(cfg, since, invocation)
        if isinstance(seen, dict) and seen.get("devices") and seen.get("complete"):
            break
        # A log read that is unreadable reads so on every try: a file this
        # run may not open, one cut short of the offset, or two loads after
        # it. Only a block still arriving is worth the wait.
        if not isinstance(seen, dict) or "unreadable" in seen:
            break
        time.sleep(pause)
    if not isinstance(seen, dict) or "unreadable" in seen:
        return {"unreadable": f"the engine's log for the load under invocation {invocation}"
                              f" did not read: {json.dumps(seen)}"}, invocation
    if seen.get("devices") and not seen.get("complete"):
        return {"unreadable": f"the device block under invocation {invocation} did not complete"
                              f" within {tries} reads: {json.dumps(seen['devices'])}"}, invocation
    if seen.get("devices"):
        try:
            printed = sorted(_bus_id(d.get("pci_bus_id") or "") for d in seen["devices"])
        except ValueError as e:
            return {"unreadable": f"the engine's device lines: {shell._why(e)}"}, invocation
        holding = sorted(d["pci_bus_id"] for d in held["devices"])
        if printed != holding:
            return {"unreadable": f"the engine's lines name the cards at {printed} and the unit's"
                                  f" processes hold the cards at {holding}"}, invocation
    return {"devices": held["devices"], "journal": seen}, invocation


def device_bindings(cfg, since):
    """Every distinct binding seen in the window, in first-seen order.

    `serving_device` answers for one load. A run that loads repeatedly needs
    to know whether the answer held, which is the assumption issue #370
    falsified, so this reports the set rather than a representative.
    """
    groups = _device_groups(cfg, since)
    if "unreadable" in groups:
        return [groups]
    seen = []
    for g in groups["groups"]:
        if g not in seen:
            seen.append(g)
    return seen


def log_offset(cfg):
    """The worker's log's size now, in bytes, the place a device read of the
    next load starts: the load's lines are the ones written after it. Read
    before the load's verb, and at preflight for the run's start, the window
    read at the close. An absent log is 0, since admin opens it at the first
    verb. A log that does not read answers its `unreadable` note, which the
    device read then carries, and nothing here raises.

    **The size is the opened log's**, never `stat`'s alone: `stat` sizes a log
    this run may not read, which then passed preflight and failed every load's
    device read (CodeRabbit's pass on WeaverTools #22). Opened, the log this
    run may not read is unreadable here, and the matrix refuses it at
    preflight."""
    path, why = worker_log(cfg)
    if why is not None:
        return {"unreadable": why}
    try:
        with open(path, "rb") as fh:
            return os.fstat(fh.fileno()).st_size
    except FileNotFoundError:
        return 0
    except OSError as e:
        return {"unreadable": f"{path}: {shell._why(e)}"}


def worker_log(cfg):
    """The worker's log, `<territory>/worker.log`, as `(path, None)` or
    `(None, why)`. Admin opens it for the worker's output, the engine's
    included, at every load (WeaverAgent #72, the start step of #77), in the
    territory the agent's root names, and the journal holds none of it. The
    operator reads it through the agent's access group, the log being the
    access group's (WeaverAgent #533 names the groups)."""
    root, why = admin_config._admin_root(cfg)
    if why is not None:
        return None, why
    text, why = admin_config._read_admin(root, "territory")
    if why is not None:
        return None, why
    territory = admin_config._trim(text)
    stated = os.path.join(root, "territory")
    if not territory:
        return None, f"{stated} names no path"
    if not os.path.isabs(territory):
        return None, f"{stated} names a relative path {territory!r}"
    return os.path.join(territory, "worker.log"), None


def _device_groups(cfg, since):
    """The `using device` blocks in the worker's log after the byte `since`,
    one list of devices per load.

    **The load boundary is read explicitly and not inferred from adjacency.**
    An earlier draft grouped on contiguity, which is correct against the raw
    log and wrong the moment the read keeps only the matched lines: four
    single-device loads arrive as four adjacent lines and read as one
    four-device binding. The engine prints
    `ggml_cuda_init: found N CUDA devices` once per load ahead of the block,
    so that line is matched too and starts a new group.

    **The read is bound by where it starts, not by a time.** Admin's run end
    kills the agent's cgroup before an unload answers, and a load takes the
    run lock, so no process of an earlier load writes after the offset read
    before a load's verb. A log shorter than that offset was cut or replaced,
    and is unreadable rather than read from its start. A line still being
    written, the last one without its newline, is left for the next read.
    """
    if isinstance(since, dict) and "unreadable" in since:
        return {"unreadable": since["unreadable"]}
    if not isinstance(since, int) or isinstance(since, bool) or since < 0:
        return {"unreadable": f"the worker log's offset {since!r} is not a byte offset"}
    path, why = worker_log(cfg)
    if why is not None:
        return {"unreadable": why}
    try:
        with open(path, "rb") as fh:
            size = os.fstat(fh.fileno()).st_size
            if size < since:
                return {"unreadable": f"{path} holds {size} bytes, fewer than the {since} it held"
                                      " where the read began, so it was cut or replaced"}
            fh.seek(since)
            # Read a line at a time and only the engine's kept, since the
            # window read at a run's close covers every line of its hours.
            lines = []
            for raw in fh:
                # A line without its newline is still being written.
                if not raw.endswith(b"\n"):
                    break
                line = raw[:-1].decode("utf-8", "surrogateescape")
                if ENGINE_LINES.search(line):
                    lines.append(line)
    except OSError as e:
        return {"unreadable": f"{path}: {shell._why(e)}"}
    groups, complete, current, done = [], [], None, False
    for line in lines:
        if LOAD_BOUNDARY.search(line):
            if current is not None:
                groups.append(current)
                complete.append(done)
            current, done = [], False
            continue
        # The block's end, which can follow the device lines it closes, and a
        # device line after it undoes it.
        if LOAD_COMPLETE.search(line):
            if current is None:
                current = []
            done = True
            continue
        # **No evidence is dropped** (#716 round three). A device line met
        # before any boundary is a load whose boundary fell before the
        # offset, and it opens its own group rather than vanishing. A line
        # the match kept and this pattern cannot read is kept as an
        # unreadable device, and a load that named no device keeps its empty
        # group, so either leaves the binding unheld rather than unread.
        if current is None:
            current = []
        done = False
        m = DEVICE_LINE.search(line)
        if m:
            current.append({"ordinal": int(m.group(1)),
                            "name": m.group(2),
                            "pci_bus_id": m.group(3)})
        else:
            current.append({"unreadable": f"a device line this reader cannot parse: {line[:200]}"})
    if current is not None:
        groups.append(current)
        complete.append(done)
    # **A log read whole is its own control.** The journal answered an
    # unprivileged reader with nothing rather than a refusal, so its empty
    # read needed systemd's start entry to count (the smokes of 2026-10-01).
    # A file this run may not read refuses at the open above, so an empty
    # read here is an engine that printed no device line.
    return {"groups": groups, "complete": complete}
