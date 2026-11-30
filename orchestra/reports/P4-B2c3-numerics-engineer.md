# P4-B2c3 — numerics-engineer (opus) — gpu suite segfault and context errors after close (D-138)

Branch worktree-agent-a7060c70cab90d67f, HEAD c333ac45, clean. Commits: 4804a486 (merge of P4-B2c + B2c2 3eb6a3ee, no
conflict), 3c0466c8 (retire a closed context's deferred-deallocation queues), 1bd8ce68 (drop numba's launch-configuration
cache before a context reset), c333ac45 (rebind every code library at a reset; no dead module proxies). Only
src/parcels/gpu/cuda/_context.py changed by this task.
Cost: 149,171 tokens, 98 tool uses, 3,455 s.

Conductor check: gpu seq 67 verified (12 failures = OPEN-75, -76, -78, -79 + 8 integration items for P4-B3); console log
0 matches for Segmentation / CONTEXT_IS_DESTROYED / ReferenceError; verify_manifests OK.

## Result
Full gpu suite in one process, no segfault, no context errors: seq 67 251/263 (seq 61: 129/263), 830 s, peak RSS 5.7 GB.
/home/danliba/.orchestra-results/gpu/0000000067-20261130T112911315816Z-c333ac45c2-worktree-agent-a7060c70cab90d67f.json
Console: scratchpad/final_B2c3.txt. Signature f5f5b8f8d9c1 1/5.

## Root cause (numba-cuda 0.30.4; fixed in parcels.gpu.cuda)
1. CUDADispatcher.configure is a class-level lru_cache(128) keyed on the stream: every kernel[grid, block, stream] keeps
   that Stream alive, so run.gpu streams outlive their set and context (30 alive at the first close, 52 at the second).
2. Their finalizers queue cuStreamDestroy on the OLD context's deallocation queue; when it passes 10 items it is flushed in
   the NEW context -> segfault (11 x cuStreamDestroy then crash in test_g43_launch_shape::test_fk1; traceback = seq 65).
   Device / pinned frees go through a second old queue (memory_manager.deallocations) and could free a new allocation at
   a reused address: consistent with the seq 63 CUDA_ERROR_UNKNOWN chain (not reproduced separately).
3. B2c2's _RETIRED kept CUfunctions holding weakref.proxy to destroyed modules; _gpulib.live_device_soas() isinstance()s
   gc.get_objects() and raised ReferenceError (19 failures in an intermediate run).
Evidence: scratchpad/probe/ctxprobe.py (diagnostic plugin, not committed), repro2.txt, probe1.jsonl, repro3.txt,
probe2.jsonl, repro4.txt.

## Fix (_context.py)
install_reset_hook() wraps numba Context.reset once per process (installed by ensure_live_context): before the reset,
_drop_launch_configurations() empties CUDADispatcher.configure; after it, retire_deallocations(ctx) empties and seals both
old queues (the primary-context reset already destroyed those resources), and _rebind_all_libraries() drops cached
CUfunctions and swaps each loaded ObjectCode for a fresh copy (old kept in _RETIRED, host memory). live_kernel() shares
_rebind_library. Module import still does not import numba.
Caveat: a numba.cuda.close() before any parcels GPU call is not hooked (live_kernel still rebinds per dispatcher); does not
occur in the gpu suite.

## seq 67 vs seq 61 (passed/failed)
bio_hook 4/0 (0/4), edge_codes 7/0 (0/7), find_elements 5/0, parity_api 16/0 (15/1), per_step 24/0, record_upload 14/0
(1/13), reference 6/0, resume 12/0 (1/11), run_path 12/0 (0/12), trajectory 11/0 (0/11), wfield 14/0, prefetch 10/0
(0/10), rerun 7/0 (2/5), restart 8/0 (0/8), rng 10/0, launch_shape 8/0 (0/8), math_probes 6/0, ptx_scan 6/1, source_scan
5/1, time_blend 6/1 (5/2), g44_plan 22/0 (19/3), g44_soa 12/1 (0/13), g44_vram 6/2 (1/7), clock_scan 6/0, g45_jit 5/2
(1/6), launch_time 9/4 (2/11).

## Remaining failures (12)
OPEN-75 ptx_scan fk11_4; OPEN-76 source_scan hd3; OPEN-79 time_blend fk4_2; OPEN-78 g44_soa test_ds1.
Integration (P4-B3; causes from B2c2, not re-checked): vram gs1 (child releases 1,048,576 ids, not 2,000,000); vram
ledger_equals_plan (peak 610,713,468 vs plan 612,664,732 in B2c2's run); g45_jit su1 (no cache files from the cold run),
su3 (JIT keys step kernel only); launch_time lt1 x2 (_soa_scatter_kernel 1.18 s > 0.5 s; < 72 timed steps), tm3 x2.

## Other
kelpstep test_g23b_no_cuda_import.py 16/16 (exclusive lock). No integration change required (optional: release
_GpuSet.compute / .copy at run end). No OPEN on the test harness needed.
