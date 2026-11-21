# P1-T3b Record the north-edge count and re-freeze — test-engineer (sonnet, medium), main checkout   [D-046]
Context: P1-T1e (orchestra/reports/P1-T1e-architect.md) amended MERGE_SPEC v1.1 H6 / v1.7 L1, L3 and tolerances.yaml
(text only): at V[k, ny-1, i] with k < face_levels_v[ny-1, i] a raw NaN decodes to 0.0 (as KELP) and is counted, not
raised; fill, |value| > 1e30 and +-inf are still refused there. The count is reported in the results "extra" under
`north_edge_nan_to_zero` per record (not gated). Step 3 is still open (tests not yet committed).
Do:
1. In the conversion suite, record `north_edge_nan_to_zero` (per record 0 and 10) computed by the test from the raw
   record and the fixture face_levels_v (as P1-T1e describes; expected 42 per record per P1-T3; report the values), via
   the existing "extra" mechanism. Not gated: no new assertion on the count. Add (if not already covered) the
   assertions that at those faces a planted fill value, 1e31 or inf in a scratch copy still raises. Keep test ids stable
   where possible; if ids change, that is fine (re-freeze), list them.
2. Check the existing tests against the amended L1/L3 and v1.6 P6 text (land/frame/below-floor values of e3b, e3t, e3u,
   e3v): if a test contradicts the amended contract, fix the test and list it; otherwise change nothing.
3. Stub run: conversion and wfield must still FAIL 100 % on the stubs (record results paths).
4. `orchestra/bin/run python tests/check.py freeze-ids`, `python3 -I orchestra/bin/verify_manifests.py freeze tests`,
   `... check` -> manifests OK.
Files to read: orchestra/reports/P1-T1e-architect.md; MERGE_SPEC v1.1 H6, v1.6 P6, v1.7; tolerances.yaml P1.G1.1;
tests/contract/conversion/*.py, tests/contract/p1lib.py; your P1-T3 report.
Files you may write: tests/contract/** (conversion suite, p1lib.py, expected_ids), tests/MANIFEST.sha256 (freeze only).
Tests that must pass: stub failure 100 %; manifests OK. Attempt budget: 5 per failure signature. Use --task P1-T3b.
Dependencies: P1-T1e. Out of scope: contract edits, implementations.
Report path: final message -> orchestra/reports/P1-T3b-test-engineer.md.
