"""The run-wide verdict, `run_verdict`, and what it reads: one binding
across the sessions, no binary resolved by a guess, and every load its
own invocation.

A module of the harness, which `confirm_cells.py` presents as one module.
It reaches another part's names through that part's module, never a
copied name, so a replacement a test sets on `confirm_cells` is the one
every caller meets.
"""


def run_binding(records):
    """The one binding every session read, or why there is none: the
    sessions' own per-load reads, not a window the journal may have lost."""
    seen = []
    for r in records:
        d = r.get("devices")
        if d is not None and d not in seen:
            seen.append(d)
    if len(seen) == 1:
        return seen[0]
    if not seen:
        return {"unreadable": "no session read its serving device"}
    return {"varied": seen}


# The stack a run reads at both ends, and the windows every run's verdict
# requires: the weights and the stack (#716 round eleven). A caller that
# passes no weights window fails it.
STACK_WINDOW = ("engine_libraries", "weaver_binaries", "toolchain")
REQUIRED_WINDOWS = ("weights",) + STACK_WINDOW


def guessed(reading):
    """True where the reading resolved a binary by a guess, the admin
    configuration naming none. It reads identically at both ends and is
    still never shown to be the one the runtime launches (#716 round
    three)."""
    return isinstance(reading, dict) and any(
        isinstance(e, dict) and str(e.get("resolved_by", "")).startswith("guessed")
        for e in reading.values())


def run_verdict(records, windows, interrupted=False, expected=None):
    """**The run-wide verdict**, which the matrix exits on and only formats
    (#716 round nine), as `verify_session` is the one session verification.
    `records` are the run's session records, and `windows` the closing
    envelopes it read, the weights, the stack's and any more. `expected` is
    a finite schedule's session count, and a run short of it did not
    reproduce (#716, after the fold). Answers whether every session
    reproduced, one at least having run, every expected one run, and no
    interrupt having cut the run short, and the held fields the run cannot
    show held:

    - every window field, the weights and each of the stack's among them,
      reads `unchanged`;
    - no binary was resolved by a guess;
    - the sessions that read a serving device read one binding, and at
      least one did.
    """
    reproduced = (not interrupted and bool(records)
                  and (expected is None or len(records) >= expected)
                  and all(r.get("verdict") == "REPRODUCED" for r in records))
    fields = list(REQUIRED_WINDOWS) + [k for k in windows if k not in REQUIRED_WINDOWS]
    unheld = [k for k in fields
              if not (isinstance(windows.get(k), dict) and windows[k].get("status") == "unchanged")]
    if "weaver_binaries" not in unheld and guessed(windows["weaver_binaries"].get("reading")):
        unheld.append("weaver_binaries")
    device = run_binding(records)
    if not (isinstance(device, list) and device
            and all(isinstance(d, dict) and "unreadable" not in d for d in device)):
        unheld.append("serving_device")
    return reproduced, unheld


def hold_invocations(rec, seen):
    """Every load of a run is its own unit invocation: one an earlier
    session read is a load that did not happen, and the session's verdict
    says so. The matrix holds each record to it as it closes (#716 round
    nine), `seen` carrying the run's invocations so far."""
    reused = [i for i in rec.get("invocations") or [] if i in seen]
    if reused:
        rec["verdict"] = f"a load read invocation {reused[0]}, which an earlier session read"
    seen.update(rec.get("invocations") or [])
    return rec
