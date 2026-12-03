# P5-T4d — test-engineer (sonnet, medium) — Phase 5 step-3 final freeze (rewritten 2026-12-03, D-173)

**Status: READY once P5-T4b has returned and P5-T1i is committed (the conductor says so in the spawn prompt).**
- Work in the main checkout. No other agent is running. Do not commit.
- If a safety check or permission prompt refuses a command, do not rephrase or split it to get around the refusal.
  Stop that step and report the exact command and the reason given.

**Goal, in order.**
1. **Adjust tests to P5-T1i.** Read orchestra/reports/P5-T1i-architect.md and D-174. Adjust any test in
   tests/contract/{stream,kelpstep,output,runloop}/ whose reading the clarifications changed. List each change. If
   nothing changed, say so.
2. **Regression-lock proofs (D-173 (2)).** Every new test file with tests that PASS on main's stubs must be shown able
   to fail:
   - Break each such file once in scratch and record the failing test ids and messages. Examples: a reordered load
     list, a one-bit change in a scratch copy of a fixture, a patched function in a scratch conftest or wrapper.
   - Never change src/, golden data, or the frozen test files themselves.
   - An existing planted-defect self-test that covers the file counts; name it.
   - Files: P5-T4a's test_g51_ring_loads, test_g51_time_interp, test_g51_trajectory_wrap,
     test_g42b_reference_identity, test_g43a_dispatcher_options, test_g43a_ledger_scan, test_g44a_context_reset;
     P5-T4c's test_g32d_stock_row_groups; and any P5-T4b file with passing tests.
   - Table: file → method → failing ids → evidence file in /home/danliba/oracle-scratch/p5t4d/.
3. **Expected ids:** `orchestra/bin/run python tests/check.py freeze-ids` for kelpstep, output, runloop (D-173 (1):
   refused in P5-T4c, now yours), and for stream if step 1 changed ids. Show the diffs; expected additions are
   kelpstep +24, runloop +12, output +5, unless step 1 changed ids.
4. **Stub failures:** `check.py stub-failures` for stream, kelpstep, output, runloop. There must be no "other".
   Passing tests must be the regression locks covered in step 2. The two known failing stream tests (AC1 twin
   options, AC3 direct-reset frees) stay failing.
5. **Timing (D-173 (4)), on a quiet machine only:** check that no other check.py or bench process is running
   (`pgrep -f "[c]heck.py"`, `pgrep -f "[b]ench.py"`), then run the harness suite.
   - test_g01_timing must pass. If it fails on a quiet machine, report the numbers; do not change the test or the
     limit.
6. **Freeze:** `python3 -I orchestra/bin/verify_manifests.py freeze tests`, then `... check`, which must say
   "manifests OK".
7. **Gates:** `orchestra/bin/run python tests/check.py gates P5a`. Report every row. G0.1d must PASS; the others are
   expected to FAIL or be missing until BUILD.

**Files you may write.**
- The new Phase 5 test files and helpers in tests/contract/{stream,kelpstep,output,runloop}/ (step 1 only).
- tests/contract/expected_ids/*.json (via freeze-ids).
- tests/MANIFEST.sha256 (via freeze).
- Scratch: /home/danliba/oracle-scratch/p5t4d/.

**Attempt budget.** 3 runs per command; 5 failing runs per signature.
**Machine.** As in P5-T4a's brief, section "Machine". Never kill processes. Wait on PIDs or bracket patterns, and end
every wait loop when its job is done.

**Report.** Final message: step-1 changes; the step-2 table; expected-ids diffs; stub-failure tables; timing numbers;
freeze / check output (file count); gates P5a rows with results files. Saved as
orchestra/reports/P5-T4d-test-engineer.md.
