# P3-T4c — test-engineer — Phase 3 test freeze (runloop, output, P3a files)

Goal: finish step 3. The runloop suite (P3-T4a), the output suite and P3a files (P3-T4b) and all three fixtures
(F-O, F-M, F-A; golden manifest frozen at e2d49750) exist. Contract text P3-T1f (D-079) is committed (61ce6ea3).
 1. Align tests with the final contract and fixtures: test_g32b_analytic.py against ~/data/golden/p3/analytic_sphere
    (closed_form lon with fac, lon_m, fac; PROVENANCE script sha256 rule of v1.43 vs oracle/p3_analytic_sphere.py and
    p3_analytic_stock.py at the commit), test_g32b_multistep_counts.py against p3/kelp_multistep (D-077: NaN at
    status 4), test_g32a_schema.py against p3/parcels_schema. Fixture-dependent tests must no longer skip.
 2. Fold in the conductor's answers to the P3-T4a / P3-T4b questions (listed below by the conductor when spawning).
 3. `orchestra/bin/run python tests/check.py stub-failures <suite>` for runloop, output, kelpstep, conversion: record
    class counts; refuse the freeze on any "other". Passes on merged Phase 2 code are allowed only for P3a tests with
    a stated reason.
 4. `check.py freeze-ids runloop output kelpstep conversion` (expected ids), then freeze the tests manifest
    (`python3 -I orchestra/bin/verify_manifests.py freeze tests`), then `verify_manifests.py check` must be clean.
 5. Harness suite still passes (`check.py suite harness`).
Files to read: orchestra/briefs/_common.md; orchestra/reports/P3-T4a-test-engineer.md, P3-T4b-test-engineer.md;
MERGE_SPEC.md v1.40, v1.43, v1.44; tolerances.yaml P3, P3a; DECISIONS D-076..D-08x; the tests named above;
~/data/golden/p3/*/PROVENANCE.json.
Files you may write: tests/contract/** (runloop, output, the P3a files), tests/contract/expected_ids/*.json,
tests/MANIFEST.sha256, ~/.orchestra-results/. Not conftest.py unless the conductor's answers say so.
Contract sections: v1.37 E5 (stub-failure classes, freeze refusal), v1.40, v1.43, v1.44.
Tests that must pass: harness 61/61 (or its new count if unchanged ids); verify_manifests check clean.
Attempt budget: 3 stub-failure runs per suite with distinct "other" failures.
Dependencies: P3-T4a, P3-T4b reports; e2d49750.
Out of scope: src/, fixtures, contract.
Report: final message (conductor saves orchestra/reports/P3-T4c-test-engineer.md): stub-failure record per suite,
expected ids per suite, freeze output, manifest check.
Git: do not commit. No Co-Authored-By trailers (CLAUDE.md). Literal absolute paths.

## Conductor answers (2026-11-28, item 2)
- P3-T4a Q1-Q10: D-086 (Q2-Q10 accepted as written). Q1: SL8 (3) restated by D-088, which matches test_g31_no_move as written.
- P3-T4b: D-089 (message regexes, the AU1 direct-import scan, K2 messages and the F-O copy method accepted). T = 0 pair: D-090
  (SC2 (1), SC4 (1) restated to (4, 0) at T = 0), which matches the tests as written. .gitignore now tracks tests/contract/output/.
- conftest.py MAY be edited for one thing only: classify a failure whose innermost frame is a compiled or third-party file (e.g.
  scipy/spatial/_ckdtree.pyx, resolved relative to the repo root by mistake) by the nearest frame in a tests/contract file or
  in src/, not as "other". Keep the pytest.fail wrapping in test_g32b_nonfinite if it stays correct. Re-run the harness suite
  after the edit (G0.1a evidence tests).
- OPEN-48 (human, pending): freeze test_g21a_math_mode as written. Its parallel=True scan fails on merged code until the human
  decides. If the decision amends AU1, a later re-freeze follows.
- Memory: runloop peaked at 6.4 GB on stubs. Run heavy suites one at a time through check.py only.
