# P4-I1b — integration-engineer (sonnet, high) — the GPU run path (rest of v1.66 P4-I1, D-122 (3))

**Goal.** The rest of v1.66's P4-I1, after P4-I1a (`_device.py`, kelp_device) merged:
1. **The GPU branch of src/parcels/kelp/run/_run.py:**
   - K3 device choice through resolve_device;
   - DM4: the run uses the parcels.gpu.cuda device run API (allocate_device_soa, soa_to_device / soa_to_host,
     allocate_record_slots, load_record, device_step, step_scalars), imported lazily (CX1);
   - HD2 sync points; CX3 (one context, one thread);
   - the prefetcher (RT3-RT7):
     - one `parcels-kelp-prefetch` daemon thread that calls `parcels.gpu.device._device.read_record_host`, looked up
       at every read (D-127, RT4 (iii));
     - pinned staging with the pageable fallback and its WARNING;
     - the ring and streams;
     - the late-prefetch accounting in PrefetchStats (incl. `loads`, D-119);
     - a reader exception re-raised on the main thread with `record <index>`;
   - launch timing PB5 and LaunchStats;
   - the accessors of _device.py on a GPU set (the parts P4-I1a left as NotImplementedError).
2. **_io.py:** the checkpoint download from a GPU set (RD1) and the device resume (RD2: the cold loads idx_a, then
   idx_b, in RT6 order; D-120).
3. **MX1** in the front end; **SB2**'s incremental structures (OPEN-66 (a)).
4. **bench/:** the fork_gpu contender and the BR3 / BR4 fields (startup split, environment block).

**Files to read.**
- /home/danliba/parcels-gpu/orchestra/briefs/_common.md.
- orchestra/reports/P4-I1a-integration-engineer.md.
- DECISIONS D-084, D-118..D-127.
- MERGE_SPEC:
  - K3, C6; DM4; HD1-HD3; CX1-CX6;
  - v1.50 RT1-RT8; v1.54 RD1-RD3;
  - MX1, SB2, PB5, LT1-LT3, TM1-TM3;
  - BR3, BR4;
  - v1.66 BUILD split.
- tolerances.yaml P4.G4.1 run_path, P4.G4.2 prefetch_determinism.
- src/parcels/gpu/{device,cuda}/interfaces.py, src/parcels/gpu/device/_device.py.
- src/parcels/kelp/run/_run.py, src/parcels/kelp/io/_io.py, bench/.
- tests/contract/gpu/test_g41_run_path.py, test_g41_resume.py, test_g42_prefetch.py, _g42lib.py, test_g44_plan.py
  (read only).

**Files you may write** (in your worktree):
- src/parcels/gpu/device/_device.py;
- src/parcels/kelp/run/_run.py;
- src/parcels/kelp/io/_io.py;
- the front-end file holding MX1 (name it in your report);
- bench/.

No interfaces files, no src/parcels/gpu/cuda/, no tests/, no contracts.

**Tests.** Until P4-B2 merges, the GPU-path tests fail on the parcels.gpu.cuda stubs. That is expected; list them.
What must pass on your branch:
- suites output, runloop and kelpstep in full. The seven D-121 tests are real failures (D-122 (2)). No new failures.
- P4a test_g23b_mixed_paths, test_g31a_host_bookkeeping, test_g33a_* (if not already green after P4-I1a);
- G4.4 test_g44_plan;
- conversion and wfield unaffected.

If P4-B2 has merged by the time you finish, rebase or merge main into your branch and run test_g41_run_path,
test_g42_prefetch and test_g41_resume once each.

**How to run.** Worktree, orchestra/bin/run, task id P4-I1b.
- The heavy suites one at a time, under the machine lock, at most twice each.
- Single gpu files with
  `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <file>`
  with ORCHESTRA_GPU_LOCK=held for that command only.
- P4-B2 runs in parallel: one heavy or GPU run at a time. While a run waits for a lock, start no light runs.
- No `gates`.

**Attempt budget.** 5 failing runs per signature. **Dependencies.** main 2a45bf93 (P4-I1a + P4-I1a2 merged; report orchestra/reports/P4-I1a2-integration-engineer.md). SB2 (2) (the queue flag in kelp_output_codes) is yours too. kelpstep baseline at 2a45bf93: 215/218, the 3 failures are test_g23b_mixed_paths x2 (yours, MX1) and test_cx2 (P4-B2). Run check.py as `orchestra/bin/run python tests/check.py suite <name> --task P4-I1b`.
**Out of scope.** Kernels and device code (P4-B2); contract or tolerance changes (report them).
**Commits.** Commit on your branch. No Co-Authored-By trailer (CLAUDE.md).
**Report.** Your final message is the report (ORCHESTRA section 8 template). Include the commit hash, the branch, the
suite results files, the per-file gpu results, and the tests left for P4-B3. The conductor saves it as
orchestra/reports/P4-I1b-integration-engineer.md.
