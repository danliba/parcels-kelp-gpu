# P4-T4d — test-engineer (sonnet, medium) — check.py stub-failures on gpu suites; gpu G4.2 + G4.3 files

**Goal.** Part 3 of 4 of P4-T4 (v1.66). P4-T4c's files are committed (455d2e4f); keep them unchanged unless item 3
needs a fix.
1. **check.py fix, do this FIRST.** `stub_failures()` (tests/check.py ~:650) calls `run_suite(name, False, None, ...)`,
   so a gpu: true suite is never run under the gpu lock. The gpu conftest's CX4 check then refuses collection
   (conductor run, seq 14: "other 1, FREEZE REFUSED").
   - Change: pass gpu = `suite_is_gpu(name)` (already in check.py), so stub-failures takes the machine lock and then
     the gpu lock, and sets ORCHESTRA_GPU_LOCK=held only inside it (CX4, D-114 (3)).
   - This is a check.py change: list it in your report.
   - Add a harness test only if one is cheap (e.g. extend test_g06b_gpu_lock_env with a stub-failures case); else
     say so.
2. **New files (v1.66 gate table)**, each covering its rows, tolerance entry (tolerances.yaml P4.G4.2.* / P4.G4.3.*,
   values exactly as written) and inputs:
   - test_g42_rerun.py (RR1, DS5, I1, I5)
   - test_g42_rng.py (RG1-RG5, RR2, BH5; F-R ~/data/golden/p4/kelp_rng)
   - test_g42_restart.py (RD4, RR3)
   - test_g42_prefetch.py (RT4, RT6, RT7, RR4; `loads` per D-118 / D-120 where relevant)
   - test_g43_ptx_scan.py (FK9, FK11 (1)-(2), (4), RG3, RG7)
   - test_g43_source_scan.py (FK8, FK11 (3), SU2, WF1, HD3)
   - test_g43_math_probes.py (FK7, FK10, M2, M3)
   - test_g43_time_blend.py (FK4, D-084; F-C blend)
   - test_g43_launch_shape.py (FK1, DS5)
   Reuse tests/contract/gpu/_gpulib.py and conftest fixtures. Extend expected_ids/gpu.json.
3. **Explain test_g41_resume's 5 "assert" failures on main** (P4-T4c; the others are "stub"). If they fail for the
   right reason (e.g. CPU-side checks of a not-yet-built device resume), say why. If one is a test defect, fix that
   test and list the fix.
4. Run `orchestra/bin/run python tests/check.py stub-failures gpu` ONCE at the end. Required: no "other" category,
   every "assert" / "code" failure and every test passing on main explained. Then re-freeze.

**Turn budget.** P4-T4c ran out of turns (120) before reporting. Plan for it:
- write files with Write, few edits;
- at most 2 full gpu runs (the final stub-failures counts as one);
- single files via lock.py gpu, at most 6 such runs;
- stop writing new files by about turn 90 and go to step 4 and the report. Anything unfinished goes into the report as
  "not done", and the conductor gives it to P4-T4e.

**Machine (D-107, D-117).** Single files:
`python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <file>`
with ORCHESTRA_GPU_LOCK=held only for that command. One heavy / GPU run at a time; no `gates`; no CPU heavy suites;
while a heavy run waits for the machine lock, start no light runs. Known failing frozen tests on main (D-121 (2)):
not yours.

**Files to read.**
- orchestra/briefs/_common.md; orchestra/reports/P4-T4c-test-engineer.md; DECISIONS D-110, D-114, D-118, D-120, D-121;
- MERGE_SPEC v1.48 FK1-FK12; v1.52 RG1-RG7; RR1-RR4; I1, I5; RD4; RT4-RT7; SU2; WF1; HD3; M2, M3; D-084 / FK4; DS5;
  BH5; v1.66;
- gates.yaml P4 G4.2, G4.3; tolerances.yaml P4.G4.2.*, P4.G4.3.*;
- src/parcels/gpu/{cuda,device,rng}/interfaces.py;
- tests/contract/gpu/* (P4-T4c); tests/check.py.

**Files you may write.** tests/contract/gpu/test_g42_*.py, test_g43_*.py (new) and gpu helpers; test_g41_resume.py
(only a listed defect fix); tests/check.py (item 1); tests/contract/harness/test_g06b_gpu_lock_env.py (optional
item 1 test); tests/contract/expected_ids/gpu.json (and harness.json if a harness test is added);
tests/MANIFEST.sha256 (freeze).

**Tests that must pass.** stub-failures gpu as in item 4; harness green (run once); verify_manifests check OK.
**Attempt budget.** 5 failing runs per signature. **Dependencies.** main 455d2e4f.
**Out of scope.** G4.4 / G4.5 files (P4-T4e), src/, contracts (report questions).

**Report.** Your FINAL message is the report (ORCHESTRA section 8 template). Hand back exactly once, at the very end.
Include:
- the check.py change;
- new files and ids;
- the stub-failure table per file;
- the explanation for every assert / code failure and every test passing on main;
- results file names;
- "not done" items;
- the frozen file count.
