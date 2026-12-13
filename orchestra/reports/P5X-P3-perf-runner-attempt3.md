# P5X-P3 attempt 3 — perf-runner: Step C (shared JIT cache) and Step B (warm re-timing, 1k / 10k / 100k)

Cost: 224,316 tokens, 437 tool uses, 15,533 s.
Brief: orchestra/briefs/P5X-P3-perf-runner-small-n-warm.md (addendum 2; Step D cancelled, addendum 4).
Evidence: JSONs in /home/danliba/bench-runs/case2/json-shared/ (Step C) and /home/danliba/bench-runs/case2/json-warm/
(Step B, tags w1 / w2 / w3). All runs: status ok, exit 0. No repo writes; no run after 01:30.

## Result (agent's report, condensed; conductor notes at the end)

### Driver caveat
`bench_commit` moved during the session: 9524a381, then c4ab7d75, 92547f07 and bf039d9d. The conductor committed
orchestra-only files on main while the runs went on, and README.md was dirty (the held edit), so `bench_dirty` is true
in every Step B JSON. `bench/case2.py` itself did not change. Fork GPU and CPU ran from the gates checkouts
(gates-4e8eb57e / gates-eebdf70c). "available" memory stayed at 9.1-9.3 GB around every run.

### Step C (fork GPU, layout a, N = 100k, shared NUMBA_CACHE_DIR /home/danliba/parcels-gpu/.numba_cache)

| run | checkout | execute s | k3_setup s | fieldset s | import s | wall s | day-1 execute s |
|---|---|---:|---:|---:|---:|---:|---:|
| sharedC1 | B 4e8eb57e | 54.59 | 13.11 | 12.20 | 17.93 | 106.46 | 21.71 |
| sharedC2 | H eebdf70c | 57.27 | 30.03 | 16.95 | 10.42 | 119.96 | 34.14 |
| sharedC3 | H | 97.80 | 71.45 | 16.41 | 10.63 | 191.94 | 75.06 |
| sharedC4 | B | 68.40 | 22.81 | 8.65 | 20.88 | 117.25 | 28.69 |
| sharedC5 | H | 39.87 | 14.13 | 11.91 | 11.53 | 89.26 | 16.94 |

JIT `_w_record` C1 6.55 s, C4 2.70 s, else ≈ 0.3 s. No cache-clash pattern: the order of checkouts does not predict the
time. The spread follows k3_setup.

### Step B (warm: inputs pre-read before every run)
ns per particle-step = execute_s × 1e9 / particle_steps on each code's own basis. Released-based for fork GPU, fork CPU
and WY: 1,123,200 / 11,167,200 / 111,607,200. KELP uses N × 2160.

| N | code | runs: execute s (k3 / setup s) | ns per particle-step (median) |
|---|---|---|---:|
| 1k | fork GPU | 122.90 (104.2), 21.47 (13.1), 44.62 (35.7) | 39,727 |
| 1k | fork CPU | 596.40, 608.33 | 536,300 |
| 1k | KELP | 398.90, 414.68 | 188,330 |
| 1k | WY GPU (comparison) | 252.20, 233.24 | 216,100 |
| 10k | fork GPU | 78.69 (31.1), 93.47 (81.7), 59.52 (38.1) | 7,046 |
| 10k | fork CPU | 642.00, 744.68, 656.70 | 58,815 |
| 10k | KELP | 464.44, 495.27 | 22,216 |
| 10k | WY GPU (comparison) | 273.47, 341.08, 291.99 | 26,148 |
| 100k | fork GPU | 151.99 (123.3), 141.99 (113.4) | 1,317 |
| 100k | fork CPU | 956.37, 965.98 | 8,610 |
| 100k | KELP | 1052.25, 1051.03 | 4,868 |
| 100k | WY GPU (comparison) | 308.15, 339.64, 417.38 | 3,043 |

Third runs (by the 10 % rule): 1k fork GPU; 10k fork GPU, fork CPU and WY; 100k WY.

Fork GPU variance is dominated by k3_setup (13-123 s) even with the inputs pre-read. The 100k Step B runs used
per-checkout caches (NUMBA_CACHE_DIR = /home/danliba/bench-runs/gates-eebdf70c/.numba_cache), not the shared one.

## Conductor notes
- The fork GPU numbers contradict the earlier runs on the same code:
  - P5X-P1: 100k H execute 27.6 s, k3_setup ≈ 4 s;
  - P5X-P3 step A, cold and warm: 27.2-27.7 s, k3 4.0-4.3 s.
  - Here: 142-152 s, with k3_setup 113-123 s.

  The slow symptom of the old P5-P4 runs (k3 98-118 s) is back. It is caused neither by the page cache (step A) nor by
  sharing the JIT cache (step C, and step B with per-checkout caches). The cause is still unknown.
- Step B's fork GPU numbers are therefore not a stable measurement of the step loop; they measure k3_setup variance.
  KELP is stable (≤ 7 %); WY and fork CPU vary by 10-25 %.
- The agent's "released-basis equivalent" for KELP is its own normalisation, not used.
- Wrong expectations in the brief: fork CPU ≤ 400 s and fork GPU < 30 s were exceeded.
