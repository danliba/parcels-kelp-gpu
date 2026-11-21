# P1-T3 Phase 1 contract tests — test-engineer (sonnet, medium), main checkout
Goal: write the Phase 1 contract tests for the P gates of contract v1 (approved, D-042), against the interface stubs and
the Phase 1 fixtures; show they FAIL or SKIP on the stubs; freeze expected ids and the tests manifest. Do not commit.
Suites and files (names fixed by orchestra/contracts/gates.yaml P1; one file per prefix, every prefix must exist):
- tests/contract/conversion/ (G1.1): test_g11_index_mapping.py, test_g11_face_fluxes.py, test_g11_cell_volumes.py,
  test_g11_land_decoding.py, test_g11_layout.py — tolerances P1.G1.1 index_mapping, face_fluxes, cell_volumes,
  land_decoding, layout_refusal (exact, full raster, subsets of MERGE_SPEC section 8 counted separately in the results
  "extra"); against src/parcels/kelp/interfaces.py and ~/data/golden/p1/kelp_reader/*.npz. Include the cell-level test
  ideas of MERGE_SPEC v1.1, v1.2 (incl. pinning which U indices stock CGrid_Velocity reads for node-cell (yi, xi);
  expected U[yi+1, xi], U[yi+1, xi+1]; a different result is a finding, report it), v1.6 (cell_volumes proves the raw
  zgr file is never opened), v1.7 (synthetic and planted-value cases in a scratch copy).
- tests/contract/wfield/ (G1.4): test_g14_continuity_w.py, test_g14_surface_floor.py, test_g14_linear.py,
  test_g14_fixw_day.py — tolerances P1.G1.4 continuity_w, surface_and_floor_zero, correction_linear,
  fixw_reproduction_day, as amended by P1-T1c (orchestra/reports/P1-T1c-architect.md "Inputs changed": true-floor exact
  checks for column_depth / interface_depth / w_at_seam over all four WSource x WSurface combinations, partial_bottom
  columns counted separately; fixw_reproduce at k = 0 only in surface_floor; linear uses interface_depth/column_depth as
  d, H; fixw_day compares at wet points, reports floor values ungated; first check depthw[0] == 0); against
  src/parcels/gpu/interfaces.py and ~/data/golden/p1/{kelp_reader,fixw}/. Optional: surface_fix raises ValueError on
  d[nlev] != H (D-044).
- Also apply P1-T1d (orchestra/reports/P1-T1d-architect.md "Inputs changed", D-045): Fix_W uses z = -depthw_ps;
  test_g14_fixw_day computes depthw_ps = fixw_depthw_ps(...) and H = fixw_h_bottom(...) from the derived mesh and calls
  fixw_reproduce(w_dec, depthw_ps, H, mbathy_raw); the golden's depthw is not an input; compare only k < mbathy_raw at
  mbathy_raw > 0 (golden W_fixed/W_eta are NaN elsewhere, as written); report floor values (0 non-zero expected) and the
  count of wet columns with depthw_ps[m] == H bitwise (121,997 expected); test_g14_surface_floor's precondition is
  depthw_ps[0] == 0 at every column (replaces "depthw[0] == 0" above).
- Do NOT create tests/contract/wfield/test_g14b_fixw_month.py (P4b, after the Phase 4 gate, D-027).
- G1.2 = existing tests/contract/data/test_g05_mesh_kelp.py: no new test.
- G1.3, G1.5 are report gates: no tests here.
Shared helpers: a tests/contract/p1lib.py (fixture paths with the default root ~/data/golden/p1 overridable by
ORCHESTRA_GOLDEN like p0lib; loaders; subset counts into the results "extra"). Tests import only public interfaces
(parcels.kelp.interfaces, parcels.gpu.interfaces and later their implementations through those names), never kelp (KELP
values come from fixtures only). Keep each suite well under 60 s on the full Peru crop (report timings).
Stub-failure record (ORCHESTRA.md section 5 step 3): run both suites on the stubs; every new test must FAIL or SKIP
(NotImplementedError counts as FAIL; a test that PASSES on the stubs is a defect: fix it or explain it). Record the
results JSON paths and counts.
check.py: make sure `gates P4b` treats the absent G1.4b file correctly (gate FAIL "missing", no crash) and `gates P1`
runs the new suites; extend check.py only if needed (command line stable).
Freeze: `orchestra/bin/run python tests/check.py freeze-ids` (all suites: conversion, wfield, and re-freeze harness,
data, mesh since tests/conftest.py and pyproject.toml are now in the tests scope, f4330f1a), then
`python3 -I orchestra/bin/verify_manifests.py freeze tests` and `... check` -> manifests OK. Then re-run harness, data,
mesh once (no regressions; data still 35/35 with the new tests manifest) and report.
Use literal absolute paths in Bash commands that write files.
Files to read: orchestra/briefs/_common.md; orchestra/contracts/MERGE_SPEC.md v1.0-v1.9 and section 8;
tolerances.yaml P1 and P4b; gates.yaml header and P1/P4b; orchestra/reports/P1-T1a-architect.md ("Inputs for the
test-engineer"), P1-T1c-architect.md ("Inputs changed"); orchestra/reports/P1-T2-oracle-keeper.md (fixture files,
shapes, OPEN-4 answers); src/parcels/kelp/interfaces.py, src/parcels/gpu/interfaces.py; tests/check.py;
tests/contract/p0lib.py (sample_points :279, decode_fill :360); tests/contract/conftest.py; src/parcels/interpolators/
_xinterpolators.py:194-260 and src/parcels/convert.py:296-420 (public behaviour of stock CGrid_Velocity / nemo_to_sgrid).
Files you may write: tests/contract/** (new suites, p1lib.py, expected_ids), tests/check.py (only if needed),
tests/MANIFEST.sha256 (via freeze only).
Tests that must pass: on the stubs, every new test FAILS or SKIPS; harness/data/mesh unchanged and passing;
verify_manifests check OK after freeze (golden scope included).
Attempt budget: 5 per failure signature. Dependencies: P1-T1c (contract final), P1-T2 (fixtures, golden manifest frozen).
Out of scope: implementations (src/ other than reading the stubs); G1.3/G1.5 report generation; Phase 2 tests;
any contract or tolerance change (a contract gap: stop and report).
Report path: final message -> orchestra/reports/P1-T3-test-engineer.md (conductor saves): tests per file with the
tolerance entry each covers, stub-failure record, expected-id counts per suite, timings, findings (e.g. the
CGrid_Velocity index pin), manifests state.
