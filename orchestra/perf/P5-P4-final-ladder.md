# P5-P4 final ladder (perf-runner report, measurement only)

Brief: orchestra/briefs/P5-P4-perf-runner-final-ladder.md. Numbers only; no acceptance judgement.
Runs: GPU, fork_gpu, month runs (BC1 settings), layout (a) unless stated. Every run status "ok", exit code 0.
Figures are from the case2 JSON files in /home/danliba/bench-runs/case2/json-final/ and the lock lines in
/home/danliba/bench-runs/case2/final/<run>/run.log.

## Environment (HEAD runs)

- CPU: Intel(R) Core(TM) i5-9400F CPU @ 2.90GHz, 6 cores (nproc 6); governor not readable (WSL2)
- Kernel: 6.18.58.1-microsoft-standard-WSL2; WSL memory 10 GB, swap 8 GB (/mnt/c/Users/danli/.wslconfig)
- MemTotal 10186856 kB; SwapTotal 8388608 kB
- GPU: NVIDIA GeForce RTX 2060, 6442450944 B VRAM, driver 621.40, CUDA wheels 12.9.x (cuda-bindings 12.9.10)
- Python wheels: numba 0.68.1, numba-cuda 0.30.4, numpy 2.5.4, xarray 2026.9.0, pyarrow 26.0.1, netCDF4 1.7.5
- Fork: bench_commit / fork_commit eebdf70cedbb1de0f13f5cf3b7dc7337d12751b0, fork_dirty false
  (checkout /home/danliba/bench-runs/gates-eebdf70c)
- PRE runs: bench_commit 4e8eb57e9a6a40e0cd5dea740b69a6ca18bb77f4 (checkout /home/danliba/bench-runs/gates-4e8eb57e)
- GPU state before run (100k example): SM 300 MHz, mem 405 MHz, max SM 2100, P8, 27.4 C, 552 MiB used
- Locks: machine (exclusive) then gpu lock via orchestra/bin/lock.py, taken by the driver
- Clock: perf_counter; backend nemo; nemo/parcels per the JSON environment block

Note: the brief's "ORCHESTRA.md section 7" is the phases section in /home/danliba/parcels-gpu/ORCHESTRA.md, which
has no environment block; the block above is the one recorded in the run JSON (environment, gpu, gpu_before/after).

## Per run

Columns: commit; status; ns_per_particle_step_loop; execute_s; wall_total_s; peak_rss_tree_kb; device peak used minus
baseline (bytes); output bytes on disk; output bytes uncompressed estimate; rows; lock wait (s).
n_deleted: the JSON contains no n_deleted field (grep for "deleted" in the 100k JSON found nothing); not recorded.

| run | commit | status | ns/particle-step | execute_s | wall_total_s | peak_rss_tree_kb | device peak - baseline (B) | bytes on disk | bytes uncompr. est. | rows | lock wait (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| HEAD a 1k | eebdf70c | ok | 8897.12 | 32.18 | 290.60 | 6255784 | 534773760 | 2297321 | 3304980 | 110166 | 153 |
| PRE a 1k | 4e8eb57e | ok | 10227.09 | 95.46 | 306.98 | 6122544 | 509607936 | 2297321 | 3304980 | 110166 | 86 |
| HEAD a 10k | eebdf70c | ok | 925.06 | 108.86 | 467.23 | 6123696 | 534773760 | 20117389 | 32860980 | 1095366 | 221 |
| PRE a 10k | 4e8eb57e | ok | 853.87 | 27.67 | 581.62 | 6226688 | 509607936 | 20117389 | 32860980 | 1095366 | 351 |
| HEAD a 100k | eebdf70c | ok | 243.24 | 183.17 | 390.99 | 6111376 | 541065216 | 208885466 | 328420980 | 10947366 | 32 |
| HEAD a 1M | eebdf70c | ok | 182.51 | 218.74 | 946.68 | 6369936 | 599785472 | 1604927836 | 3284020980 | 109467366 | 592 |
| HEAD a 2M | eebdf70c | ok | 186.46 | 424.29 | 1762.34 | 6498896 | 662700032 | 2877065932 | 6568020990 | 218934033 | 1151 |
| HEAD b 1M probe | eebdf70c | ok | 228.07 | 19.13 | 522.07 | 5756584 | 597688320 | 94501212 | 210000000 | 7000000 | 249 |

Release files written (layout a, BC5 default seed, from the HEAD checkout; they did not exist before):
- /home/danliba/bench-runs/case2/release/release_layout_a_1000.npz sha256 1a466b84368769140ca90644ff3a2795e6b1172b07eac5dc403f2a5ee078b47d
- /home/danliba/bench-runs/case2/release/release_layout_a_10000.npz sha256 4cb43c0a362415af785bf0e59243901f0f4f6c6e56c35219d458e8513705836f

Note on the layout (b) probe row: its rows (7,000,000) and output bytes differ in kind from the month runs (probe mode).
Note on rows: the observed 1M / 2M row counts (109.5 M, 218.9 M) are about 109 and 109 per particle, not the brief's
94 per particle (BC12 estimate); recorded as observed.

Output files: /home/danliba/bench-runs/case2/final/{head_a_1000, pre_a_1000, head_a_10000, pre_a_10000,
head_a_100000, head_a_1000000, head_a_2000000, head_b_1000000_probe}/ and JSON under
/home/danliba/bench-runs/case2/json-final/.

## HEAD vs BC8 baseline (layout a, GPU, month)

Baseline (P5-G5.6 section 4): 100k 276.18, 1M 253.44, 2M 251.34 ns per particle-step.

| N | BC8 baseline ns | HEAD ns | ratio baseline / HEAD |
|---|---|---|---|
| 100k | 276.18 | 243.24 | 1.1355 |
| 1M | 253.44 | 182.51 | 1.3885 |
| 2M | 251.34 | 186.46 | 1.3480 |

The ratio is PW8's cumulative factor as stated: a statement, not a gate. No acceptance judgement is made.

Layout (b) 1M probe: HEAD 228.07 ns per particle-step, next to section 5's 315.24 (value as given in the brief).

## PRE vs HEAD at 1k and 10k (layout a, month)

| N | PRE ns | HEAD ns | ratio PRE / HEAD |
|---|---|---|---|
| 1k | 10227.09 | 8897.12 | 1.1495 |
| 10k | 853.87 | 925.06 | 0.9231 |

## Deviations and gaps

- Only the rows of the contract named in the brief were read (BC8, BC12, BC13, PW8 in orchestra/contracts/MERGE_SPEC.md,
  not the full set of listed files); the baseline figures used are those given in the brief.
- n_deleted is not in the JSON output; not recorded.
- Token usage: not available to the perf-runner.
- No run was repeated; no run failed; no command was changed.
