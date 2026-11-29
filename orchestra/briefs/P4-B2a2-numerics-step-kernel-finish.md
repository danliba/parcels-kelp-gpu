# P4-B2a2 — numerics-engineer (OPUS, high) — finish P4-B2a: three open items + the missing report (D-131)

**Where (D-129 procedure).** In your own worktree, FIRST run `git merge --no-ff worktree-agent-ae419400a1d75e883`.
That branch is at ff4bf0c9 and holds P4-B2a's 5 commits:
- _step.py, _kernels.py, _parity.py, _probes.py;
- the helpers _rn, _mathfn, _ledger.
If the merge conflicts, stop and report. Then work and commit on your own branch.

**State** (conductor runs on ff4bf0c9, gpu suite seq 34 + single-file runs).
- Passing: test_g41_per_step 24/24, find_elements 5/5, reference 6/6, parity_api 12/16, test_g45_clock_scan 6/6.
- Every other failure raises NotImplementedError("P4-B2b"/"P4-B2c"), which is expected, with these exceptions:
  - test_g43_ptx_scan.py::test_rg3_rg7_... ("no RNG kernel", which is B2b);
  - the three open items below.

**Goal: the three open items, each fixed or explained with evidence.**
1. **tests/contract/gpu/test_g43_ptx_scan.py::test_fk11_4_self_test_fastmath_true_is_reported_by_the_ir_scan**
   fails: "fastmath=True planted must be reported: []". The production IR scan (FK11 (2)) must report a planted
   `fastmath=True`. Read the test (:150-170) to see which of your functions it calls, then fix that function.
2. **tests/contract/gpu/test_g43_source_scan.py::test_hd3_a_numpy_argument_to_a_kernel_is_an_error_in_this_suite_and_the_warning_switch_is_not_off**
   fails: "DID NOT RAISE Warning". NumbaPerformanceWarning "Host array used in CUDA kernel" is emitted but not raised
   as an error.
   - The gpu conftest's HD3 filter is supposed to make it an error.
   - Find out whether your code (or something it imports) changes the warning filters or the numba config switch
     (HD3: the warning switch must not be off).
   - If your code causes it, fix it.
   - If the frozen conftest / test is wrong, do NOT edit it: report it with evidence as a test defect.
3. **Order dependence of test_g43_math_probes.py.** All 6 tests fail in the full gpu suite run (seq 34, each in
   ~0.0005 s), but all pass when the file runs alone.
   - Find what an earlier gpu file leaves behind that breaks `math_mode_probes()`. Candidates: a cached failure in
     your module, a context or stream state, the warning filter.
   - Fix it if it is in your code; otherwise report it with evidence.
   - Reproduce first with a short ordered run (the earlier files of the suite, then test_g43_math_probes.py), not the
     whole suite.

**Then:**
- run `orchestra/bin/run python tests/check.py suite gpu --task P4-B2a2` ONCE at the end;
- run the kelpstep test test_g23b_no_cuda_import.py once under the machine lock (test_cx2 must pass).

**Turn plan.**
- Commit after each item.
- Stop new work by turn ~75, then run the final gpu suite and write the report.

**Files to read.**
- /home/danliba/parcels-gpu/orchestra/briefs/P4-B2a-numerics-step-kernel-parity.md (the parent brief; same rules,
  same line ranges);
- DECISIONS D-130, D-131;
- the three test files above, the gpu conftest (tests/contract/gpu/conftest.py, read only), and your merged code.

**Files you may write.** Under src/parcels/gpu/cuda/ only, not __init__.py and not interfaces.py.

**Commands.**
- Single gpu files:
  `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <files>`
  with ORCHESTRA_GPU_LOCK=held for that command only.
- The conductor is running heavy CPU suites in parallel: one GPU or heavy run at a time.
- Keep Python heredocs out of commands that also name orchestra/bin paths. No `gates`.

**Attempt budget.** 5 failing runs per signature.
**Out of scope.** B2b / B2c names, tests, contracts.
**Commits.** Commit on your branch. No Co-Authored-By trailer.
**Report.** Your final message is the report (section 8). It also stands in for P4-B2a's lost report. Include:
- the commit hash and branch;
- per-file results of the final gpu suite run (results file name);
- per_step max errors;
- the math_mode_probes table;
- scan counts (kernels × signatures);
- each open item: cause and fix, or evidence of a test defect;
- the failures expected for B2b / B2c / P4-B3.

Hand it back exactly once.
