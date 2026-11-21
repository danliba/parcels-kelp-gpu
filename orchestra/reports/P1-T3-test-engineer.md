# P1-T3 Phase 1 contract tests — test-engineer (sonnet, medium)
Brief: briefs/P1-T3-test-engineer-p1-tests.md · Main checkout · Commits: with the step-3 bundle
Cost: 244,858 tokens, 57 tool uses, 1,319 s (conductor, from agent usage)
## Result
PASS — 110 new tests (conversion 81, wfield 29); all 110 FAIL on the stubs (NotImplementedError, checked with
--tb=line); expected ids frozen for 5 suites; tests manifest frozen (43 files); manifests OK; harness 52/52, data 35/35,
mesh 13/13 after the freeze. One contract issue (L3 vs H6, north edge) -> D-046.
## What changed
tests/contract/p1lib.py; conversion/test_g11_{index_mapping (9), face_fluxes (8), cell_volumes (18), land_decoding (26),
layout (4)}.py; wfield/test_g14_{continuity_w (8), surface_floor (11), linear (4), fixw_day (6)}.py;
expected_ids/{conversion,wfield}.json (81, 29; harness 52, data 35, mesh 13 re-frozen unchanged); tests/MANIFEST.sha256.
No check.py change. test_g14b not created. Tests import parcels.kelp.interfaces / parcels.gpu.interfaces and call the
functions on those modules (pytest.importorskip).
Coverage highlights: full-raster exact gating with section-8 subsets reported; SGRID coded-field test via nemo_to_sgrid;
stock CGrid_Velocity pin; raw zgr never opened (openers patched, HOME/ORCHESTRA_RAW emptied); land decoding synthetic,
25 inf/±1e31/5e36 cases, raw fill count 1,784,545 per variable; layout refusal (Iperio/Jperio/NFold); continuity W
bit-exact (f8) and f4 vs w_vd; true-floor checks over all 4 WSource x WSurface; correction_linear rel 8.9e-16 x |c[0]|;
fixw_day in the D-045 form (depthw_ps from fixw_depthw_ps, wet points only, floor values reported); D-044 ValueError test.
## Tests
- Stub runs: conversion ~/.orchestra-results/conversion/20261121T213823909796Z-f1eddeef56-dirty-main.json 0/81 (2.1 s);
  wfield ~/.orchestra-results/wfield/20261121T213828861962Z-f1eddeef56-dirty-main.json 0/29 (4.2 s).
- Dry run against a throwaway implementation in the scratchpad (never in src/, not frozen): 81/81 and 29/29 pass; fixw 0
  differing points; 9 mutants (index offset, u*(e2u*e3u), d[nlev] = zw[nlev], H without partial cell, shifted SGRID U,
  frame nlev not zeroed, no raise on inf/1e31, depthw_ps from 1-D depthw, 1e-9 non-linear correction) each caught.
  Timings with it: conversion 16.6 s, wfield 32 s cold.
- gates P4b: G1.4b FAIL missing test_g14b (no crash). gates P1 at f1eddeef56: G1.1 FAIL (stubs), G1.2 PASS, G1.3/G1.5
  REPORT, G1.4 FAIL (stubs); ~/.orchestra-results/gates-P1-f1eddeef56.json.
- Post-freeze: harness 52/52 (104 s), data 35/35 (51 s cold), mesh 13/13 (7 s).
## Attempts
Signatures 3d3e711ed1e6 (conversion) 3/5, 580622be3d7b (wfield) 2/5 (test-building iterations on the stubs).
## Contract issues
- L3 vs H6 (north edge): W10 V files hold raw NaN at 42 north-edge faces V[k, ny-1, i] (33 columns, records 0 and 10)
  where H6 gives k < face level; KELP/fixture give 0.0; L3 read literally raises, contradicting G1.1 face_fluxes. Tests
  plant markers at interior faces and require the unedited real record not to raise -> D-046, P1-T1e.
- Land/below-floor values of e3b, e3u, e3v: fixture holds KELP's values (e.g. e3b = 249.65 at land (0,0)); contract
  has no formula; tests gate every point (n_fail_wet and n_fail_land_or_below_floor recorded) -> P1-T1e states it.
- w_from_continuity docstring ambiguous (cumsum(div)/area vs cumsum(div/area)); fixture: reverse cumsum first, then
  divide, is bit-exact -> P1-T1e.
- L3 planted markers at wet T/W points: no Phase 1 interface can check them (decode_land has no mesh); only U/V tested.
- L3 message: tests check variable name and k, j, i substrings, not the record.
- Assumed face_velocities_from_sgrid indexes the nemo_to_sgrid `time` dim with `record` and the dataset has depthw.
- Implementation module names not in the contract (human: architect records them; P1-T1e).
## Out of scope, noticed
Fixture-load memory ~1 GB; data suite 51 s cold (not a 60 s gate here). Stock CGrid_Velocity reads U[yi+1, xi],
U[yi+1, xi+1], V[yi, xi+1], V[yi+1, xi+1]: matches the pin (no finding).
