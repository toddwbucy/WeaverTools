"""Driving the agent: the admin's verbs under `sudo -n`, the gate socket and
its turns, and the run's closing unload.

A module of the harness, which `confirm_cells.py` presents as one module.
It reaches another part's names through that part's module, never a
copied name, so a replacement a test sets on `confirm_cells` is the one
every caller meets.
"""
import json
import os
import socket
import time

from . import declaration, shell


def admin(cfg, verb):
    """The admin's answer to `verb`, its last stdout line as a JSON object,
    with the process's exit status beside it as `exit` (#716 round twelve).
    The admin prints its answer and exits 0, or prints its refusal and exits
    1 (`weaver-admin/src/surface.rs`), and an answer is read only where the
    two agree, by `admin_answered`."""
    r = shell.sh(["sudo", "-n", f"WEAVER_ADMIN_CONFIG={cfg['admin_config']}",
            cfg["admin_bin"], verb, cfg["agent"]])
    line = (r.stdout.strip().splitlines() or [""])[-1]
    try:
        answer = json.loads(line)
    except json.JSONDecodeError:
        answer = None
    if not isinstance(answer, dict):
        return {"kind": "unparsed", "stdout": r.stdout, "stderr": r.stderr,
                "exit": r.returncode}
    return dict(answer, exit=r.returncode)


def admin_answered(answer, states=(), refusals=()):
    """True where the admin's answer is one this step accepts: exit 0 with a
    `state` answer in `states`, or exit 1 with a refusal whose kind is in
    `refusals`. A load answers `idle` and an unload `unloaded`
    (`weaver-admin/src/main.rs`), and a kind the exit status does not bear
    out is no answer (#716 round twelve)."""
    if not isinstance(answer, dict):
        return False
    if answer.get("exit") == 0 and answer.get("kind") == "state":
        return answer.get("state") in states
    return answer.get("exit") == 1 and answer.get("kind") in refusals


def wait_socket(cfg, timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        if os.path.exists(cfg["gate_socket"]):
            try:
                s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                s.connect(cfg["gate_socket"])
                s.close()
                return True
            except OSError:
                pass
        time.sleep(0.5)
    return False


def gate_turn(cfg, text, timeout=600):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(timeout)
    s.connect(cfg["gate_socket"])
    s.sendall((json.dumps({"text": text}) + "\n").encode())
    line = s.makefile().readline()
    s.close()
    return json.loads(line)


def release(cfg):
    """The unload a run makes as it ends, after every session's own, and a
    note where the admin did not answer unloaded or nothing resident: no
    session's verdict rests on it, and the note says the agent may still be
    loaded (#716 round twelve)."""
    answer = admin(cfg, "unload")
    if admin_answered(answer, states=("unloaded",), refusals=("no_residency",)):
        return None
    return f"the run's closing unload was refused, the agent may still be loaded: {declaration.canonical(answer)}"
