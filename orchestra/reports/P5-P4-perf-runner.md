# P5-P4 perf-runner: final G5.6 re-run (BC13 (7), PW8, D-195) — measurement only

All 8 runs status ok, rc 0. Table and environment: orchestra/perf/P5-P4-final-ladder.md. Outputs
/home/danliba/bench-runs/case2/final/, JSON /home/danliba/bench-runs/case2/json-final/. Precheck: 8,491 MB available,
844 GB free disk.

| run | ns/particle-step (loop) | execute_s | wall_total_s | peak RSS tree kB | device peak − baseline B | rows | lock wait s |
|---|---|---|---|---|---|---|---|
| HEAD a 100k (eebdf70c) | 243.24 | 183.17 | 390.99 | 6,111,376 | 541,065,216 | 10,947,366 | 32 |
| HEAD a 1M | 182.51 | 218.74 | 946.68 | 6,369,936 | 599,785,472 | 109,467,366 | 592 |
| HEAD a 2M | 186.46 | 424.29 | 1,762.34 | 6,498,896 | 662,700,032 | 218,934,033 | 1,151 |
| HEAD b 1M probe | 228.07 | 19.13 | 522.07 | 5,756,584 | 597,688,320 | 7,000,000 | 249 |
| HEAD a 1k | 8,897.12 | 32.18 | 290.60 | 6,255,784 | 534,773,760 | 110,166 | 153 |
| PRE a 1k (4e8eb57e) | 10,227.09 | 95.46 | 306.98 | 6,122,544 | 509,607,936 | 110,166 | 86 |
| HEAD a 10k | 925.06 | 108.86 | 467.23 | 6,123,696 | 534,773,760 | 1,095,366 | 221 |
| PRE a 10k (4e8eb57e) | 853.87 | 27.67 | 581.62 | 6,226,688 | 509,607,936 | 1,095,366 | 351 |

PW8 cumulative factor (BC8 baseline / HEAD, statement only, not a gate): 100k 276.18/243.24 = 1.136; 1M 253.44/182.51 =
1.389; 2M 251.34/186.46 = 1.348. PRE/HEAD: 1k 1.150, 10k 0.923. Release files layout (a) 1k / 10k written (sha256 in the
perf file). Gaps: no n_deleted field in the JSON; environment taken from the JSON blocks; token usage not available.

Conductor notes: (1) the layout (b) comparison in the brief (315.24) is section 5's probe metric
ns_per_particle_step_released; the HEAD figure 228.07 is the loop metric, so the two are not like for like (the brief
was wrong to pair them; reported, not interpreted). (2) 1k / 10k: execute_s moves opposite to ns/step (HEAD 1k 32 s vs
PRE 95 s; HEAD 10k 109 s vs PRE 28 s): fixed costs dominate at small N; report only (D-195). (3) Rows ~109.5 per
particle vs the 94 estimate of BC12: a precheck estimate only. (4) The 2-3x target (PW8) is missed: 1.14-1.39x; the
"why" is PW1's limiting resource (post-BL: gpu_launch_wait, P5-P3a).

Cost: 51,872 tokens, 33 tool uses, 5,246 s (recorded by the conductor).
