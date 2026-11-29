# P4-T4c — test-engineer (sonnet, medium) — gpu suite part 1: conftest + G4.1 files

**Goal.** Part 2 of 3 of P4-T4 (v1.66). Create tests/contract/gpu/ with:
1. **conftest.py** (v1.66 "suite gpu"):
   - the CX4 collection check: FAIL at collection unless ORCHESTRA_GPU_LOCK=held;
   - the HD3 filter: numba-cuda's implicit-copy warning becomes an error;
   - the CX6 per-session NUMBA_CACHE_DIR under the session tmp path;
   - the GS1 session fixture;
   - at module level, `import parcels.gpu.cuda`, which applies the NumPy 2.5 shim (DM7 as clarified by P4-T1e2:
     numpy only, no context, so CX2 / CX4 hold).
2. **The G4.1 files of the v1.66 gate table**, each covering its listed rows, tolerance entry and inputs:
   - test_g41_reference.py (CR1, CR7)
   - test_g41_per_step.py (DM2, FK1-FK3, CR2-CR6, CR8)
   - test_g41_trajectory.py (CR2-CR4, CR8, v1.20 item 1)
   - test_g41_wfield.py (DM3, M6)
   - test_g41_record_upload.py (RT1, RT5, RT9, FK5)
   - test_g41_parity_api.py (DM2, DM3, RG1, FK2)
   - test_g41_edge_codes.py (CR4, SC1-SC2 on the GPU)
   - test_g41_find_elements.py (FK6, CR5)
   - test_g41_run_path.py (DM4, HD1, HD2, HD4, DS2, DS3, RT2, RT3, RT8). RT3 / RT8 exactly as amended by OPEN-68 (b),
     D-118 / D-120: `kelp_prefetch_stats(pset).loads` == F-C records/order.json `records_in_build_order`, optionally
     followed by exactly RT3's next record (computed with the CPU's `resolve_time_bracket`). RT8 allows that one
     extra record with count 1.
   - test_g41_resume.py (RD1-RD3, RD5)
   - test_g41_bio_hook.py (BH4)
   Fixtures: ~/data/golden/p4/cpu_ref (F-C), ~/data/golden/p4/kelp_rng (F-R), the p2 / p0 sets named in v1.66. All
   are read-only and frozen. Tolerances: the P4.G4.1 entries of tolerances.yaml (use the values exactly; never write
   a number of your own).
3. **Expected ids:** tests/contract/expected_ids/gpu.json for these files (P4-T4d extends it).
4. **Stub failures:** every new test FAILs or SKIPs on main's stubs (`check.py stub-failures gpu`, which runs under
   the gpu lock), with no "other" category. A test passing on main must be explained.
5. Re-freeze tests/MANIFEST.sha256 at the end.

**Machine (D-107, D-117).**
- The gpu suite is heavy and gpu: true. Run it only through check.py (machine lock exclusive, then the gpu lock;
  never wrap it yourself), one run at a time, at most 3 full gpu runs.
- Single files: `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <file>`
  with ORCHESTRA_GPU_LOCK=held set only for that command. One at a time.
- Do not run `check.py gates`. Do not run the CPU heavy suites.
- While a heavy run is waiting for the machine lock, start no new light runs.

**Known failing frozen tests on main (D-121 (2); not yours to fix):** output O7 x3 / O11 x2, runloop
test_g33_continuation::test_ck12, kelpstep test_g23b cx1 execute.

**Files to read.**
- orchestra/briefs/_common.md; DECISIONS D-104, D-110, D-113, D-115, D-118..D-121;
- orchestra/reports/P4-T4a2-architect.md, P4-T4a3-architect.md, P4-T2-oracle-keeper.md, P4-T4b-test-engineer.md;
- MERGE_SPEC.md:
  - v1.47 (DM1-DM7, HD1-HD4);
  - v1.48 (FK1-FK12);
  - v1.49 DS1-DS7; v1.50 RT1-RT10; v1.53 CX1-CX6;
  - v1.54 RD1-RD6;
  - CR1-CR8;
  - v1.62 BH4;
  - v1.64 SR*;
  - v1.65 (fixtures); v1.66 (gate table, suite gpu);
- gates.yaml P4 G4.1 and suites.gpu; tolerances.yaml P4.G4.1.*;
- src/parcels/gpu/{cuda,device,rng}/interfaces.py and src/parcels/gpu/step/interfaces.py (public interfaces only);
- the existing kelpstep tests and p2lib.py (helpers to reuse; do not edit them);
- ~/data/golden/p4/*/PROVENANCE.json.

**Files you may write.** /home/danliba/parcels-gpu/tests/contract/gpu/** (new: conftest.py, the 11 files, helpers
such as gpu/_gpulib.py); tests/contract/expected_ids/gpu.json; tests/MANIFEST.sha256 (freeze). Nothing else in tests/
(report a needed check.py change instead of making it).

**Contract sections.** As above. **Tests that must pass.** Stub-failure evidence for the gpu suite, as in step 4; harness
still green (run once, light); verify_manifests check OK after the freeze.
**Attempt budget.** 5 failing runs per signature. **Dependencies.** main 084214bb.
**Out of scope.** G4.2-G4.5 files (P4-T4d), src/, contracts (report questions; do not decide them).

**Report.** Your FINAL message is the report (ORCHESTRA section 8 template). Hand back exactly once, at the very end,
after every background run has finished. Do not hand back interim text. The conductor saves it as
orchestra/reports/P4-T4c-test-engineer.md. Include:
- new files and ids;
- the stub-failure table per file (stub / assert / code / other);
- tests passing on main, with reasons;
- results file names;
- contract questions;
- the frozen file count.
