# P5-T3b — test-engineer (sonnet, medium) — step-3 re-freeze (part 1) and quiet re-measure of G0.1 timing

**Status: READY (2026-12-02).** Main checkout. Do not commit (the conductor commits). No other agent runs meanwhile;
the machine is quiet. Contract is committed through ab1cb592 (P5-T1e, P5-T1f).
1. Before freezing, on the quiet machine: `orchestra/bin/run python tests/check.py suite data` then
   `orchestra/bin/run python -m pytest -q -p no:cacheprovider tests/contract/harness/test_g01_timing.py` (or the
   harness suite, whichever the timing test needs) and record: warm data-suite time, the time of
   test_g02_golden_manifest alone (pytest --durations), cold vs warm if visible. Do not change the test or the limit.
2. `orchestra/bin/run python tests/check.py freeze-ids wfield` and `... freeze-ids harness` (new ids: P5-T2's 2 in
   test_g14b_fixw_month.py, P5-T3's 5 g01d ids); show the diff of the expected_ids files (only additions expected).
3. `python3 -I orchestra/bin/verify_manifests.py freeze tests`, then `... check` (must be clean).
4. `orchestra/bin/run python tests/check.py suite wfield` is NOT needed again unless the gate rejects old evidence;
   run `orchestra/bin/run python tests/check.py gates P4b` (G1.4b must PASS; if it asks for fresh evidence at the new
   commit, run the wfield suite under `systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python tests/check.py suite wfield`, heavy).
5. `orchestra/bin/run python tests/check.py gates P0` (report every row; G0.1 timing may still fail: report numbers).
   `... gates P5a`: G0.1d must PASS; other rows as expected missing.
Note: the evidence must be on a committed tree; if a gate rejects "dirty" evidence, stop after step 3 and say so (the
conductor commits, then you run steps 4-5).
**Files you may write.** tests/contract/expected_ids/wfield.json, harness.json (via freeze-ids); tests/MANIFEST.sha256
(via freeze). Nothing else. **Attempt budget.** 3 runs per command. Never kill processes.
**Report.** Final message: timings of step 1, expected_ids diffs, freeze / check output, gates outputs with results
files. Hand it back once.
