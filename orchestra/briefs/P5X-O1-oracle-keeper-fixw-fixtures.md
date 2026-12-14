# P5X-O1 — oracle-keeper: regenerate F-C2, F-W2, F-B2, F-G2 with fixw (DRAFT brief — only if OPEN-125 = (b); after P5X-T4)

## Goal
Regenerate the fork-built residual fixtures with w_surface = fixw, as in v1.81 TF9-TF14:
- **F-C2:** traj / resume / slots, at tag gate-P3, CPU, machine lock;
- **F-W2:** at tag gate-P4, CPU (oracle/p5_cpu_wrap.py l. 118; a config change only);
- **F-B2:** at tag gate-P4, CPU. Without the stock-KELP code check, per OPEN-125 (b);
- **F-G2:** at tag gate-P4, GPU, with the gpu lock.

Write each to a new path under ~/data/golden/p5x/, with PROVENANCE files. The old fixtures stay untouched as the record.
Report sizes, sha256 values, and the run times of each build.

Each fixture needs the human's approval (fixture checkpoint, as in D-204); the conductor presents them.

## Files to read
- v1.81 TF9-TF14;
- the generators oracle/p4_cpu_reference.py l. 342, p5_cpu_wrap.py l. 118, p5_cpu_boundary.py l. 149,
  p5_gpu_ref.py l. 318;
- their PROVENANCE files.

## Files you may write
- ~/data/golden/p5x/** (new);
- oracle/ generator copies or a config flag, only as the contract allows.

## Tests that must pass
The generators' own self-checks.

## Attempt budget
5.

## Dependencies
P5X-T4.

## Out of scope
- tests;
- src;
- KELP fixtures (F-P, F-E, F-M, p0 KELP golden stay).

## Timing rule
No heavy run between 01:30 and 03:00 CET.

## Report
orchestra/reports/P5X-O1-oracle-keeper.md.
