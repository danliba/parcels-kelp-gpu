# P4-B3 — integration-engineer (sonnet, high) — end to end on the GPU (v1.66 P4-B3)

**Status: READY (2026-11-30).** Base: main 34cc7f68 (everything merged: P4-I1b, I1c, B2a/B2a2, B2b, B2c/B2c2/B2c3).

**State at the base (gpu seq 67, 251/263; orchestra/reports/P4-B2c3-numerics-engineer.md).** Most end-to-end files
already pass (trajectory 11/0, edge_codes 7/0, run_path 12/0, resume 12/0, rerun 7/0, restart 8/0, prefetch 10/0).
The 8 integration failures left are YOUR focus (causes from P4-B2c2's report, not re-checked):
- test_g44_vram::test_gs1_... (the GS1 child releases 1,048,576 ids at step 0 instead of 2,000,000);
- test_g44_vram::test_ledger_equals_plan_... (ledger peak 610,713,468 vs plan 612,664,732: the run path allocates
  1,951,264 B less than planned; integration's static_bytes_of / upload);
- test_g45_jit::test_su1_... (the cold run creates no cache files), test_su3_... (JIT keys name the step kernel only);
- test_g45_launch_time::test_lt1_... x2 (_soa_scatter_kernel 1.18 s > 0.5 s; fewer than 72 timed steps) and test_tm3_... x2.
If a cause turns out to be in parcels.gpu.cuda (e.g. the scatter kernel itself), stop on it with evidence (see Goal).
Known failures on a correct build, do not touch: OPEN-75 (ptx_scan fk11_4), OPEN-76 (source_scan hd3), OPEN-78
(g44_soa test_ds1), OPEN-79 (time_blend fk4_2). The context reset hook (parcels.gpu.cuda._context) is in place;
optionally release _GpuSet.compute / .copy at the end of a run.

**Turn plan** (limit about 80 turns): commit after each test file turns green; stop new work by turn ~60, then the
final suite runs and the report. List anything unfinished as "not done".

**Goal.** Make the whole GPU path pass its end-to-end tests (v1.66 P4-B3 line), fixing integration code only:
- G4.1: test_g41_trajectory, test_g41_edge_codes, test_g41_run_path, test_g41_resume;
- G4.2: test_g42_rerun, test_g42_restart, test_g42_prefetch;
- G4.4: test_g44_vram;
- G4.5: test_g45_launch_time, test_g45_jit, test_g45_clock_scan.
A failure whose cause is in parcels.gpu.cuda (kernels, device numerics) is NOT yours: stop on it, give the evidence
(test id, max error vs tolerance, the smallest reproducer), and carry on with the other files. The conductor then
decides on P4-B4 (numerics, ORCHESTRA section 3).

**Files to read.**
- /home/danliba/parcels-gpu/orchestra/briefs/_common.md.
- orchestra/reports/P4-I1b-integration-engineer.md and the P4-B2a2 / P4-B2b / P4-B2c reports (orchestra/reports/).
- MERGE_SPEC (/home/danliba/parcels-gpu/orchestra/contracts/MERGE_SPEC.md), these ranges only:
  - v1.47 DM4, HD1-HD4 (:2406-2414);
  - v1.50 RT1-RT9 (:2486-2513); v1.51 AS1-AS6 (:2514-2538);
  - v1.54 RD1-RD5 (:2577-2600); v1.55 (:2601-2618);
  - v1.58 CR1-CR8 (:2715-2732); v1.59 RR1-RR4 (:2733-2746); v1.60 (:2747-2761);
  - v1.66 test map (:2873-2906).
- tolerances.yaml P4.G4.1 (day10, edge_codes, run_path, cpu_to_gpu_resume, gpu_to_cpu_resume), P4.G4.2,
  P4.G4.4 vram_peak / ledger_equals_plan / device_wide, P4.G4.5 (grep).
- src/parcels/kelp/run/_run.py, src/parcels/kelp/io/_io.py, src/parcels/gpu/device/_device.py, bench/.
- The test files above and their helpers (_gpulib.py, _g42lib.py, _g44lib.py, _g45lib.py, _gs1_child.py), read only.

**Files you may write** (in your worktree): src/parcels/gpu/device/_device.py, src/parcels/kelp/run/_run.py,
src/parcels/kelp/io/_io.py, the MX1 front-end file, bench/. No interfaces files, no src/parcels/gpu/cuda/, no tests/,
no contracts.

**Tests that must pass.**
- the gpu files above (run each with the single-file command first);
- at the end `orchestra/bin/run python tests/check.py suite gpu --gpu --task P4-B3` ONCE: list every remaining failure with
  its owner;
- runloop, output and kelpstep in full, one at a time under the memory cap: no new failures vs the main commit in the
  spawn message.

**Commands.**
- Single gpu files:
  `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <files>`
  with ORCHESTRA_GPU_LOCK=held for that command only.
- Heavy suites: `systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python tests/check.py suite <name> --task P4-B3`.
- One GPU or heavy run at a time; do not kill processes. Keep Python heredocs out of commands that name orchestra/bin
  paths. No `gates`.

**Attempt budget.** 5 failing runs per signature.
**Dependencies.** main with P4-I1b, P4-B2a/B2a2, P4-B2b, P4-B2c merged (commit in the spawn message).
**Out of scope.** Kernels / device numerics (P4-B4); tests; contracts; tolerances; the G4.6 / G4.7 reports (P4-P1).
**Commits.** Commit on your branch. No Co-Authored-By trailer.
**Report.** Your final message is the report (ORCHESTRA section 8). Include: commit hash and branch; results file
names; per-file gpu results; the G4.1 trajectory / edge_codes numbers vs tolerance; G4.4 vram peak and ledger vs plan;
G4.5 launch time; "not done"; failures with owner and evidence.
Hand it back exactly once. The conductor saves it as orchestra/reports/P4-B3-integration-engineer.md.
