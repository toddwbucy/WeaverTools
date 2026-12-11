"""Holding each load to the session's loop, declaration and SPU, read from
the load event of the run the half's gate closes named.

A module of the harness, which `confirm_cells.py` presents as one module.
It reaches another part's names through that part's module, never a
copied name, so a replacement a test sets on `confirm_cells` is the one
every caller meets.
"""
import json
import os
import time

from . import trace


def assert_loop(cfg, event, run):
    """Refuse a load composed by a loop other than the one the config declares.

    **The digest is the identity and the name is not**, per issue #426. Every
    `load` event carries `payload.composer`, the loop that composed the run's
    prompts, with `sha256` present where the loop is a file the pyworker read
    and absent where it is compiled in. `dev_loop.py` and `basic_loop.py`
    were byte-identical when this was measured, as were `alpha_loop.py` and
    `bravo_loop.py`, so a criterion written against a name passes a box
    running either, and a box that silently changed loops would deposit a
    comparable-looking run. The config's `loop_sha256` is compared to the
    recorded digest and nothing else.

    **A config declaring no loop is unchecked**, so the configs that predate
    the key keep running, and a deposit made under one carries no
    `loop_refused` field either way - absence of the key means the question
    was not asked, and the README says so.

    Answers `None` where the load's composer carries the declared digest, and
    otherwise the refusal, carrying both digests so the report names what
    was declared and what was found. A composer with no digest - a compiled
    loop, or a build from before #419 that recorded no composer - is refused
    where a digest is declared, because it cannot be shown to be the one
    declared. `event` is the load event of `run`, the run the half's turns
    were served in, read by `load_held`, and None where none reached the
    trace, which cannot be shown to be the declared loop either.
    """
    declared = cfg.get("loop_sha256")
    if declared is None:
        return None
    if event is None:
        return {"declared": declared, "recorded": None, "run": run, "composer": None,
                "note": f"no load event for run {run} reached the trace, so the loop"
                        " cannot be shown to be the declared one"}
    composer = (event.get("payload") or {}).get("composer")
    recorded = composer.get("sha256") if isinstance(composer, dict) else None
    if recorded == declared:
        return None
    return {"declared": declared, "recorded": recorded, "run": run,
            "composer": composer}


def loop_refusal(report, refused, half, log):
    """Land a refusal in the cell's report, loudly and typed.

    One field, `loop_refused`, beside a verdict that names it, so a consumer
    reads the field rather than parsing the verdict, and the driver's summary
    line cannot read as a reproduction result.
    """
    report["loop_refused"] = dict(refused, half=half)
    report["verdict"] = (
        f"loop refused at the {half} load: declared "
        f"{refused['declared']}, recorded {refused['recorded']}")
    log(f"LOOP REFUSED: {json.dumps(report['loop_refused'])}")
    return report


def held_spu(opening):
    """The SPU every load is held to, from the opening `weaver_binaries`
    reading: its file name, the key admin's load event records it under in
    `stack`, and its sha256. The matrix sets it on the run's config at
    preflight, and a config may not carry it."""
    entry = opening["weaver_binaries"]["spu-binary"]
    return {"name": os.path.basename(entry["path"]), "sha256": entry["sha256"]}


def load_held(cfg, run, declaration_sha, half, rec, log=None, timeout=15.0):
    """The loop that composed a half's load and the declaration it served
    are the session's, read from the load event of `run`, the run the half's
    gate closes named (#716, the pass on 26b93db). The loop is checked by
    `assert_loop` against the config's `loop_sha256`. The declaration is
    checked by the digest the load event records, which is the declaration
    file's sha256, so the artifact path, the seed, the sampling knobs and
    every other declared field are held per load. **The SPU is held too**,
    where the run set `held_spu`: the digest admin recorded in the event's
    `stack` under the SPU's file name is the one the run read at preflight,
    so a binary swapped between the opening reading and a load, which the
    closing reading may never see if it is swapped back, is a fault of that
    load's session. The event is awaited,
    since the sink writes behind the close, and its absence is a fault.
    Answers True where both hold, and otherwise sets the verdict and answers
    False. Every load a session makes is held here, one way (#716 rounds two
    and six)."""
    spu = cfg.get("held_spu")
    if cfg.get("loop_sha256") is None and declaration_sha is None and spu is None:
        return True
    end, delay = time.time() + timeout, 0.02
    event = trace.run_load(cfg["trace"], run)
    while event is None and time.time() < end:
        time.sleep(delay)
        delay = min(delay * 1.5, 1.0)
        event = trace.run_load(cfg["trace"], run)
    refused = assert_loop(cfg, event, run)
    if refused:
        loop_refusal(rec, refused, half, log or (lambda m: None))
        return False
    if declaration_sha is None and spu is None:
        return True
    if event is None:
        rec["verdict"] = f"no load event reached the trace for the {half} run {run}"
        return False
    payload = event.get("payload") or {}
    served = payload.get("declaration")
    if declaration_sha is not None and served != declaration_sha:
        rec["verdict"] = (f"the {half} load served another declaration:"
                          f" declared {declaration_sha}, served {served}")
        return False
    if spu is not None:
        stack = payload.get("stack")
        recorded = stack.get(spu["name"]) if isinstance(stack, dict) else None
        if recorded != spu["sha256"]:
            rec["verdict"] = (f"the {half} load's stack records the SPU {spu['name']} as"
                              f" {recorded!r}, not the {spu['sha256']} the run read at preflight")
            return False
    return True
