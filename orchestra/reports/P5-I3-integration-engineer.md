# P5-I3 case 2 driver: KELP contender; worker from the invoking checkout — integration-engineer (sonnet, high) — DONE
Brief: briefs/P5-I3-integration-case2-kelp-driver.md · Branch worktree-agent-a6c28c36116ed11a6 @ daca32d7 (bench/case2.py
+116/-12, bench/test_case2_driver.py new) · Merged (see STATUS)
Cost: 41,563 tokens, 24 tool uses, 133 s (from the agent's returned usage)

## Changes
- `case2.py run --build kelp`: worker_kelp in the oracle env via orchestra/bin/run-oracle, machine lock exclusive only
  (no gpu lock), same timeout wall limit; release npz -> KELP inicloud text; config as worker.py run_kelp (rk4,
  nemo_cgrid, Fdrift3D, instant averaging, on_exhausted stop, dt 1200, output_freq 12 = 14,400 s, start idx 0); M31
  stem; n_steps = days*72; one run_tracking call; PARCELS_KELP_* and NUMBA_NUM_THREADS cleared (all cores).
- worker_command(): lock.py, launcher and bench/case2.py all under the invoking checkout (no main hard-code);
  bench_commit / fork_commit from git rev-parse in that checkout.
## Tests
bench/ 18/18 (3 new: kelp parses; kelp uses run-oracle, no gpu lock; gpu/cpu/kelp commands under a fake checkout).
Conductor rerun in the worktree: 18/18.
## Smoke (kelp, layout a, 10k, 1 day; /home/danliba/oracle-scratch/p5i3/json/case2_kelp_a_10000.json)
status ok, bench_commit daca32d7 clean; wall 38.6 s, execute 34.2 s (whole run_tracking incl. load + JIT); 72 steps;
particle_steps_released 720,000 (= N x n_steps); peak RSS tree 1.56 GB; output 2.93 MB on disk (3.54 MB uncompr.);
10k x 6 times; all alive.
## Definitions / not matched vs BC1 (also in JSON worker.not_matched_vs_bc1)
particle_steps_released = N x n_steps (all particles every step); rows = KELP's rectangular trajectory x time.
Not matched: all N start at t = 0 (KELP inicloud has no release time; BC5 spreads releases over the month); KELP's own
W treatment (not continuity + residual; not confirmed from source); one run / one NetCDF, no daily segments; KELP NetCDF
dtypes, not 30 B parquet rows; no state dumps, no BC9.
Env note: the JSON's env.NUMBA_CACHE_DIR is the driver's; run-oracle overrides it for the worker.
