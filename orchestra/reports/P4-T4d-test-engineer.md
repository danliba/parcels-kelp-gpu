# P4-T4d check.py stub-failures on gpu suites; gpu G4.2 + G4.3 files — test-engineer (sonnet, medium)
Brief: briefs/P4-T4d-test-engineer-gpu-g42-g43.md · main checkout · Commits: none (conductor commits)
Cost: 246,813 tokens, 69 tool uses, 927 s.

## Result
PASS. `check.py stub-failures gpu` (seq 16, canonical, gpu: true): 194 tests; stub 177, assert 0, code 0, other 0;
17 pass on stubs (as in P4-T4c). Harness 72/72 (seq 15). Re-frozen: 133 files; manifests OK. The conductor re-checked
the classification and the manifest.

## What changed
- tests/check.py:656, stub_failures(): `run_suite(name, False, ...)` -> `run_suite(name, suite_is_gpu(name), ...)`,
  so gpu: true suites run under the machine lock and then the gpu lock (CX4).
  - New harness test: test_g06b_gpu_lock_env.py::test_stub_failures_runs_a_gpu_true_suite_under_the_gpu_lock_and_a_gpu_false_suite_without
  - harness.json: 72 ids.
- New gpu files (69 tests):
  - test_g42_rerun (7), test_g42_rng (10), test_g42_restart (8), test_g42_prefetch (10);
  - test_g43_ptx_scan (7), test_g43_source_scan (6), test_g43_math_probes (6), test_g43_time_blend (7),
    test_g43_launch_shape (8);
  - helpers _g42lib.py, _g43lib.py, scripts/gpu_g42_child.py.
  - gpu.json: 194 ids.
- test_g41_resume.py (+3 lines, a defect fix of the failure class only). The 5 RD5 child tests asserted the child's
  rc, so a stub error in the child showed as "assert". `_run_child` now calls `resolve_device()` in the parent first,
  so the failure surfaces as "stub". No expectation changed (D-123).

## Tests
| Files | Result on stubs |
|---|---|
| all G4.2 / G4.3 files | stub only |
| test_g41_resume | 12 stub |
| test_g41_reference | 6 pass (fixture checks, CR7 scan) |
| test_g41_parity_api | 11 pass (signatures), 5 stub |
Records: gpu seq 16 (0000000016-20261129T180414245341Z-d2bd006dd5-dirty-main.json), harness seq 15.

## Attempts
1 official stub-failures run; 2 single-file diagnostic runs; 1 harness run.

## Contract issues (to the architect, P4-T4f)
1. RR4: a 72-step run from t = 0 never changes bracket, so "delayed run late_count > 0" is impossible. The test uses a
   two-call protocol (36 + 72 steps). Confirm or amend RR4.
2. RT4 / RT6 "reader monkeypatched": no hook is named. The test patches xarray
   `ImplicitToExplicitIndexingAdapter.get_duck_array` on the parcels-kelp-prefetch thread. A stable hook should be
   named.
3. RT4 reader-exception test: it checks only "raises, message contains 'record'". The record number 3 is not
   observable from the patch point.
4. FK11 (2): `KernelInfo.py_func` = "Python function", but the test needs the production dispatcher (it accepts
   either). The contract should state which.
5. FK11 (3): float atomics are recognised only by array-name tokens (counter / list / index).
6. RG3: the typed-IR part (`inspect_types`) is not tested; only the PTX part is.
7. Note: the restart cases need ~10 child processes; GPU checkpoint capacity is the default 2.5 M slots (slow and
   heavy at BUILD time).

## Out of scope, noticed
Scratch scanner check script /tmp/claude-1000/-home-danliba-parcels-gpu/9f9d8b57-97f0-48e2-a660-a54678fe6d48/scratchpad/chk_scan.py
(not in the suite).
