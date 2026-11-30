# P4-B2c3 — numerics-engineer (OPUS, high) — the full gpu suite segfaults; in-process context / handle failures (D-138)

**Where (D-129 procedure).** In your own worktree (from main), FIRST `git merge --no-ff worktree-agent-a74762d9ba19c65bc`
(P4-B2c2 HEAD 3eb6a3ee: P4-B2c + B2c2). Conflicts: stop and report. Commit the merge.

**State** (read orchestra/reports/P4-B2c2-numerics-engineer.md and P4-B2b / P4-B2a2 reports, context sections only):
- Full gpu runs (`check.py suite gpu --gpu`) segfault: seq 65 at d3803c10 (inside test_g43_launch_shape::test_fk1, a
  numba deferred-deallocation flush from a stream finalizer) and seq 66 at 3eb6a3ee (after the _RETIRED fix; 0/0 recorded;
  location not captured by the conductor). Failure signature 388998ebfecf at 2/5.
- seq 63 (-k run): per_step[h168] CUDA_ERROR_UNKNOWN on cuMemcpyHtoD after test_g41_edge_codes ran the GPU run path in the
  same process; everything after failed CONTEXT_IS_DESTROYED / UNKNOWN. Without edge_codes first (seq 64) it passes.
- The tests call numba.cuda.close() in the parent before starting child processes (_gpulib.release_parent_context);
  numba-cuda 0.30.4 / cuda-core 1.2.2 do not recover cleanly (P4-B2a2 item 3, P4-B2b section 6). The repairs so far:
  _context.ensure_live_context, _context.live_kernel, _context._RETIRED.
- Baseline to beat: gpu seq 61 = 129/263 (main before B2c). -k runs at d3803c10 reached 162/263.

**Goal.** A full gpu suite run in ONE process that completes (no segfault) with no context-error chain reaction.
1. Reproduce cheaply first: an ordered -k run of the files up to and including the crash (start with
   test_g41_edge_codes, test_g41_per_step, test_g43_launch_shape and whatever closes the context in between). Capture the
   faulthandler output in full (`-p faulthandler` / `PYTHONFAULTHANDLER=1`, tee to your scratchpad).
2. Find the root cause: which object (module, stream, event, device array, pinned buffer, deferred-dealloc entry) outlives
   its context and is freed or used after numba.cuda.close() / a reset. Candidates: device arrays or streams held by the
   run path (integration's _device.py ring / streams, P4-I1b) or by test fixtures across a close; numba's deferred
   deallocation list carrying handles from the old context; cuda-core's Device singleton.
3. Fix it in src/parcels/gpu/cuda/ if the cause is there (e.g. flush / drop pending deallocations of the old context when
   live_kernel or ensure_live_context sees a context change).
   - If the fix belongs in integration code (src/parcels/gpu/device/, src/parcels/kelp/), do NOT edit it: give the exact
     change (file:line, what to release before a close) for an integration task.
   - If no product-code fix can make an in-process numba.cuda.close() safe on this stack, say so with evidence (minimal
     reproducer script with no fork code, if possible). The conductor then raises an OPEN on the test plumbing.
4. Commit after each step.
- Known failures, do not fix: OPEN-75, -76, -77, -78 (g44_soa _free), -79 (time_blend fk4_2).

**Files you may write.** Under src/parcels/gpu/cuda/ only (not __init__.py, not interfaces.py).
**Commands.**
- Single / -k gpu runs:
  `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider -p faulthandler <files or -k>`
  with ORCHESTRA_GPU_LOCK=held for that command only.
- The final full run: `orchestra/bin/run python tests/check.py suite gpu --gpu --task P4-B2c3` ONCE, only after an ordered
  reproduction of the crash no longer crashes. Keep its full console output in your scratchpad and name the file.
- kelpstep tests/contract/kelpstep/test_g23b_no_cuda_import.py once under the exclusive machine lock.
- One GPU or heavy run at a time; never kill processes; Python only via orchestra/bin/run; no `gates`; keep Python
  heredocs out of commands naming orchestra/bin paths.
**Turn plan.** Merge by ~5; reproduction with a full traceback by ~25; stop new work by ~70; final run and report.
**Attempt budget.** 5 failing runs per signature (388998ebfecf is at 2/5).
**Out of scope.** Tests; contracts; integration files (describe changes instead); the known OPENs.
**Commits.** On your branch. No Co-Authored-By trailer.
**Report.** Final message (ORCHESTRA section 8): commit and branch; root cause with evidence; the fix or the proposed
integration change / OPEN; final gpu results file, per-file counts vs seq 61, and remaining failures with owner. Hand it
back exactly once.
