# P4-B2 — numerics-engineer (OPUS, high; ORCHESTRA section 3: the fused-kernel task starts on opus) — parcels.gpu.cuda._step

**Goal.** Implement `src/parcels/gpu/cuda/_step.py` (module `parcels.gpu.cuda._step`, bound by
src/parcels/gpu/cuda/interfaces.py, DM6) and its helper modules under src/parcels/gpu/cuda/. Follow the v1.66
P4-B2 line. Every name of that interfaces file's `_CONTRACT_NAMES` (27):
1. **The parity API (DM2):** `RecordVelocity`, `StepMesh`, `build_step_mesh`, `find_elements`, `kelp_rk4_step`. GPU
   results equal the CPU build within P4.G4.1 per_step, and the status codes are exact.
2. **The W twins (DM3):** `w_from_continuity`, `surface_fix`, `w_at_seam`.
3. **The RNG twins (DM3, v1.52):**
   - `rng_hash`, `rng_uniforms`, `rng_normals`;
   - hash and uniforms bitwise equal to the merged CPU twin parcels.gpu.rng._cpu (P4-B1, 7359557f) and to F-R;
   - normals within P4.G4.2 rng_normals.
4. **The device run API (DM4):**
   - `StepScalars`, `step_scalars` (FK4);
   - `DeviceSoA`, `allocate_device_soa`, `soa_to_device`, `soa_to_host` (v1.49);
   - `DeviceRecordSlot`, `allocate_record_slots`, `load_record` (v1.50);
   - `device_step` (v1.48), with per-particle time interpolation from two raw records in the kernel (FK4, D-084). It
     does NOT port the full-field blend.
5. **Measurement and proof:**
   - `DeviceMemoryUsage`, `device_memory_usage` (AS4);
   - `math_mode_probes` (FK10);
   - `KernelInfo`, `device_kernels`, `compile_scan_twin` (FK11, OPEN-52 (a); `KernelInfo.py_func` as D-125 (a)).

Helpers, per v1.48:
- the `_rn` helpers (dmul_rn / dadd_rn / ddiv_rn / dsqrt_rn) and the `_mathfn` wrapper module (FK8);
- the step-kernel factory with the BH4 hook argument;
- the W kernel, the RNG device functions, SoA gather / scatter;
- the ledger and `device_alloc`, `kernel_overload_count`.

Math-mode rules M1-M8 and FK7-FK11:
- every parity-path `cuda.jit` has literal `fastmath=False, lto=False, cache=True`;
- no FMA contraction;
- float64 throughout, with exact widening of float32 records;
- no float atomics.

Import rules:
- `parcels.gpu.cuda/__init__.py` (the DM7 shim) stays as it is;
- no numba.cuda import in the parent packages (CX1);
- the module does not import its own interfaces file (DM6).

**Files to read.**
- /home/danliba/parcels-gpu/orchestra/briefs/_common.md.
- DECISIONS D-084, D-104, D-106, D-110, D-118..D-127.
- MERGE_SPEC:
  - v1.17 M1-M8;
  - v1.27 (step rules);
  - v1.47-v1.53 (DM1-DM7, FK1-FK11, DS1-DS7, RT1-RT3 + load_record, AS4, RG1-RG7, CX1-CX6);
  - v1.58 (G4.1 comparison, R-009 codes);
  - v1.59 RR2;
  - v1.62 BH4;
  - v1.66 (test map, BUILD split).
- tolerances.yaml P4.G4.1, P4.G4.2 rng_*, P4.G4.3, P4.G4.4.
- src/parcels/gpu/cuda/interfaces.py; src/parcels/gpu/step/_cpu.py and its modules (the CPU build: the arithmetic
  you port, operand for operand); src/parcels/gpu/_wfield.py; src/parcels/gpu/rng/_cpu.py.
- KELP numerics/ (path in _common.md).
- The test files listed below (read only).

**Files you may write** (in your worktree):
- src/parcels/gpu/cuda/_step.py and new helper modules under src/parcels/gpu/cuda/.
- Not src/parcels/gpu/cuda/__init__.py, interfaces files, tests/, contracts, or the CPU builds (step/_cpu.py,
  _wfield.py, rng/_cpu.py). If a CPU file must change, stop and report it.

**Tests that must pass** (gpu suite files; v1.66 P4-B2 line):
- G4.1: test_g41_per_step, test_g41_wfield, test_g41_record_upload, test_g41_parity_api, test_g41_find_elements,
  test_g41_bio_hook;
- G4.2: test_g42_rng (all 10). This explicitly includes
  `test_rr2_5_the_tuples_with_k2_two_pow_63_plus_one_match_the_fixture`.
  - That test calls the GPU twin only. P4-B1 checked its logic against the CPU twin in a scratch script only, which is
    not a gate run (human, 2026-11-29).
  - Once your GPU RNG exists, it must pass in a recorded run: the final `check.py suite gpu --task P4-B2` results
    JSON.
  - Name its outcome in your report.
  - The conductor confirms it in that results file before merging.
- G4.3: every test_g43_* file;
- G4.4: test_g44_soa;
- P4a: kelpstep/test_g23b_no_cuda_import.py part (3).

Tests that need the run path (P4-I1b / P4-B3) still fail on `_device` / `_run` stubs or NotImplementedError. List
them; that is expected.

**How to run.** In your worktree, through orchestra/bin/run, task id P4-B2. Single gpu files:
`python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <file>`
with ORCHESTRA_GPU_LOCK=held for that command only.
- When the files above pass, run `orchestra/bin/run python tests/check.py suite gpu --task P4-B2` once (it takes the
  gpu lock).
- Run the kelpstep suite (heavy, ~8.2 GB, ~10 min) once at the end, alone, under the machine lock.
- P4-I1b (integration) runs in parallel in another worktree: one heavy or GPU run at a time. While a run waits for a
  lock, start no light runs (D-117).
- Do not run `gates`.

**Attempt budget.** 5 failing runs per signature. If a numerics mismatch persists after the budget, stop and report:
the conductor decides the next step (ORCHESTRA section 3).
**Dependencies.** main 2a45bf93 (P4-B1 7359557f, P4-I1a/I1a2 merged, tests frozen 4be71dc2). kelpstep baseline: 215/218; test_cx2 (yours) and test_g23b_mixed_paths x2 (P4-I1b) fail. Run check.py as `orchestra/bin/run python tests/check.py suite <name> --task P4-B2`.
**Out of scope.**
- the run loop, the prefetcher thread, `_device.py`, `_run.py`, `_io.py`, bench/ (integration);
- any tolerance or contract change: report contract issues, do not decide them.

**Commits.** Commit on your branch. No Co-Authored-By trailer (CLAUDE.md).
**Report.** Your final message is the report (ORCHESTRA section 8 template). Include:
- the commit hash and branch;
- per-file results;
- the measured P4.G4.1 per_step max errors;
- the math_mode_probes table;
- the scan counts (kernels × signatures);
- the tests left for P4-I1b / P4-B3.

The conductor saves it as orchestra/reports/P4-B2-numerics-engineer.md.
