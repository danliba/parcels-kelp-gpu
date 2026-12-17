# P6-T2c DRAFT biogpu tests (G6.5 except temperature, G6.10, G6.7) — test-engineer (sonnet)
Brief: briefs/P6-T2c-test-engineer-biogpu.md · Main checkout · Commit: conductor (drafts, no freeze)

## Result
DONE in two runs. The first run wrote all the files and was then stopped by the API usage limit with no report.
Suite biogpu on the stubs: 33 tests, 29 failed, 4 skipped. Classes: stub 17, assert 12, code 0, other 0. 0 passed on
the stubs; no collection errors. Results: biogpu/0000000038 at 1169dfb7. 2 of 5 stub-failure runs used.
- Run 1 had 1 "other": a ModuleNotFoundError in test_g65_kernel's source scan. It now becomes pytest.fail.
- The 12 asserts:
  - 5 G6.10: F-OFF r2 is not present yet;
  - 7 G6.5 kernel: no hooked kernel exists and the plan has no `biology` keyword yet.
- The 4 skips are the G6.7 tests: F-PROTO is made at BUILD task 6, after Exp A/B is defined.

## Files (tests/contract/biogpu/)
_bglib.py, conftest.py (refuses to import without ORCHESTRA_GPU_LOCK=held), scripts/run_child.py, test_g610_biology_off.py,
test_g65_growth_lethal_bitwise.py, test_g65_kernel.py, test_g65_migration_bitwise.py, test_g65_random_walk_bitwise.py,
test_g67_prototype_replay.py, test_g67_restart.py.
- FOFF_ROOT = staging biology_off_r2, set in one place. foff_problems() lists what is missing, and the test fails with
  an assertion, not a crash.
- Neutral settings: C1 = C2 = 0, seed 20131001, W10 10k, 72 steps of 1200 s, depths 10 / 30 m.
- Tolerances are read only through _biolib.tolerance.

## F-OFF r2 layout the tests ASSUME (to reconcile with P6-O4's output)
- The old layout: <cpu|cuda>_run1/{A,B,C}_call0.parquet, A_s72.npz, B_s36.npz, C_s72.npz, B_ckpt.npz, the info files.
- PLUS release.npz (lon, lat, z, t_release_s in id order).
- PLUS PROVENANCE.json with n_w10, n_fe, n_arrivals, n_arrivals_in_dry_ring (≥ 50) and n_s7_in_dry_ring (≥ 3).
After P6-O4 the conductor reconciles: either the oracle-keeper adds these files or the tests follow what it wrote.

## Contract gaps (for the architect / CP2)
- **G-2:** random-walk draws are keyed by particle_id, so a permuted release changes the draws. The "permuted rerun"
  entry (G6.7 prototype_rerun_permuted) needs a slot shuffle that keeps the ids, and no public API for that is named.
- **G-3:** BioCapture is named inside BiologyLaunch, but no run-path switch turns it on. The G6.7 replay driver is a
  specification to be finished at BUILD task 6.
- The F-PROTO layout (release.npz, scenario.json, PROVENANCE.json) is assumed; BUILD task 6 must match it.
- Not re-read by the continuation: the three G6.5 bitwise files and run_child.py. They only collect and fail on the stubs.

## Guard exceptions
None.
Cost: first run usage not returned (stopped by the API usage limit); continuation 58,750 tokens, 16 tool uses, 281.2 s (agent usage).
