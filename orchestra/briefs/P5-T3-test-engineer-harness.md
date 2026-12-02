# P5-T3 — test-engineer (sonnet, medium) — harness: check.py AC4 / AC8 / AC10 and G0.1d tests

**Status: READY (2026-12-02).** Main checkout /home/danliba/parcels-gpu (not a worktree). Do not commit; the conductor
commits. Runs in parallel with P5-T2 (test-engineer, tests/contract/wfield/test_g14b_fixw_month.py) and P5-T1e
(architect, contract fixes): do not touch their files; do NOT freeze any manifest (the conductor schedules one re-freeze
after P5-T1e is committed).

**Goal (MERGE_SPEC v1.77 AC4, AC6, AC8, AC10; v1.78 test map row G0.1d and BUILD split P5-T3).**
1. tests/check.py:
   - AC8: an outcome `xfailed` or `xpassed` in a P gate's tests counts as FAIL ("xfail not allowed in contract suites");
     `skipped` keeps today's rule.
   - AC10: for every run of a `gpu: true` suite, the results JSON holds gpu_name, driver_version, cuda_driver_version
     from an nvidia-smi query (no CUDA context in check.py, CX3); absent on gpu-false records.
   - AC4: option `--order reversed` (reversed collection order) for scratch runs only, recorded in the results JSON,
     never canonical evidence (gates ignore such records).
   Keep every existing behaviour and output key; G0.1 / G0.1a-c tests must still pass.
2. tests/contract/harness/test_g01d_xfail_outcome.py and test_g01d_gpu_record.py (P5a.G0.1d xfail_outcome, gpu_record)
   using scratch suites / scratch records as the existing G0.1x harness tests do (harness suite stays not heavy,
   gates.yaml note MP3).
3. Stub-failure proof (AC6): show both new tests FAIL against the pre-change check.py (e.g. run them with
   `git stash`-free means: a scratch copy of HEAD's tests/check.py selected by the test's own override if one exists,
   or run them before your check.py edit) and record it; then `orchestra/bin/run python tests/check.py stub-failures harness`
   if it applies to harness, and report its output.
4. Run `orchestra/bin/run python tests/check.py suite harness`, then `orchestra/bin/run python tests/check.py gates P5a`
   (only G0.1d is expected to PASS now; others missing / not run) and `... gates P0` (must still PASS).
**Files to read.** tests/check.py; tests/contract/harness/test_g01*.py; gates.yaml suites, P0, P5a; tolerances.yaml
P5a.G0.1d; MERGE_SPEC v1.37 MP3, v1.77 AC4 / AC6 / AC8 / AC10, v1.78 (test map, BUILD split), CX3 (grep).
**Files you may write.** tests/check.py; tests/contract/harness/test_g01d_xfail_outcome.py,
tests/contract/harness/test_g01d_gpu_record.py (new); scratch outside the repo (/home/danliba/oracle-scratch/p5t3/).
**Contract sections.** v1.77 AC4, AC6, AC8, AC10; v1.78. **Tests that must pass.** harness suite; gates P0; P5a G0.1d.
**Attempt budget.** 5 failing runs per failure signature. **Dependencies.** e93d616a, D-163.
**Out of scope.** The G4.2c reversed-order report run itself (later); other suites; freezing; contract questions (report).
**Report.** Final message (ORCHESTRA section 8 template): diff summary of check.py (functions, one line each), new test
ids, stub-failure evidence, suite / gates outputs and results files. Hand it back once.
