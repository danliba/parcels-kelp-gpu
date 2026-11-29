# P4-B2a — numerics-engineer (OPUS, high) — _step.py skeleton, helpers, step kernel + parity API, scan machinery (D-130)

**Why this brief is narrow.** P4-B2 ran out of turns while reading the contract (D-130). Read ONLY the line ranges
below, and in this order. Do not read the whole MERGE_SPEC.

**Turn plan** (your limit is about 100 turns):
1. By turn ~15: start the files from the three helpers (step 1 below) and commit the skeleton (step 2).
2. Commit after each milestone (3a, 3b, 3c).
3. Stop new work by turn ~75. Then run the final checks and write the report. List anything unfinished as "not done".

**Goal.**
1. **Helpers.** Copy these three files into your worktree as your starting point, then review them against FK8-FK10
   and keep or fix them:
   - /home/danliba/parcels-gpu/.claude/worktrees/agent-a23082beecf8cf862/src/parcels/gpu/cuda/_rn.py
   - /home/danliba/parcels-gpu/.claude/worktrees/agent-a23082beecf8cf862/src/parcels/gpu/cuda/_mathfn.py
   - /home/danliba/parcels-gpu/.claude/worktrees/agent-a23082beecf8cf862/src/parcels/gpu/cuda/_ledger.py
   They are an earlier opus session's untracked work. Read them, then write them into your worktree. Do not git-operate
   on that other worktree.
2. **Skeleton.** Write src/parcels/gpu/cuda/_step.py. It defines every name of `_CONTRACT_NAMES` in
   src/parcels/gpu/cuda/interfaces.py (:568-577, 29 names; DM6 binds all of them at once). The names owned by later
   parts raise NotImplementedError("P4-B2b") or NotImplementedError("P4-B2c"):
   - B2b: w_from_continuity, surface_fix, w_at_seam, rng_hash, rng_uniforms, rng_normals;
   - B2c: DeviceSoA, allocate_device_soa, soa_to_device, soa_to_host, DeviceRecordSlot, allocate_record_slots,
     load_record, device_step, DeviceMemoryUsage, device_memory_usage, device_alloc.
   Dataclasses owned by B2c may be defined fully now if that is simpler.
   Commit.
3. **Implement:**
   - 3a. The step kernel factory (FK1-FK6, BH4 hook argument) and the parity API (DM2):
     - RecordVelocity, StepMesh (both may be the CPU classes, DM2);
     - build_step_mesh, find_elements, kelp_rk4_step (upload, launch, download inside the call; the same refusals as
       the CPU);
     - StepScalars, step_scalars.
     Port the CPU build (src/parcels/gpu/step/_cpu.py, _cgrid.py, _search.py) operand for operand, with the _rn
     helpers and the _mathfn wrappers.
   - 3b. math_mode_probes (FK10).
   - 3c. KernelInfo, device_kernels, compile_scan_twin (FK11, OPEN-52 (a); py_func as D-125 (a)), and
     kernel_overload_count (PB2).

**Read, in this order** (MERGE_SPEC = /home/danliba/parcels-gpu/orchestra/contracts/MERGE_SPEC.md):
1. /home/danliba/parcels-gpu/orchestra/briefs/_common.md.
2. MERGE_SPEC rows:
   - v1.17 M1-M8 (:1333-1340);
   - v1.47 DM1-DM7 and HD1-HD3 (:2403-2412);
   - v1.48 FK1-FK11 (:2425-2435);
   - v1.62 BH4 (:2792);
   - v1.53 CX1-CX6 (:2570-2575);
   - PB2 (grep "^| PB2 ").
3. tolerances.yaml P4.G4.1 per_step, P4.G4.3 (grep).
4. src/parcels/gpu/cuda/interfaces.py: the docstrings of your names only.
5. The CPU build files above.
6. The test files below: their imports and helpers only, as needed.

**Files you may write** (in your worktree): src/parcels/gpu/cuda/_step.py, _rn.py, _mathfn.py, _ledger.py, and new
helper modules under src/parcels/gpu/cuda/. Not __init__.py, not interfaces.py, nothing outside that directory.

**Tests that must pass** (gpu suite files):
- test_g41_per_step, test_g41_find_elements, test_g41_parity_api, test_g41_bio_hook;
- test_g43_math_probes;
- test_g43_ptx_scan and test_g43_source_scan for the kernels that exist (list any failures that need B2b / B2c
  kernels);
- kelpstep/test_g23b_no_cuda_import.py::test_cx2_... (it needs parcels.gpu.cuda._step to exist).

Run single gpu files with:
`python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <file>`
with ORCHESTRA_GPU_LOCK=held for that command only.
- Run the kelpstep test with
  `orchestra/bin/run python -m pytest -q -p no:cacheprovider tests/contract/kelpstep/test_g23b_no_cuda_import.py`
  under `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py machine --exclusive -- ...`.
- At the end, run `orchestra/bin/run python tests/check.py suite gpu --task P4-B2a` ONCE. It records the results;
  failures owned by B2b / B2c / P4-I1b / P4-B3 are expected and must be listed.
- P4-I1b runs in parallel: one GPU or heavy run at a time.
- Keep Python heredocs out of commands that also name orchestra/bin paths (the guard rejects them). No `gates`.

**Attempt budget.** 5 failing runs per signature. If a per_step mismatch persists, stop and report it.
**Dependencies.** main (see the spawn message).
**Out of scope.** B2b / B2c names; the run loop; tests; contracts.
**Commits.** Commit on your branch. No Co-Authored-By trailer.
**Report.** Your final message is the report (section 8). Include:
- the commit hash and branch;
- per-file results;
- the per_step max errors;
- the math_mode_probes table;
- the scan counts;
- "not done";
- the list of failures expected for later parts.

Hand it back exactly once.
