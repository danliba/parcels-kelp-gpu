# P2-B3 KELP path end to end through ParticleSet.execute (G2.1 trajectory, G2.2, G2.3) — integration-engineer (sonnet, medium), worktree
Goal: wire the merged pieces (P2-B1 step: src/parcels/gpu/step/_cpu.py; P2-B2 run path: src/parcels/kelp/run/_run.py and the
front-end hooks) into the full KELP path of ParticleSet.execute(AdvectionRK4_3D_KELP, ...), per the MERGE_SPEC BUILD split
("P2-B3 ... end to end"), so that the whole kelpstep suite passes: test_g21_soa (5), test_g21_trajectory.py,
test_g22_status.py (whole), test_g23_user_script.py (user_script_runs), test_g23_run_config.py (execute part),
test_g23_user_writes.py; every other kelpstep test, conversion and wfield stay passing.
Rules: MERGE_SPEC v1.24 K1-K8 (run loop order per step: activation, bracket/payload, step, status derivation, (TR4 slot
for a later sampling pass), Parcels-visible writes; K6 user-kernel writes), v1.30 U1-U6 (user writes: float32 x / y / z
written back as float64(X), dz additions, state 60 transition then Success, Delete -> RETIRED and frozen), v1.29 D1-D5
(user script differs from stock only in the kernel name; runs with both config variables unset, C1 (i) (a), C6 INFO line),
v1.25 C1-C6, v1.16 T1-T6 (segments of 14400 s, time by value), v1.13 ST1-ST8 (no particle moves; TR2: fields by name only),
v1.12 + derivation table (D-060 readings), v1.31 TR3 (record cache keyed by record index, room for a second object), K10
(no fastmath anywhere on this path). Call the step only through parcels.gpu.step.interfaces; never import kelp.
If a failure traces to the step numerics (src/parcels/gpu/step/) or to a contract ambiguity: stop and report (the
numerics-engineer owns gpu/step; only the architect changes the contract). D-054 pure clarifications: list and continue.
Iterate: `orchestra/bin/run python tests/check.py suite kelpstep --task P2-B3 --budget 5`; before returning also run the
conversion and wfield suites. Report the Numba compile time and the wall time of the 10-day 10k trajectory test
separately. Literal absolute worktree paths in Bash commands that write files; edit with Edit/Write.
Files to read: orchestra/briefs/_common.md; orchestra/reports/P2-B1-numerics-engineer.md, P2-B2-integration-engineer.md;
MERGE_SPEC.md v1.12, v1.13, v1.16, v1.24-v1.27, v1.29, v1.30, v1.31 (TR2-TR4), the "Gate map" and "BUILD split";
tolerances.yaml P2.G2.1 (soa_layout, trajectory_main, trajectory_edge), P2.G2.2 status_mapping, P2.G2.3 (all entries);
src/parcels/kelp/run/{interfaces,_run}.py, src/parcels/gpu/step/{interfaces,_cpu}.py (read only),
src/parcels/_core/{kernel,particleset}.py, src/parcels/kernels/**; oracle/golden_parcels.py,
tests/contract/kelpstep/scripts/golden_parcels_kelp.py and the target tests, tests/contract/p2lib.py (read only).
Files you may write: src/parcels/kelp/run/** except interfaces.py; src/parcels/_core/kernel.py, particleset.py;
src/parcels/kernels/**. Not src/parcels/gpu/, any interfaces.py, tests/, orchestra/, tools/.
Tests that must pass: kelpstep all 139 expected ids; conversion 161; wfield 84.
Attempt budget: 5 per failure signature; on exhaustion write a diagnosis and stop.
Dependencies: P2-B1 and P2-B2 merged on main (worktree must branch from the commit named in the spawn prompt).
Out of scope: GPU, output storage / zarr (Phase 3), tracer sampling (Phase 6), performance tuning.
Report: final message (section 8 template; not on disk) with branch, commits, per-test-file counts, day-1 / day-10
median / p95 / max of h and v for trajectory_main, bit-identical counts, compile and run times.
