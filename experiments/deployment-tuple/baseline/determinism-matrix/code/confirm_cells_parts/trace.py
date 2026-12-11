"""Reading the trace: runs by name from its tail, the load event of a run,
and a run's turns, awaited and cut whole.

A module of the harness, which `confirm_cells.py` presents as one module.
It reaches another part's names through that part's module, never a
copied name, so a replacement a test sets on `confirm_cells` is the one
every caller meets.
"""
import json
import os
import time

from . import declaration


def run_named(value):
    """True where `value` names a run as the trace and the gate name one: a
    non-empty string (#716 round nine)."""
    return isinstance(value, str) and bool(value)


def read_runs(trace_path, keep=None):
    """Run -> its events, in first-appearance order.

    **`keep` reads the tail rather than the file**, and a caller wanting the
    most recent runs should pass it. The trace is append-only and grows
    without bound, so a full parse costs the whole history to answer a
    question about its end: measured 2026-08-27 against a 251 MiB trace, the
    full scan took 4.0 s and ran twice per cell, which is the harness
    charging a run for every run before it. With `keep` the cost follows the
    tail instead.

    The scan walks backward in chunks and stops one run past the `keep`th, so
    the `keep` newest runs are whole rather than cut at a chunk edge. A
    partial line at a chunk boundary is held for the next block for the same
    reason. `keep=None` reads everything, which is the original behaviour.

    **The oldest run returned is a boundary fragment and carries one event.**
    The stop fires on the first line of the `keep`-plus-first run met going
    backward, so `keep=k` answers k+1 runs and `order[0]` is a stub. Every
    caller here takes `order[-1]` or indexes by a run it already names, so
    the stub is inert, and it is described rather than trimmed because a
    caller that iterated `runs` would otherwise meet it unwarned.

    **A run's events are assumed contiguous**, which holds by construction:
    a run is one load-to-unload cycle against a sequentially served agent, so
    no second run interleaves it. Were they interleaved the backward stop
    could fall inside a run and truncate it, and the interleaving checks
    elsewhere in this harness guard the reissue rather than this scan.
    """
    lines = open(trace_path) if keep is None else _tail_lines(trace_path, keep)
    runs = {}
    order = []
    for line in lines:
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        r = e.get("run")
        # A run is named by a string. An event naming anything else is of
        # no run the harness can name, and as keys 1 and true are one run.
        if not run_named(r):
            continue
        if r not in runs:
            runs[r] = []
            order.append(r)
        runs[r].append(e)
    return order, runs


def _tail_lines(trace_path, keep, chunk=1 << 20):
    """The trailing lines covering the last `keep` runs, in file order."""
    with open(trace_path, "rb") as f:
        f.seek(0, os.SEEK_END)
        pos = f.tell()
        held = b""
        out = []
        seen = []
        done = False
        while pos > 0 and not done:
            step = min(chunk, pos)
            pos -= step
            f.seek(pos)
            block = f.read(step) + held
            parts = block.split(b"\n")
            # The first element may be the tail of a line beginning further
            # back, so it is held for the next block rather than parsed here.
            held = parts[0]
            for raw in reversed(parts[1:]):
                if not raw.strip():
                    continue
                out.append(raw)
                try:
                    r = json.loads(raw).get("run")
                except json.JSONDecodeError:
                    continue
                if run_named(r) and r not in seen:
                    seen.append(r)
                    # One past `keep`: the `keep`th run is whole only once a
                    # newer boundary has been crossed.
                    if len(seen) > keep:
                        done = True
                        break
        if not done and held.strip():
            out.append(held)
    return [raw.decode("utf-8", "replace") for raw in reversed(out)]


def run_load(trace_path, run, keep=4):
    """The `load` event of `run`, or None where the trace does not hold one,
    or does not exist.

    **A load is read by its run, never as the newest** (#716, the pass on
    26b93db). The newest load event after a snapshot is whichever the sink
    wrote next, and a sink trailing its writer can hand back the previous
    load's. The run is the identity: the gate's closes name the run a half's
    turns were served in, and its load event is that load's.
    """
    try:
        _, runs = read_runs(trace_path, keep=keep)
    except OSError:
        return None
    return next((e for e in runs.get(run, []) if e.get("kind") == "load"), None)


def await_turns(trace_path, want, run_id, keep=4, timeout=None):
    """`run_id` once it carries `want` turns, or once time runs out.

    **The run is named by the caller rather than taken as the newest**, per
    the seat's finding of 2026-08-27. A wait on whichever run is newest is
    satisfied by the wrong run when the sink is dead rather than slow: the
    cell before this one left a run of the same length, `want` is met on the
    first read, and the caller reissues against a stale record and reports a
    match that never happened. The close already carries the run it opened,
    so the identity is in hand and is passed.

    **The sink writes after the close answers**, so a read taken the instant
    a turn closes can miss the events that turn produced. This was invisible
    while `read_runs` scanned the whole trace, because the scan itself took
    seconds and the sink caught up inside it. The tail read of 2026-08-27
    removed that accidental delay and the race surfaced as a run one turn
    short, every time, the missing turn always the last. Waiting for the
    record is what the harness meant to do, and an accidental sleep is not a
    way to do it.

    Answers `(turns, events)` with whatever stands when the count is reached
    or the timeout expires, and the caller reports the shortfall - a wait
    that raised would turn a slow sink into a failed cell. **The events come
    back beside the turns** so a caller depositing the run needs no second
    read and holds no `runs` dict of its own.
    """
    # **The bound follows the work.** A deep session flushes many times the
    # events of a shallow one behind a sink that has just spent a minute
    # generating, so a fixed bound is generous for one and tight for the
    # other.
    if timeout is None:
        timeout = 30.0 + 0.5 * want
    end = time.time() + timeout
    turns, events = [], []
    delay = 0.02
    while True:
        _, runs = read_runs(trace_path, keep=keep)
        if run_id in runs:
            events = runs[run_id]
            turns = cut_turns(events)
            if sum(1 for t in turns if not t["incomplete"]) >= want:
                return turns, events
        if time.time() >= end:
            return turns, events
        time.sleep(delay)
        # Backing off rather than polling flat: the scan has a one mebibyte
        # floor, so a wait that runs to its bound reads on the order of a
        # gigabyte to learn nothing.
        delay = min(delay * 1.5, 1.0)


def cut_turns(events):
    """Turn -> its events, in first-appearance order. The request text
    is the turn's last message.user event, identity messages preceding
    the request in render order."""
    order, by, names = [], {}, {}
    for e in events:
        t = e.get("turn")
        if t is None:
            continue
        # Keyed by canonical JSON rather than by the value, so 1 and true
        # stay two turns, and a kind that is not a string is no kind (#716
        # round nine).
        key = declaration.canonical(t)
        if key not in by:
            by[key], names[key] = {}, t
            order.append(key)
        kind = e.get("kind")
        by[key].setdefault(kind if isinstance(kind, str) else None, []).append(e)
    turns = []
    for key in order:
        t, k = names[key], by[key]
        users = k.get("message.user", [])
        text = None
        # The request is exactly one text part. A request of several parts
        # would be reissued as its first alone and read as a divergence, so
        # any other shape is incomplete by name (#716 round five).
        request_shape = None
        if users:
            c = users[-1].get("payload", {}).get("content", [])
            if (isinstance(c, list) and len(c) == 1 and isinstance(c[0], dict)
                    and c[0].get("type") == "text" and isinstance(c[0].get("text"), str)):
                text = c[0]["text"]
            else:
                request_shape = "the request is not one text part"
        payload = {kind: (k[kind][0].get("payload") if kind in k else None)
                   for kind in ("model.request", "model.output",
                                "model.measurement")}
        wall = {kind: (k[kind][0].get("wall_ms") if kind in k else None)
                for kind in ("turn.started", "turn.closed")}
        # **An incomplete turn is kept and named, never dropped** (#716
        # round three). A turn missing its request text or a payload kind,
        # or carrying a compared kind twice, is evidence the harness cannot
        # compare whole, and dropping it could hide surplus traffic in a
        # replay. Callers wait on complete turns and refuse incomplete ones.
        incomplete = []
        if not (isinstance(t, str) and t):
            incomplete.append(f"the turn id {declaration.canonical(t)} is not a string")
        if request_shape:
            incomplete.append(request_shape)
        elif text is None:
            incomplete.append("no request text")
        if None in k:
            incomplete.append(f"{len(k[None])} events with no string kind")
        # `turn.closed` is the turn's last event, so a turn is whole only
        # once it stands: a wait that took the compared kinds alone could
        # read a turn before the sink had written all of it (#716, after
        # round twelve).
        for kind in ("model.request", "model.output", "model.measurement", "turn.closed"):
            n = len(k.get(kind, []))
            if n == 0:
                incomplete.append(f"no {kind}")
            elif n > 1:
                incomplete.append(f"{n} {kind} events")
        turns.append({"turn": t, "text": text, "payload": payload,
                      "wall": wall, "incomplete": incomplete})
    return turns
