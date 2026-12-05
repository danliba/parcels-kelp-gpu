# P5-P1p soak --profile, 32 days (PW9 host-time profile) — perf-runner

Kind: R (report; numbers as measured, no fixes proposed).
Commit: 4969aaf7 (bench_commit 4969aaf7ec7dcbe6a0d8132053fdfa1f682616f2, bench_dirty false; fork_commit same, fork_dirty false). Brief's src = 4e8eb57e.
Checkout: /home/danliba/bench-runs/prof-4969aaf7 (driver run through its own `orchestra/bin/run`, not wrapped in lock.py; the driver took the machine (exclusive) and gpu locks itself).
Command: `bench/soak.py run --days 32 --profile --out-dir /home/danliba/bench-runs/soak_prof32 --json-dir /home/danliba/bench-runs/soak_json --tag prof32` (scaled: true, 32 days, R 66,000, lifetime 2,505,600 s).

## 0. Precheck and run status

- Precheck (`--precheck-only`, exit ok, no stop): days 32, 2,112,000 releases, capacity 2,475,000, steady live 1,980,000; particle-steps 2.495e9; GPU estimate 11.8 min (case 2 rates), band 7.3-20.8 min; disk output 1.04 GB, free 914.3 GB: ok; host memory need 5.36 GB, available 6.13 GB: ok.
- Real run: background, completed, exit code 0, status ok, nothing killed. wall_total_s 6,046.3; chain_wall_s 2,180.7; worker_wall_s 2,164.5; setup_s 66.9; k3_setup_s 30.0; execute_s 2,024.3; execute_loop_s 1,939.3; peak_rss_tree_kb 7,117,544.
- Flags: sk3 false, sk4 false, sk5 false, late_count false; restart_difference null (SK6 not run, --days 32 < 33). ledger drift 0; capacity 2,475,000 (ok); violations none; late 0.

## 1. Category table (result.worker.profile, execute segments only, main thread, pyinstrument 1 ms)

Sampled host time total_s = 2,024.07 s (execute_wall_s 2,024.26; 340,135 samples; session 1,844.8 s); host_s_per_step = 0.8785 (2,304 steps). s/step below = time_s / 2,304. Ranked by time_s.

| rank | cat | key | time_s | share | s per step | gpu_wait_inside_s | by_match (s) |
|---|---|---|---|---|---|---|---|
| 1 | a | user_kernel_round_trip | 1,794.885 | 0.88677 | 0.77903 | 566.661 | _timed_transfer[subtree] 1,542.109; _execute_kelp[self] 186.456; advance_parcels_t[self] 34.164; Lifetime[subtree] 26.807; _mask[subtree] 5.105; remove_indices[subtree] 0.232; __getitem__[subtree] 0.012 |
| 2 | i | other | 135.398 | 0.06689 | 0.05877 | 0.0 | (none; see section 4) |
| 3 | h | gpu_launch_wait | 70.886 | 0.03502 | 0.03077 | 0.0 | launch_step[subtree] 69.900; _resolve_launches[subtree] 0.981; synchronize[subtree] 0.005 |
| 4 | e | output_writes | 8.416 | 0.00416 | 0.00365 | 0.0 | close[subtree] 5.784; _to_write_particles[subtree] 1.846; kelp_write[subtree] 0.661; write[self] 0.125 |
| 5 | g | record_loads_prefetch | 7.016 | 0.00347 | 0.00305 | 0.088 | prepare_step[subtree] 7.016 |
| 6 | b | id_slot_map | 3.794 | 0.00187 | 0.00165 | 0.0 | lookup[subtree] 3.246; rebuild_map[subtree] 0.444; _row_slots[self] 0.103 |
| 7 | d | release_write | 2.519 | 0.00124 | 0.00109 | 0.038 | _timed_transfer[subtree, under _one_step_gpu] 2.203; release_into_soa[subtree] 0.190; _release_write[self] 0.067; _one_step_gpu[self] 0.058 |
| 8 | c | queue_membership | 1.158 | 0.00057 | 0.00050 | 0.0 | kelp_output_codes[self] 0.846; is_queued[subtree] 0.307; mark_queued[subtree] 0.004 |
| 9 | f | room_sweeps | 0.000 | 0.00000 | 0.00000 | 0.0 | (no match) |

share_sum 1.0. Category total 2,024.07 s.

## 2. The three P3-audit sites (measured)

- (b) id -> slot map: **3.794 s** (share 0.19 %; 0.00165 s/step). lookup 3.246 s, rebuild_map 0.444 s, _row_slots self 0.103 s. gpu_wait_inside 0.
- (c) queue membership: **1.158 s** (share 0.06 %; 0.00050 s/step). kelp_output_codes self 0.846 s, is_queued 0.307 s, mark_queued 0.004 s. gpu_wait_inside 0.
- (d) release write including the queue pop: **2.519 s** (share 0.12 %; 0.00109 s/step). The category rule has no separate queue-pop frame: the pop is inside _release_write / release_into_soa / _one_step_gpu bookkeeping. Measured parts: _timed_transfer under _one_step_gpu 2.203 s (this includes the sweep and activation H2D, per the README known limits), release_into_soa 0.190 s, _release_write self 0.067 s, _one_step_gpu self 0.058 s. gpu_wait_inside 0.038 s. The queue pop is not sampled as its own frame (it is included in the figures above).

## 3. Output writes (e) and daily releases (d)

- Output writes (e): **8.416 s** main thread (share 0.42 %; 0.00365 s/step): close 5.784, _to_write_particles 1.846, kelp_write 0.661, write self 0.125. The async writer thread is not sampled; its measured total in output_stats is write_s_sum 12.497 s (max single write 0.338 s), overlap_s 6.766, backpressure 0 (count and s).
- Daily releases (d): **2.519 s** (see section 2; 0.12 % share). Sum of the release write categories includes the sweep H2D.
- Room sweeps (f): not sampled (0.000 s).

## 4. other_top (15 frames with most self time among unclaimed frames; category i total 135.398 s)

| # | frame | file : line | self_s | share |
|---|---|---|---|---|
| 1 | <genexpr> | parcels/_core/particleset.py:530 | 79.022 | 0.03904 |
| 2 | _warn_outputdt_release_desync | parcels/_core/particleset.py:528 | 8.845 | 0.00437 |
| 3 | asarray | <built-in> | 4.789 | 0.00237 |
| 4 | ndarray.nonzero | <built-in> | 3.888 | 0.00192 |
| 5 | __call__ | llvmlite/binding/ffi.py:210 | 3.765 | 0.00186 |
| 6 | ndarray.copy | <built-in> | 3.190 | 0.00158 |
| 7 | ndarray.cumsum | <built-in> | 2.754 | 0.00136 |
| 8 | _unique_hash | <built-in> | 2.014 | 0.00099 |
| 9 | dlopen | <built-in> | 1.882 | 0.00093 |
| 10 | safe_cuda_api_call | numba_cuda/.../driver.py:322 | 1.565 | 0.00077 |
| 11 | poll.poll | <built-in> | 1.412 | 0.00070 |
| 12 | ufunc.reduce | <built-in> | 1.341 | 0.00066 |
| 13 | open | <built-in> | 1.305 | 0.00064 |
| 14 | BufferedReader.read | <built-in> | 1.078 | 0.00053 |
| 15 | rd | parcels/kelp/_conversion.py:159 | 0.840 | 0.00042 |

Top 15 sum 116.5 s of the 135.4 s in category i. Frames under category a (profile.txt call tree, measured): _GpuSet.d2h 1,544.5 s = _timed_transfer 1,542.0 s, of which soa_to_host (lambda) 941.6 s (its _check_transfer -> numpy unique 892.6 s, of which _unique_hash 854.4 s), Stream.synchronize 562.9 s, _GpuSet._overloads 31.9 s. Also in the tree: _execute_kelp self 186.5 s, _one_step_gpu 80.6 s (launch_step 69.9 s), advance_parcels_t self 36.2 s, _warn_outputdt_release_desync 87.9 s (genexpr 79.0 s), kelp_prepare 30.1 s (outside execute).

## 5. Profiler overhead (execute per step, same days 0-32)

- Profiled (this run): execute_s sum over day segments 0-32 = 2,024.256 s over 2,304 steps = **0.87858 s/step**.
- Unprofiled G5.8 soak (/home/danliba/bench-runs/soak_json/soak_gpu_100d_g58.json, per-day samples 0-32): execute_s sum = 2,031.377 s over the same 2,304 steps = **0.88169 s/step**.
- Difference: profiled **-7.12 s** (-0.35 %). Day 0: profiled 90.23 s vs unprofiled 74.07 s (+16.15 s); days 1-32 together: profiled 23.27 s lower. No overhead is resolvable from this comparison (the two runs are separate processes on the same machine; run-to-run variation is not measured here).

## 6. Steady state (days 28-32) host time per step vs kernel time per step

Segments of 72 steps each: days 28-32 = 360 steps.
- Host time per step (execute per step, days 28-32): sum of execute_s 505.724 s / 360 = **1.4048 s/step** (profiled run; includes the profiler).
- Kernel time per step (CUDA-event step kernel, sum of kernel_total_s 143.978 s / 360): **0.3999 s/step**. Per-step median of kernel_step_median_s over days 28-32: mean 0.3963 s.
- Derived difference (execute minus kernel total, not a sampled category): 1.0049 s/step outside the step kernel.
- Run-wide (days 0-32, for reference): kernel_time per_step_median 0.2333 s, total kernel 527.94 s; sb1_host_outside_kernels_s_per_step 0.6126 (from the worker, execute loop basis); profile host_s_per_step 0.8785.
- Steady-state category split is not available: the profile is one session over the whole run; category times above are for all 32 days.

## 7. Files

- Profile text: /home/danliba/bench-runs/soak_prof32/profile.txt
- Profile HTML: /home/danliba/bench-runs/soak_prof32/profile.html
- Profile session: /home/danliba/bench-runs/soak_prof32/profile.pyisession (874 MB)
- Driver JSON: /home/danliba/bench-runs/soak_json/soak_gpu_32d_prof32.json (contains result.worker.profile and result.worker.samples)
- Also in the run dir: /home/danliba/bench-runs/soak_prof32/soak_result.json, worker.json, worker.log, run.log, kelp_soak.toml

## 8. Environment (benchmark table fields)

- Machine lock: held exclusive by the driver (lock.py machine --exclusive), then the gpu lock for the worker command; not wrapped by the perf-runner.
- CPU: Intel(R) Core(TM) i5-9400F CPU @ 2.90GHz; nproc 6; governor not readable (WSL2).
- WSL2 memory limit (/mnt/c/Users/danli/.wslconfig): `memory=10GB swap=8GB`; MemTotal 10,186,856 kB; SwapTotal 8,388,608 kB.
- Kernel: 6.18.58.1-microsoft-standard-WSL2.
- GPU: NVIDIA GeForce RTX 2060, VRAM 6,442,450,944 B; driver 621.40; CUDA driver API version not reported (null).
- Wheel versions (worker.versions): numba 0.68.1, numba-cuda 0.30.4, numpy 2.5.4, xarray 2026.9.0, pyarrow 26.0.1, netCDF4 1.7.5; cuda-bindings 12.9.10, nvidia-cuda-nvcc/nvrtc 12.9.86, cuda-runtime 12.9.79, cccl 12.9.27, nvjitlink 12.9.86; profiler pyinstrument 5.1.3.
- Fork commit 4969aaf7ec7dcbe6a0d8132053fdfa1f682616f2; fork_dirty false; bench_commit 4969aaf7 (bench_dirty false); clock perf_counter.
- Env: PARCELS_KELP_DEVICE=cuda, PARCELS_KELP_OUTPUT_MODE=async, PARCELS_KELP_CONFIG=/home/danliba/bench-runs/soak_prof32/kelp_soak.toml.
- Model IDs of the build agents: model_id null in the JSON for all P4 build tasks listed; model_class recorded only (sonnet / OPUS).
- Peak RSS: process tree 7,117,544 kB; worker self 6,691,400 kB.

## Notes

- Nothing was killed; no script or parameter was changed; no commit was made.
- Figures in sections 5-6 that combine two runs or derive a difference are marked as derived.
