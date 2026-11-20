# P0-T1 Harness, data and mesh tests — test-engineer (sonnet, medium), two sessions
Brief: briefs/P0-T1-test-engineer-harness-tests.md · Worktree branch: none (main checkout) · Commits: none (conductor commits)
Cost (conductor, from agent usage): session 1 219,919 tokens · 65 tool uses · 1974 s (hit maxTurns 60, no report);
session 2 117,454 tokens · 43 tool uses · 1241 s. Total 337,373 tokens · 108 tool uses · 3215 s. Model sonnet, effort medium.

## Result
PASS with contract issues — tests written and frozen (tests/MANIFEST.sha256, 26 files; verify_manifests check OK).
Two approved G0.5b checks fail on the raw GLORYS mesh itself (deepest partial cells); human decision needed (below).

## What changed
- tests/check.py: results JSON records `kexpr` and `dataset`; `gates` ignores -k / non-default-dataset results and re-runs;
  per-test properties and skip reasons merged into the results JSON under "extra". CLI unchanged; nothing loosened.
- tests/contract/conftest.py (incl. session fixture `fixw` running oracle/fixw_mesh.py once via run-oracle),
  tests/contract/p0lib.py (paths via ORCHESTRA_RAW / ORCHESTRA_DERIVED / ORCHESTRA_GOLDEN / ORCHESTRA_P0_DATASET; crop
  helpers, R, sample_points, assert_exact, assert_within, stats, decode_fill), tests/contract/kelp_dump.py.
- harness/: test_g01_results_written, test_g01_timing, test_g04_guard_selftest, test_g04_manifest_planted,
  test_g04_protected_writes, test_g06_locks, test_g07_import_isolation.
- data/: test_g02_golden_exists, test_g02_golden_manifest, test_g05_crop_rule, test_g05_provenance, test_g05_mesh_kelp,
  test_g05_forcing_kelp, test_g05_forcing_raw, test_g05_masks.
- mesh/: test_g05b_schema, test_g05b_fixw, test_g05b_faces, test_g05b_invariants.
- Session-2 fixes: raw land fill 9.96921e36 decoded to NaN (`decode_fill`, as xarray and KELP do; removed 1.78 M false
  mask mismatches); run-oracle fixtures run with cwd=REPO; KELP's layout label has no word "regional", so the load test
  asserts "no fold", no halo, no periodicity and "joined" in "no fold; unjoined raster edges (open where wet): S, N, E, W".

## Tests
- harness: 45/45 PASS in 241 s — ~/.orchestra-results/harness/20261120T203714297699Z-95a86d0b57-dirty-main.json
- data: 4 passed, 31 skipped — .../data/20261120T204121513234Z-95a86d0b57-dirty-main.json
- mesh: 13 skipped — .../mesh/20261120T204139073226Z-95a86d0b57-dirty-main.json
- Skip reasons: "derived data (data-clerk P0-T5) not present yet: <path>"; golden parcels/kelp: "golden set not produced yet".
- `check.py gates P0` -> ~/.orchestra-results/gates-P0-95a86d0b57.json: PASS G0.1, G0.4, G0.6, G0.7; FAIL G0.2, G0.5,
  G0.5b (skips count as not passed; data absent — expected).
- Self-validation (scratch only, not a deliverable): a throwaway synthetic adapter (scratchpad synth_mesh.py,
  synth_forcing.py) run with ORCHESTRA_DERIVED -> fixw fixture, KELP dump, masks and forcing tests run end to end and pass;
  the synthetic mesh (raw e3t_ps copied as the contract says) loads in KELP without refusal. Not exercised: M31, piece,
  PROVENANCE/MANIFEST tests, two schema attribute tests.

### Test node ids per gate (tests/contract/...)
G0.1 harness/test_g01_timing.py::test_suite_under_limit_warm[harness|data|mesh], harness/test_g01_results_written.py ·
G0.2 data/test_g02_golden_exists.py, data/test_g02_golden_manifest.py · G0.4 harness/test_g04_{guard_selftest,
manifest_planted,protected_writes}.py · G0.6 harness/test_g06_locks.py · G0.7 harness/test_g07_import_isolation.py ·
G0.5 data/test_g05_{crop_rule,provenance,mesh_kelp,forcing_kelp,forcing_raw,masks}.py · G0.5b mesh/test_g05b_{schema,
fixw,faces,invariants}.py (individual node ids in the agent's final message, kept in the conductor's transcript).

## Attempts
Under budget (5); no repeated failure signature.

## Contract issues
At 1213 Peru-crop columns with mbathy = 49 (deep SW corner, ~29.95°S 72.5°W) raw e3t_ps is up to 2.02 x e3t_1d[48]
(e.g. 803 m vs 447.6 m) and hdepw exceeds gdepw_1d[49] (5856 vs 5500 m):
1. tolerances P0.G0.5b schema bound `e3t_ps <= e3t_1d[mbathy-1]*(1+1e-3)` fails (test_e3t_ps_finite_positive_and_bounded).
2. P0.G0.5b hdept_hdepw_brackets `hdepw <= gdepw_1d[m] + s` fails at 1207 columns, all m = 49, max excess 458 m
   (test_hdept_hdepw_brackets_raw_part).
3. KELP accepted the synthetic mesh, so KELP itself is not the blocker. Tests were not loosened.
Conductor evidence (raw zgr, 2026-11-20): global max mbathy = 49 (NEMO: level jpk = 50 is always land); at all 1897
mbathy = 49 crop columns e3t_ps == hdepw - gdepw_0[48] exactly (0 m); at mbathy < 49 the ratio is <= 1.0 and
|e3t_ps - (hdepw - gdepw_0[m-1])| <= 0.082 m. The deepest wet cell is stretched to the true bathymetry: a NEMO convention,
not a data error.

## Out of scope, noticed
M31/piece/PROVENANCE paths verified only for syntax and skip behaviour until the derived data exist.
