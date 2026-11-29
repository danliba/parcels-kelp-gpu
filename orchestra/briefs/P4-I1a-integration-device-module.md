# P4-I1a — integration-engineer (sonnet, high) — _device.py + kelp_device (D-122 (3) split, first BUILD task)

**Goal.** First Phase 4 BUILD task (D-122: P4-I1 first, split as P4-I1a / P4-I1b). It makes main fully green again on
the CPU suites. Three parts:

1. **src/parcels/gpu/device/_device.py (new)**, module `parcels.gpu.device._device`, bound by
   src/parcels/gpu/device/interfaces.py (DM6). DM6 binds every contract name at once, so define every name of that
   file's `_CONTRACT_NAMES`:
   - `resolve_device` (K3);
   - `DeviceMemoryPlan` and `plan_device_memory` (AS1-AS3, DS7, BH6, BH7, CS2), including the module-level byte and
     reservation tables of DS7 / BH7 as written by D-126 / D-127 (OPEN-73 (a));
   - `PrefetchStats`, `LaunchStats`;
   - the accessors `kelp_device_plan`, `kelp_device_memory`, `kelp_prefetch_stats`, `kelp_launch_stats`;
   - `season_capacity` (CS1-CS3);
   - the reader hook named in D-127 (OPEN-70 (a)).

   Behaviour:
   - Names whose real behaviour needs the GPU run path (P4-I1b / P4-B2) may raise NotImplementedError with a message
     naming P4-I1b. This applies to the accessors on a GPU set and to the reader hook's use by the prefetcher.
   - The dry, host-only parts must be complete: resolve_device, plan_device_memory, season_capacity, the dataclasses,
     and the accessors' CPU-set behaviour as contracted.
   - Constraints:
     - no numba.cuda import at module import (CX1);
     - no import of its own interfaces file (DM6);
     - device-memory figures come through parcels.gpu.cuda only when called (lazily).

2. **kelp_device in output (O7 (2))**: src/parcels/kelp/io/_io.py writes metadata key `kelp_device` ("cpu" on the
   CPU path) in every output file. Also write checkpoint provenance `build.device` (RD3).

3. **The C6 device= line**: the K3 INFO config line in src/parcels/kelp/run/_run.py ends with `device=<resolved>`
   (C6, as amended for Phase 4). On the CPU path, the K3 device choice uses resolve_device. The CPU path never imports
   numba.cuda (CX1, test_cx1_a).

The seven D-121 (2) tests must go green. After this merge they count as real failures (D-122 (2)):
- tests/contract/output/test_g32a_schema.py: O7 x3, O11 x2;
- tests/contract/runloop/test_g33_continuation.py::test_ck12_scope_every_process_ran_on_this_host_and_build;
- tests/contract/kelpstep/test_g23b_no_cuda_import.py::test_cx1_a_cpu_kelp_execute_never_imports_numba_cuda_and_the_c6_line_ends_with_device_cpu.

Also target:
- the dry-plan tests of tests/contract/gpu/test_g44_plan.py that need no GPU;
- the P4a test_g23b_mixed_paths;
- test_g31a_host_bookkeeping;
- test_g33a_resume_checks.

Some of these may need the GPU path: list which ones, and leave them for P4-I1b.

**Files to read.**
- /home/danliba/parcels-gpu/orchestra/briefs/_common.md.
- DECISIONS D-121, D-122, D-126, D-127.
- MERGE_SPEC:
  - K3, C6 (both tables: grep "^| C6 " and "^| K3 ");
  - O7, O11; RD1-RD3; DM1-DM6; CX1, CX2;
  - AS1-AS6, DS1, DS6, DS7, BH6, BH7, CS1-CS3; RT4 (the hook only);
  - v1.66 BUILD split (P4-I1).
- tolerances.yaml P4.G4.4.
- src/parcels/gpu/device/interfaces.py.
- src/parcels/kelp/io/{interfaces,_io}.py; src/parcels/kelp/run/{interfaces,_run}.py.
- The tests above (read only).

**Files you may write** (in your worktree):
- src/parcels/gpu/device/_device.py (new);
- src/parcels/kelp/io/_io.py;
- src/parcels/kelp/run/_run.py.

No interfaces.py edits, no tests/, no contracts.

**Checks you run** (worktree, through orchestra/bin/run, task id P4-I1a). Run them one at a time:
- `check.py suite output`, `check.py suite runloop` and `check.py suite kelpstep` are heavy (kelpstep ~8.2 GB, ~10
  min). Run each in the foreground, under its own machine lock, at most twice each.
- Expect:
  - output, runloop, kelpstep: all pass, including the seven D-121 tests;
  - conversion / wfield unaffected (run once at the end if you touched shared code).
- gpu dry-plan file: `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider tests/contract/gpu/test_g44_plan.py`
  with ORCHESTRA_GPU_LOCK=held for that command only. Report pass / stub per test.
- P4-B1 (numerics) runs in parallel on the gpu RNG file: one heavy run at a time; while a heavy run waits for the
  lock, start no light runs (D-117).

**Contract sections.** As listed. **Tests that must pass.** Suites output, runloop and kelpstep in full; no NEW
failures elsewhere.
**Attempt budget.** 5 failing runs per signature. **Dependencies.** main f64048a0 (P4-T4g/T4h, final freeze).
**Out of scope** (P4-I1b and P4-B2):
- the GPU branch of _run.py: DM4, HD2, the prefetcher thread and streams (RT4-RT6), launch timing PB5;
- device resume (RD2);
- MX1, SB2, bench/;
- any kernel.

**Commits.** Commit on your branch. No Co-Authored-By trailer (CLAUDE.md).
**Report.** Your final message is the report (ORCHESTRA section 8 template). Include the commit hash, the branch, the
suite results files, and the list of tests left for P4-I1b. The conductor saves it as
orchestra/reports/P4-I1a-integration-engineer.md.
