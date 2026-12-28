# P6-T2x — test-engineer — G6.7: complete the capture driver, contract horizons (D-316)

## Goal
F-PROTO will exist today: ~/data/golden/p6/prototype/{release.npz, scenario.json, PROVENANCE.json}, made by run_expb.py prepare from D-316's settings
with G1: 220,000 larvae, 11 daily releases, dt 1200 s, steps = 2160, lifetime_s = 20.01 days in scenario.json. The three G6.7 test files / helpers must then run.
1. test_g67_prototype_replay.py: complete `_capture_prototype_run` as its docstring and VG7 (G-3) specify. Horizon: every step of the prototype run (2160).
   The capture of 220,000 slots over 2160 steps does not fit in 12 GB of RAM: hand the steps to the test one at a time (e.g. a lazy sequence with a
   length), so that each captured step is compared and dropped. The comparison rule, "every slot evaluated", and abs 0 / rel 0 stay as they are.
   VG7 says the driver steps the build itself with device_step. `_bglib.captured_steps` (P6-T2q) instead observes the run path: if you find that the
   contract's text excludes it for G6.7, do not use it.
2. test_g67_restart.py: horizons as the contract says (tolerances.yaml P6.G6.7): prototype_restart: checkpoint at step 360, resume to step 720, CPU and GPU;
   prototype_rerun_permuted: the whole prototype run on the GPU. Today both use scenario steps. No other change of meaning.
3. Does scripts/run_child.py / `G.segments` pass what the scenario holds (release times of 11 days, the lifetime, Wc, M31, the file times)? If the lifetime is not
   passed, add it from scenario.json: the prototype has one.
4. If F-PROTO's assumed layout (`proto_problems`) needs one more item, say so at once in your report; do not write under ~/data.
Develop with a small stand-in (about 200 larvae, a few days) in your scratch area, with PROTO_ROOT pointed at it only during your own runs, never in the committed
files. Show: replay passes on it, restart (CPU, GPU) passes, permuted passes; and that one flipped bit in one captured column makes the replay fail (change data in
the test's memory, not src/). Estimate from it the run time and peak memory of the full tests.

## Files to read
orchestra/briefs/_phase6.md; D-316; MERGE_SPEC VG7, BS6, BS12, MB3, MB5, CK1, CK11; tolerances.yaml P6.G6.7; tests/contract/biogpu/{_bglib.py, test_g67_*.py, scripts/}.
## Files you may write
tests/contract/biogpu/test_g67_prototype_replay.py, test_g67_restart.py, _bglib.py (G6.7 helpers only), scripts/run_child.py (G6.7 needs only).
LOGGED FROZEN-TEST CHANGE (D-316): the driver was left open for BUILD task 6 by its own docstring; horizons aligned with the contract. No assertion is weakened, no
tolerance changes. If something needs either, stop and report.
## Tests that must pass
The above on the stand-in; test_g65_* that use changed helpers: `check.py suite biogpu --gpu --task P6-T2x -k ...`.
## Attempt budget: 3. Dependencies: main b9ee7564 or later.
## Out of scope
src/, contracts, freezes, golden data, push. Commit on your branch; no co-author trailer. Never `sed -i`. Other jobs share the laptop: use the locks
(ORCHESTRA_LOCK_TIMEOUT=21600), stop only processes you started. A guard refusal means stop and report.
## Report path
Final message (section 8 format), saved by the conductor as orchestra/reports/P6-T2x-test-engineer.md.
