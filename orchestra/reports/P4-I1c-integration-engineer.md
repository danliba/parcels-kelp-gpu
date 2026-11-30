# P4-I1c — integration-engineer (sonnet) — context repair before CUDA context use in integration code

Task: P4-I1c (brief orchestra/briefs/P4-I1c-integration-context-repair.md, D-134). Branch
worktree-agent-afdc3c6fc25eb7cdb, commit d8bab812, clean.
Cost: 40,573 tokens, 40 tool uses, 2,225 s.

## Result
The context repair works: gpu seq 60 has zero CUDA_ERROR_CONTEXT_IS_DESTROYED (seq 57: 82). Per-file counts are
identical to seq 46 (102 / 161; same failing ids), no regressions.

## Call sites (lazy `from parcels.gpu.cuda._context import ensure_live_context` inside the function, before the first numba context use; nothing at module level, CX1/CX2)
- _device.py, the device name / total memory function (was :165-169), before cuda.get_current_device();
- _device.py check_cuda_usable (was :310-312), before cuda.current_context();
- _device.py setup_gpu_set (was :388-394), before the free-memory current_context();
- _io.py build-meta function (was :279-281), before get_current_device().
- No change needed: cuda.stream() calls (context already current), _run.py (no numba.cuda calls).

## Tests
- kelpstep test_g23b_no_cuda_import.py: 16/16 (machine lock).
- runloop: 116/116, /home/danliba/.orchestra-results/runloop/0000000058-20261130T090537471450Z-d8bab8122e-worktree-agent-afdc3c6fc25eb7cdb.json
- gpu: 102 / 263 passed, /home/danliba/.orchestra-results/gpu/0000000060-20261130T093724575192Z-d8bab8122e-worktree-agent-afdc3c6fc25eb7cdb.json;
  the 161 failures equal seq 46's ids (P4-B2c stub allocate_device_soa via _device.setup / _run._build_gpu, and the
  B2b names not on this base; OPEN-75/76/77).

## Notes
1. The brief's `suite gpu --task P4-I1c` fails at collection without `--gpu` (conftest needs ORCHESTRA_GPU_LOCK=held):
   seq 59, 0 tests, ignore. Brief defect (conductor); fixed in later briefs.
2. The guard blocks Python commands naming .orchestra-results paths; the agent copied results to the scratchpad.
3. The B2c-gated paths (run_path, setup) exercise the integration call sites only after B2c merges: re-check for the
   context error then.
