# P4-B2a2 — numerics-engineer (opus) — report (also stands in for P4-B2a's lost report)

Task: P4-B2a2 (re-spawn 2026-11-30, brief orchestra/briefs/P4-B2a2-numerics-step-kernel-finish.md, D-131).
Branch worktree-agent-a926934ba83e5bafc, head 87b53277 (d4add377 = merge of P4-B2a ff4bf0c9; 87b53277 = item 3 fix).
Cost: 193,410 tokens, 110 tool uses, 3,040 s (re-spawned instance; the earlier killed instance: 122,908 tokens, 79 tool uses, 888 s).

Conductor notes:
- Items 1 and 2 are logged as test defects OPEN-75 and OPEN-76 (DECISIONS D-133), for the human.
- Deviations the agent reported itself: it ran GPU diagnostics through `check.py suite gpu -k` (seq 40, 41, 43; recorded
  with a kexpr, so not used as evidence), and it ran system python3 directly twice (a regex check and a text
  substitution; no GPU, no shared environment). Noted; no effect on the evidence.
- Conductor check: the conftest line HD3_FILTER = "error:Host array used in CUDA kernel:Warning" (tests/contract/gpu/
  conftest.py:62) is as described; the planted fastmath kernel is test_g43_ptx_scan.py:162-166.

---

## Summary
All three open items are resolved. Item 3 was in our code path and is fixed in 87b53277. Items 1 and 2 are defects in
the frozen tests, not in our code. The final gpu suite shows no new failures: every remaining failure belongs to B2b,
B2c or P4-I1b, or is one of the two test defects.

## Final gpu suite (run once)
Results: /home/danliba/.orchestra-results/gpu/0000000046-20261130T081555540978Z-87b5327770-worktree-agent-a926934ba83e5bafc.json
(seq 46, clean, 87b53277). 102 passed, 161 failed. Signature 0dfc8a5a6d0c at 1/5. No CUDA_ERROR_CONTEXT_IS_DESTROYED
(in seq 34 every test after test_g41_resume hit it).

| File | Passed | Failed |
|---|---|---|
| g41_find_elements | 5 | 0 |
| g41_per_step | 24 | 0 |
| g41_reference | 6 | 0 |
| g41_parity_api | 12 | 4 |
| g41_record_upload | 1 | 13 |
| g41_resume | 1 | 11 |
| g41_bio_hook | 0 | 4 |
| g41_edge_codes | 0 | 7 |
| g41_run_path | 0 | 12 |
| g41_trajectory | 0 | 11 |
| g41_wfield | 0 | 14 |
| g42_prefetch | 0 | 10 |
| g42_rerun | 0 | 7 |
| g42_restart | 0 | 8 |
| g42_rng | 3 | 7 |
| g43_launch_shape | 0 | 8 |
| g43_math_probes | 6 | 0 |
| g43_ptx_scan | 5 | 2 |
| g43_source_scan | 5 | 1 |
| g43_time_blend | 5 | 2 |
| g44_plan | 19 | 3 |
| g44_soa | 0 | 13 |
| g44_vram | 1 | 7 |
| g45_clock_scan | 6 | 0 |
| g45_jit | 1 | 6 |
| g45_launch_time | 2 | 11 |

Failure owners:
- P4-I1b (85; that branch was not merged into this one): 49 NotImplementedError "GPU branch of the KELP run path is not
  built yet (task P4-I1b)"; 36 child-process failures ending in the same error; 1 g42_prefetch "must name `record 3`"
  wrapping it.
- P4-B2c (46): NotImplementedError("P4-B2c").
- P4-B2b (27): 25 NotImplementedError("P4-B2b"); g43_ptx_scan rg3_rg7 "no RNG kernel among device_kernels()"; g42_rerun
  i5 "no call of _rng_hash_dev found".
- Test defects (2): items 1 and 2.

## per_step (P4.G4.1)
- Every compared case: n_compared 10000, n_bit_identical 10000, n_code_mismatch 0.
- main, edge_surface, edge_bottom: h.max = 0.0, v.max = 0.0.
- Diagnostic velocity differences: u <= 5.55e-17, v <= 8.33e-17, w <= 5.42e-20.
- find_elements: n_differ 0 (121954 and 100000 points); found counts equal the CPU's (83852, 122773).

## math_mode_probes
36 entries; all 35 gated entries bit-identical CPU vs GPU: m2_helpers 1 (0x0 both); m3 3 (1/3, sqrt(2), float32
denormal 1e-40 widening); fk10 sum start +0.0 + -0.0 1; fk7 wrap 8, clamp 5, maximum 4, searchsorted_right - 1 7,
floor_to_int 6. Reported only: report_m2_plain CPU 0x0, GPU 0xbc30000000000000 (-2^-60, contracted FMA, as FK10 expects).

## Scan counts
- FK9 / FK11 (1): 2 kernels (_kelp_step_kernel, _find_elements_kernel) x 3 signatures; 29,536 FP instructions, 0 findings.
- FK11 (2): 3 production IRs, 0 findings.
- FK11 (3) source scan, FK8, SU2, WF1, clock scan: pass.

## Item 1 — FK11 (4) "fastmath=True planted must be reported: []": test defect
- The test calls only ci.device_kernels(); the rest is cuda.jit(..., fastmath=True) plus _g43lib.ir_findings.
- With numba-cuda 0.30.4, fastmath=True leaves no fast-math flags in the LLVM IR: the CUDA target has no fast-math
  rewrite pass (numba_cuda/numba/cuda/core/base.py:1198, post_lowering empty); fastmath reaches only the NVVM options
  (cudadrv/nvvm.py:548: ftz, fma, prec_div, prec_sqrt) and float32 libdevice fast replacements (mathimpl.py:54-73).
- Evidence: offline compile (compile_cuda, cc=(8,6), the test's `plain` kernel), scratchpad fm_ir.py / fm_diff.py: the
  IR for fastmath False and True differs only in mangled names; both have plain fmul/fadd double; ir_findings [] for both.
- Suggested test fix: plant a float32 math.cos kernel with fastmath=True (its IR calls a fast libdevice function), or
  read the planted kernel's NVVM options / PTX instead of the IR.
- So the FK11 (2) IR scan cannot detect fastmath=True on this numba-cuda version; the FK11 (3) source scan does.

## Item 2 — HD3 "DID NOT RAISE Warning": test defect (gpu conftest filter)
- Nothing in src/ changes warning filters or NUMBA_CUDA_WARN_ON_IMPLICIT_COPY (default 1); the warning is emitted
  (devicearray.py:1097).
- numba's NumbaWarning highlights the message with colorama (core/errors.py:41-62, 191-215): the text starts with ESC[1m.
  Python's warning filter matches the message regex with re.match (anchored), so
  HD3_FILTER = "error:Host array used in CUDA kernel:Warning" never matches. pytest.raises(match=...) uses re.search.
- Evidence: diagnostic run seq 41, log scratchpad/runA.log lines 46-59.
- Suggested test fix: filter "error:.*Host array used in CUDA kernel:Warning", or set
  NUMBA_DISABLE_ERROR_MESSAGE_HIGHLIGHTING=1 in the gpu suite environment. Not set from product code (global, user-visible).

## Item 3 — test_g43_math_probes order dependence: fixed (87b53277)
- In seq 34 every test from g43_launch_shape on hit CUDA_ERROR_CONTEXT_IS_DESTROYED on cuMemGetInfo, after the first
  G.release_parent_context() (numba.cuda.close()) in test_g41_resume.
- Mechanism (numba-cuda 0.30.4, cuda-core 1.2.2): close() releases/resets the primary context; numba re-creates its
  context through cuda.core Device.set_current(), whose singleton still has _has_inited=True and the old Context, so the
  primary context is never retained again and prepare_for_use fails.
- Reproduced in ordered run seq 40 (temporary instrumentation, not committed).
- Fix: _context.ensure_live_context() acts only in that exact state (numba knows the device, holds no primary context,
  cuda.core initialised with the same handle, no current context, main thread): retains the primary context once and
  hands it to numba; numba's next close() releases it. No-op otherwise; no module-level numba import (CX2). Called before
  every allocation (device_alloc) and in scan_twin_ptx.
- Verified: ordered run seq 43; final suite math_probes 6/6, ptx_scan FK9/FK11 (1)/(2) pass in suite order.
- Note: _gpulib.release_parent_context assumes "the next use creates a fresh context", which is false on this stack. The
  repair covers tests whose first GPU action after a close goes through the fork API; a test that compiles or launches a
  scratch kernel directly as its first GPU action after a close would still fail.

## Other checks
tests/contract/kelpstep/test_g23b_no_cuda_import.py under the exclusive machine lock: 16 passed, test_cx2 included.

## Files
src/parcels/gpu/cuda/_context.py (new), _ledger.py, _kernels.py (plus P4-B2a's _step.py, _kernels.py, _parity.py,
_probes.py, _rn.py, _mathfn.py, _ledger.py via the merge).
