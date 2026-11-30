# P4-B2c2 — numerics-engineer (OPUS, high) — finish P4-B2c on top of B2b; kernel reload after a close for every kernel (D-135)

**Status: READY (2026-11-30).** Base: main bc42f74d (P4-I1c a5289c55 and P4-B2b merged; gpu seq 61 = 129/263, the baseline to beat).

**Where (D-129 procedure).** In your own worktree (it starts from main, which then has P4-I1c and P4-B2b), FIRST run
`git merge --no-ff worktree-agent-a0a375e3168a2b940` (P4-B2c's commit e5449c9b: new _devrun.py, _step.py binding).
- Expect a conflict only in src/parcels/gpu/cuda/_step.py (device_kernels / compile_scan_twin: B2b added module
  routing for _wdev / _rngdev; add _devrun the same way). Resolve it keeping both. Any other conflict: stop and report.
- Commit the merge.

**State.** P4-B2c stopped at its turn limit with no report: orchestra/reports/P4-B2c-numerics-engineer.md (gpu seq 56:
record_upload 14/0, resume 12/0, restart 8/0, edge_codes 7/0, bio_hook 4/0; run_path, trajectory, prefetch, rerun,
launch_shape, soa 3/10, time_blend 5/2, launch_time 7/6, g45_jit 5/2, g44_vram 6/2 failing; reasons not recorded).

**Goal.**
1. Bind `load_record`'s W binding point to B2b's device column functions in src/parcels/gpu/cuda/_wdev.py
   (w_continuity_column, w_file_column, w_mask_column, surface_fix_column / _inplace). Report how.
2. Kernel reload after `numba.cuda.close()` for EVERY kernel (D-134 (2)): numba-cuda caches loaded kernels per device,
   not per context, so after a close a launch gives INVALID_HANDLE. B2b's `_wdev.live_kernel(disp)` is the repair; use
   one shared helper for all kernels (_kernels.py step / find kernels, _devrun.py, _wdev, _rngdev). Commit.
3. Make the B2c test files pass: test_g44_soa, test_g43_time_blend, test_g43_launch_shape, test_g41_parity_api (incl.
   rg1 x3), test_g41_record_upload, test_g41_bio_hook; and keep everything that passes now. For each other failing file,
   find the cause from the failure message and name its owner (numerics / integration P4-B3 / test defect). Commit
   after each fix.
- Known failures, do not fix: OPEN-75 (test_fk11_4), OPEN-76 (HD3 filter), OPEN-77 (w_at_seam float64 w_file_up
  refusal; leave B2b's refusal as it is).
- Do NOT read the whole MERGE_SPEC. Read only, as needed: DM4 (:2406), FK4-FK5 (:2428-2429), v1.49 DS1-DS7
  (:2471-2477), RT1 / RT5 / RT9 (:2496, :2500, :2504), AS1 / AS4 (:2523, :2526); the P4-B2c brief
  (orchestra/briefs/P4-B2c-numerics-device-run-api.md); reports P4-B2b and P4-B2a2 in orchestra/reports/.

**Files you may write.** Under src/parcels/gpu/cuda/ only, not __init__.py and not interfaces.py.
**Commands.**
- Single gpu files:
  `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <files>`
  with ORCHESTRA_GPU_LOCK=held for that command only. Read failure messages from the pytest output (the results JSON
  holds none).
- At the end, `orchestra/bin/run python tests/check.py suite gpu --gpu --task P4-B2c2` ONCE, and kelpstep
  tests/contract/kelpstep/test_g23b_no_cuda_import.py once under the exclusive machine lock.
- One GPU or heavy run at a time; never kill processes; Python only through orchestra/bin/run; no `gates`; keep Python
  heredocs out of commands naming orchestra/bin paths.
**Turn plan.** Merge + commit by turn ~10; item 2 by ~35; stop new work by turn ~70, then the final runs and the report.
**Attempt budget.** 5 failing runs per signature. **Out of scope.** _run.py / _device.py / _io.py (integration, P4-B3);
tests; contracts; tolerances.
**Commits.** On your branch. No Co-Authored-By trailer.
**Report.** Final message (ORCHESTRA section 8), also standing in for P4-B2c's lost report: commit and branch; final gpu
results file and per-file counts; record_upload and soa results; bytes per slot; ledger vs plan; scan counts with all
kernels; each remaining failing test with cause and owner; "not done". Hand it back exactly once.
