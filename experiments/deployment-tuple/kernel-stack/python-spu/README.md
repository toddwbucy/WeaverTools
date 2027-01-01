# kernel-stack/python-spu - a retired probe

**Retired on 2026-10-20 (issue #16), with the Python SPU that it was to measure.** The
comparison it was built for was never run, so it shows nothing about a second SPU
implementation. What it did show is that python-spu served an agent and that its turn
certified under the replay. Those records stay here as they were written.

It was the deployment tuple's probe of a second SPU implementation: python-spu served the
weights the Rust native engine serves, so that a difference between the two would have
the implementation as its one cause, kernels included.

**What is where:**
- **The criteria that the records are judged by** are in `python-spu-probe-Spec.md` beside
  this README.
- **The probe's code**, `turn.py` and `replay.py`, is in git alone, up to
  11d09758c61eeae3154601125c910c593ab37dad, under `code/` here. The records name both.
- **The dated records** are in `results/`, which no gate reads.
- **The implementation under test** was `python-spu/` in WeaverAgent, until its merge
  2eb5c5a2e47f89309631327ff121393d393be85c took it away.
- **The claim** is in the kernel-stack paragraph of this experiment's charter,
  `experiments/deployment-tuple/README.md`, as retired.

## Results

| Result | What it establishes | Where |
| --- | --- | --- |
| Stage B, thinkpad, 2026-09-29 | The precondition: python-spu serves an agent under admin, chosen per agent by `agent-spu`, its load event's `stack` names it by digest, and its turn certifies under the diagnostic replay. Five of six registered criteria are measured, and criterion 4, the external maps listing, rests on in-process evidence only | [`results/2026-09-29-thinkpad-stage-b/`](results/2026-09-29-thinkpad-stage-b/README.md) |
| Stage B2, thinkpad, 2026-09-30 | The precondition at main: python-spu at 112ec31c on the dc3a0f7a stack, with the worker's `--headroom-bytes` and no deployment `CUBLAS_WORKSPACE_CONFIG`. Every registered criterion is measured. Eight pass as registered, criterion 4 among them: one SPU process, its 72 code mappings all admitted by python-spu's own rule, read from outside. The seventh, registered against dc3a0f7a's zipapp, passes as amended before the resume to #756's | [`results/2026-09-30-thinkpad-stage-b2/`](results/2026-09-30-thinkpad-stage-b2/README.md) |
| Stage C, the comparison | nothing: it was never run, and it is retired | none |
