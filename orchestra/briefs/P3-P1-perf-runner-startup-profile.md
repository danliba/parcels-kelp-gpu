# P3-P1 — perf-runner — fork CPU fixed startup breakdown (D-074), no code change
Goal: explain the fork CPU's ~173 s fixed cost per run (G0.3: 1k execute 174.5 s vs stock 21.7 s; derived fixed part
fork ~173 s, KELP ~115 s, stock ~17 s; PHASE-P2b.md). Break it into: imports; fieldset build; ParticleSet; the KELP-path
setup inside the first `execute` (contract v1.24 K3: config, mesh conversion, node check, step mesh, file_times, W file
check, record builds of forcing); Numba first-call dispatch (cache hit vs miss / compile); the per-step loop; output
(parquet) writes. Compare warm and cold Numba cache. Record numbers only; propose (do not make) fixes.
Runs (all from /home/danliba/parcels-gpu, each worker under `orchestra/bin/lock.py machine --exclusive -- ...`, one at a
time, nothing else heavy running; use the bench worker exactly as bench.py calls it: read bench/bench.py for the worker
command line, release file /home/danliba/bench-runs/fork_cpu/1000/release_1000.txt, out dirs under
/home/danliba/bench-runs/p3p1/):
 1. warm cache, fork_cpu, 1k, 10 days, under cProfile (`orchestra/bin/run python -m cProfile -o <out>.prof bench/worker.py
    --contender fork_cpu --release <file> --days 10 --out-dir <dir>`); report the top 40 by cumulative time and the
    cumulative time of the K3 setup functions in parcels.kelp.run._run, parcels.kelp (mesh conversion), parcels.gpu
    (W / reader) and parcels.gpu.step (build_step_mesh), plus ParticleFile.write.
 2. same, 1 day (separates per-run fixed from per-day costs such as record builds).
 3. warm cache with NUMBA_DEBUG_CACHE=1, 1 day, no cProfile: count cache hits / misses / saves per function (grep the log).
 4. cold cache: NUMBA_CACHE_DIR set to a new empty dir under /home/danliba/bench-runs/p3p1/cold_cache, 1 day; then the same
    command again (now warm in that dir); difference = compile cost. Find how orchestra/bin/run sets the cache dir
    (read only) and report it.
 5. `orchestra/bin/run python -X importtime -c "import parcels"` (2>&1, top 15 by cumulative) for the fork, and the
    same through orchestra/bin/run-oracle for stock Parcels.
 6. stock Parcels 1k, 10 days under cProfile through run-oracle (as bench.py runs parcels_stock), top 20, for comparison.
Files to read: orchestra/briefs/_common.md; bench/README.md, bench/bench.py, bench/worker.py; orchestra/reports/PHASE-P2b.md;
orchestra/perf/P0-G0.3-cpu-baselines.md; MERGE_SPEC.md v1.24 K3/K5 (grep "| K3 |"), orchestra/DECISIONS.md D-074;
src/ (read only, to name functions).
Files you may write: /home/danliba/bench-runs/p3p1/**, orchestra/perf/P3-P1-startup-profile.md and .json (table:
component, seconds warm 10 d, seconds warm 1 d, seconds cold 1 d, share of fixed cost; cache hits/misses; import times).
Tests that must pass: none (no code change). Every run exits 0; record exit code, peak RSS and the lock statement.
Attempt budget: one run of each item; a failed item is reported, not retried more than once.
Dependencies: P3-T3 fixture runs finished (machine free), commit 353ca9ab or later.
Out of scope: changing src/, bench/, orchestra/bin; the fix itself (a later BUILD task); GPU.
Report: final message (conductor saves orchestra/reports/P3-P1-perf-runner.md): the breakdown table, the three largest
components with evidence, cache behaviour, comparison with stock, and candidate fixes ranked by expected saving.
