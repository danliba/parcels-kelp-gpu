# P5-T4s — test-engineer — G4.2d GPU CK13 restart: the counterpart of P5-T4p's CK13 exemption (D-219)
**Goal.** P5-T4p made `_bl.run_problems` compare the two runs' warnings and exempted the CPU CK13 comparison
(X unbroken vs X resumed: not the same execute calls) with `compare_warnings=False`
(tests/contract/runloop/test_g31b_builtin_lifetime.py l. 387). The GPU counterpart was missed:
tests/contract/stream/test_g42d_builtin_lifetime_gpu.py l. 193 (`CK13 GPU X unbroken vs X resumed`) still compares
warnings, so test_gpu_restart_..._new_process[end-of-step-142/143] fail on the BL candidate (0000000330) only because
the resumed run raises different (environment) warnings (DeprecationWarning, NumbaPerformanceWarning grid size,
ParticleSetWarning). Make exactly the same change at l. 193 (add `compare_warnings=False` with the same comment);
nothing else. The GPU built-in vs reference comparisons (l. 101) keep comparing warnings.
**Then** freeze-ids stream (ids unchanged expected), `verify_manifests.py freeze tests`, `... check`. No heavy suites.
**Files you may write.** tests/contract/stream/test_g42d_builtin_lifetime_gpu.py, tests/MANIFEST.sha256,
tests/contract/expected_ids/stream.json; report. Main checkout; do not commit. One plain command per Bash call.
**Report.** orchestra/reports/P5-T4s-test-engineer.md, with the one-line diff.
