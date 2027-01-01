# Two deposits of 2026-08-29: one has no summary, and one has a stale one

Written 2027-01-01 from the deposits themselves, for issue #11. A note on what the two
hold, read by no gate. Nothing was measured again, and nothing was written to either.

- **`determinism-matrix-thinkpad-2026-08-29-616d0d4` has no `summary.json`.** The run was
  cut short, so **it is a partial run**: its conditions were never read a second time, and
  no device is recorded. No summary is made for it here.
- **`determinism-matrix-olympus-2026-08-29/summary-recovered.json` is stale. Do not cite
  it.** The result of that run is the `summary.json` beside it.

Both are pre-tree runs, by earlier revisions of the code that `../../code/` now holds.

## The thinkpad deposit at `616d0d4`

It holds `matrix.jsonl` and `matrix.log`, and nothing else.

| What | What the files say |
|---|---|
| Sessions in `matrix.jsonl` | 5,707, each `REPRODUCED` |
| By character | 2,142 confident, 1,426 mid, 2,139 near-tie |
| Sweeps | 178 whole ones of 32 sessions, and 11 sessions of the 179th |
| First and last line of the log | 09:27:48, with a deadline in 7.0 hours, and 15:18:29 |

**What the run can show:** each session that it wrote reproduced. The counts above are of
its lines, and they are not a summary that the run made.

**What it cannot show:**

- **That its stack held.** `matrix.log` opens with the sha256 of five engine libraries, the
  worker, the SPU and the gate, and with the toolchain. Those are the readings of the
  start. A run reads them again at its close and says whether each held, and this one has
  no close. Issue #11 said that the deposit records none of them. It records the first
  half.
- **Which card served it.** Neither file names a device.
- **Why it ended.** The log stops after a session's line, with no word of a stop.

So it is no evidence for a claim that needs the card or a held stack. The other
thinkpad deposit of that date, `determinism-matrix-thinkpad-2026-08-29-basicloop`, has a
summary of its own, and it is another run.

## The two summaries of the olympus deposit

| | `summary-recovered.json`, stale | `summary.json`, the result |
|---|---|---|
| Sessions | 4,662 | 4,813 |
| Reproduced | 4,662 | 4,813 |
| Confident, mid, near-tie | 1,749, 1,166, 1,747 | 1,806, 1,204, 1,803 |
| Device, libraries, binaries, toolchain | none | all four |

- `matrix.jsonl` has 4,813 lines, and the log ends on
  `done: 4813/4813 reproduced, 0 diverged, 0 errors`.
- The recovered file was written while the run still went, 11 minutes before the end. Its
  note says that a SIGINT had ended the run without a `summary.json`. That was not so: the
  run went on, and wrote one when it ended.
- **That run was cut short too.** Its log says `interrupted` at 15:31:06, 6 hours and 3
  minutes into 7. It closed in order all the same, with both readings of its stack.
- No verdict changes, since every session in both reproduced. The count does, by 151.

**The stale file still stands in the deposit.** The deposits are kept as they were left, so
it is named here and not removed.

## The files that were read

```
d09493c36f8a9e0e229c38d4c13c12aa51ada03cab0fddda1bf73174a0761e74  determinism-matrix-thinkpad-2026-08-29-616d0d4/matrix.jsonl
09a00f1affae923347cbe8ead23e121f5718ebcf97ff3398884b4aeaf66ae48b  determinism-matrix-thinkpad-2026-08-29-616d0d4/matrix.log
09efc02c4045184b3082485edf050279e77d8052f8d815d7ff035d955f9297a9  determinism-matrix-olympus-2026-08-29/matrix.jsonl
b408366d0137343479c491a1f58472ef7ff9cf1c1e7364fa53cac5385b1a4815  determinism-matrix-olympus-2026-08-29/matrix.log
7742a4e7ee765d9d9933ac30d666a6cedb999348ef1052ad9f78c0d33965d647  determinism-matrix-olympus-2026-08-29/summary.json
cb43f6a6dd956859fb6d661ce91614a0f7322df5bf6fe660d8bcff206dc66d38  determinism-matrix-olympus-2026-08-29/summary-recovered.json
```
