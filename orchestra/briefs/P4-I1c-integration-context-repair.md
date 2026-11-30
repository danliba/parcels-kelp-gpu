# P4-I1c — integration-engineer (sonnet, high) — call the context repair before every CUDA context use in integration code (D-134)

**Goal.** After `numba.cuda.close()` in the same process (the gpu tests do this in `_gpulib.release_parent_context`),
numba-cuda 0.30.4 / cuda-core 1.2.2 leave the primary context destroyed. P4-B2a2 added
`parcels.gpu.cuda._context.ensure_live_context()` (src/parcels/gpu/cuda/_context.py, read it) which repairs exactly that
state. It must run BEFORE anything makes a context current; once a destroyed context has been pushed, it declines.
P4-I1b's code calls numba's context directly without it, which in the full gpu suite (seq 57) destroyed every later
CUDA use in the process (82 x CUDA_ERROR_CONTEXT_IS_DESTROYED, first at test_g41_run_path::test_hd1).
Call `ensure_live_context()` first at every such site in integration code:
- src/parcels/gpu/device/_device.py:167-169 (get_current_device / current_context), :312 (check_cuda_usable),
  :394 (free memory);
- src/parcels/kelp/io/_io.py:281 (get_current_device);
- any other numba.cuda context / device call in src/parcels/gpu/device/, src/parcels/kelp/ (grep).
Import lazily inside the function (CX1/CX2: no numba.cuda import at module level of these packages).

**Files to read.** src/parcels/gpu/cuda/_context.py; the call sites above; tests/contract/gpu/_gpulib.py
(release_parent_context) read only; orchestra/reports/P4-B2a2-numerics-engineer.md item 3.
**Files you may write.** src/parcels/gpu/device/_device.py, src/parcels/kelp/io/_io.py, src/parcels/kelp/run/_run.py.
Nothing under src/parcels/gpu/cuda/, no tests, no contracts.
**Tests that must pass.**
- kelpstep tests/contract/kelpstep/test_g23b_no_cuda_import.py (16/16) under the exclusive machine lock;
- `orchestra/bin/run python tests/check.py suite gpu --task P4-I1c` ONCE at the end: no CUDA_ERROR_CONTEXT_IS_DESTROYED
  anywhere in the results (grep the results JSON), and no test that passed in seq 46 fails (list per-file counts vs seq
  46; seq 46 = /home/danliba/.orchestra-results/gpu/0000000046-*.json). Failures owned by P4-B2b / P4-B2c (not merged on
  your base) and OPEN-75 / OPEN-76 / OPEN-77 are expected.
- runloop suite once, under `systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python tests/check.py suite runloop --task P4-I1c`.
**Commands.** Single gpu files:
`python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <files>`
with ORCHESTRA_GPU_LOCK=held for that command only. One GPU or heavy run at a time (P4-B2c runs in parallel); never kill
processes; no `gates`; keep Python heredocs out of commands naming orchestra/bin paths.
**Attempt budget.** 5 failing runs per signature. **Turn plan.** Small task: aim for ~30 turns.
**Dependencies.** main 04caeea8 + orchestra commits (P4-I1b, P4-B2a + B2a2 merged).
**Out of scope.** Kernel-handle reload after a close (numerics, P4-B2d); src/parcels/gpu/cuda/; tests; contracts.
**Commits.** On your branch. No Co-Authored-By trailer.
**Report.** Final message (ORCHESTRA section 8): commit, branch, call sites changed, results files, per-file gpu counts vs
seq 46, any remaining context error. The conductor saves it as orchestra/reports/P4-I1c-integration-engineer.md.
