# python-spu-probe - Spec

**Status:** RETIRED on 2026-10-20 (issue #16). Kept for the criteria that the records in
`results/` are judged by. No run is made under it.

**Date filed:** 2026-09-29
**Document ID:** `python-spu-probe-Spec`
**Parent:** `deployment-tuple-PRD`
**Editorial:** Per the Working Rules.
**Landing PR:** #749

---

## 0. What this document is

The Spec of the kernel-stack arm's python-spu probe. It says what the probe measured and
the criteria each measurement was judged by.

**The implementation under test was not this probe's code.** `python-spu/` in WeaverAgent
was the served program, and `python-spu-Spec` governed it until both were removed there.
Its last text is `docs/crates/weaver-spu/python-spu-Spec.md` in WeaverAgent at
e8c004ddb1f189ace0faceaf0480c643aae5c471. This document cites that Spec for the
implementation and for the lines a comparison reads against, and restates neither. The
claim, the prediction and the falsifier are the kernel-stack paragraph of the charter,
`experiments/deployment-tuple/README.md`, as it stood at
11d09758c61eeae3154601125c910c593ab37dad. The charter of today says only that the claim
retired untested.

## 1. What the probe is

Two measurements were planned, in order, and the first was made:
- **Stage B, the precondition.** python-spu serves an agent under admin, and the
  agent's turn certifies under the diagnostic replay. Section 2.
- **Stage C, the comparison.** Cells in which python-spu and the Rust SPU serve the
  same weights at the same precision. Retired, and never run. Section 3.

Stage A, epic #726's Spec, carry, sampler and environment, is code and not a
measurement. Its pass is python-spu-Spec section 6's conformance suite, and it records
nothing here.

The probe's directory holds this Spec and `results/`:
- `results/<date>-<box>-<stage>/` holds one dated record, which no gate reads.

## 2. Stage B, the precondition

### 2.1 The arrangement

- **One agent under its own admin configuration directory**, selected by
  `WEAVER_ADMIN_CONFIG`, so no other agent's configuration, binaries or trace is
  touched. `spu-implementations` names the python-spu zipapp, and `agent-spu` names
  that key for the agent, per `weaver-admin-Spec` section 9.
- **python-spu installed by its README's block**, so the prefix is recreated and held
  to the lock, per python-spu-Spec section 8.
- **A safetensors directory the agent's uid can read.**

### 2.2 The criteria

They are registered before the run, in the plan the result keeps. Each is decided by
the evidence named:

1. **The load answers ready.** Admin's log line for the load names the SPU admin
   launched.
2. **The load event's `stack` names the SPU**, by a sha256 equal to the installed
   file's, beside the worker's and the gate's.
3. **One turn is answered.** The trace carries the turn's `model.request` and
   `model.measurement`, and the measurement's `weights_hash` is the directory's digest
   as python-spu computes it, recomputed independently.
4. **Only admitted code is mapped.** The served SPU's executable file-backed mappings,
   read from `/proc/<pid>/maps` from outside the process, are each admitted by
   python-spu-Spec section 8's rule. The SPU is selected by its command line, anchored
   at the interpreter the zipapp's shebang names, and the listing is read only when
   exactly one process matched.
5. **The card is empty after the unload**, and the agent's unit is inactive.
6. **The diagnostic replay of the turn certifies.**

**Beside the criteria, nothing belonging to another agent changes.** The following are
captured before the load and after the unload, and each pair must diff empty:
- The other agent's unit state and runtime directory.
- Admin's configuration, binaries and libraries for the other agents.
- The other agent's declaration, and its trace by size and modification time.
- Admin's own log.

The capture time is written to a file of its own, never into a compared file.

**A criterion that was not measured is reported as not measured.** Evidence of another
kind is recorded beside it and never counted as the criterion. The in-process maps rule
of python-spu-Spec section 8 is such evidence for criterion 4.

## 3. What retired with the probe

What the probe's code enforced, and stage C, the comparison of python-spu with the Rust
SPU, which was never run and whose code was never written. Both are in git, up to
11d09758c61eeae3154601125c910c593ab37dad, in sections 2.3 and 3 of this document.

## 4. What this document does not carry

- **python-spu's behaviour, its environment and its conformance.** They are
  python-spu-Spec's.
- **The lines of section 7 and the two levels they read at.** They are also
  python-spu-Spec's.
- **The claim, the prediction and the falsifier.** They are the charter's kernel-stack
  paragraph, at the commit that section 0 names.
- **Admin's configuration and its lifecycle.** They are `weaver-admin-Spec`'s.
- **What the diagnostic replay certifies.** It is the replay's own Specs'. This probe
  reads the outcome and does not define it.
