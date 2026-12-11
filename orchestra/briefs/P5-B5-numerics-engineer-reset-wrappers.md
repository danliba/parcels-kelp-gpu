# P5-B5 — numerics-engineer (sonnet) — the reset wrappers refuse a close over a reader thread (RL7; D-216)
**Start from** branch worktree-agent-a646c10166c6d985c @ 00d12dfd (P5-B4b, which provides
`parcels.gpu.device._device.ensure_reader_threads_stopped`): create your worktree branch from that commit. P5-B4b2 may
add commits to _device.py on that branch meanwhile; you touch only _context.py, so the two merge cleanly.
**Goal.** MERGE_SPEC v1.80 RL7 exactly, all eight items as amended by P5-T1z (D-216): in
src/parcels/gpu/cuda/_context.py, both the Device.reset and the Context.reset wrapper (install_reset_hook, v1.77 AC3)
call `ensure_reader_threads_stopped()` as the first statement after their lazy import, directly in the wrapper body
(not inside try / with / if), before `_drop_launch_configurations()` and the read of primary_context; if it raises,
nothing else runs (no original reset, no cache clear, no `_HOOK["resets"]` increment, no rebind, no queue retire) and
the RuntimeError propagates; if it returns None, the wrapper behaves exactly as before. The fixed text W1 goes in
install_reset_hook's docstring and in each wrapper's __doc__ after numba's original docstring, byte for byte as the
contract writes it. Nothing else in _context.py changes.
**Files to read.** MERGE_SPEC v1.80 (end of file: RL3, RL7, T1, T3, T5), v1.77 AC3; DECISIONS D-134, D-213 to D-216;
src/parcels/gpu/cuda/_context.py; tests/contract/gpu/test_g42e_reader_lifetime.py, scripts/g42e_child.py (in main
53215140; T1's close step, T3's placement scan, T5); tests/contract/gpu/test_g44a*.py (AC3).
**Files you may write.** src/parcels/gpu/cuda/_context.py only.
**Tests on your branch** (`--task P5-B5`, ORCHESTRA_LOCK_TIMEOUT=21600; one suite at a time when the code is done): gpu
--gpu (all except G4.2e, which needs the interfaces stub applied in the merge commit). To check G4.2e locally you may
`git apply orchestra/archive/P5-T1y-stub-ensure_reader_threads_stopped.diff` and copy in the G4.2e test files from main
in your worktree WITHOUT committing them, then run `suite gpu --gpu -k g42e`; report the outcome.
**Attempt budget.** 5 per signature. **Rules.** One command per Bash call; Write / Edit only; Python via
orchestra/bin/run; never kill; refused command: stop and report; keep turns for the report. Commit on your branch, no
co-author trailers. **Report.** orchestra/reports/P5-B5-numerics-engineer.md (section 8).

**Amendment (2026-12-11 19:20).** Never reset. Your worktree branch starts at current main; bring P5-B4b's code in with
`git merge --no-edit 00d12dfd` (a normal merge; or `git cherry-pick c0ecedb1 00d12dfd`). Then work as above.
