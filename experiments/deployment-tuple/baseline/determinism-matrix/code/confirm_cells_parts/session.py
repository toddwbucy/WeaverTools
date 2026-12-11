"""The one session verification, `verify_session`: serve, unload fully,
reload, reissue from the record and compare.

A module of the harness, which `confirm_cells.py` presents as one module.
It reaches another part's names through that part's module, never a
copied name, so a replacement a test sets on `confirm_cells` is the one
every caller meets.
"""
import hashlib
import json

from . import admin_driving, compare, devices, load_holds, trace
from . import declaration as declaration_part


# The verdict of a session an interrupt cut short, on which both loops stop.
INTERRUPTED = "interrupted"


def verify_session(cfg, texts, rec, declared_seed, declaration_sha,
                   step=None, log=None, turn_timeout=600, declaration=None):
    """**The one session verification**: the matrix's `run_session` calls
    it for every session, a matrix cell or a cell of the cross-precision
    protocol, and verifies nothing outside it (#716 round eight). Three
    checks the matrix made had each gone missing from a standalone path in
    turn, the declaration digest, then the recorded seed, and one function,
    and since the fold one entry point, is what stops a fourth.

    It serves `texts`, unloads, reloads, reissues the turns from the record
    and compares them. It holds each half's load to the session's
    declaration, loop and device, the recorded seed to `declared_seed`, the
    replay's seed to the source's, absence as a named fault, and every
    CHECKS field. It sets `rec["verdict"]`, a named fault or REPRODUCED or
    DIVERGED, and the run, seed, device and invocation fields it read, and
    answers the compared turns as `(source, replay, checks)` with the
    evidence the caller deposits or records.

    `declaration`, where given, is written to the declaration file before
    the first load, and its digest is the one both loads are held to.
    **Every exception is a verdict here, on both paths** (#716 round ten): a
    raise is the apparatus fault `error: <type>: <message>`, and an interrupt
    is the fault `interrupted`, on which the caller's loop stops. The agent
    is unloaded whichever way it leaves, and a raise from that unload is
    recorded the same way."""
    step = step or (lambda verb: admin_driving.admin(cfg, verb))
    log = log or (lambda m: None)
    pairs = []
    evidence = {"source_events": [], "replay_events": [], "source_read": None, "replay_read": None}

    def fault(message):
        rec["verdict"] = message
        log(message)
        return pairs, evidence

    def hold_load(half):
        """One half's load: the load itself, its socket, and its device read
        by its own unit invocation, the engine's lines read from the worker's
        log after the size it had before the verb. Its declaration and loop
        are held once the half's closes name its run."""
        offset = devices.log_offset(cfg)
        loaded = step("load")
        if not admin_driving.admin_answered(loaded, states=("idle",)):
            return f"{'load' if half == 'source' else 'reload'} refused: {declaration_part.canonical(loaded)}"
        if not admin_driving.wait_socket(cfg):
            return "gate socket never stood" if half == "source" else "gate socket never stood after reload"
        seen, invocation = devices.load_devices(cfg, since=offset)
        evidence[f"{half}_read"] = seen
        log(f"{half} devices: {json.dumps(seen)}")
        if invocation is None:
            return f"the {half} load's unit invocation could not be read: {json.dumps(seen)}"
        if not (isinstance(seen, dict) and seen.get("devices")):
            return (f"the {half} load's serving device could not be read under"
                    f" invocation {invocation}: {json.dumps(seen)}")
        return seen["devices"], invocation

    def seed_of(turns, half):
        """The one seed `turns` were recorded under and no fault, or what
        they carry and the fault. Each seed is held to the sampler's u64
        before any comparison, so true cannot stand for 1."""
        seeds = []
        for t in turns:
            value = compare.pointer(t["payload"]["model.request"], "/sampling/seed")
            if value is not None:
                try:
                    declaration_part.recorded_seed(value, f"the {half} {t['turn']} recorded seed")
                except ValueError as e:
                    return value, str(e)
            if value not in seeds:
                seeds.append(value)
        if len(seeds) > 1:
            return seeds, f"the {half} turns were recorded under {len(seeds)} seeds: {seeds}"
        if seeds in ([], [None]):
            return None, f"the {half} turns carry no recorded seed"
        return seeds[0], None

    try:
        # The loads are held to the digest of the bytes written, never to a
        # read of the file back (#716 round eleven).
        if declaration is not None:
            data = declaration.encode()
            with open(cfg["declaration"], "wb") as fh:
                fh.write(data)
            declaration_sha = hashlib.sha256(data).hexdigest()
        # Whatever held the device before this session: nothing resident is
        # as good as unloaded here, and anything else is not a clean start.
        opened = step("unload")
        if not admin_driving.admin_answered(opened, states=("unloaded",), refusals=("no_residency",)):
            return fault(f"the opening unload was refused: {declaration_part.canonical(opened)}")
        held = hold_load("source")
        if isinstance(held, str):
            return fault(held)
        source_devices, source_invocation = held

        log("serving the source turns")
        source_runs = []
        for text in texts:
            close = admin_driving.gate_turn(cfg, text, timeout=turn_timeout)
            if close.get("kind") != "answered":
                return fault(f"source turn not answered: {close.get('kind')}")
            source_runs.append(close.get("run"))
        # The closes name the run, so the wait is on that run rather than on
        # whichever is newest, which the previous session's run can satisfy.
        # A run is named by a string, as the trace names it: anything else
        # names no run, and a set would take 1 and true for one.
        if not all(trace.run_named(r) for r in source_runs) or len(set(source_runs)) != 1:
            return fault("the source turns did not share one run")
        source_run = source_runs[0]
        rec["source_run"] = source_run
        # The load held by its run, the one the closes name, never by
        # whichever load event the sink wrote next.
        if not load_holds.load_held(cfg, source_run, declaration_sha, "source", rec, log):
            return fault(rec["verdict"])
        source_turns, evidence["source_events"] = trace.await_turns(cfg["trace"], len(texts), source_run)
        if len(source_turns) != len(texts):
            return fault(f"expected {len(texts)} source turns, found {len(source_turns)}")
        broken = next((st for st in source_turns if st["incomplete"]), None)
        if broken:
            return fault(f"source {broken['turn']} is incomplete: {', '.join(broken['incomplete'])}")
        # **The texts served are the texts the record carries** (#716, after
        # the fold): the source's requests, in order and byte-exact, are the
        # session's texts, or the record is of another session, and a replay
        # reissued from it would measure that one under this one's labels.
        for i, (st, text) in enumerate(zip(source_turns, texts), start=1):
            if st["text"] != text:
                return fault(f"source {st['turn']} carries a request other than turn {i} of the"
                             " texts served")
        # **The seed the record carries is read back, never assumed**: one
        # seed, present, and the one the session was declared under.
        recorded, why = seed_of(source_turns, "source")
        rec["recorded_seed"] = recorded
        if why:
            return fault(why)
        if declared_seed is not None and recorded != declared_seed:
            return fault(f"the declared seed did not reach the record:"
                         f" declared {declared_seed}, recorded {recorded}")

        # Unloaded fully, Spec section 3 step 3, or the reload is not cold.
        between = step("unload")
        if not admin_driving.admin_answered(between, states=("unloaded",)):
            return fault(f"the unload between the halves was refused: {declaration_part.canonical(between)}")
        held = hold_load("replay")
        if isinstance(held, str):
            return fault(held)
        replay_devices, replay_invocation = held
        rec["invocations"] = [source_invocation, replay_invocation]
        # The reload is its own unit invocation, or it never happened and the
        # replay's device read is the source's.
        if replay_invocation == source_invocation:
            return fault(f"the reload is the load's own invocation {source_invocation}")
        # Both halves on one binding, or the comparison is across silicon.
        if replay_devices != source_devices:
            return fault(f"source and replay did not bind the same devices:"
                         f" {json.dumps(source_devices)} against {json.dumps(replay_devices)}")
        rec["devices"] = source_devices

        # Reissued from the record rather than from the caller's texts,
        # because the record is the artifact under test.
        log("reissuing from the record")
        runs_seen = []
        for st in source_turns:
            close = admin_driving.gate_turn(cfg, st["text"], timeout=turn_timeout)
            if close.get("kind") != "answered":
                return fault(f"reissue {st['turn']} closed {close.get('kind')}")
            runs_seen.append(close.get("run"))
        if (not all(trace.run_named(r) for r in runs_seen) or len(set(runs_seen)) != 1
                or runs_seen[0] == source_run):
            return fault("reissues did not land in one fresh run")
        replay_run = runs_seen[0]
        rec["replay_run"] = replay_run
        if not load_holds.load_held(cfg, replay_run, declaration_sha, "replay", rec, log):
            return fault(rec["verdict"])
        replay_all, evidence["replay_events"] = trace.await_turns(cfg["trace"], len(source_turns), replay_run)
        if not replay_all:
            return fault(f"the closes named run {replay_run}, absent from the trace")
        # A short replay read is the sink one turn behind, not the model, and
        # never shares a word with DIVERGED.
        if len(replay_all) < len(source_turns):
            return fault(f"replay read short: expected {len(source_turns)} turns,"
                         f" found {len(replay_all)} - the record is incomplete")
        broken = next((rt for rt in replay_all if rt["incomplete"]), None)
        if broken:
            return fault(f"replay {broken['turn']} is incomplete: {', '.join(broken['incomplete'])}")
        # The replay's requests are the source's, in the source's order, as
        # the record carries them.
        for st, rt in zip(source_turns, replay_all):
            if rt["text"] != st["text"]:
                return fault(f"replay {rt['turn']} carries a request other than source {st['turn']}'s")
        # Both halves load one declaration, so a replay under another seed is
        # the apparatus, which the knobs check would otherwise read DIVERGED.
        rec["replay_recorded_seed"], why = seed_of(replay_all, "replay")
        if why:
            return fault(why)
        if rec["replay_recorded_seed"] != recorded:
            return fault(f"the replay was recorded under another seed:"
                         f" source {recorded}, replay {rec['replay_recorded_seed']}")

        replay_by = {t["turn"]: t for t in replay_all}
        all_match = True
        for st in source_turns:
            rt = replay_by.get(st["turn"])
            # A source turn the replay does not carry is the record, and so is
            # a check either side carries no value for.
            if rt is None:
                return fault(f"the replay carries no {st['turn']}")
            checks = compare.compare_turn(st, rt)
            why = compare.unobserved(checks)
            if why:
                return fault(f"{st['turn']}: {why}")
            pairs.append((st, rt, checks))
            all_match = all_match and all(c["match"] for c in checks)
        # A replay carrying turns the source did not is interleaved traffic.
        surplus = sorted({t["turn"] for t in replay_all} - {st["turn"] for st in source_turns})
        if len(replay_all) != len(source_turns) or surplus:
            return fault(f"the replay carries {len(replay_all) - len(source_turns)} turns"
                         f" the source did not: {', '.join(surplus)}")
        rec["verdict"] = "REPRODUCED" if all_match else "DIVERGED"
        return pairs, evidence
    except KeyboardInterrupt:
        return fault(INTERRUPTED)
    except Exception as exc:  # an unattended run records rather than dies
        return fault(f"error: {type(exc).__name__}: {exc}")
    finally:
        # **The closing unload is guarded too** (#716 round eleven): a raise
        # here left `verify_session` past both clauses above and lost the
        # session's record. An interrupt makes the session `interrupted`,
        # and any other raise is a fault, as is an answer other than
        # `unloaded` (#716 round twelve), the first fault standing where the
        # session already had one.
        said = None
        try:
            closed = step("unload")
            if not admin_driving.admin_answered(closed, states=("unloaded",)):
                said = f"the closing unload was refused: {declaration_part.canonical(closed)}"
        except KeyboardInterrupt:
            rec["verdict"] = INTERRUPTED
            log(f"{INTERRUPTED} at the closing unload")
        except Exception as exc:  # the device may still be held
            said = f"error: {type(exc).__name__}: {exc} (the closing unload)"
        if said:
            if rec.get("verdict") in ("REPRODUCED", "DIVERGED", None):
                rec["verdict"] = said
            log(said)
