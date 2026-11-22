# P2-T3 Phase 2 contract tests — test-engineer (sonnet, medium)
Brief: briefs/P2-T3-test-engineer-p2-tests.md · Main checkout (no worktree) · Commits: none
Cost: 396,796 tokens, 121 tool uses, 1820 s (conductor, from agent usage)
## Result
PARTIAL (as briefed) — all test files, the script copy and the stub-failure record done; NOT frozen (by instruction).
F-E missing at the time: 9 kelpstep tests fail on the missing file (FAIL, not skip).
## What changed
tests/contract/p2lib.py (fixture loaders, missing file = FAIL via need(); separation metric; Phase-1-composed
RecordVelocity (LRU 3); KELP blend; env/config/log helpers; node-source helpers; stock fieldset builder; scratch forcing
writer scratch_copy, sgrid_from_scratch, scratch_dir fixture).
kelpstep/ (136): test_g21_golden_content (7, golden_content), test_g21_bracket (15, time_bracket), test_g21_step_mesh
(17, step_mesh incl. R-007 point by the v1.12 rule and F-E elem0), test_g21_forcing (7, record_forcing),
test_g21_soa (7, soa_layout 1-5), test_g21_per_step (26, per_step: 11 hours, exact codes, max h/v <= 1e-6 m per
subset, elem-hint independence, refusals), test_g21_trajectory (9, trajectory_main/edge: 60 x 4 h via execute +
kelp_state, matched by time), test_g22_status (4, status_mapping vs F-E), test_g22_derivation (4, state_derivation +
AST scan), test_g23_user_script (7, user_script_diff + user_script_runs subprocess with both variables removed),
test_g23_run_config (26, run_config_resolver incl. execute cases a, b, b', c, "", keyless TOML, parity run),
test_g23_user_writes (7, user_writes 1-6); scripts/golden_parcels_kelp.py (one NAME token changed at line 48,
AdvectionRK4_3D -> AdvectionRK4_3D_KELP; sha256 5b9d2e50…9b01; stock sha256 recorded in the test
3f82c639df6e7d60046216c4d7e5f40939759c57bca395dc2016f68d239d0632).
conversion/ (+74): test_g11a_packed_refusal (20), test_g11a_north_edge_v_only (6), test_g11a_tsw_refusal (48).
wfield/ (+55): test_g14a_seam_fixw (16), test_g14a_dtypes (39).
Edited: conversion/test_g11_land_decoding.py docstring only (I1-1). tests/check.py unchanged (gates P2/P2a read the
groups with prefix filters; checked by reading).
## Tests
Stub-failure record (HEAD 056d009b31 + uncommitted work), via orchestra/bin/run python tests/check.py suite <s> --task P2-T3:
| Suite | Results JSON | Result | Elapsed |
|---|---|---|---|
| kelpstep | ~/.orchestra-results/kelpstep/20261122T113425983018Z-056d009b31-dirty-main.json | 10 passed, 126 failed (136) | 37.9 s |
| conversion | ~/.orchestra-results/conversion/20261122T113504698297Z-056d009b31-dirty-main.json | 93 passed, 68 failed (161) | 50.7 s |
| wfield | ~/.orchestra-results/wfield/20261122T113556600291Z-056d009b31-dirty-main.json | 45 passed, 39 failed (84) | 47.6 s |
P1 baseline still passes (conversion 87, wfield 29). kelpstep failures: 109 NotImplementedError, 9 missing F-E,
4 user_script_runs (no AdvectionRK4_3D_KELP export), 1 static scan (_run.py absent). Passing on stubs, explained:
golden_content 7 (golden check, no code), user_script 3 text tests. P2a tests passing on the Phase 1 implementation: 22
(north_edge_v_only 6, seam_fixw 16); scratch mutants killed: U last row exempt (1 fail), V first row exempt (1), U first
column exempt (1), FIXW zeroing only w[0] (8), FIXW as w - 1e-9 w[0] (8); third seam mutant (RESIDUAL zeroing w[0]) not
read. Debug mocks (scratch) exercised tsw (48), derivation table, soa (1)-(3), static scan with planted violations.
No flaky tests (two runs). Not exercised until implemented: trajectory, per_step, execute-level runs; runtimes unknown.
Expected ids if frozen now: kelpstep 136, conversion 161, wfield 84. verify_manifests: 38 expected pre-freeze problems.
## Attempts
kelpstep 3 of 5 (signature 821886ab2048; one aborted run); conversion, wfield 1 of 5 each in the final run.
## Contract issues
None blocking. Clarifications (D-054), conductor approved (D-060): (1) derive_parcels_state: OUTSIDE->OUTSIDE accepts
reasons 1, 2 only; NOT_RELEASED and BEACHED transitions need reason 0; only (2,2,0)->0 asserted for BEACHED;
(2) user_writes (5): retired slot keeps its id, live ids unique (re-release is Phase 3); (3) soa (2) FREE slots built by
resetting slot_state on a full SoA; (4) status_mapping S10 activation emulated in the test; (5) cases read from the
file, only >= 1 per row and >= 1 S3 asserted; (6) golden_content (4) checks the p0/kelp manifest entries.
Findings: user_writes (4) and S3 coverage need F-E's S3 case (now found, D-058); trajectory_main t = 0 vs KELP release
positions covered by soa (5) and per_step; F5 build-once counter not implemented (needs a run-path hook); P2a tests use
p2lib.need_p1() (missing P1 data = FAIL; old P1 tests still skip).
## Out of scope, noticed
Scratch mutation/mock plugins in the session scratchpad (mutplug/); oracle/ and ~/data/golden untouched.
