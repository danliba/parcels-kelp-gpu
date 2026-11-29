# P4-T4c gpu suite part 1: conftest + G4.1 files — test-engineer (sonnet, medium)
Brief: briefs/P4-T4c-test-engineer-gpu-g41.md · main checkout · Commits: none (conductor commits)
Cost: 429,351 tokens, 130 tool uses, 1,707 s.

NOTE: the agent hit maxTurns 120 without a report. This report is RECONSTRUCTED by the conductor from the files, the
gpu results records (seq 10-12) and the conductor's own classification of the latest record. Nothing here is
self-reported.

## Result
PARTIAL / PASS on content.
- Done: tests/contract/gpu/ (conftest + 11 G4.1 files + helpers), expected_ids/gpu.json, re-freeze (verify_manifests
  check OK).
- Missing: the official `check.py stub-failures gpu` record. check.py's stub_failures() calls
  run_suite(name, False, ...), so it never takes the gpu lock. The conftest's CX4 check then refuses collection
  (conductor run, seq 14: "other 1, FREEZE REFUSED"). This is a check.py gap, to P4-T4d.

## What changed
tests/contract/gpu/:
- conftest.py (140 lines): CX4 collection check verified (it refused without ORCHESTRA_GPU_LOCK);
- _gpulib.py (417), _gs1_child.py (111), scripts/;
- test_g41_reference, per_step, trajectory, wfield, record_upload, parity_api, edge_codes, find_elements,
  run_path, resume, bio_hook (2,718 lines in total);
- tests/contract/expected_ids/gpu.json; tests/MANIFEST.sha256.

## Tests
gpu seq 10, 11 and 12 (suite runs under the gpu lock; exit 1; ~42-67 s; peak ~5.3 GB). Conductor classification of seq
12 from the record's per-test failure_class sidecar: 125 tests; stub 103, assert 5, code 0, other 0; passed 17.

| File | Outcome on main |
|---|---|
| test_g41_reference | 6 passed (fixture checks of F-C and the CR7 static scan; "code under test: none" in v1.66) |
| test_g41_parity_api | 11 passed (DM2 / DM3 / RG1 signature checks against the contracted stubs), 5 stub |
| test_g41_resume | 7 stub, 5 assert (to be explained in P4-T4d) |
| per_step 24, record_upload 14, wfield 14, run_path 12, trajectory 11, edge_codes 7, find_elements 5, bio_hook 4 | all stub |

## Attempts
3 gpu suite runs (the brief's limit).

## Contract issues
Unknown (report lost). Conductor finding: the check.py stub-failures gpu-lock gap (above).

## Out of scope, noticed
-
