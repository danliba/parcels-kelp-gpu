# P5X-O1b — oracle-keeper: rebuild F-C2, F-W2, F-B2, F-G2 on the laptop (D-260; GPU task for F-G2)

## Goal
`~/data/golden/p5x/` was not in the travel backup. Rebuild the four fixw fixtures of P5X-O1 exactly as before
(MERGE_SPEC v1.81 TF9-TF14), with the **committed** generator copies in `oracle/p5x/` (unchanged), at the same tags and
to the same paths:
- **F-C2** `~/data/golden/p5x/cpu_ref_fixw/` (traj, resume, slots): tag gate-P3, CPU — `oracle/p5x/p5x_p4_cpu_reference.py`
  parts 3, 7, det, then finalize;
- **F-W2** `~/data/golden/p5x/cpu_wrap_fixw/`: tag gate-P4, CPU — `oracle/p5x/p5x_cpu_wrap.py` parts selfcheck, cycle,
  backward, then finalize;
- **F-B2** `~/data/golden/p5x/cpu_boundary_fixw/`: tag gate-P4, CPU — `oracle/p5x/p5x_cpu_boundary.py` parts release
  (copy of F-B's release file), run, finalize;
- **F-G2** `~/data/golden/p5x/gpu_ref_fixw/`: tag gate-P4, **GPU** (this is a GPU task: every GPU part under the gpu
  lock) — `oracle/p5x/p5x_gpu_ref.py` parts day10 --run 1, day10 --run 2, restart, rng, then finalize;
  `oracle/p5x/p5x_ck13_driver_fixw.py` where the generator calls it.

Order: F-C2 -> F-W2 -> F-B2 -> F-G2 (F-G2's check needs F-C2). **One heavy job at a time**, each under
`python3 -I orchestra/bin/lock.py machine --exclusive -- ...` (and the gpu lock for F-G2 GPU parts). Try the
`systemd-run --user --scope -p MemoryMax=8960M -p MemorySwapMax=4G` cap from the scripts' headers; if it is refused,
run without it and record peak RSS (as P5X-O1 did). Laptop: 11 GB RAM, WSL limit 12 GB.

## Machine notes (laptop)
- `/home/danliba` is a link to `/home/danli`: the scripts' hard-coded paths work.
- The P5X-O1 worktrees and scratch dirs are gone. Recreate detached worktrees with
  `git worktree add --detach /home/danliba/bench-runs/p5x-o1b/wt-gate-P3 gate-P3` and
  `git worktree add --detach /home/danliba/bench-runs/p5x-o1b/wt-gate-P4 gate-P4`. Scratch / check records go to
  `/home/danliba/oracle-scratch/p5x/` as the scripts set.
- If a script refers to the old worktree path (`/home/danliba/bench-runs/p5o1/wt-gate-P4` etc.), pass the new path the
  way the script allows (argument / env); if it only allows the old path, STOP and report (do not edit the committed
  copies).
- GPU: GTX 1060 (sm_61), not the RTX 2060 the old fixtures came from.

## Report for every fixture (in this order, one section per fixture)
1. Every self-check: name, expected relation, measured value, PASS / FAIL.
2. **W at the surface and the floor**: the max |W| at k = 0 and at k = nlev of the fixw W field the build used, over
   every record / day the build loaded (CPU for F-C2, F-W2, F-B2; the GPU build's W for F-G2). Measure it from the same
   run config / fieldset the build used (read-only, through `orchestra/bin/run` in the build's worktree). It must be
   exactly 0; give the value as a number.
3. Files, sizes, sha256 (full), run time per part, peak RSS.
4. Comparison with the P5X-O1 report (orchestra/reports/P5X-O1-oracle-keeper.md): its sha256 prefixes and its
   vs-old-fixture numbers next to yours. Information only.

## Stop rules (D-260)
- Any self-check FAILS -> stop and report; do not go on to the next fixture.
- F-G2 GPU stop rule: its own self-checks must hold — rng sha256 equal to F-G's and to F-R's; day10 runs 1 and 2
  bitwise equal; day10 vs F-C2 within the P4.G4.1 day10 tolerance (tolerances.yaml). If any fails, stop.
- F-G2 vs F-G status codes and positions: **report only** (F-G used residual W).
- W at the surface or floor not exactly 0 -> report it (do not stop the build; the conductor decides).

## Files to read
- MERGE_SPEC v1.81 TF9-TF14 (orchestra/contracts/MERGE_SPEC.md l. ~5008-5013) and the F-C / F-W / F-B / F-G rows;
- tolerances.yaml P4.G4.1 day10;
- the five scripts in oracle/p5x/ (headers give the exact commands);
- orchestra/reports/P5X-O1-oracle-keeper.md; PROVENANCE files of the old fixtures in ~/data/golden/p4, p5.

## Files you may write
- `~/data/golden/p5x/**` (new; PROVENANCE.md / .json per fixture, laptop GPU / driver / CUDA / numba-cuda recorded);
- `/home/danliba/oracle-scratch/p5x/**`, `/home/danliba/bench-runs/p5x-o1b/**` (worktrees, logs).
- Nothing in the repository (the committed oracle/p5x/ copies stay unchanged).

## Do not
- Do not freeze the golden manifest (`verify_manifests.py freeze golden`): the human does it.
- Do not touch the old fixtures, tests, src, contracts.

## Contract sections
v1.81 TF9-TF14, WD7 (d) (P5X-O1 scripts allowed by name, CL5).

## Tests that must pass
The generators' own self-checks (above).

## Attempt budget
5 failing runs with the same signature per fixture.

## Dependencies
Main at the commit of D-260 (8be8d1c0 + orchestra files). Tags gate-P3, gate-P4.

## Out of scope
Tests; src; KELP fixtures; the WD5 helper split (T7, later).

## Report path
Return the report as your final message; the conductor saves it to orchestra/reports/P5X-O1b-oracle-keeper.md.
