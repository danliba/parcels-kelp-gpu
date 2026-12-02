# P5-T3b — step-3 re-freeze (part 1) and quiet G0.1 re-measure — test-engineer (sonnet, medium)
Brief: briefs/P5-T3b-test-engineer-refreeze.md · main checkout · committed by the conductor
Cost: 45,993 tokens, 45 tool uses, 4,635 s (test-engineer, sonnet, medium; wall time mostly suite runs).

## Result
PASS — freeze clean ("manifests OK", 145 files); gates P4b G1.4b PASS; gates P0 all PASS (G0.1 timing passes on the
quiet machine); gates P5a G0.1d PASS; other P5a rows missing as expected, except G2.1c rejected (tree changed during
the run; see below).

## What changed
- tests/contract/expected_ids/wfield.json 84 -> 86 (+2 g14b ids); harness.json 72 -> 77 (+5 g01d ids); additions only.
- tests/MANIFEST.sha256: froze 145 files.

## Tests
- Quiet timings (before freeze): suite data 221.8 s pytest (test_g02_golden_manifest 83.5 s call, the dominant cost);
  test_g01_timing.py 3 passed in 332.9 s (warm data 205.4 s, harness 90.1 s, mesh 14.4 s — under its limits).
- gates P4b: G1.4b PASS, ~/.orchestra-results/gates-P4b-e107ac9604.json (wfield 86 passed in 94 s, evidence 0000000108).
- gates P0: all PASS, ~/.orchestra-results/gates-P0-e107ac9604.json (harness 0000000109, data 0000000110, mesh 0000000111).
- gates P5a, ~/.orchestra-results/gates-P5a-e107ac9604.json: G0.1d PASS; G2.1c FAIL (kelpstep 218 passed, evidence
  0000000112 rejected: tree fingerprint changed during the run); G3.2d, G3.3b missing files; G4.2b / G4.3a / G4.4a no
  stream suite; G4.2c REPORT. Run ~75 min (runloop 32 min, kelpstep 13 min).

## Attempts
No failing runs of its own.

## Contract issues
none.

## Conductor notes
- G2.1c rejection: the conductor appended D-167 to orchestra/DECISIONS.md and a STATUS line during that window (tree
  writes by the conductor) — the likely cause; the same probably explains P5-T3's G3.2d rejection. Its test files
  (test_g21c_*) do not exist yet anyway (P5-T4), so the row would be "missing" on a clean run. Rule for the next sessions:
  the conductor does not write in the tree while a gate run is in progress.
- G0.1 timing: within limit on a quiet machine; data suite now ~220 s total, dominated by the golden-manifest hash test
  (grown golden). No contract question for now; watch it (heavy concurrent runs push it over).
- OPEN DISCREPANCY (conductor): the report calls warm data 205.4 s "under the limit", but test_g01_timing's limit is
  tolerances.yaml P0.G0.1 abs 60.0 s on the warm run (lock wait subtracted). The test passed (3 passed) and gates P0
  PASS, so the measured warm_s (record_property in the results JSON) must differ from the quoted wall figure. To check
  next session from the harness results JSON (warm_s, cold_s, limit_s) before relying on G0.1.
