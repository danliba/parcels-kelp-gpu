# P4-B2c — numerics-engineer (OPUS, high) — the device run API (D-130)

**Status: READY (2026-11-30).** Base: main 04caeea8 (P4-I1b, P4-B2a + P4-B2a2 merged). Known failures on a correct build: OPEN-75 (test_fk11_4 fastmath self-test) and OPEN-76 (HD3 filter), D-133; do not try to fix them. Baseline gpu suite: seq 46 (orchestra/reports/P4-B2a2-numerics-engineer.md). Was: spawn after the merge; commit named in the
spawn message. May run in parallel with P4-B2b.

**Why this brief is narrow.** P4-B2 ran out of turns reading the contract (D-130). Read ONLY the line ranges below, in
this order. Do not read the whole MERGE_SPEC.

**Turn plan** (limit about 100 turns):
1. By turn ~25: DeviceSoA + allocate_device_soa / soa_to_device / soa_to_host and device_alloc; commit.
2. Then DeviceRecordSlot, allocate_record_slots, load_record; commit.
3. Then device_step (in-kernel time blend, FK4) and DeviceMemoryUsage / device_memory_usage; commit.
4. Stop new work by turn ~70. Then run the final checks and write the report. List anything unfinished as "not done".

**Goal.** In src/parcels/gpu/cuda/_step.py (and helper modules under src/parcels/gpu/cuda/), replace the
NotImplementedError("P4-B2c") names:
- `DeviceSoA`, `allocate_device_soa`, `soa_to_device`, `soa_to_host` (v1.49 DS1-DS7);
- `DeviceRecordSlot`, `allocate_record_slots`, `load_record` (v1.50 RT1, RT5, RT9). `load_record` computes W on the
  device with the W device function. If P4-B2b has not merged yet, keep the W call behind one internal function and
  say so in the report: the conductor resolves the order at merge;
- `device_step` (v1.48 FK4, D-084): per-particle time interpolation from the two raw bracket records inside the kernel,
  using the merged step kernel factory. It does NOT port the full-field blend;
- `DeviceMemoryUsage`, `device_memory_usage`, `device_alloc` (v1.51 AS1, AS4; the ledger `_ledger.py` is merged).

Same math-mode rules as P4-B2a (M1-M8, FK7-FK11). HD1-HD3: no host numpy array is passed to a kernel.

**Read, in this order** (MERGE_SPEC = /home/danliba/parcels-gpu/orchestra/contracts/MERGE_SPEC.md):
1. /home/danliba/parcels-gpu/orchestra/briefs/_common.md.
2. MERGE_SPEC rows:
   - v1.47 DM4, HD1-HD3 (:2406, :2410-2412);
   - v1.48 FK4 (:2428) and FK5 (next row);
   - v1.49 DS1-DS7 (:2447-2485);
   - v1.50 RT1, RT5, RT9 (:2496, :2500, :2504);
   - v1.51 AS1, AS4 (:2523, :2526);
   - v1.66 test map rows for G4.1 record_upload and G4.4 (grep "test_g41_record_upload\|test_g44_").
3. tolerances.yaml: P4.G4.1 record_upload, P4.G4.4 soa_roundtrip, ledger_accounting, bytes_per_slot (grep).
4. src/parcels/gpu/cuda/interfaces.py: the docstrings of your names only.
5. Your merged code: src/parcels/gpu/cuda/_step.py, _kernels.py, _ledger.py (as needed); CPU SoA layout
   src/parcels/gpu/step/ (only what DS1 names).
6. Tests (read only, imports and helpers as needed): test_g41_record_upload.py, test_g44_soa.py,
   test_g43_time_blend.py, _gpulib.py, _g44lib.py.

**Files you may write** (in your worktree): src/parcels/gpu/cuda/_step.py and helper modules under
src/parcels/gpu/cuda/. Not __init__.py, not interfaces.py, nothing outside that directory.

**Tests that must pass** (gpu suite):
- tests/contract/gpu/test_g41_record_upload.py (the W-dependent cases may wait for B2b; list them);
- tests/contract/gpu/test_g44_soa.py;
- tests/contract/gpu/test_g43_time_blend.py, and test_g43_* re-run with all kernels;
- test_g41_parity_api.py: the 4 cases P4-B2a left failing, if they need only your names;
- no new failure among the files P4-B2a/B2a2 left passing;
- kelpstep/test_g23b_no_cuda_import.py (test_cx2 stays passing).
Tests that need the run path (_run.py, P4-B3) may still fail: list them.

**Commands.**
- Single gpu files:
  `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <files>`
  with ORCHESTRA_GPU_LOCK=held for that command only.
- The kelpstep file under `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py machine --exclusive -- ...`.
- At the end, `orchestra/bin/run python tests/check.py suite gpu --task P4-B2c` ONCE.
- P4-B2b may run in parallel in another worktree: one GPU or heavy run at a time. Do not kill processes.
- Keep Python heredocs out of commands that also name orchestra/bin paths. No `gates`.

**Attempt budget.** 5 failing runs per signature. If a numerics mismatch persists, stop and report.
**Dependencies.** main with P4-B2a + P4-B2a2 merged (commit in the spawn message); P4-I1b merged (the GPU run path
that calls these names).
**Out of scope.** B2b names (W and RNG twins); _run.py, _device.py, the prefetcher thread (integration); tests;
contracts; tolerances.
**Commits.** Commit on your branch. No Co-Authored-By trailer.
**Report.** Your final message is the report (ORCHESTRA section 8). Include: commit hash and branch; per-file results
of the final gpu suite run (results file name); record_upload and soa round-trip results; bytes per slot; ledger vs
plan; scan counts with all kernels; "not done"; failures expected for P4-B3.
Hand it back exactly once. The conductor saves it as orchestra/reports/P4-B2c-numerics-engineer.md.
