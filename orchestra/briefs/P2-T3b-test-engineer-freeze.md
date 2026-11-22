# P2-T3b Phase 2 tests: F-E alignment and freeze — test-engineer (sonnet, medium, maxTurns 80), main checkout
Context: P2-T3 wrote all tests (orchestra/reports/P2-T3-test-engineer.md) without freezing; F-E now exists and the p2
golden is frozen (orchestra/reports/P2-T2d-oracle-keeper.md). Contract amendments since P2-T3 started: P2-T1e
(orchestra/reports/P2-T1e-architect.md "Inputs changed ... Test-engineer": rows S1/S8 may hold S5/sweep candidates, S5
rows end at z == 0.0, info["skipped_edges"], backward on-snapshot idx_vel == idx_vel_next == idx_a). F-E as built: orchestra/reports/P2-T2d-oracle-keeper.md and
DECISIONS D-061 (S4 stored as twin cases with row "S4", same start as their S2/S3 originals; 108 cases; arrays
(108, 4) per step incl. t = 0; row S7 also holds 2 inland points whatever their outcome).
Do: (1) align test_g22_status.py, test_g23_user_writes.py, test_g21_step_mesh.py (F-E elem0) and test_g21_bracket.py
with F-E as built and with P2-T1e; (2) re-run kelpstep, conversion, wfield on the stubs: every test that needs F-E must
now FAIL for NotImplementedError / missing implementation (not for a missing file); record the results JSON paths and
counts; P1 conversion 87 and wfield 29 still pass; (3) check that the third seam mutant from P2-T3 (RESIDUAL zeroing
w[0]) is killed (scratch plugin outside the repo); (4) freeze: `/home/danliba/parcels-gpu/orchestra/bin/run python
tests/check.py freeze-ids kelpstep conversion wfield`, then `python3 -I /home/danliba/parcels-gpu/orchestra/bin/verify_manifests.py
freeze tests` and `... check` -> manifests OK (golden, tests, infra). Do not commit.
Standing rule D-054: pure clarifications — implement, list under "Clarifications (D-054)"; anything else: STOP.
Files to read: the three reports above; orchestra/contracts/MERGE_SPEC.md v1.12, v1.16, v1.28 F-E row; tolerances.yaml
P2.G2.2; /home/danliba/data/golden/p2/kelp_edge/PROVENANCE.json; tests/contract/kelpstep/*, tests/contract/p2lib.py.
Files you may write: tests/contract/**, tests/MANIFEST.sha256 (via freeze only).
Tests that must pass: stub record as above; verify_manifests check OK after freeze.
Attempt budget: 5 per failure signature. Dependencies: P2-T3, P2-T2d.
Report: final message -> orchestra/reports/P2-T3b-test-engineer.md: changes, stub-failure record, expected-id counts,
mutant result, manifests state.
