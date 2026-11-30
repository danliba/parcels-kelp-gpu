# P4-B3 — integration-engineer (sonnet) — end to end on the GPU (partial)

Branch worktree-agent-a7805ba4b30b5347a, HEAD 2cf61261 (6346e7aa, 2cf61261 on 05d4e43d); only
src/parcels/gpu/device/_device.py changed. Hit the 80-turn limit, then handed back.
Cost: 165,639 tokens, 106 tool uses, 3,664 s (final, after its runloop run ended).

Conductor notes (D-140): gpu seq 68 verified (clean, 253/263; failures = OPEN-75/76/78/79 + gs1, su1 x2, lt1 72-steps,
tm3 x2). Claims checked: particlefile.py:207 write_table without row_group_size vs O1 (MERGE_SPEC :2023, "one row group per
write") -> integration fix P4-B3b; _g45lib.run_jit_child (:217-223) sets NUMBA_CACHE_DIR then runs orchestra/bin/run,
which exports its own (:24) -> OPEN-80; GS1 (MERGE_SPEC :2756) all 2,000,000 released at t = 0 and deleted at age >= 43200 s
yet "72 steps" -> OPEN-81. Its runloop run was still going when it handed back; output / kelpstep not run.

## Final gpu run
seq 68, 253 passed / 10 failed, 820 s:
/home/danliba/.orchestra-results/gpu/0000000068-20261130T120233284463Z-2cf61261be-worktree-agent-a7805ba4b30b5347a.json
(console scratchpad/suite_gpu.txt).

## Fixed (_device.py)
1. G4.4 ledger_equals_plan: static_bytes_of counted elem_center_lon / elem_center_lat (975,632 B each, 1,951,264 B) that
   FK5 never uploads; now exactly the 21 uploaded arrays. Ledger peak 610,713,468 = plan total 610,713,468 (B6 bound 4.5e9).
2. G4.5 su3: watched _w_continuity_kernel but load_record compiles _w_record_kernel; now sums overload counts over all
   _w_* kernels, names the launch _w_record_kernel. JIT keys include _w_record_kernel:run_path_f32 (cold 0.45 s) and the
   step kernel (0.02 s).
3. Transfer launch times: event pairs inflated by WDDM batching (0.57 s for a 10-slot copy) -> _timed_transfer
   synchronises the copy stream and both events. A 2,000,000-slot gather / scatter took ~1.15 s (validation in the cuda
   package) -> subset transfers in chunks of 262,144 slots, one timed launch each. GS1: no timed launch > 0.2 s (the 8
   compiled step chunks of step 0 excluded: 0.02-0.13 s). Execute 73 s -> 47 s. lt1 longest-launch passes.

## Not fixable in its files
- g44_vram gs1 (n_ids_written_at_step_0 1,048,576 vs 2,000,000): stock particlefile.py:207 write_table(pa.table(columns))
  without row_group_size -> pyarrow splits at 1 Mi rows (1,048,576 + 951,424); O1 says one row group per write. Fix:
  row_group_size=max(1, n).
- g45_jit su1 (cold run creates no cache files; and "warm < cold" now fails because probe runs left the shared cache
  warm): orchestra/bin/run overrides NUMBA_CACHE_DIR. Suggested: `${NUMBA_CACHE_DIR:-$HERE/.numba_cache}`.
- g45_launch_time lt1 >= 72 steps, tm3 x2: GS1 deletes every particle at age >= 43200 s (step 35); the run loop stops on an
  empty set; 36 steps, 288 step launches. Tests need steps 0..71.

## Numbers
- G4.1 trajectory 11/0, edge_codes 7/0, run_path, resume; G4.2 rerun, restart, prefetch pass (numbers vs tolerance not
  extracted).
- G4.4 vram peak 610,713,468 B (budget 4.5e9); ledger = plan exactly.
- G4.5 longest timed launch < 0.2 s (tolerance 0.5 s; from its own GS1 run). Step median / p95 not computed (tm3).

## Not done
runloop running at hand-back (62%, no failures shown); output, kelpstep not run; optional _GpuSet stream release not done.
