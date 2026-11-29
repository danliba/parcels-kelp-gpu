# P4-T4b P4a kelpstep / runloop tests and logged frozen-test changes — test-engineer (sonnet, medium)
Brief: briefs/P4-T4b-test-engineer-p4a-files.md · main checkout · Commits: none (conductor commits)
Cost: 204,122 tokens, 84 tool uses, 4,415 s.

NOTE: the agent's final report never reached the conductor. Its first hand-back was an interim "placeholder", and
the real report was refused as a second hand-back. This report is RECONSTRUCTED by the conductor from git diff, the
results records and verify_manifests. Nothing here is self-reported.

## Result
PASS (reconstructed). The new P4a tests exist, stub-failure evidence is recorded with no "other" category, the logged
frozen-test changes are made, freeze-ids takes the gpu lock, and the manifests are re-frozen (verify_manifests check:
OK, which covers the P4-T4a..T4a3 contract edits too).

## What changed
- New:
  - kelpstep/test_g21b_parallel_allowlist.py (25 ids), test_g23b_mixed_paths.py (3), test_g23b_no_cuda_import.py
    (16, incl. 2 DM7 shim tests);
  - runloop/test_g31a_host_bookkeeping.py (4), test_g33a_resume_checks.py (10).
- Frozen-test changes (D-121):
  - output/_out.py: OUTPUT_METADATA_KEYS + "kelp_device" (10 -> 11);
  - output/test_g32a_schema.py: test_o7_values_of_the_script_run_... adds `assert m["kelp_device"] == "cpu"`;
  - runloop/test_g33_continuation.py::test_ck12_scope_every_process_ran_on_this_host_and_build: the RD6 replacement of
    the vacuous `calls >= 1` check. It checks PARCELS_KELP_DEVICE unset or "cpu", kelp_device "cpu" in every
    segment's output metadata, and checkpoint build.device "cpu" where present.
- tests/check.py: new suite_is_gpu(); collect_ids takes `held("gpu")` for gpu: true suites and sets
  ORCHESTRA_GPU_LOCK=held only inside it; inherited values are removed (D-114 (3)).
- expected_ids/kelpstep.json, runloop.json; tests/MANIFEST.sha256.

## Tests (stub-failure runs on main + the uncommitted P4-T4a stub changes)
- kelpstep seq 6 (exit 1, 602 s, peak 8,725.7 MB): 212 pass / 6 fail. stub_failures counts: stub 2, assert 4, code 0,
  other 0. Failing:
  - g23b_mixed_paths x2 (MX1 refusals);
  - g23b_no_cuda_import: cx1 execute + C6 device=cpu, cx2 _step import, dm5 resolve_device x2.
- runloop seq 7 (exit 1, 1,761.5 s, peak 5,134.7 MB): 109 pass / 7 fail. stub_failures: assert 7, other 0. Failing:
  - g31a sb3 x2;
  - g33a x4;
  - frozen test_g33_continuation::test_ck12 (RD6).
- output seq 8 (exit 1, 364.8 s): 75 pass / 5 fail, all frozen test_g32a_schema O7 / O11 tests (11 keys expected,
  _io.py writes 10 until P4-I1).
- harness seq 9: exit 0 (222 s).
- New tests already passing on main (tests of merged code):
  - g21b: all 25. Its planted cases (remove / falsify / decorator / non-literal / stale name) show the scan can fail;
  - g23b: the CX1 / DM1 / DM6 import checks and both DM7 shim tests;
  - g31a: 2; g33a: 6 (a correct checkpoint resumes; SoA length refusals).
  The auditor should confirm the passing ones can fail.

## Attempts
No P4-T4b entries in attempts.jsonl (stub-failures runs carry no task id).

## Contract issues
Unknown (report lost). Conductor finding: the frozen O7 / O11 / CK12 tests now FAIL on main until P4-I1 writes
kelp_device in _io.py (D-121 (2)).

## Out of scope, noticed
-
