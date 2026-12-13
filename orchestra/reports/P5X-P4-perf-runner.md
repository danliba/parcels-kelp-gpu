# P5X-P4 — perf-runner: fork GPU / CPU setup diagnosis at 100k (D-246)

Cost: 45,572 tokens, 63 tool uses, 1,700 s. These are interim figures: the agent hit its 30-turn limit and then
reported after its last run.
Brief: orchestra/briefs/P5X-P4-perf-runner-setup-diagnosis.md.
Evidence:
- JSONs: /home/danliba/bench-runs/case2/json-diag/;
- out-dirs: /home/danliba/bench-runs/case2/diag/{gpu,cpu}_100000_d1..d7;
- the agent's summary script: diag/summarize_run.py.

All 7 runs were status ok and ran from 00:00 to 00:50 CET on 2026-12-14, inside the window. No run was retried and the
main checkout was not touched. The inputs were pre-read before every run. The `free -m` reading before d5 is missing.

## Per run (s)

| run | build | execute | k3_setup | wall | import | fieldset |
|---|---|---:|---:|---:|---:|---:|
| d1 | gpu | 32.63 | 7.94 | 89.90 | 22.12 | 12.11 |
| d2 | gpu | 50.56 | 25.17 | 86.72 | 0.82 | 11.95 |
| d3 | cpu | 916.11 | 6.18 | 955.52 | 4.63 | 9.52 |
| d4 | gpu | 44.45 | 19.01 | 112.61 | 8.22 | 18.77 |
| d5 | gpu | 33.93 | 8.95 | 63.00 | 4.10 | 8.24 |
| d6 | cpu | 923.77 | 3.36 | 952.11 | 1.99 | 9.23 |
| d7 | gpu | 35.03 | 9.69 | 88.19 | 21.64 | 8.42 |

## Setup split (s; setup total in brackets)

| run | numba_compile | hits / misses | cuda_context | field_setup (outermost incl.) | other | cache files created / rewritten / unchanged |
|---|---:|---|---:|---|---:|---|
| d1 gpu | 3.90 | 7 / 0 | 0.47 | 17.09 (20.99) | 35.66 [57.12] | 0 / 0 / 62 |
| d2 gpu | 14.99 | 7 / 0 | 3.07 | 27.62 (42.61) | 4.24 [49.92] | 0 / 0 / 62 |
| d3 cpu | 2.60 | 5 / 0 | — | 24.20 (26.80) | 8.84 [35.63] | 6 / 0 / 659 |
| d4 gpu | 11.88 | 7 / 0 | 3.68 | 38.00 (49.88) | 24.60 [78.16] | 0 / 0 / 62 |
| d5 gpu | 3.55 | 7 / 0 | 3.80 | 14.60 (18.15) | 8.36 [30.31] | 0 / 0 / 62 |
| d6 cpu | 1.33 | 5 / 0 | — | 16.32 (17.65) | 3.91 [21.56] | 0 / 0 / 665 |
| d7 gpu | 5.37 | 7 / 0 | 0.41 | 13.20 (18.57) | 36.12 [55.10] | 0 / 0 / 62 |

NUMBA_CACHE_DIR:
- gpu runs: /home/danliba/bench-runs/gates-eebdf70c/.numba_cache;
- cpu runs: /home/danliba/parcels-gpu/.numba_cache.

## Load (other-process CPU, % of one core)

| run | mean | max | time > 50 % (s) | top offender (CPU s) | min MemAvailable (MB) |
|---|---:|---:|---:|---|---:|
| d1 | 14.0 | 99.2 | 1.0 | claude 2821, 0.91 | 3,738 |
| d2 | 13.1 | 38.9 | 0 | claude 2821, 0.80 | 3,687 |
| d3 | 24.2 | 57.9 | 3.0 | claude 2821, 7.42 | 3,853 |
| d4 | 11.1 | 46.9 | 0 | claude 2821, 1.13 | 3,798 |
| d5 | 16.3 | 41.4 | 0 | claude 2821, 0.87 | 3,339 |
| d6 | 24.7 | 47.7 | 0 | claude 2821, 7.77 | 3,856 |
| d7 | 12.6 | 33.0 | 0 | claude 2821, 0.83 | 3,675 |

## free -m: MemAvailable / buff/cache (MB)

| run | before | after |
|---|---|---|
| d1 | 9279 / 417 | 9236 / 4017 |
| d2 | 9252 / 4032 | 9246 / 4216 |
| d3 | 9268 / 4216 | 9236 / 4532 |
| d4 | 9258 / 4532 | 9227 / 4184 |
| d5 | not recorded | 9243 / 3685 |
| d6 | 9202 / 5676 | 9275 / **228** |
| d7 | 9275 / 4585 | 9256 / 3975 |

## Conductor notes (numbers only; no cause is claimed)
- **No recompiling.** There were 0 cache misses and 0 rewritten cache files in all 7 runs, GPU and CPU. Only d3
  created 6 new cache files in the main checkout's cache. Numba recompiling does not explain the variance, and fork GPU
  and CPU do not share that cause.
- **GPU setup spread.** Total setup was 30-78 s. The spread is in:
  - field_setup (13-38 s);
  - numba_compile (3.5-15 s, all cache hits, so this is loading from the cache);
  - other (4-36 s; large in d1 and d7, both of which also have import 22 s).

  Other-process load was low in every run (mean 11-25 % of one core, mostly this Claude session).
- **CPU.** execute was 916 / 924 s, matching step B's 956 / 966 s. The fork CPU speed at 100k is stable; setup is
  3-6 s.
- **Page cache.** buff/cache fell from 5.7 GB to 0.2 GB during d6 and refilled between runs. The inputs that were
  pre-read before each run may therefore not stay cached during the run. This is not established: there was no
  per-file cache residency check.
- Compared with step B (k3 up to 123 s), k3 was lower this session (8-25 s) but still well above P5X-P1 and step A
  (about 4 s).
