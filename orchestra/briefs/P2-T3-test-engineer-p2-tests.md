# P2-T3 Phase 2 contract tests — test-engineer (sonnet, medium, maxTurns 120), main checkout
Goal: write the contract tests for gates.yaml P2 (G2.1, G2.2, G2.3; suite kelpstep) and P2a (G1.1a conversion, G1.4a
wfield) of the approved contract (D-052), against the interface stubs and the p2 fixtures; show every new test FAILS on
the stubs; freeze expected ids and the tests manifest. Do not commit.
Files (names fixed by gates.yaml P2 / P2a; one file per prefix, every prefix must exist):
- tests/contract/kelpstep/: test_g21_golden_content.py, test_g21_bracket.py, test_g21_step_mesh.py, test_g21_forcing.py,
  test_g21_soa.py, test_g21_per_step.py, test_g21_trajectory.py, test_g22_status.py, test_g22_derivation.py,
  test_g23_user_script.py, test_g23_run_config.py, test_g23_user_writes.py, and the script copy
  tests/contract/kelpstep/scripts/golden_parcels_kelp.py (oracle/golden_parcels.py with exactly one NAME token changed:
  the kernel -> AdvectionRK4_3D_KELP; MERGE_SPEC v1.29 D1-D5). Each test covers the tolerances.yaml P2 entry the
  MERGE_SPEC v1.31 gate map assigns to it (golden_content, time_bracket, step_mesh, record_forcing, soa_layout,
  per_step, trajectory_main, trajectory_edge, status_mapping, state_derivation, user_script_diff, user_script_runs,
  run_config_resolver incl. the UNSET-env case -> (CONTINUITY, FIXW) and no error (D-052 addition 1), user_writes).
  Every KELP comparison sets continuity + residual explicitly (W8). Fixtures: ~/data/golden/p2 (P2-T2 report) and the
  p0 golden; overridable root as p1lib (ORCHESTRA_GOLDEN).
- tests/contract/conversion/: test_g11a_packed_refusal.py, test_g11a_north_edge_v_only.py, test_g11a_tsw_refusal.py
  (P2a.G1.1a entries). tests/contract/wfield/: test_g14a_seam_fixw.py, test_g14a_dtypes.py (P2a.G1.4a entries).
  Details: orchestra/reports/P2-T1a-architect.md "Test-engineer inputs" and the tolerances entries.
- I1-1: fix the stale "CONTRACT ISSUE" docstring in tests/contract/conversion/test_g11_land_decoding.py:125-127 (text
  only; no test logic change).
Imports: plain `import parcels.kelp.run.interfaces`, `parcels.gpu.step.interfaces` etc. — never importorskip (MERGE_SPEC
v1.27 binding rules: a binding ImportError must FAIL). Never import kelp (KELP values come from fixtures only). Shared
helpers in a tests/contract/p2lib.py. Keep each suite's runtime reported; G2.1 trajectory (10k x 10 days) may be the
long one: report it, and state in the report if any suite exceeds 10 min.
Stub-failure record (ORCHESTRA.md section 5 step 3): run kelpstep, conversion and wfield on the stubs; every NEW test
must FAIL (NotImplementedError / binding error counts as FAIL; a SKIP or a PASS on the stubs is a defect: fix it or
explain it; note G2.3 user_script_diff is a pure text test and may pass on the stubs — explain it if so). The existing
P1 conversion 87 and wfield 29 tests must still PASS. Record results JSON paths and counts.
check.py: `gates P2` and `gates P2a` must run the right suites; extend check.py only if needed (command line stable).
Freeze: `orchestra/bin/run python tests/check.py freeze-ids` (kelpstep, conversion, wfield; others unchanged), then
`python3 -I /home/danliba/parcels-gpu/orchestra/bin/verify_manifests.py freeze tests` and `... check` -> manifests OK.
Use literal absolute paths in Bash commands that write files.
Files to read: orchestra/briefs/_common.md; orchestra/contracts/MERGE_SPEC.md v1.5 W8-W11, v1.7 L3/L5, v1.12-v1.16,
v1.22-v1.31; tolerances.yaml P2, P2a; gates.yaml header, P2, P2a; orchestra/reports/P2-T1a-architect.md,
P2-T1b-architect.md, P2-T1c-architect.md, P2-T2-oracle-keeper.md; src/parcels/kelp/run/interfaces.py,
src/parcels/gpu/step/interfaces.py, src/parcels/{kelp,gpu}/interfaces.py; tests/check.py; tests/contract/p1lib.py,
conftest.py; oracle/golden_parcels.py.
Files you may write: tests/contract/** (new suite, new files, p2lib.py, expected_ids, the I1-1 docstring),
tests/check.py (only if needed), tests/MANIFEST.sha256 (via freeze only).
Tests that must pass: on the stubs every new test FAILS (exceptions explained); P1 conversion/wfield still pass;
verify_manifests check OK after freeze.
Attempt budget: 5 per failure signature. Dependencies: P2-T1c (contract final), P2-T2 (fixtures, golden frozen).
Out of scope: implementations; any contract or tolerance change (a contract gap: STOP and report; the human must be
asked for every contract change, D-048).
Report: final message -> orchestra/reports/P2-T3-test-engineer.md (conductor saves): tests per file with the entry
each covers, stub-failure record, expected-id counts per suite, timings, findings, manifests state.
