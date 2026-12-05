# P5-P2a perf-runner report: PW5 BC13 pair and D-196 identity

Brief: orchestra/briefs/P5-P2a-perf-runner-pw5-pair.md. Full section: orchestra/perf/P5-P2a-pw5-pair.md (G5.6 md not edited, no Edit tool; the JSON key `pw5_pair` was added to orchestra/perf/P5-G5.6-bench-case2.json). Attempts: 1 of 2, no failed commands. Nothing committed.

## Pair table (layout a, probe, 1 day, ns_per_particle_step_released, 5 interleaved repeats each)

| N | B r1..r5 | C r1..r5 | B median | C median | nu_B | B band | C/B |
|---|---|---|---|---|---|---|---|
| 100k | 703.142, 737.023, 690.954, 895.846, 719.461 | 824.634, 648.957, 3932.729, 784.628, 744.768 | 719.461 | 784.628 | 0.2848 | 514.57-924.35 | 1.0906 |
| 1M | 328.030, 322.103, 330.536, 322.265, 328.134 | 259.968, 257.539, 268.108, 257.245, 256.183 | 328.030 | 257.539 | 0.0257 | 319.60-336.46 | 0.7851 |
| 2M | 290.055, 307.504, 303.766, 311.115, 303.983 | 234.872, 235.505, 234.829, 243.591, 239.934 | 303.983 | 235.505 | 0.0693 | 282.92-325.04 | 0.7747 |

SB1 host outside kernels per step (median B / C, s): 100k 0.020529 / 0.030898; 1M 0.083390 / 0.070751; 2M 0.144339 / 0.130501.
Mean kernel time per step (median B / C, s): 100k 0.023277 / 0.017737; 1M 0.209153 / 0.150114; 2M 0.414708 / 0.294819.

BC13 (6) inputs: at 1M, C 257.539 vs B·(1 − nu) 319.60; at 100k, C 784.628 vs B·(1 + nu) 924.35; at 2M, C 235.505 vs B·(1 + nu) 325.05. Acceptance not judged here. PW3 gates on C not run.

## Environment (BR4 block, first probe JSON of each, B_r1 and C_r1)

Equal on every field: CPU Intel i5-9400F @ 2.90GHz (nproc 6), governor not readable (WSL2), .wslconfig memory=10GB swap=8GB, MemTotal 10186856 kB, SwapTotal 8388608 kB, kernel 6.18.58.1-microsoft-standard-WSL2, RTX 2060 (VRAM 6442450944 B), driver 621.40, CUDA wheels 12.9.x, numba 0.68.1, numba-cuda 0.30.4, numpy 2.5.4, xarray 2026.9.0, pyarrow 26.0.1, netCDF4 1.7.5, machine lock held exclusive.
Differ only in fork_commit (8afbc759 vs 33d7b800) and parcels_file path (gates-8afbc759 vs cand-33d7b800). Flag for the conductor: the brief's literal rule says any difference voids the pair; the BC8 re-check precedent treated commit and parcels_file differences as not void. Not judged here.

Notes: B 100k r1 wall_total_s 1074.2 (lock wait). C 100k r3 sb1 0.3205 s/step, ns 3932.7 (outlier kept in the median and in nu_C; nu_B is B-only). GPU SM clock before each repeat was 300 MHz in 29 of 30 runs (315 MHz for B 100k r3); temperature before each repeat 22.5-48.6 C.

## D-196 identity (layout c, 100,000 starts, 10 days)

Release file sha256 452b7d30924fb45bc6647c6b7e9b24c6a98e1f0b94a2bfe9bd96e31f214079c2 (matches). Candidate run exit 0. identity_case2.py exit 0.

Verdict: identical.
- kelp_state days 1 and 10: 100,000 ids each side, no ids only on one side, no duplicates; n_differ 0 for particle_id, lon, lat, z, kelp_status, failure_reason.
- Output rows traj_day01 to traj_day10: 700,000 rows each side; n_differ 0 for t, z, y, x, particle_id, kelp_status, failure_reason; no column differences.
- Output: /home/danliba/bench-runs/identity_ref/pw5_identity.json.

## Paths
- Probe JSONs: /home/danliba/bench-runs/case2/json-pw5/ (30 files, all exit 0)
- Probe outputs: /home/danliba/bench-runs/case2/pw5/
- Identity: /home/danliba/bench-runs/identity_ref/cand33d7b800_c_100000_10d, /home/danliba/bench-runs/identity_ref/ref_c_100000_10d, /home/danliba/bench-runs/identity_ref/pw5_identity.json

## Conductor (2026-12-05)
Cost: 87,836 tokens, 63 tool uses, 3,765 s (from the agent's returned usage).
BC13 (6) applied: 1M 257.539 <= 319.60 (gain 21.5 %, > ν 2.6 %); 100k 784.628 <= 924.35; 2M 235.505 <= 325.05 ->
ACCEPTED subject to PW3's gates at the merge commit. BR4: only fork_commit / parcels_file differ (as in the BC8
re-check, not void). D-196 identity: identical (days 1 / 10 dumps, rows days 1-10). Note: the figure is
ns_per_particle_step_released (as the re-check), the C 100k r3 outlier (3,933 ns) is in C's median only.
