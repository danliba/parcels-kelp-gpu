# P5-T3 — harness: check.py AC4 / AC8 / AC10, G0.1d tests — test-engineer (sonnet, medium)
Brief: briefs/P5-T3-test-engineer-harness.md · main checkout · committed by the conductor with the re-freeze
Cost: 118,668 tokens, 110 tool uses, 10,275 s (test-engineer, sonnet, medium; wall time includes lock waits).

## Result
PASS (tests) / gates pending re-freeze — 5 new G0.1d tests fail on HEAD check.py, pass after the change. gates P5a G0.1d
FAIL only on expected_ids/harness.json (not refreshed); gates P0: G0.2 fails on the expected pre-freeze manifest state;
G0.1 fails on test_g01_timing[data] (load / golden-size dependent, see below).

## What changed (tests/check.py +85/-7)
- AC8: XFAIL_OUTCOMES; only `passed` passes a P gate; xfail/xfailed/xpass/xpassed FAIL, row key xfail_outcomes, message
  "xfail not allowed in contract suites: <id> [outcome]"; skipped unchanged.
- AC10: gpu_info() via nvidia-smi (query name, driver_version; header parse accepts "CUDA Version" and "CUDA UMD Version");
  "unavailable" if missing; keys only on gpu-true records.
- AC4: `--order {collection,reversed}` (temporary pytest plugin reverses items); every record has `order`; reject_reason()
  refuses order != collection as evidence. Allowed in any mode (refused as evidence), not only scratch.
- OUTSIDE BRIEF: suite_present(): a gate on a missing suite directory gives a FAIL row instead of sys.exit (so `gates P5a`
  gets past the absent stream suite).
- New: tests/contract/harness/test_g01d_xfail_outcome.py (2 tests), test_g01d_gpu_record.py (3 tests; real-nvidia-smi test
  skips without nvidia-smi).

## Tests
- Stub proof: HEAD check.py: 5 failed (~/.orchestra-results/harness/0000000086-...-837d07134b-dirty-main.json); after:
  5 passed (0000000088-...). stub-failures harness: 77 tests, 76 pass on stubs (harness does not use fork stubs), assert 1
  (test_g01_timing[data]).
- suite harness: 76 passed, 1 failed (test_g01_timing[data]), 425 s (0000000089-...).
- gates P5a: G0.1d FAIL (expected_ids), G2.1c / G3.3b missing files, G3.2d evidence rejected (tree changed during run),
  G4.2b / G4.3a / G4.4a no stream suite. gates P0: G0.4-G0.7 PASS; G0.1 FAIL (timing); G0.2 FAIL (pre-freeze manifest).

## Attempts
1 of 5 (signature fba46a1880ea, the stub proof); one regex fix (CUDA UMD Version).

## Contract issues
- test_g01_timing.py::test_suite_under_limit_warm[data]: warm data suite ~115 s vs 60 s limit (history ~10 s); passed once
  in a -k run. Likely cause: test_g02_golden_manifest hashes the whole golden tree, grown by the 3.6 GB month golden
  (837d0713); that test alone 78 s; concurrent heavy runs (P5-T2) made it worse.

## Out of scope, noticed
- Harness suite ~7 min under load.
