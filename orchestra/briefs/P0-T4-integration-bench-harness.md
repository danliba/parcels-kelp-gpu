> DEFERRED until after Phase 2 (D-012, human 2026-11-20): benchmark harness. Not spawned in Phase 0; brief to be refreshed before use.

# P0-T4 Benchmark harness, case 1 — integration-engineer (sonnet, medium), worktree
Goal: bench/ harness for benchmark case 1 on our native C-grid data (10 REAL days, records 0-10 = 2013-10-01..10-11 12:00, 20-min steps (D-018),
RK4, 30 release points, particle counts 1k → 2M). Contenders (D-004): stock Parcels (1 core) and KELP (all cores),
run via `orchestra/bin/run-oracle`; plus slots for the fork CPU build and fork GPU build (run via `orchestra/bin/run`),
defined now but wired and run only from Phase 2/4 on (a clear 'not available yet' in Phase 0). The accuracy
comparison is every contender vs KELP after 10 days, near-coast and near-bottom separately. Each run records wall-clock, ns per particle-step,
peak memory, and the environment block of ORCHESTRA.md section 7 (CPU model, governor, .wslconfig memory, driver,
CUDA, package versions, commit). Every benchmark command must take `lock.py machine --exclusive`.
Files to read: _common.md; E/kelp/tracking.py
(run_tracking :2980), E/kelp/core/config.py (MeshConfig :458, DataConfig :659, NumericsConfig :270);
E/parcels/_core/fieldset.py:310, E/parcels/convert.py:328; orchestra/bin/lock.py (read only).
Files you may write: bench/**.
Tests that must pass: a smoke run of each contender at 1k particles, 1 day (report output paths).
Attempt budget: 5.  Dependencies: P0-T0 committed. Parallel with P0-T3 (disjoint files); full runs need P0-T5 data.
Out of scope: OceanTracker (D-004); case 2 runs, GPU runs, running the accuracy comparison (later); running the full sweep (perf-runner, P0-T8).
Report path: final message → orchestra/reports/P0-T4-integration-engineer.md.
