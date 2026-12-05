# P5-P2a PW5 pair (BC13) and D-196 identity

Brief: orchestra/briefs/P5-P2a-perf-runner-pw5-pair.md (P5-P2a). Written to this file because the perf-runner has no Edit
tool (the brief's fallback); the same section is keyed `pw5_pair` in orchestra/perf/P5-G5.6-bench-case2.json.
Builds: B = 8afbc759 (fork_commit 8afbc75927e2ddd204949859b33b49a014be1fa3, checkout /home/danliba/bench-runs/gates-8afbc759,
src = 4e8eb57e); C = 33d7b800 (fork_commit 33d7b800a1710615e57a16bff06704f5d342f5a8, checkout
/home/danliba/bench-runs/cand-33d7b800). Metric: ns_per_particle_step_released (probe, layout a, 1 day, 72 steps,
warm-up discarded), field worker.per_day[0] of each JSON, the field the BC8 re-check used. Probe JSONs:
/home/danliba/bench-runs/case2/json-pw5/. Outputs: /home/danliba/bench-runs/case2/pw5/<B|C>_a_<N>_r<k>/.

## Part A: BC13 pair

### (1) Environment block (BR4), first probe JSON of each (B_r1, C_r1, N = 100k)

| item | B (8afbc759) | C (33d7b800) | equal |
|---|---|---|---|
| machine lock | held exclusive via orchestra/bin/lock.py machine --exclusive, then the gpu lock | same | yes |
| CPU | Intel(R) Core(TM) i5-9400F CPU @ 2.90GHz, nproc 6 | same | yes |
| governor | not readable (WSL2) | same | yes |
| memory limit (.wslconfig) | /mnt/c/Users/danli/.wslconfig: memory=10GB, swap=8GB | same | yes |
| MemTotal / SwapTotal | 10186856 kB / 8388608 kB | same | yes |
| kernel | 6.18.58.1-microsoft-standard-WSL2 | same | yes |
| GPU | NVIDIA GeForce RTX 2060 | same | yes |
| VRAM total | 6442450944 B | same | yes |
| NVIDIA driver | 621.40 | same | yes |
| CUDA wheels (cuda-bindings 12.9.10, nvcc/nvrtc/runtime/nvjitlink/cccl 12.9.x) | as listed in JSON environment.gpu.wheel_versions | same | yes |
| numba / numba-cuda / numpy / xarray / pyarrow / netCDF4 | 0.68.1 / 0.30.4 / 2.5.4 / 2026.9.0 / 26.0.1 / 1.7.5 | same | yes |
| fork commit | 8afbc759 | 33d7b800 | no (the two builds) |
| parcels_file | /home/danliba/bench-runs/gates-8afbc759/src/parcels/__init__.py | /home/danliba/bench-runs/cand-33d7b800/src/parcels/__init__.py | no (checkout path) |

Only the fork commit and the parcels_file path differ. The BC8 re-check treated "identical except the commits and
parcels_file" as not void, and this pair follows that rule. The brief's literal rule ("any difference -> void") is
flagged for the conductor; the perf-runner did not judge it.

### (2) Probe runs (all 30 exit 0; status ok)

GPU clocks and temperature from the JSON: before = `gpu_before`, after = `gpu_after`. ns = ns_per_particle_step_released;
sb1 = worker.sb1_host_outside_kernels_s_per_step (s per step); kmean = worker.kernel_time.total_s / n_steps (72), s per step.

| N | build | r1 | r2 | r3 | r4 | r5 |
|---|---|---|---|---|---|---|
| 100k | B ns | 703.142 | 737.023 | 690.954 | 895.846 | 719.461 |
| 100k | C ns | 824.634 | 648.957 | 3932.729 | 784.628 | 744.768 |
| 1M | B ns | 328.030 | 322.103 | 330.536 | 322.265 | 328.134 |
| 1M | C ns | 259.968 | 257.539 | 268.108 | 257.245 | 256.183 |
| 2M | B ns | 290.055 | 307.504 | 303.766 | 311.115 | 303.983 |
| 2M | C ns | 234.872 | 235.505 | 234.829 | 243.591 | 239.934 |

GPU clocks SM (MHz) and temperature (C), before each repeat (B / C in the same order as above):
- 100k: B clk 300, 300, 315, 300, 300 (T 22.5, 25.1, 26.9, 23.8, 24.8); C clk 300, 300, 300, 300, 300 (T 25.4, 25.8, 26.7, 24.0, 24.9)
- 1M: B clk 300 x5 (T 25.5, 33.0, 36.8, 36.1, 36.7); C clk 300 x5 (T 32.1, 36.0, 36.9, 36.5, 38.0)
- 2M: B clk 300 x5 (T 37.0, 42.6, 45.4, 45.5, 47.1); C clk 300 x5 (T 43.1, 45.4, 47.6, 48.6, 46.9)

Per-repeat clock and temperature after each run and wall times are in the JSON files. Notable values: the first
B probe (100k, r1) has wall_total_s 1074.2 (the run waited for the locks; worker_wall_s 79.9). C 100k r3 has an
sb1 of 0.3205 s per step and ns 3932.7 (the only such value in the 30 runs).

### (3)-(5) Per N: medians, noise band, SB1 and kernel time

| N | B median ns | C median ns | C/B | nu_B = max(0.02, (max-min)/median_B) | B band (median_B·(1 ∓ nu_B)) |
|---|---|---|---|---|---|
| 100k | 719.461 | 784.628 | 1.0906 | 0.2848 | 514.57 - 924.35 |
| 1M | 328.030 | 257.539 | 0.7851 | 0.0257 | 319.60 - 336.46 |
| 2M | 303.983 | 235.505 | 0.7747 | 0.0693 | 282.92 - 325.04 |

B min/max: 100k 690.954 / 895.846; 1M 322.103 / 330.536; 2M 290.055 / 311.115.
C min/max: 100k 648.957 / 3932.729; 1M 256.183 / 268.108; 2M 234.829 / 243.591.

SB1 host outside kernels per step (s, median of 5) and mean kernel time per step (s, median of 5):

| N | B SB1 | C SB1 | B kernel mean | C kernel mean |
|---|---|---|---|---|
| 100k | 0.020529 | 0.030898 | 0.023277 | 0.017737 |
| 1M | 0.083390 | 0.070751 | 0.209153 | 0.150114 |
| 2M | 0.144339 | 0.130501 | 0.414708 | 0.294819 |

### (6) BC13 (6) inputs (numbers only; acceptance is the conductor's, with PW3's gates)

- At 1M: median_C 257.539 vs median_B·(1 − ν_B) = 328.030 · (1 − 0.0257) = 319.60 (the gain test).
- At 100k: median_C 784.628 vs median_B·(1 + ν_B) = 719.461 · (1 + 0.2848) = 924.35 (no-slowdown test).
- At 2M: median_C 235.505 vs median_B·(1 + ν_B) = 303.983 · (1 + 0.0693) = 325.05 (no-slowdown test).
- PW3 gates on C: not run by the perf-runner (the brief lists only the identity check in Part B).

## Part B: D-196 coastal identity check (layout c, 100,000 starts, 10 days)

- Release file sha256 check: 452b7d30924fb45bc6647c6b7e9b24c6a98e1f0b94a2bfe9bd96e31f214079c2 (matches).
- C run (33d7b800): /home/danliba/bench-runs/identity_ref/cand33d7b800_c_100000_10d, exit 0.
- Identity tool: /home/danliba/bench-runs/gates-8afbc759/bench/identity_case2.py, reference
  /home/danliba/bench-runs/identity_ref/ref_c_100000_10d, output /home/danliba/bench-runs/identity_ref/pw5_identity.json.
- Verdict: identical (exit 0).
- Per field: kelp_state dumps days 1 and 10, each with 100,000 ids on both sides, no ids only on one side, no duplicate
  ids. n_differ = 0 for particle_id, lon, lat, z, kelp_status, failure_reason on both days.
- Output rows: traj_day01 to traj_day10.parquet, 700,000 rows each side; n_differ = 0 for t, z, y, x, particle_id,
  kelp_status, failure_reason; no columns only on one side.

## JSON key

orchestra/perf/P5-G5.6-bench-case2.json gains key `pw5_pair` (same figures as this file).
