# P2b-T4 Benchmark harness, case 1 (G0.3) — integration-engineer (sonnet, medium), worktree
Refresh of the deferred orchestra/briefs/P0-T4-integration-bench-harness.md (D-012, D-066).
Goal: bench/ harness for benchmark case 1 (gates.yaml P2b G0.3): W10 = 10 real days (records 0-10, 2013-10-01..10-11
12:00, the derived p0 forcing/w10 and mesh exactly as oracle/golden_kelp.py and oracle/golden_parcels.py use them),
dt 1200 s (D-018), RK4 3-D, output every 4 h (D-021), particle counts 1k, 10k, 100k, 1M, 2M.
Release (D-067 test-data decision): 30 release points drawn by the D-021 rule (open ocean, seafloor deeper than 350 m,
at least 24 cells from every crop edge, not in R; the rule as in oracle/golden_release_set.py: copy its logic, do not
import oracle/), at 300 m depth, fixed seed 20131001; N particles assigned round-robin to the 30 points (exact
duplicates are fine); one release file per N written next to the run output.
Contenders: stock Parcels 1 core (oracle env via orchestra/bin/run-oracle; numba / OMP / MKL / OpenBLAS threads = 1;
setup as oracle/golden_parcels.py incl. its delete-on-error kernel) and KELP all cores (oracle env, setup as
oracle/golden_kelp.py, numba threads = all cores); a slot for the fork CPU build (orchestra/bin/run; the user-script
path of tests/contract/kelpstep/scripts/golden_parcels_kelp.py: AdvectionRK4_3D_KELP, defaults) wired and smoke-tested
now; the fork GPU build defined with a clear "not available until Phase 4". G0.3 sweeps only the first two.
Each run writes one JSON: contender, N, wall-clock (setup / execute / output split where measurable), ns per
particle-step (execute wall / (N x 720)), peak RSS of the run process tree (resource.getrusage(RUSAGE_CHILDREN) or
/usr/bin/time -v), particles alive / deleted at the end, exit status, and the environment block of ORCHESTRA.md
section 7 (CPU model, governor if readable, nproc, .wslconfig memory limit if readable else total RAM, package versions
per env, fork commit, lock held). One driver command runs one (contender, N) pair under
`orchestra/bin/lock.py machine --exclusive --`; a sweep command runs the counts in order for one contender and stops
that contender at the first N that exceeds a wall limit (default 2 h) or is killed / out of memory (record it, then
continue with the next contender). Trajectory outputs and logs go under /home/danliba/bench-runs/<contender>/<N>/
(outside the repo; never the derived or golden data folders); bench JSONs under a directory given on the command line
(the perf-runner will use /home/danliba/parcels-gpu/orchestra/perf/P2b/). Accuracy comparison vs KELP is out of scope.
Also bench/README.md with the exact commands for the perf-runner (P2b-T8), and a memory note: the machine has ~7 GB RAM;
estimate peak RSS per contender and N from the smoke runs and say which N are likely to exceed it.
Iterate with smoke runs of each wired contender at 1k particles, 1 day (--days 1), under the machine lock; report
paths, wall times and peak RSS. No check.py suite applies (bench/ has no contract tests).
Commit trailers: CLAUDE.md applies: NO Co-Authored-By trailer in commit messages.
Files to read: orchestra/briefs/_common.md; orchestra/contracts/gates.yaml (P2b); oracle/golden_kelp.py,
golden_parcels.py, golden_release_set.py; tests/contract/kelpstep/scripts/golden_parcels_kelp.py; orchestra/bin/lock.py,
run, run-oracle (read only); E/kelp/tracking.py (run_tracking), E/kelp/core/config.py (NumericsConfig, MeshConfig,
DataConfig).
Files you may write: bench/** only.
Tests that must pass: smoke runs of stock Parcels, KELP and fork CPU at 1k / 1 day complete with exit 0 and write their JSON.
Attempt budget: 5 per failure signature (smoke-run failures). Dependencies: gate-P2 (09fdff29).
Out of scope: running the sweep (P2b-T8); GPU; case 2; accuracy comparison; src/, tests/, tools/.
Report: final message (section 8 template; not on disk) with branch, commits, the perf-runner commands, smoke results.
