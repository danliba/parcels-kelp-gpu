# P6-O5 — oracle-keeper — F-PROTO, the prototype release set (G6.7; D-316)

## Goal
Make the fixture F-PROTO in ~/data/golden/p6/prototype (a new folder), from the prepared run /home/danli/bench-runs/p6-expb/proto_g1 (made by
run_expb.py from the human's approved values, D-316): copy release.npz and scenario.json unchanged, and write PROVENANCE.json: source folder, the commit and
settings sha256 of its own PROVENANCE.json, sha256 of both copied files, decision D-316, why G1 (its growth depends on temperature, so it tests more), who
and when. Layout: `proto_problems()` in tests/contract/biogpu/_bglib.py.

## Checks, before the copy
- release.npz: 220,000 larvae; 20,000 at each of 11 release times, 2013-10-01 .. 2013-10-11 12:00 UTC (t = 0, 86400, ... 864000 s after record 0, which is
  2013-10-01 12:00 UTC); lat in [-18.5, -14.0]; z in [0, 50] m; no NaN.
- scenario.json: steps 2160, dt 1200, lifetime_s 1,728,864 (20.01 days), growth G1 (-0.598; 0.046), lethal 12 / 24 degC, 24 h, vmax 0, Kz 0, output every 21600 s.
- Afterwards: the two copies have the source's sha256, and `proto_problems()` returns [].
Any mismatch: stop, write nothing more, report.

## Files you may write
~/data/golden/p6/prototype/* only. The parent folder is not locked; if the system refuses the write, stop and report. Do not lock (the human has the sudo), do not
freeze the golden manifest.
## Contract / tests / budget / dependencies / out of scope
VG7. Budget: 1 attempt. Dependency: P6-B8q step 2. Out of scope: any other golden file, src/, tests/, git. A guard refusal means stop and report.
## Report path
Final message, saved by the conductor as orchestra/reports/P6-O5-oracle-keeper.md: checks with values, the sha256 of the three files.
