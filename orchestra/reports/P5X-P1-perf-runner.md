# P5X-P1 report — perf-runner — fork GPU case 2 at 10k and 100k: repeats with the per-part split

Brief: orchestra/briefs/P5X-P1-perf-runner-gpu100k-repeats.md (D-232 (a), D-235 (2), D-236).
Status: done. All runs ok, exit 0, 14:00-14:21 CET 2026-12-13 (just after the human's travel backup had read ~24 GB).
B = src 4e8eb57e, H = src eebdf70c (fork_dirty false); driver main 49a27dd1 (bench_dirty false); parcels_file in each
run's own src. Outputs /home/danliba/bench-runs/case2/rep/, JSON /home/danliba/bench-runs/case2/json-rep/; extraction
output kept as json-rep/p5x_p1_extract_out.txt.
Cost: 140,873 tokens, 79 tool uses, 1,460 s. Attempt 1 of 2 per run.

Deviation: month runs took 25-30 s wall (10k) and 45-61 s (100k), not the 6-10 min the brief expected. Lock wait is not
in the JSON (driver_minus_worker_s 0.86-0.91 s includes it).

## Smoke (1 day, 1k, --split; first run in each checkout, cold JIT cache)
B execute 51.28 s: compile 42.93, other 6.92, field_load 0.66, output 0.61, step_loop 0.13, pw5 null (absent in 4e8eb57e).
H execute 47.47 s: compile 38.11, other 5.29, pw5 3.35, field_load 0.51, step_loop 0.14, output 0.06. Sums exact.

## Per (N, commit): median (min, max) over 5 month runs, seconds
| | execute | ns/step loop | field_load | step_loop | call_entry_exit | compile | pw5 | output | row_slots | other (K3 ~3.8) |
|---|---|---|---|---|---|---|---|---|---|---|
| 10k B | 11.833 (11.598, 12.174) | 670 | 2.011 | 4.802 | 0.330 | 0.505 | null | 0.244 | 0.077 | 3.827 |
| 10k H | 11.509 (11.376, 14.058) | 638 | 1.729 | 4.999 | 0.037 | 0.249 | 0.314 | 0.270 | 0.083 | 3.823 |
| 100k B | 37.490 (37.290, 39.801) | 295 | 23.656 | 4.605 | 2.919 | 0.730 | null | 1.425 | 0.367 | 3.918 |
| 100k H | 27.574 (27.289, 28.791) | 207 | 16.364 | 4.931 | 0.097 | 0.310 | 0.365 | 1.364 | 0.396 | 3.859 |
Per run (also import_s, fieldset_s, k3_setup_s, ns released, rss, device peak): in the agent's report, kept in the
extraction output. k3_setup_s 3.76-6.15 s in all 20 runs; import_s 1.26-7.02 s; peak RSS 5.92-6.29 GB; device peak
510-541 MB.

B -> H (median): 10k execute -0.32 s (spread over compile, field_load, call_entry_exit; step_loop +0.20); 100k -9.92 s
(field_load -7.29, call_entry_exit -2.82, compile -0.42, step_loop +0.33). PW5 tables 0.31-0.37 s, once (day 1, H only).
R-013 path (row_slots bucket, incl. all of _finish_plain_call): 0.08 s (10k) and 0.37-0.40 s (100k) per run.

## Per-call shape (30 calls)
Day 1 holds compile, pw5 and the K3 setup (~3.8-3.9 s in "other"). Step_loop flat (~0.15-0.17 s/call). field_load_transfer
grows with the call index (released particles): slope 100k B 0.0518 s/call, H 0.0369; 10k B 0.00195, H 0.00093.
call_entry_exit constant per call: B 0.0108 (10k) / 0.0964 (100k) s; H 0.0012 / 0.0032 s. Output slope ~0.0019 s/call at 100k.

## Profiles (one each; overhead large, shares only)
100k: gpu_launch_wait ~70 % at both commits. 10k H: "other" 49 %, top frame numba types __hash__ 5.39 s; 10k B:
gpu_launch_wait 50 %. Common top frames: ndarray.cumsum ~2.5 s, find_nonconvex_quads, build_step_mesh, build_grid_hash
(K3 setup), particleset.py:530 genexpr (B 100k 3.66 s: pre-PW10 release-desync warning).

## Could not name
What inside field_load_transfer grows per call (prepare_step / h2d / d2h not split per call in the extraction); why B's
call_entry_exit is 0.096 s/call at 100k (residual bucket); why the earlier whole-run growth (10k 27.67 -> 108.86 s, 100k
79.28 -> 183.17 s) does not reproduce (not interpreted by the runner; see the conductor's note in STATUS / D-237).
