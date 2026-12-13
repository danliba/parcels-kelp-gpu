# P5X-P2 report — perf-runner — fork CPU case 2 at eebdf70c, layout (a), 1M and 2M

Brief: orchestra/briefs/P5X-P2-perf-runner-cpu-eebdf70c.md (with the D-237 addendum: 1M and 2M only).
Status: done; both ok, exit 0, attempt 1 of 2 each. 1M ~14:40-15:40 CET, 2M 15:41-17:34 CET (outside 01:30-03:00).
Cost: 27,260+ tokens (final usage line below), 27+ tool uses, ~3,770 s+.
JSONs (new, tag head): /home/danliba/bench-runs/case2/json/case2_cpu_a_{1000000,2000000}_head.json; out-dirs
/home/danliba/bench-runs/case2/cpu_a_{1000000,2000000}_head. Driver and src: /home/danliba/bench-runs/gates-eebdf70c.
Pre-read (dd, the P5X-P3 definition plus the release file) before each run. free -m before 1M: available 9,257 MB
(buff/cache 5,606); before 2M: available 9,268 (buff/cache 6,473). After-run free -m not recorded. df: 806 / 804 GB avail.

| field | 1M head (eebdf70c) | 1M pre (0d52c893, bench_dirty true) | 2M head | 2M pre (425a16e1) |
|---|---|---|---|---|
| execute_s | 3,822.20 | 3,587.34 | 7,306.63 | 6,869.79 |
| wall_total_s | 4,003.25 | 3,682.89 | 7,468.08 | 7,021.97 |
| particle_steps_released | 1,116,007,200 | 1,116,007,200 | 2,232,007,200 | 2,232,007,200 |
| ns per released particle-step | 3,424.9 | 3,214.4 | 3,273.1 | 3,077.7 |
| peak RSS tree (kB) | 5,622,600 | 5,872,232 | 5,928,304 | 5,957,920 |
| output bytes / rows | 1,604,927,806 / 109,467,366 | same | 2,877,065,902 / 218,934,033 | same |
| import_s / fieldset_s / k3_setup_s | 0.61 / 18.73 / 14.42 | 3.35 / 32.03 / 2.87 | 8.45 / 15.02 / 7.33 | 7.74 / 24.72 / 4.35 |

Head vs pre ns per step: 1M 1.066, 2M 1.064 (eebdf70c about 6-7 % slower per step on CPU; single runs).
Release sha256: 1M 70aecef3...b07e4, 2M 64f05cfd...a14ce. Environment from the run JSONs (i5-9400F, 6 cores, WSL2 10 GB +
8 GB swap, kernel 6.18.58.1, numba 0.68.1, numba-cuda 0.30.4, numpy 2.5.4; jit_cache default, cold_read false).
