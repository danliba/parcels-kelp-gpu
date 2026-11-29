# P4 GPU smoke test (D-108 (4), D-110) — conductor, 2026-11-29

Command (main at bd186d41, gpu lock only):
`python3 -I orchestra/bin/lock.py gpu -- orchestra/bin/run python orchestra/perf/P4-smoke-gpu.py` (raw output
P4-smoke-gpu.out). Exit 0.

**Run 1 (7dbd6596, before the shim): FAIL.** Device listing was OK. The first kernel compile raised
`AttributeError: module 'numpy' has no attribute 'row_stack'` at numba_cuda/numba/cuda/np/arrayobj.py:6860
(numba-cuda 0.30.4 with NumPy 2.5.4). That led to D-110, MERGE_SPEC v1.47 DM7, and P4-B0 (merged bd186d41).

**Run 2 (bd186d41, with the shim): PASS.**

| Item | Value |
|---|---|
| Environment | default pixi env: numpy 2.5.4, numba 0.68.1, numba-cuda 0.30.4, nvidia cu12 12.9 wheels; no install |
| Shim | `import parcels.gpu.cuda` from src/parcels/gpu/cuda/__init__.py; `np.row_stack is np.vstack` True |
| Device | NVIDIA GeForce RTX 2060, CC 7.5, SUPPORTED, watchdog enabled, FP32/FP64 ratio 32 |
| VRAM | 6143.7 MiB total, 5095 MiB free (WSL2 / Windows display share) |
| Driver | 621.40 (nvidia-smi); CUDA driver API 13.5; runtime 12.9 |
| float64 vector add | n = 1,048,576; result float64, bit-identical to NumPy (max abs diff 0.0); first call incl. JIT 2.36 s |
| No-op launch (CUDA events, 200 launches, warm) | median 0.0034 ms, p95 0.0039 ms, min 0.0022 ms, max 0.0041 ms |

The no-op figure is GPU time between two events around a <<<1,1>>> launch. It is not the host-side launch call
overhead. No other NumPy 2.5 removal showed up in this compile path. Larger kernels may reach other numba-cuda modules:
D-110 / DM7's report-and-stop rule still applies.

Host during the run: machine otherwise idle. Just before it, kelpstep on merged main (bd186d41) passed 174/174 in
607.7 s with peak_rss_mb 8531.9 (results kelpstep/20261129T142156798194Z-bd186d41aa-main.json): +4.5 % over P4-P0's
8160.5 MB, under the 8960M cap.
