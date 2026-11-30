# P4-T5b — test-engineer — OPEN-75, -76, -77, -78, -79, -81 applied to the frozen tests; re-freeze (D-142, D-143)

Cost: 69,111 tokens, 43 tool uses, 796 s.
Frozen 142 files; verify_manifests check OK; tests/MANIFEST.sha256 sha256 64a35ac399a0aeee57d66217cf543d5695acb3f5d1b53538c89bd66b41f70abd.
No test id renamed or added. test_g44_vram.py, test_g45_launch_time.py, _g45lib.py unchanged (already assert 72 steps,
8 chunks, 2,000,000 ids, consistent with D-143). test_g45_jit.py not run.

## Changes
- OPEN-75 test_g43_ptx_scan.py:160-175 (+ import re :13): the planted fastmath=True kernel is now `cos32` (float32
  math.cos, signature (float32[:], float64[:])); asserts __nv_fast_cosf is in the IR and the scan reports it. Finding:
  _g43lib.ir_findings' symbol regex `@(__nv_\w+)` misses numba's quoted form `@"__nv_fast_cosf"`; the test strips the
  quotes before calling it. The production IR scan (test_fk11_2) has the same blind spot for quoted libdevice symbols
  -> OPEN-82 (conductor).
- OPEN-76 conftest.py:62: HD3_FILTER = "error:.*Host array used in CUDA kernel:Warning" (+ comment).
- OPEN-77 test_g41_wfield.py:119-124: float64 w_file_up now accepted: GPU and CPU w_at_seam on
  file_w_seam_input(0).astype(float64) are bit-identical (G.same_bits).
- OPEN-78 test_g44_soa.py:203-205: `del dsoa; gc.collect(); G.cuda_module().synchronize()` in test_ds1.
- OPEN-79 test_g43_time_blend.py:144-153, 164-167, 181: _start() loads p2 start_h000.npz; the host SoA from its lon, lat,
  z, status (int8), failure_reason; particle_id from F-C (asserted == arange(10000)); fk4_2 alive / agree from start
  status / elem0, find_elements on start lon / lat; F-C used only for alpha, dt, dt_to_next, u, v, w; fk4_3 alive from start.
- OPEN-81 _gs1_child.py:5-6, :132: Lifetime kernel deletes where (age >= LIFE_S) & (np.asarray(particle_id) % 2 == 0)
  (a bare ParticleSetViewArray % 2 raised TypeError; same idiom as test_g41_run_path.py:104).

## Runs (single-file lock command, main before P4-B2d)
- ptx_scan: run 1 6/1 (quoted symbol), run 2 7/7.
- wfield: 13/1, the float64 assertion (_wdev.py:493 refuses float64; passes once P4-B2d merges).
- g44_soa: 13/13.
- time_blend: 6/1, test_fk4_2 — NEW FINDING: start elements agree (10,000 alive, 0 disagreements) but the GPU first-stage
  diagnostics differ from F-C in the last bits at alpha 0.37: u 50, v 96, w 92 of 10,000 differ; max abs 5.6e-17 (u),
  4.2e-17 (v), 2.7e-20 (w); max rel 5.1e-15 (u), < 7.3e-16 (v, w); no NaN (scratch diagnosis). Not hidden. -> P4-B4.
- g44_vram + g45_launch_time together: runs 1-2 16/5 (child TypeError), run 3 21/21 (122 s).
No stub-build re-run of the changed tests. Guard once blocked a heredoc edit combined with lock.py; split into two calls.
