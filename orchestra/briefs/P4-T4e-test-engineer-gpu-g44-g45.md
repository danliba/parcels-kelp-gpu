# P4-T4e — test-engineer (sonnet, medium) — gpu G4.4 + G4.5 files, final stub-failures, final freeze

**Goal.** Part 4 of 4 of P4-T4 (v1.66). The G4.1-G4.3 files are committed (8b9f831b); keep them unchanged.
1. New files (v1.66 gate table), each covering its rows, tolerance entry (tolerances.yaml P4.G4.4.* / P4.G4.5.*,
   values exactly as written) and inputs:
   - test_g44_vram.py (AS4, AS5, GS1, GS2; the GS1 scenario as a child, via the conftest's GS1 session fixture /
     _gs1_child.py)
   - test_g44_soa.py (DS1, DS6, AS4 (1), PB1, CX5; synthetic)
   - test_g44_plan.py (AS1-AS3, DS7, BH6, BH7, CS1-CS3; dry plans, no GPU needed)
   - test_g45_launch_time.py (LT1, LT2, TM2, TM3, PB2, PB5; the GS1 scenario)
   - test_g45_jit.py (SU1-SU3; W10, 10 particles)
   - test_g45_clock_scan.py (TM1, LT3; source scan of src/ and bench/)
   Reuse _gpulib.py / _g42lib.py / _g43lib.py and the conftest; extend expected_ids/gpu.json.
2. Run `orchestra/bin/run python tests/check.py stub-failures gpu` ONCE at the end, over the whole gpu suite. Required:
   no "other"; every "assert" / "code" failure and every test passing on main explained. The 17 known passes from
   P4-T4c / T4d are already explained; list any new ones.
3. Run `check.py freeze-ids gpu` if that is how expected ids are produced (it takes the gpu lock, D-114 (3)), then
   re-freeze tests/MANIFEST.sha256. This is the FINAL Phase 4 test freeze before BUILD.

**Turn budget.**
- At most 1 full gpu run (the final stub-failures) plus at most 4 single-file runs.
- Stop writing new files by about turn 80, then go to steps 2-3 and the report. List unfinished items as "not done".

**Machine (D-107, D-117).** Single files:
`python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <file>`
with ORCHESTRA_GPU_LOCK=held only for that command.
- One heavy / GPU run at a time; no `gates`; no CPU heavy suites.
- While a heavy run waits for the machine lock, start no light runs.
- The G4.4 files must not allocate more than the contract's VRAM budget on the 6 GB card: on stubs nothing is
  allocated, but write them as if the build existed.

**Files to read.**
- orchestra/briefs/_common.md; orchestra/reports/P4-T4c-test-engineer.md, P4-T4d-test-engineer.md;
- DECISIONS D-103, D-104, D-121..D-123;
- MERGE_SPEC:
  - v1.19 B1-B6; v1.49 DS1, DS6, DS7; v1.51 AS1-AS6; GS1, GS2; CS1-CS3; PB1, PB2, PB5; CX5;
  - v1.55 SU1-SU3, TM1-TM3, LT1-LT3; v1.62 BH6, BH7;
  - v1.66;
- gates.yaml P4 G4.4, G4.5; tolerances.yaml P4.G4.4.*, P4.G4.5.*;
- src/parcels/gpu/{cuda,device}/interfaces.py; tests/contract/gpu/*.

**Files you may write.** tests/contract/gpu/test_g44_*.py, test_g45_*.py (new) and gpu helpers;
tests/contract/expected_ids/gpu.json; tests/MANIFEST.sha256 (freeze).

**Tests that must pass.** stub-failures gpu as in step 2; verify_manifests check OK.
**Attempt budget.** 5 failing runs per signature. **Dependencies.** main 8b9f831b.
**Out of scope.** src/, contracts (report questions as in P4-T4d's "Contract issues"; do not decide them), check.py.

**Report.** Your FINAL message is the report (ORCHESTRA section 8 template). Hand back exactly once, at the very end.
Include:
- new files and ids;
- the stub-failure table per file for the whole gpu suite;
- explanations for any assert / code failure or new pass on main;
- results file names;
- contract questions;
- "not done";
- the frozen file count.
