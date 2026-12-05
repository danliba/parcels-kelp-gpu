# P5-B3b — numerics-engineer (opus, D-198) — PW9 change 1: the per-transfer slot check

**Goal.** One result-neutral PW9 change (v1.76 PW9, D-197): remove the O(n log n) `np.unique(s)` that
`_check_transfer` (src/parcels/gpu/cuda/_devrun.py l. 72-104) runs on every slot-subset transfer (soa_to_device /
soa_to_host, via Device.h2d / d2h chunks). P5-P1p's soak profile (orchestra/perf/P5-PW9-soak-host-profile.md; P5-T1s
report "out of scope" item 1): 892.6 s of soa_to_host's 941.6 s over a 2,024 s execute (`_unique_hash` 854.4 s),
≈ 42 % of the soak's execute, on the HD2 (iv) user-kernel round trip (≈ 1.9 M slots per step).
**Constraints.** Same returned slots (sorted, unique, int64) and the same refusals (DS6: dtype, ndim, range) with the
same messages; a caller that passes unsorted or duplicate slots gets exactly today's result (e.g. an O(n) check that
the array is strictly increasing, falling back to np.unique otherwise; or make callers pass a flag only where the
list is built sorted; your choice, explain it). No device code change, no change of what is copied or in which order,
no new per-step O(N) work beyond an O(n) pass over the slots already being copied (SB1 (iii)). Check the callers
(src/parcels/gpu/device/_device.py h2d / d2h, `_transfer_chunks`, src/parcels/kelp/run/_run.py user-kernel path) and
say whether their slot lists are strictly increasing.
**Files to read.** MERGE_SPEC v1.76 PW9, PW3, SB1, HD2, DS6; the files above; orchestra/perf/P5-PW9-soak-host-profile.md.
**Files you may write.** src/parcels/gpu/ only (not interfaces.py). No tests, bench, contracts.
**Tests that must pass on your branch** (`orchestra/bin/run python tests/check.py suite <s> --task P5-B3b`, `--gpu`
where needed; suites take the GPU lock themselves, never lock.py): gpu (incl. P5a G4.4b), stream (all pass except the
14 G5.7 F-B skips), kelpstep, runloop, output, harness (only the known P0 G0.1 timing test may fail).
**Attempt budget.** 5 failing runs with the same signature. **Dependencies.** main c24cfb8c (PW5 merged; PW3 gates may
still be running on it: if the conductor reports a PW5 revert, rebase on the revert). **Out of scope.** the built-in
lifetime (pending human), PW10, any other PW9 change, measurement (P5-P2b does BC13 and a soak-scenario timing).
**Rules.** One command per Bash call (no &&, ;, pipes, heredocs); files with Write / Edit only; Python via
orchestra/bin/run; never kill; a refused command: stop and report. Commit on your branch, no co-author trailers.
**Report.** Final message = section 8 report (branch, commit, the change and why it is result-neutral, callers'
ordering, suite results); saved as orchestra/reports/P5-B3b-numerics-engineer.md.
