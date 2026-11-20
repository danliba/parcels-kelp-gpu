# P0-T1b Mesh tests for D-016 (deepest wet level) — test-engineer (sonnet, medium)
Brief: conductor message (D-016; mesh suite only, D-015) · Worktree branch: none (main checkout) · Commits: none (conductor commits)
Cost (conductor, from agent usage): 27,877 tokens · 10 tool uses · 155 s · model sonnet, effort medium

## Result
PASS — the two mesh tests follow the D-016 amendment; tests re-frozen (26 files); verify_manifests check OK.

## What changed
- tests/contract/mesh/test_g05b_schema.py::test_e3t_ps_finite_positive_and_bounded: mbathy > 49 at a derived wet column
  fails first with a clear message; mbathy < 49: e3t_ps <= e3t_1d[mbathy-1]*(1+1e-3) (unchanged); mbathy = 49: exact
  identity e3t_ps == hdepw - gdepw_1d[48] (float64, abs 0, rel 0; gdepw_1d[48] from raw gdepw_0 as independent reference).
  Properties: n_wet_columns, n_branch_mbathy_lt_49, n_branch_mbathy_eq_49, n_ps_above_bound_mbathy_lt_49,
  max_ratio_ps_over_e3t_1d_mbathy_lt_49, n_identity_violations_mbathy_eq_49, max_abs_deviation_identity_m.
- tests/contract/mesh/test_g05b_invariants.py::test_hdept_hdepw_brackets_raw_part: mbathy_raw > 49 fails; upper hdepw
  bracket for m < 49 only; m = 49 exact identity on raw e3t_ps / hdepw; lower and hdept brackets unchanged for all m;
  gdepw_1d[50] (gw51) and unused e1d removed. New violation keys hdepw_above_bottom_m_lt_49, e3t_ps_identity_m_eq_49;
  properties raw.n_m_lt_49, raw.n_m_eq_49, raw.max_identity_abs_dev_m, raw.max_hdepw_above_bottom_m_lt_49.
- tests/MANIFEST.sha256 regenerated. Not touched: p0lib, conftest, check.py, other tests. 2 files, +34 / -12.

## Tests
- `orchestra/bin/run python tests/check.py suite mesh --task P0-T1b --budget 5`: 13 skipped (derived data absent) —
  ~/.orchestra-results/mesh/20261120T211021509010Z-272439898b-dirty-main.json.
- Against the P0-T1 synthetic scratch mesh: both tests PASS. Derived: 120108 columns m < 49, 1882 m = 49, 0 bound
  violations (max ratio 1.0000000000000002), 0 identity violations (max dev 0.0 m). Raw: 120115 m < 49, 1882 m = 49, raw
  identity dev 0.0 m, max hdepw above gdepw[m] at m < 49 0.0 m. (Synthetic mesh is built from the raw zgr: shows tests
  and raw data agree, not evidence about the real adapter.)
- Not exercised: the mbathy > 49 failure branch (no such column exists; plain assert with message).

## Attempts
1 run, no failures.

## Contract issues
none

## Out of scope, noticed
Conductor note: 1882 mbathy = 49 columns here vs 1897 in the conductor's count on the full forcing box; the tests count
derived wet element columns (frame row/column and margins differ), so the numbers are not expected to match.

## Conductor check
git diff: only the two test files and tests/MANIFEST.sha256 changed by this task; the manifest differs from the previous
freeze only in the two D-016 contract files and these two tests; verify_manifests check OK -> within D-016, no stop.
