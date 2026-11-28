# P3-T4c2 — test-engineer — resume of the Phase 3 test freeze (P3-T4c died with the session) + AU1 (D-091)

Read first: orchestra/briefs/P3-T4c-test-engineer-freeze.md (the original brief and the conductor answers still apply,
except the OPEN-48 line, which D-091 replaces).

State found by the conductor (2026-11-28, uncommitted in the main checkout at b3377a8e):
- done: stub-failure runs for runloop, output, conversion, kelpstep (~/.orchestra-results/<suite>/, 2026-11-28
  19:07-19:35 UTC); tests/contract/expected_ids/{conversion,kelpstep}.json modified, {runloop,output}.json new;
  tests/contract/conftest.py `_repo_rel` edit (compiled / third-party frames); harness suite run after it, exit 0
  (harness/20261128T195235493224Z-b3377a8ec4-dirty-main.json).
- NOT done: tests manifest freeze; `verify_manifests.py check` fails with 36 "not in manifest" (new runloop/output files).
- The P3-T4c report was lost.

Tasks
1. Check, do not redo: confirm the recorded stub-failure results match the current test files (no "other" class; the
   conftest edit came after some of them — re-run `check.py stub-failures` only for a suite whose record predates a change
   that affects its classification). Check the four expected_ids files against `check.py freeze-ids` output.
2. D-091 (after P3-T1i, the contract text): amend kelpstep/test_g21a_math_mode.py per the new AU1 text: (c1) allow-list
   scan with accumulator / reduction-call / float-atomic checks and both planted self-tests; add the (c2) thread-count test
   in the file and quantity P3-T1i named (bitwise per_step subset at NUMBA_NUM_THREADS = 1 vs default, separate processes).
   On merged code both must pass; on stubs record their class. Update kelpstep expected ids.
3. Freeze: `check.py freeze-ids runloop output kelpstep conversion`, then
   `python3 -I orchestra/bin/verify_manifests.py freeze tests`, then `verify_manifests.py check` must be clean.
4. `check.py suite harness` passes.
Memory: runloop peaked at 6.4 GB on stubs. Run heavy suites one at a time through check.py only, nothing else running.
Files you may write: as in P3-T4c, plus kelpstep/test_g21a_math_mode.py and the new (c2) test file.
Attempt budget: 3 stub-failure runs per suite with distinct "other" failures.
Dependencies: P3-T1i done (contract text for D-091).
Out of scope: src/, fixtures, contract.
Report: final message (conductor saves orchestra/reports/P3-T4c-test-engineer.md): what was reused vs re-run, stub-failure
record per suite, expected ids per suite, the D-091 test changes, freeze output, manifest check.
Git: do not commit. No Co-Authored-By trailers (CLAUDE.md). Literal absolute paths.
