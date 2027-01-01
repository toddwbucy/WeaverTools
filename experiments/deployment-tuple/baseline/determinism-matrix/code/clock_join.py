"""Join clock.log's 5 s dmon samples to matrix.jsonl's sessions.

A session runs from the `load` of its source run to the `unload` of its
replay run, both read from the deposit's own trace, evidence/trace.ndjson.
It takes every sample inside. The time between one session's last unload
and the next one's first load belongs to no session. A session shorter than
the 5 s cadence may take one sample or none, and is reported as such rather
than given a borrowed reading.

dmon writes whole seconds, in local time (-0500 on 2026-09-27), so a sample
was taken somewhere in the second it names. A session lasts a few seconds,
so this moves which session a sample falls in. The join is made three times,
with each sample at the start, the middle and the end of its second, and a
figure is no firmer than the three agree.

Until 2027-01-01 the end was the replay run's start plus its turns plus 2 s,
which reached past the session's end and took samples of the time after it
(WeaverTools #13). A deposit with no trace is refused, since its sessions'
bounds are not known.

Usage: python3 clock_join.py <deposit> [<deposit> ...]
"""
import datetime
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

LOCAL = datetime.timezone(datetime.timedelta(hours=-5))
LATE = ((0.0, 'start'), (0.5, 'middle'), (1.0, 'end'))


def samples(path):
    out = []
    for line in Path(path).read_text().splitlines():
        if line.startswith('#') or not line.strip():
            continue
        date, time, _gpu, pwr, gtemp, _mtemp, mclk, pclk = line.split()
        at = datetime.datetime.strptime(date + time, '%Y%m%d%H:%M:%S').replace(tzinfo=LOCAL)
        out.append((at.timestamp(), int(pwr), int(gtemp), int(mclk), int(pclk)))
    return out


def run_bounds(deposit):
    """Each run's `load` and `unload` in the deposit's trace, in seconds, as
    {(run, kind): time}. Two of one kind in one run are refused."""
    path = Path(deposit) / 'evidence' / 'trace.ndjson'
    if not path.is_file():
        raise ValueError(f'{deposit} holds no evidence/trace.ndjson, so the bounds of its'
                         ' sessions are not known')
    bounds = {}
    with open(path, 'rb') as fh:
        for line in fh:
            if b'"kind":"load"' not in line and b'"kind":"unload"' not in line:
                continue
            event = json.loads(line)
            if event['kind'] not in ('load', 'unload'):
                continue
            key = event['run'], event['kind']
            if key in bounds:
                raise ValueError(f'{path} holds two {key[1]} events of run {key[0]}')
            bounds[key] = event['wall_ms'] / 1000
    return bounds


def session_bounds(bounds, row):
    """When the session of `row` began and ended, or the refusal naming the
    event that the trace lacks."""
    out = []
    for run, kind in ((row['source_run'], 'load'), (row['replay_run'], 'unload')):
        if (run, kind) not in bounds:
            raise ValueError(f'the trace holds no {kind} of run {run}')
        out.append(bounds[run, kind])
    return out


def join(deposit, late=0.0):
    """The clock samples and the sessions, each sample taken as `late` seconds
    after the whole second it names."""
    clock = samples(Path(deposit) / 'clock.log')
    bounds = run_bounds(deposit)
    rows = []
    for line in open(Path(deposit) / 'matrix.jsonl'):
        r = json.loads(line)
        # A session that faulted before its replay has no replay run and no
        # span to join, and is left out of the join.
        if not r.get('replay_run'):
            continue
        lo, hi = session_bounds(bounds, r)
        inside = [s for s in clock if lo <= s[0] + late <= hi]
        rows.append(dict(verdict=r['verdict'], probe=r['probe'], depth=r['depth'],
                         n=len(inside), mclk=sorted({s[3] for s in inside}),
                         pclk=[s[4] for s in inside], gtemp=[s[2] for s in inside]))
    return clock, rows


def report(deposit):
    clock, rows = join(deposit)
    busy = [s for s in clock if s[4] > 600]
    print(f'== {deposit}')
    print(f'  samples {len(clock)}, sessions {len(rows)}')
    print(f'  verdicts {dict(Counter(r["verdict"] for r in rows))}')
    print(f'  mclk states across all samples {dict(sorted(Counter(s[3] for s in clock).items()))}')
    if busy:
        pc = [s[4] for s in busy]
        print(f'  pclk under load (>600 MHz): min {min(pc)} median {statistics.median(pc)} max {max(pc)}')
    print(f'  gtemp range {min(s[2] for s in clock)} to {max(s[2] for s in clock)} C')
    for late, where in LATE:
        report_sessions(join(deposit, late)[1], where)


def report_sessions(rows, where):
    seen = [r for r in rows if r['n']]
    print(f'  with each sample at the {where} of its second:')
    print(f'    sessions with a sample inside {len(seen)}')
    spans = [r for r in seen if len(r['mclk']) > 1]
    print(f'    sessions whose samples saw more than one mclk: {len(spans)}, '
          f'all reproduced: {all(r["verdict"] == "REPRODUCED" for r in spans)}')
    by = Counter(tuple(r['mclk']) for r in seen)
    print('    sessions by the mclk set their samples saw:')
    for k, v in by.most_common(8):
        print(f'      {list(k)}: {v}')
    pmin = min((min(r['pclk']) for r in seen), default=None)
    pmax = max((max(r['pclk']) for r in seen), default=None)
    print(f'    pclk inside sessions: {pmin} to {pmax} MHz')


if __name__ == '__main__':
    for d in sys.argv[1:]:
        try:
            report(d)
        except ValueError as e:
            sys.exit(f'clock_join.py: {e}')
