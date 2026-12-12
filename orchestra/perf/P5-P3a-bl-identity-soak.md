# P5-P3a — D-196 coastal identity (lifetime off) + profiled 32-day soak with built-in lifetime (candidate C) — perf-runner

Kind: R (report; numbers as measured, no judgement).
Brief: orchestra/briefs/P5-P3a-perf-runner-bl-identity-soak.md (reads: P5-P2c Part B, P5-PW9 soak profile, MERGE_SPEC BL5/BL9, bench/README.md soak section).
Builds:
- B (parent, reference for identity): main f5d23bbf (PW10 merged), checkout /home/danliba/bench-runs/gates-f5d23bbf.
- C (candidate): /home/danliba/bench-runs/bl-cand (main + P5-B6 51a4ae22 + P5-B6b e628a3cb; lifetime_s stub applied uncommitted).
Commands were run each through the checkout's own `orchestra/bin/run` with the `ORCHESTRA_LOCK_TIMEOUT=43200` prefix. No command was wrapped in lock.py. Nothing was killed, no script or parameter was changed, nothing was committed. Attempt budget: 1 of 2 used (no retries needed).

## 0. Run status

| step | command (abbrev.) | status |
|---|---|---|
| release file sha256 | sha256sum oracle-scratch/p5o1b/release_layout_c_100000.npz | 452b7d30924fb45bc6647c6b7e9b24c6a98e1f0b94a2bfe9bd96e31f214079c2 (matches brief) |
| identity candidate run | case2.py run --build gpu --layout c --n 100000 --days 10 --tag candbl (bl-cand) | background, completed, exit 0 |
| identity compare | identity_case2.py (gates-f5d23bbf) | exit 0, verdict `identical` |
| soak precheck | soak.py run --days 32 --profile --precheck-only (bl-cand) | ok, no stop (memory ok) |
| soak real run | soak.py run --days 32 --profile --tag bl32 (bl-cand) | background, completed, exit 0, status ok |

## 1. Part 1: D-196 identity (lifetime off on C is the run as briefed: candidate run = bl-cand, layout c, 100,000 particles, 10 days)

Verdict: **identical** (exit 0). Output: /home/danliba/bench-runs/identity_ref/bl_identity.json (candidate dir candbl_c_100000_10d vs reference ref_c_100000_10d).

Per-field counts (n_differ, all 0):

| dump | fields compared (n_differ) | n_ref / n_cand | ids only in one side | identical |
|---|---|---|---|---|
| dump 1 | failure_reason 0, kelp_status 0, lat 0, lon 0, particle_id 0, z 0 | 100,000 / 100,000 | 0 / 0 | true |
| dump 10 | failure_reason 0, kelp_status 0, lat 0, lon 0, particle_id 0, z 0 | 100,000 / 100,000 | 0 / 0 | true |

Parquet outputs traj_day01 .. traj_day10 (10 files, 700,000 rows each on both sides): columns t, z, y, x, particle_id, kelp_status, failure_reason each n_differ 0; no columns only on one side; every file identical true. duplicate_ids false; no_output_files false.

## 2. Part 2: profiled 32-day soak on C with built-in lifetime

Command: `bench/soak.py run --days 32 --profile --out-dir /home/danliba/bench-runs/soak_bl32 --json-dir /home/danliba/bench-runs/soak_json --tag bl32` (in /home/danliba/bench-runs/bl-cand). JSON: /home/danliba/bench-runs/soak_json/soak_gpu_32d_bl32.json. Profile: /home/danliba/bench-runs/soak_bl32/profile.txt (also .html, .pyisession).

Precheck (`--precheck-only`): ok. Days 32, R 66,000, 2,112,000 releases, capacity estimate 2,475,000, steady live 1,980,000; particle-steps 2.495e9; GPU estimate 11.8 min (band 7.3-20.8 min); disk 1.04 GB of 910.1 GB free: ok; host memory need 5.36 GB, available 6.65 GB: ok.

Run status: status ok, exit_code 0, worker_exit_code 0. Driver bench_commit e8821c1b, bench_dirty true; fork_commit e8821c1b, fork_dirty true (expected per brief: lifetime_s stub uncommitted).

### 2a. Side by side with P5-P1p (4969aaf7, prof32)

| metric | P5-P1p (4969aaf7, profiled) | P5-P3a (C, e8821c1b, profiled) |
|---|---|---|
| wall_total_s | 6,046.3 | 6,666.0 |
| chain_wall_s | 2,180.7 | 519.5 |
| worker_wall_s | 2,164.5 | 518.3 |
| setup_s | 66.9 | 62.6 |
| k3_setup_s | 30.0 | 10.5 |
| execute_s | 2,024.3 | 423.5 |
| execute_loop_s | 1,939.3 | 412.1 |
| host_s_per_step (profile, execute, 2,304 steps) | 0.8785 | 0.1838 |
| peak_rss_tree_kb | 7,117,544 | 6,211,188 |
| user_kernel_round_trip time_s (cat a) | 1,794.9 | 73.5 |
| n_steps | 2,304 | 2,304 |
| particle_steps_live (worker) | not in P1p record | 2,547,006,000 |
| kernel_time total_s (CUDA-event step kernel) | 527.94 (run-wide, days 0-32) | 366.36 |
| kernel_time per_step_median_s | 0.2333 | 0.1608 |
| gpu_idle_fraction | not in P1p record | 0.1054 |

Note on wall_total_s: C's chain wall (519.5 s) is far below the P1p chain wall (2,180.7 s), while C's wall_total_s (6,666.0 s) is above P1p's (6,046.3 s). The extra wall in C sits outside the chain/worker wall fields (driver-level time as recorded by the JSON); not interpreted here.

### 2b. Flags, ledger, capacity, violations

| item | P5-P1p | P5-P3a (C) |
|---|---|---|
| sk3 flag (ledger drift) | false, drift 0 | false, ledger_drift_bytes 0, plan_total_bytes 633,454,556 |
| sk4 flag (RSS growth) | false | false (evaluable; baseline days 29-31; max_part 37.5 MB at day 32; slope flag false) |
| sk5 flag (violations) | false, violations none | false, violations [] |
| late_count flag | false, late 0 | false, late_count 0 |
| restart_difference (sk6) | null (not run, --days 32 < 33) | null (not run, --days 32 < 33) |
| capacity | 2,475,000 (ok) | 2,475,000 (ok) |
| prefetch late_count | not in P1p record | 0 (cold 2, missing 0, wait_total_s 1.658) |
| samples_complete | not in P1p record | true (32 days) |

sk4 RSS by day (bytes, days 0-32): start 4,736,368,640 (day 0), day 31 5,166,305,280, day 32 5,181,513,728.

### 2c. Category table (C, result.worker.profile, execute segments, main thread)

total_s 423.509 s; sample_count 26,393; session_duration_s 397.56; execute_wall_s 423.53; host_s_per_step 0.18381 (time_s / 2,304 steps).

| rank | cat | key | time_s (C) | share (C) | s per step (C) | P5-P1p time_s | P5-P1p share | P5-P1p s per step |
|---|---|---|---|---|---|---|---|---|
| 1 | h | gpu_launch_wait | 317.858 | 0.75053 | 0.13795 | 70.886 | 0.03502 | 0.03077 |
| 2 | a | user_kernel_round_trip | 73.499 | 0.17355 | 0.03190 | 1,794.885 | 0.88677 | 0.77903 |
| 3 | i | other | 15.715 | 0.03711 | 0.00682 | 135.398 | 0.06689 | 0.05877 |
| 4 | e | output_writes | 7.568 | 0.01787 | 0.00329 | 8.416 | 0.00416 | 0.00365 |
| 5 | b | id_slot_map | 3.600 | 0.00850 | 0.00156 | 3.794 | 0.00187 | 0.00165 |
| 6 | d | release_write | 2.458 | 0.00580 | 0.00107 | 2.519 | 0.00124 | 0.00109 |
| 7 | g | record_loads_prefetch | 1.701 | 0.00402 | 0.00074 | 7.016 | 0.00347 | 0.00305 |
| 8 | c | queue_membership | 1.110 | 0.00262 | 0.00048 | 1.158 | 0.00057 | 0.00050 |
| 9 | f | room_sweeps | 0.000 | 0.00000 | 0.00000 | 0.000 | 0.00000 | 0.00000 |

share_sum C = 1.0. Category totals: C 423.509 s; P5-P1p 2,024.07 s.

Key-level detail (C, by_match, s): 
- h: synchronize[subtree] 296.358; launch_step[subtree] 21.247; _resolve_launches[subtree] 0.253.
- a: _timed_transfer[subtree] 73.274; remove_indices[subtree] 0.155; _execute_kelp[self] 0.070. gpu_wait_inside_s 73.188.
- i: other_top led by ndarray.cumsum and others (see profile.txt); by_match empty.
- e: close[subtree] 5.142; _to_write_particles[subtree] 1.803; kelp_write[subtree] 0.492; write[self] 0.126; check_error[subtree] 0.005.
- b: lookup[subtree] 3.128; rebuild_map[subtree] 0.444; _row_slots[self] 0.027.
- d: _timed_transfer[subtree] 2.186; release_into_soa[subtree] 0.165; _release_write[self] 0.063; _one_step_gpu[self] 0.043. gpu_wait_inside_s 0.059.
- g: prepare_step[subtree] 1.701. gpu_wait_inside_s 0.086.
- c: kelp_output_codes[self] 0.815; is_queued[subtree] 0.289; mark_queued[subtree] 0.006.

Note on categories: the time moved between cat a and cat h relative to P1p (P1p's dominant key was _timed_transfer under user_kernel_round_trip with 1,542.1 s; C's _timed_transfer is 73.3 s, and C's dominant bucket is synchronize under gpu_launch_wait at 296.4 s). Reported as measured; not interpreted.

## 3. Per-day execute (C)

Per-day execute_s rises from 13.05 s (day 0) to about 22.5 s (days 27-31); the sum over 32 days is 423.53 s (2,304 steps). Full per-day samples are in the JSON (result.worker.samples).

## 4. Environment (same fields as P5-PW9 section 8)

- Machine lock: held exclusive by the driver (lock.py machine --exclusive) and the gpu lock for the worker command, taken by the driver; not wrapped by the perf-runner. ORCHESTRA_LOCK_TIMEOUT=43200 on every bench command.
- CPU: Intel(R) Core(TM) i5-9400F CPU @ 2.90GHz; nproc 6; governor not readable (WSL2).
- WSL2 memory limit (/mnt/c/Users/danli/.wslconfig): memory=10GB swap=8GB; MemTotal 10,186,856 kB.
- Kernel: 6.18.58.1-microsoft-standard-WSL2.
- GPU: NVIDIA GeForce RTX 2060, VRAM 6,442,450,944 B; driver 621.40; CUDA driver API version not reported (null). GPU before run: 30.6 C, P8, 527 MiB used; after run: 57.6 C, P8, 528 MiB used.
- Wheel versions (worker.versions): numba 0.68.1, numba-cuda 0.30.4, numpy 2.5.4, cuda-bindings 12.9.10, nvidia-cuda-nvcc/nvrtc 12.9.86, cuda-runtime 12.9.79, cccl 12.9.27, nvjitlink 12.9.86.
- Fork commit e8821c1b (fork_dirty true, lifetime_s stub uncommitted); bench_commit e8821c1b (bench_dirty true).
- Clock: perf_counter. Profiler: pyinstrument (1 ms).
- Env: PARCELS_KELP_DEVICE=cuda, PARCELS_KELP_OUTPUT_MODE=async (per soak run configuration).

## 5. Files

- Identity: /home/danliba/bench-runs/identity_ref/bl_identity.json; candidate run dir /home/danliba/bench-runs/identity_ref/candbl_c_100000_10d; reference /home/danliba/bench-runs/identity_ref/ref_c_100000_10d; identity JSON from case2 under /home/danliba/bench-runs/identity_ref/json.
- Soak JSON: /home/danliba/bench-runs/soak_json/soak_gpu_32d_bl32.json.
- Soak run dir: /home/danliba/bench-runs/soak_bl32 (profile.txt, profile.html, profile.pyisession, soak_result.json, worker.json, worker.log, run.log).
- Previous soak for comparison: orchestra/perf/P5-PW9-soak-host-profile.md.

## Conductor addendum (2026-12-12): wall time split into lock wait and run time
wall_total_s is measured by the driver (bench/soak.py run) around the whole locked chain command, so it includes the
wait for the exclusive machine lock. The lock wait is printed by orchestra's lock.py in each run's run.log.

| run | wall_total_s | machine-lock wait (run.log) | chain_wall_s (run) | remainder (gpu lock, process start) |
|---|---|---|---|---|
| P5-P1p prof32 (4969aaf7) | 6,046.3 | 3,517 | 2,180.7 | 348.6 |
| P5-P3a bl32 (bl-cand e8821c1b) | 6,666.0 | 6,138 | 519.5 | 8.5 |

Run time (chain_wall_s) 2,180.7 -> 519.5 s (4.2x); execute 2,024.3 -> 423.5 s (4.8x). The higher wall_total_s of bl32
is lock wait only (queued behind the BL runloop suite). Sources: /home/danliba/bench-runs/soak_prof32/run.log,
/home/danliba/bench-runs/soak_bl32/run.log, soak_json/soak_gpu_32d_{prof32,bl32}.json.

## Conductor addendum: BC13 pair, built-in lifetime (P5-P3b N=100k/1M, P5-P3c N=2M) — informational

B = gates-f5d23bbf (main before the lifetime), C = bl-cand. Metric ns_per_particle_step_loop, 5 runs each, interleaved B/C.
Not a BL gate (OPEN-113 (a), F6: the BC13 probe has no lifetime kernel). JSON dir /home/danliba/bench-runs/case2/json-bl.

| N | B runs | C runs | median B | median C | change | ν (B) |
|---|---|---|---|---|---|---|
| 100k | 294.29, 330.53, 423.81, 317.20, 320.63 | 473.20, 283.40, 313.12, 312.69, 319.87 | 320.63 | 313.12 | −2.34 % | 40.39 % |
| 1M | 203.39, 209.76, 201.82, 220.03, 220.24 | 204.13, 202.92, 203.69, 226.83, 209.24 | 209.76 | 204.13 | −2.69 % | 8.78 % |
| 2M | 207.49, 203.76, 202.89, 202.07, 205.10 | 206.02, 204.49, 201.78, 206.58, 202.76 | 203.76 | 204.49 | +0.36 % | 2.66 % |

No regression beyond noise at any N: the probe does not exercise the lifetime path, as expected.
