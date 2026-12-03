# P5-T4d — test-engineer (sonnet, medium) — Phase 5 step-3 final freeze

**Status: READY once P5-T4a, P5-T4b and P5-T4c are committed.**
- Work in the main checkout. No other agent is running. Do not commit.

**Goal.**
1. `orchestra/bin/run python tests/check.py stub-failures` for stream, kelpstep, output, runloop: confirm the tables
   from the P5-T4a / b / c reports, with no "other" category. Report any difference.
2. `python3 -I orchestra/bin/verify_manifests.py freeze tests`, then `... check`. It must report "manifests OK".
3. `orchestra/bin/run python tests/check.py gates P5a`:
   - G0.1d must PASS;
   - the other rows are expected to FAIL or be missing until BUILD;
   - report every row.

**Files you may write.** tests/MANIFEST.sha256 (via freeze). Nothing else.
**Attempt budget.** 3 runs per command.
**Machine.** As in P5-T4a's brief. Never kill processes.

**Report.** Final message: stub-failure tables, freeze / check output (file count), gates P5a rows with results files.
Saved as orchestra/reports/P5-T4d-test-engineer.md.
