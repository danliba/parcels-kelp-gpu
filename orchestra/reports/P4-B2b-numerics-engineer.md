# P4-B2b — numerics-engineer (opus) — W twins and RNG twins on the device

Task: P4-B2b (brief orchestra/briefs/P4-B2b-numerics-w-rng-twins.md, D-130). Branch worktree-agent-a0844418ac996d189,
HEAD 74e2e562 (clean; base f6ddfb4a = 04caeea8 + briefs). Commits f19999de, 596d6a3c, 74e2e562.
Cost: 230,881 tokens, 108 tool uses, 2,412 s.

Conductor notes (D-134):
- Merge held: the recorded final suite (seq 57) is broken by a context cascade in P4-I1b code (_device.py
  check_cuda_usable calls cuda.current_context() without _context.ensure_live_context()). Conductor confirmed the call at
  src/parcels/gpu/device/_device.py:312 (also :169, :394, _io.py:281). Fix task P4-I1c; then a combined gpu run.
- test_rr2_5 (human requirement): FAILED in the recorded run (cascade, before any hash); passed in -k runs seq 50, 52.
  Not yet met.
- Deviation -> OPEN-77: the GPU w_at_seam refuses a float64 w_file_up because the frozen test requires it; contract W9
  allows float32 or float64 for w_file_up (and the CPU accepts it).
- Second context exposure: numba-cuda caches loaded kernels per device id, not per context; after numba.cuda.close() a
  launch gives INVALID_HANDLE. B2b repaired it for its own kernels (_wdev.live_kernel); B2a's _kelp_step_kernel and
  _find_elements_kernel and B2c's kernels are still exposed -> follow-up P4-B2d (numerics) after B2c.

---

## Summary
All six P4-B2b names are implemented; 74e2e562 passes every W, RNG and RG3 test when those files run on their own. The
one recorded final gpu suite run (seq 57) does not show it: test_rr2_5 and most of g41_wfield, g42_rng, g43_ptx_scan
failed there as cascade failures (CONTEXT_IS_DESTROYED), not bitwise mismatches, rooted in P4-I1b's _device.py.

## Files
- New src/parcels/gpu/cuda/_wdev.py (W) and _rngdev.py (RNG), both with KELP's licence header (commit e72e3b76).
- _step.py: the six names delegate to the new modules; device_kernels() appends _module_kernels(_WD) +
  _module_kernels(_RD); compile_scan_twin calls the kernel's own module's scan_twin_ptx. A B2c module with
  kernel_signatures() and scan_twin_ptx(name, sig) plugs in the same way.

## Final gpu suite (run once)
/home/danliba/.orchestra-results/gpu/0000000057-20261130T084345742556Z-74e2e5628b-worktree-agent-a0844418ac996d189.json
(seq 57, clean, 74e2e562): 98 passed, 165 failed. Signature 837321ae088b, 1/5.

| File | Passed | Failed |
|---|---|---|
| g41_bio_hook | 0 | 4 |
| g41_edge_codes | 0 | 7 |
| g41_find_elements | 5 | 0 |
| g41_parity_api | 15 | 1 |
| g41_per_step | 24 | 0 |
| g41_record_upload | 1 | 13 |
| g41_reference | 6 | 0 |
| g41_resume | 1 | 11 |
| g41_run_path | 0 | 12 |
| g41_trajectory | 0 | 11 |
| g41_wfield | 2 | 12 |
| g42_prefetch | 0 | 10 |
| g42_rerun | 1 | 6 |
| g42_restart | 0 | 8 |
| g42_rng | 3 | 7 |
| g43_launch_shape | 0 | 8 |
| g43_math_probes | 0 | 6 |
| g43_ptx_scan | 1 | 6 |
| g43_source_scan | 5 | 1 |
| g43_time_blend | 5 | 2 |
| g44_plan | 19 | 3 |
| g44_soa | 0 | 13 |
| g44_vram | 1 | 7 |
| g45_clock_scan | 6 | 0 |
| g45_jit | 1 | 6 |
| g45_launch_time | 2 | 11 |

vs seq 46: g43_math_probes 6/0 -> 0/6, g43_ptx_scan 5/2 -> 1/6, both from the cascade.
Cascade: check_cuda_usable() (_device.py:305-312) runs cuda.current_context() in the parent after
release_parent_context; first hit test_g41_run_path::test_hd1; numba pushes the destroyed primary context; from then a
context is "current", so ensure_live_context declines; every later CUDA use fails (82 x CONTEXT_IS_DESTROYED).

## W (seq 51, -k run of g41_wfield, g42_rng, g43 scans; all abs 0)
- w_from_continuity rec 0, rec 10: 0 differing points.
- surface_fix (w_fixed, correction) rec 0, rec 10: 0.
- w_at_seam rec 0, rec 10, CONTINUITY/FILE x RESIDUAL/FIXW: 0 each.
- Refusals pass (float32 flux/area/w -> ValueError "float64" before launch; floating nlev; d[nlev] != H); inputs unmodified.
- Deviation: GPU w_at_seam refuses float64 w_file_up (frozen test test_surface_fix_and_w_at_seam_refuse_wrong_dtypes_and_
  inconsistent_depths requires it; CPU accepts it, W9 allowed exception).

## RNG (seq 51, 52)
- Hash, u1, u2: 0 of 10^6 differ from KELP and from the CPU twin (rr2_2).
- Normals: max rel diff 4.86e-16 (limit 1.8e-15); 1,723,419 of 2e6 bit-identical; max 3 ulp.
- rr2_4, rg1, rg5, bh5, i5 pass (seq 52, 53). test_rr2_5: passed seq 50 and 52; FAILED seq 57 (cascade).

## Scans (seq 51, 52)
- FK9 / FK11 (1) PTX: 9 kernels, 10 signatures, 29,837 FP instructions, 0 findings. FK11 (2) IR: 10, 0 findings.
  FK11 (3) source: 8 modules, 0 findings.
- rg3_rg7: shr.s64 from numba negative-index wraparound fixed with uint64 indexing; passed seq 52 (scans not re-run
  after that change; it adds no FP instruction).
- kelpstep test_g23b_no_cuda_import (seq 55): 16/16, test_cx2 included.

## Other
- One thread per column (W, M5), one per tuple (RNG); _rn / _mathfn helpers; literal fastmath=False, lto=False,
  cache=True. File-W negation as mul(float64(x), -1.0), NaN test on the result.
- For B2c load_record: w_continuity_column, w_file_column, w_mask_column, surface_fix_column,
  surface_fix_column_inplace (nlev int32, clipped to [-1, K+1]). RNG device functions _rng_hash_dev, _rng_uniforms_dev,
  _rng_normals_dev; constants from the CPU twin.
- _wdev.live_kernel(disp): on a context change drops the cached function and rebuilds the loaded code from the same
  bytes (INVALID_HANDLE after close; clearing only the cache segfaulted). Only B2b kernels use it.

## Not done
test_rr2_5 and the other B2b tests have not passed in a recorded full-suite run (cascade). No second full run (brief).

## Expected failures (other owners)
B2c NotImplementedError (g44_soa, g41_record_upload, parity_api fk2, run-path setup, g45, g44 parts); P4-B3 run path
(g41_resume, run_path, trajectory, edge_codes, bio_hook; g42_prefetch, restart, rerun rr1); OPEN-75, OPEN-76; the cascade.
