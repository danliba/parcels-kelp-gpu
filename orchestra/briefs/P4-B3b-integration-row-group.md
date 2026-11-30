# P4-B3b — integration-engineer (sonnet, high) — one row group per ParticleFile write (O1); merge-check suites for B3 (D-140)

**Where (D-129).** In your own worktree, FIRST `git merge --no-ff worktree-agent-a7805ba4b30b5347a` (P4-B3, 2cf61261).
Conflicts: stop and report. Commit the merge.
**Goal.**
1. MERGE_SPEC O1 (orchestra/contracts/MERGE_SPEC.md:2023): "one row group per write". src/parcels/_core/particlefile.py:207
   calls `self._writer.write_table(pa.table(columns))`, so pyarrow splits writes above 1,048,576 rows (GS1 writes
   1,048,576 + 951,424). Pass `row_group_size` so every write is exactly one row group (also a write of 0 rows must keep
   today's behaviour; check what the stock path does with empty writes). Stock and KELP paths share this class (O1).
   Commit.
2. Run the merge-check suites, one at a time, each under the memory cap:
   `systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python tests/check.py suite <name> --task P4-B3b`
   for output, runloop, kelpstep; and `orchestra/bin/run python tests/check.py suite gpu --gpu --task P4-B3b` ONCE.
   Expected: output 80/80, runloop 116/116, kelpstep 218/218; gpu: seq 68's 253 plus test_g44_vram::test_gs1 = 254,
   remaining failures only OPEN-75, -76, -78, -79, -80 (g45_jit su1 x2), -81 (lt1 72 steps, tm3 x2).
**Files to read.** particlefile.py around :150-215; O1 / O5 rows; tests/contract/gpu/_gs1_child.py and test_g44_vram.py
(read only); orchestra/reports/P4-B3-integration-engineer.md.
**Files you may write.** src/parcels/_core/particlefile.py only.
**Commands.** P4-B3's own runloop run may still be running in its worktree: wait for the locks; never kill processes.
One GPU or heavy run at a time; Python only via orchestra/bin/run; no `gates`.
**Turn plan.** ~30 turns. **Attempt budget.** 5 failing runs per signature.
**Out of scope.** OPEN-80 / OPEN-81 items; tests; contracts; orchestra/bin.
**Commits.** On your branch. No Co-Authored-By trailer.
**Report.** Final message (ORCHESTRA section 8): commit, branch, the change, results files and counts of all four suites,
remaining failures with owner. Hand it back exactly once.
