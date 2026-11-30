# P4-B2b — numerics-engineer (OPUS, high) — the W twins and the RNG twins on the device (D-130)

**Status: READY (2026-11-30).** Base: main 04caeea8 (P4-I1b, P4-B2a + P4-B2a2 merged). Known failures on a correct build: OPEN-75 (test_fk11_4 fastmath self-test) and OPEN-76 (HD3 filter), D-133; do not try to fix them. Baseline gpu suite: seq 46 (orchestra/reports/P4-B2a2-numerics-engineer.md). Was: spawn after the merge; commit named in the
spawn message.

**Why this brief is narrow.** P4-B2 ran out of turns reading the contract (D-130). Read ONLY the line ranges below, in
this order. Do not read the whole MERGE_SPEC.

**Turn plan** (limit about 100 turns):
1. By turn ~20: the W kernel and the three W twins; commit.
2. Then the RNG device functions and the three RNG twins; commit.
3. Stop new work by turn ~70. Then run the final checks and write the report. List anything unfinished as "not done".

**Goal.** In src/parcels/gpu/cuda/_step.py (and helper modules under src/parcels/gpu/cuda/), replace the six
NotImplementedError("P4-B2b") names:
1. **W twins (DM3):** `w_from_continuity`, `surface_fix`, `w_at_seam`.
   - Same signatures and refusals as parcels.gpu.interfaces, including the v1.5 W9 dtype refusals; a float32 flux
     raises before any launch.
   - Computed on the device, one thread per column (v1.17 M5); host arrays in and out.
   - Bitwise equal to the CPU build (src/parcels/gpu/_wfield.py) on fixture records 0 and 10, all four
     WSource × WSurface pairs (P4.G4.1 w_field, abs 0).
   - Write the W device function so B2c's `load_record` can call the same code (DM3 last sentence; record_upload).
2. **RNG twins (DM3, v1.52):** `rng_hash`, `rng_uniforms`, `rng_normals`, with the signatures of
   parcels.gpu.rng.interfaces.
   - Hash and uniforms bitwise equal to the CPU twin parcels.gpu.rng._cpu (P4-B1) and to fixture F-R;
   - normals within P4.G4.2 rng_normals (Box-Muller on the device, RG4);
   - uint64 discipline RG3; keys RG5; static check RG7 (the RNG kernels must pass the g43 scans).
   - Must pass, in the recorded gpu suite run: `test_rr2_5_the_tuples_with_k2_two_pow_63_plus_one_match_the_fixture`
     (human requirement, 2026-11-29). Name its outcome in the report.

Same math-mode rules as P4-B2a (M1-M8, FK7-FK11): literal `fastmath=False, lto=False, cache=True` on every parity-path
`cuda.jit`, no FMA contraction, float64, no float atomics. Use the `_rn` / `_mathfn` helpers already merged.

**Read, in this order** (MERGE_SPEC = /home/danliba/parcels-gpu/orchestra/contracts/MERGE_SPEC.md):
1. /home/danliba/parcels-gpu/orchestra/briefs/_common.md.
2. MERGE_SPEC rows:
   - v1.5 W1-W11 (:860-869);
   - v1.17 M1-M8 (:1333-1340);
   - v1.47 DM3 (:2405);
   - v1.48 FK7-FK11 (:2425-2435, those rows only);
   - v1.52 RG1-RG7 (:2539-2554);
   - v1.59 RR2 (:2743).
3. tolerances.yaml: P4.G4.1 w_field, P4.G4.2 rng_hash_uniforms and rng_normals (grep).
4. src/parcels/gpu/cuda/interfaces.py: the docstrings of your six names only.
5. CPU builds (port operand for operand): src/parcels/gpu/_wfield.py, src/parcels/gpu/rng/_cpu.py,
   src/parcels/gpu/rng/interfaces.py.
6. Your merged code: src/parcels/gpu/cuda/_step.py, _kernels.py, _rn.py, _mathfn.py (as needed).
7. Tests (read only, imports and helpers as needed): tests/contract/gpu/test_g41_wfield.py, test_g42_rng.py,
   _gpulib.py.

**Files you may write** (in your worktree): src/parcels/gpu/cuda/_step.py and helper modules under
src/parcels/gpu/cuda/. Not __init__.py, not interfaces.py, nothing outside that directory. If a CPU file must change,
stop and report.

**Tests that must pass** (gpu suite):
- tests/contract/gpu/test_g41_wfield.py (all);
- tests/contract/gpu/test_g42_rng.py (all 10, including test_rr2_5);
- test_g43_ptx_scan.py and test_g43_source_scan.py for your new kernels (test_rg3_rg7_... must now pass);
- no new failure among the files P4-B2a/B2a2 left passing (per_step, find_elements, reference, math_probes, ...);
- kelpstep/test_g23b_no_cuda_import.py (test_cx2 stays passing).

**Commands.**
- Single gpu files:
  `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <files>`
  with ORCHESTRA_GPU_LOCK=held for that command only.
- The kelpstep file under `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py machine --exclusive -- ...`.
- At the end, `orchestra/bin/run python tests/check.py suite gpu --task P4-B2b` ONCE.
- P4-B2c may run in parallel in another worktree: one GPU or heavy run at a time. Do not kill processes.
- Keep Python heredocs out of commands that also name orchestra/bin paths. No `gates`.

**Attempt budget.** 5 failing runs per signature. If a bitwise mismatch persists, stop and report.
**Dependencies.** main with P4-B2a + P4-B2a2 merged (commit in the spawn message); P4-B1 (CPU RNG, 7359557f).
**Out of scope.** B2c names (device SoA, record slots, load_record, device_step, memory usage, device_alloc); the run
loop; tests; contracts; tolerances.
**Commits.** Commit on your branch. No Co-Authored-By trailer.
**Report.** Your final message is the report (ORCHESTRA section 8). Include: commit hash and branch; per-file results
of the final gpu suite run (results file name); W bitwise result per record × pair; RNG hash/uniform equality and the
normals max error; the test_rr2_5 outcome; scan counts; "not done"; failures expected for B2c / P4-B3.
Hand it back exactly once. The conductor saves it as orchestra/reports/P4-B2b-numerics-engineer.md.
