# P5-T4q — test-engineer — G0.1[data] timing investigation (D-221)
**Goal.** Find why the data suite's G0.1 run takes ~100-120 s against the 60 s limit (main 0000000316: warm 100.6 s,
cold 116.0 s; reader-fix candidate 0000000308: warm 121.8 s, cold 112.5 s). Report which tests / fixtures take the time
(pytest --durations on the data suite), since when (compare with the last passing G0.1 result in
~/.orchestra-results/harness/), and the cause. Run a few ALTERNATED timings, main vs the reader fix (after the merge:
main vs the pre-merge commit 8e35a230, in a scratch worktree), at least 3 pairs, to confirm the fix adds no time. The
60 s limit stays: do not change it, any tolerance or any test. If a fix in tests/ is needed, propose it in the report
and stop (the conductor asks the human).
**Files to read.** tests/contract/harness/test_g01_timing.py, tests/check.py (read), tests/contract/data/**, harness
results history, MERGE_SPEC G0.1 row. **Files you may write.** Your report only, scratch files in your scratchpad.
**Tests that must pass.** None (investigation). Heavy runs one at a time via orchestra/bin/run python tests/check.py
under the machine lock (ORCHESTRA_LOCK_TIMEOUT=21600). One plain command per Bash call. No git reset / stash.
**Attempt budget.** 2 h wall. **Dependencies.** B4 merge commit. **Out of scope.** Any edit outside your report.
**Report.** orchestra/reports/P5-T4q-test-engineer.md: durations table, alternated timings, cause, proposed fix.
