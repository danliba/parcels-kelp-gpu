# P5X-P3 report, attempt 2 — perf-runner — Step A verdict NO (Step B not run)

Brief: orchestra/briefs/P5X-P3-perf-runner-small-n-warm.md with addendum 1 (real page-cache drop).
Cost: 71,873 tokens, 70 tool uses, 403 s. Attempt 2 (attempt 1: P5X-P3-perf-runner-attempt1.md).
Fork GPU, 100k, layout a, eebdf70c, --split; 14:30-14:36 CET. Drop check (U file, 64 MB after the drop): 61.8 and
65.5 MB/s (cold); pre-read before warm runs (T at ~66 MB/s, the rest at GB/s).

| tag | condition | execute_s | k3_setup_s | import_s | fieldset_s | split other_s | output_s | wall_total_s |
|---|---|---|---|---|---|---|---|---|
| coldA1b | drop | 27.390 | 4.282 | 1.243 | 53.189 | 4.016 | 1.267 | 89.92 |
| warmA2b | pre-read | 27.221 | 4.046 | 1.269 | 7.985 | 3.798 | 1.278 | 44.75 |
| coldA3b | drop | 27.656 | 4.321 | 1.215 | 54.022 | 4.038 | 1.276 | 90.92 |
| warmA4b | pre-read | 27.416 | 4.103 | 1.203 | 7.448 | 3.831 | 1.329 | 44.09 |

pw5_tables 0.24-0.28 s; row_slots_rebuild 0.40 s (421 calls) in each. Cold / warm: k3 ~1.05x, execute ~1.01x; fieldset_s
~7x (outside execute). Verdict (k3 >= 5x and execute >= 2x): NO; Step B not run.
free -m before cold runs: buff/cache 1,244-1,385 MB; before warm runs 5,680-5,687 MB; available 9,218-9,299 MB throughout.
Peak RSS coldA1b 5,963,480 kB. Deviation: the JSONs were written untagged (case2_gpu_a_100000.json, overwritten each
run); the runner copied each to a tagged name (json-warm/case2_gpu_a_100000_<tag>.json). Out-dirs warm/gpu_100000_<tag>.

Conductor note: the old slow runs (P5-P4, 2026-12-12) all ran with NUMBA_CACHE_DIR = /home/danliba/parcels-gpu/.numba_cache
(the main checkout's cache, shared by the PRE and HEAD checkouts); today's runs use each src checkout's own cache.
Their fieldset_s was 70-123 s (today 7.4-8.0 warm, 53-54 cold). Not tested yet.
