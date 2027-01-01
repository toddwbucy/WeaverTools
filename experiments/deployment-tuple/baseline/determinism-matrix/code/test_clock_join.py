"""clock_join.py: which clock samples fall inside a session, on a made-up deposit.

Run with `python3 test_clock_join.py` or under pytest.
"""
import contextlib
import io
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import clock_join  # noqa: E402

# 2026-09-28T04:00:00Z, which dmon writes as 23:00:00 on the day before.
START = 1790568000
SOURCE, REPLAY = "2026-09-28T04:00:00.000Z-a-1", "2026-09-28T04:00:02.000Z-a-2"


def event(run, kind, at, payload=None):
    return json.dumps({"session": "s", "run": run, "sequence": "0", "kind": kind,
                       "wall_ms": int((START + at) * 1000), "payload": payload},
                      separators=(",", ":"))


def deposit(tmp, events, session=None, samples=range(0, 12)):
    """A deposit of one session, with a clock sample at each of `samples`,
    whose memory clock is 8000 and the sample's second."""
    os.makedirs(os.path.join(tmp, "evidence"))
    with open(os.path.join(tmp, "evidence", "trace.ndjson"), "w") as fh:
        fh.write("".join(line + "\n" for line in events))
    with open(os.path.join(tmp, "clock.log"), "w") as fh:
        fh.write("#Date Time gpu pwr gtemp mtemp mclk pclk\n")
        fh.write("".join(f" 20260927 23:00:{s:02d} 0 80 60 - {8000 + s} 1800\n" for s in samples))
    row = dict(verdict="REPRODUCED", probe="p", depth=2, source_run=SOURCE, replay_run=REPLAY,
               turns=[{"turn": "t-1", "replay_ms": 1000}])
    row.update(session or {})
    with open(os.path.join(tmp, "matrix.jsonl"), "w") as fh:
        fh.write(json.dumps(row) + "\n")
    return tmp


EVENTS = [event(SOURCE, "load", 1), event(SOURCE, "unload", 1.9),
          event(REPLAY, "load", 2),
          # Two events of another kind that hold the word: neither bounds the run.
          event(REPLAY, "fault", 3, {"kind": "unload"}), event(REPLAY, "fault", 3, {"kind": "unload"}),
          event(REPLAY, "unload", 4)]


def refusal(act):
    try:
        act()
    except ValueError as e:
        return str(e)
    return None


def test_a_session_runs_from_its_first_load_to_its_last_unload():
    # The samples at 1, 2, 3 and 4 s are the session's. The one at 5 s is
    # after its end, and the run name and the turns' time plus 2 s, which
    # the join went by until 2027-01-01, took it. Perturbation: end the
    # session there and 8005 joins; begin it at the run's name and 8000 does.
    with tempfile.TemporaryDirectory() as tmp:
        _, rows = clock_join.join(deposit(tmp, EVENTS))
    assert [r["mclk"] for r in rows] == [[8001, 8002, 8003, 8004]], rows


def test_a_sample_is_placed_within_the_second_it_names():
    # At the end of their seconds the sample of 0 s is inside and the one of
    # 4 s is past the unload. Perturbation: drop `late` from the comparison.
    with tempfile.TemporaryDirectory() as tmp:
        _, rows = clock_join.join(deposit(tmp, EVENTS), 1.0)
    assert [r["mclk"] for r in rows] == [[8000, 8001, 8002, 8003]], rows


def test_a_session_with_no_replay_is_left_out():
    with tempfile.TemporaryDirectory() as tmp:
        _, rows = clock_join.join(deposit(tmp, EVENTS, {"replay_run": None}))
    assert rows == [], rows


def test_a_run_the_trace_does_not_bound_is_refused_by_name():
    # Perturbation: fall back to the run's name and nothing is said.
    for events, lacks in ((EVENTS[1:], f"no load of run {SOURCE}"),
                          (EVENTS[:-1], f"no unload of run {REPLAY}"),
                          (EVENTS + EVENTS[-1:], f"two unload events of run {REPLAY}")):
        with tempfile.TemporaryDirectory() as tmp:
            said = refusal(lambda: clock_join.join(deposit(tmp, events)))
        assert said and lacks in said, said


def test_a_deposit_with_no_trace_is_refused_and_says_so():
    with tempfile.TemporaryDirectory() as tmp:
        deposit(tmp, EVENTS)
        os.remove(os.path.join(tmp, "evidence", "trace.ndjson"))
        said = refusal(lambda: clock_join.join(tmp))
        assert said and "holds no evidence/trace.ndjson" in said and tmp in said, said


def test_the_report_counts_the_sessions():
    with tempfile.TemporaryDirectory() as tmp:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            clock_join.report(deposit(tmp, EVENTS, samples=[0, 2, 4]))
    # The sample of 4 s is the session's at the start of its second alone,
    # and the one of 0 s at the end of its.
    said = out.getvalue()
    assert [line.strip() for line in said.splitlines() if "]: " in line] == [
        "[8002, 8004]: 1", "[8002]: 1", "[8000, 8002]: 1"], said
    assert said.count("sessions with a sample inside 1") == 3, said


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
