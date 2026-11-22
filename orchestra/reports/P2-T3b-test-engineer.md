# P2-T3b Phase 2 tests: F-E alignment and freeze — test-engineer (sonnet, medium)
Brief: briefs/P2-T3b-test-engineer-freeze.md · Main checkout · Commits: none (conductor commits step 3)
## Result
PASS — tests aligned with F-E as built and P2-T1e; stub-failure record taken; mutant 3 killed; ids frozen; manifests OK.
## What changed (tests/contract/** only)
- kelpstep/test_g22_status.py: S7 only ring points (elem0 >= 0) must stay unchanged and ALIVE; inland points any state
  (codes still compared with KELP); new test_s4_twins_start_like_their_s2_s3_originals; new
  test_open_edges_have_s2_cases_and_skips_are_recorded (info["skipped_edges"]); row-coverage test now runs the fork.
- kelpstep/test_g23_user_writes.py: s3_case() picks row "S3" explicitly.
- kelpstep/test_g21_step_mesh.py: F-E elem0: S7 holds ring (elem0 >= n_wet) and inland (-1); no other row has -1.
- kelpstep/test_g21_bracket.py: backward interpolated payload exactly (idx_a, idx_a, dt_to_next > 0); new
  test_backward_start_on_a_snapshot_names_idx_a_twice_but_keeps_idx_b (21 queries).
- p2lib.py: one docstring line.
## Tests (stubs, HEAD 014b62d046 + uncommitted work)
| Suite | Results JSON | Result |
|---|---|---|
| kelpstep | ~/.orchestra-results/kelpstep/20261122T122603264951Z-014b62d046-dirty-main.json | 10 pass, 129 fail (139) |
| conversion | ~/.orchestra-results/conversion/20261122T122615642152Z-014b62d046-dirty-main.json | 93 pass, 68 fail (161) |
| wfield | ~/.orchestra-results/wfield/20261122T122649569449Z-014b62d046-dirty-main.json | 45 pass, 39 fail (84) |
- P1 conversion 87 and wfield 29 pass; other passes are P2a tests met by Phase 1 code (conversion 6 north_edge_v_only,
  wfield 16 seam_fixw). kelpstep passes: 7 golden_content (fixture checks), 3 user_script text tests.
- kelpstep failures: NotImplementedError almost everywhere; 1 for _run.py absent, 4 for missing AdvectionRK4_3D_KELP
  export, a few stub assertion errors; none for a missing file/fixture. New tests all fail on stubs; deterministic (2 runs).
- Expected ids frozen: kelpstep 139, conversion 161, wfield 84 (tests/contract/expected_ids/).
- Mutant 3 (RESIDUAL zeroing w[0] in w_at_seam, scratch plugin outside repo): killed, 4 fail / 12 pass; unmutated 16/16.
## Attempts
2 of 5 per suite signature (stub runs).
## Contract issues
None beyond D-060, D-061.
## Out of scope, noticed
- oracle/_search_copy.tmp still untracked (human's removal).
- F5 build-once counter test not implemented (needs a run-path hook; noted in P2-T3).
- tests/check.py untouched.
## Manifests
verify_manifests freeze tests: 63 files; check: manifests OK (golden, tests, infra); conductor re-checked OK.
Cost: 74,829 tokens, 28 tool uses, 436 s (sonnet, medium).
