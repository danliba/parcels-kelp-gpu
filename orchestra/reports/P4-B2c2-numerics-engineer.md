# P4-B2c2 — numerics-engineer (opus) — finish the device run API; kernel reload after close (also covers P4-B2c)

Task: P4-B2c2 (brief orchestra/briefs/P4-B2c2-numerics-run-api-finish.md, D-135). Branch worktree-agent-a74762d9ba19c65bc,
HEAD 3eb6a3ee, clean. Commits: e8855623 (merge of P4-B2c e5449c9b, no conflict), 79888ef0 (shared kernel reload helper),
d3803c10 (load_record W on the device via _wdev), 3eb6a3ee (segfault fix, NOT run on the GPU by the agent).
Cost: 218,641 tokens, 122 tool uses, 2,799 s. Hit the 100-turn limit, then handed back after its last run.

Conductor notes:
- The required full gpu run (seq 65, clean d3803c10) recorded 0/0: pytest segfaulted at ~60% inside
  test_g43_launch_shape::test_fk1 (a deferred-deallocation flush; likely a double cuLibraryUnload of modules dropped by
  live_kernel). 3eb6a3ee keeps them alive in _context._RETIRED. The conductor runs the gpu suite once at 3eb6a3ee.
- Two claimed test defects: g44_soa _free (conductor verified: `del o` on the loop variable cannot free the caller's
  dsoa; tests/contract/gpu/test_g44_soa.py:27-30, 194-205) -> OPEN-78; time_blend fk4_2 F-C fixture positions ->
  oracle-keeper verification (P4-T2v), then OPEN-79.

---

## Full gpu run
seq 65 /home/danliba/.orchestra-results/gpu/0000000065-20261130T101636070701Z-d3803c109a-worktree-agent-a74762d9ba19c65bc.json:
0/0, segfault (log scratchpad/final.txt). 3eb6a3ee unrun (signature 388998ebfecf 1/5).
kelpstep test_g23b_no_cuda_import.py at 3eb6a3ee: 16/16.

## -k runs at d3803c10 (disjoint sets; together 162/263 vs seq 61 129/263; not one process)
- seq 62 (B2c files): bio_hook 4/0, parity_api 16/0 (rg1 x3 incl.), record_upload 14/0, launch_shape 8/0, time_blend 6/1,
  g44_soa 12/1, per_step 3/0 (-k subset).
- seq 63 (rest): edge_codes 7/0, find_elements 5/0, reference 6/0, restart 8/0, clock_scan 6/0, ptx_scan 6/1,
  source_scan 5/1, g44_plan 21/1, g44_vram 6/2, g45_jit 4/3, launch_time 7/6, resume 5/7, per_step 7/14, wfield 2/12,
  rng 3/7, math_probes 0/6, run_path 0/12, trajectory 0/11, prefetch 0/10, rerun 1/6.
- seq 63 chain reaction: per_step[h168] CUDA_ERROR_UNKNOWN on cuMemcpyHtoD after edge_codes ran the GPU run path in the
  same process; everything after failed with CONTEXT_IS_DESTROYED / UNKNOWN. Without edge_codes first (seq 64), per_step,
  find_elements, reference pass. Probably the same handle problem as the segfault.

## load_record W binding
_wdev._w_record_kernel on the copy stream between the H2D copies and the `ready` event, one thread per (j, i):
CONTINUITY: w_continuity_record_column then w_mask_column; FILE: w_file_column on the staging array; FIXW: then
surface_fix_record_column_inplace. B2b's column functions split into shared per-level helpers _continuity_level and
_fix_point (same arithmetic). Face fluxes (float64(u) * e2u) * e3; e3 = zw[k+1] - zw[k] except e3u_f / e3v_f at the
partial level; d, H from zw, e3b, nlev. No device allocation (ledger = plan, FK5 holds). check_record_statics once per
mesh on the host (statics reproduce the converted mesh bit for bit; refuses FIXW where the CPU would). record_upload 14/0:
every WSource x WSurface pair for records 0 and 10, 0 differing points in u, v, w.

## Kernel reload after close
_context.live_kernel(disp) (B2b's repair moved; _wdev.live_kernel delegates). Applied in _parity.launch_step (step,
bio-hook, kelp_rk4_step, device_step), find_elements, _probes.run_probes, W and RNG kernels, the record-W kernel.

## Figures
- Bytes per slot DS7: 47 (43 SoA + 4 index); allocate_device_soa books 43*C "soa", 4*C "index". RT1 slot bytes
  117,539,760 (+ 4*K*ny*nx for FILE).
- Ledger vs plan (GS1 child, seq 63): ledger peak 610,713,468 vs plan 612,664,732 (run path allocates 1,951,264 B less
  than planned: integration's static_bytes_of / upload).
- Scans: 10 kernels, 11 signatures; FK9 / FK11 (1), FK11 (2), rg3_rg7 pass (seq 63).

## Remaining failures: cause, owner
- g44_soa test_ds1_..._and_frees_them: test defect (_free cannot drop the caller's dsoa).
- time_blend test_fk4_2: fixture/test defect claim (F-C blend/start_h000_a037.npz lon/lat/z after the step; differ from
  p2 start_h000.npz at 9982 / 9990 / 10000 of 10000).
- ptx_scan fk11_4: OPEN-75. source_scan hd3: OPEN-76.
- Context chain reaction after an in-process GPU run: numerics, unresolved; 3eb6a3ee may fix.
- Integration (P4-B3): GS1 child writes 1,048,576 ids at step 0 instead of 2,000,000 and times steps 0..35 of 72 (vram
  gs1, launch_time lt1 / tm3); _soa_scatter_kernel 1.18 s > 0.5 s (lt1); cold run creates no cache files and JIT keys are
  step-only (g45_jit); ledger peak != plan (vram); as3, pb2 after the chain reaction.
- run_path / trajectory / prefetch / rerun / resume: status unknown (chain reaction); P4-B3 unless the 3eb6a3ee run shows
  otherwise.

## Not done
No valid full-suite result; root cause of per_step CUDA_ERROR_UNKNOWN; OPEN-75/76/77 left as instructed.
