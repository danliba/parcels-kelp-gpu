# P4-T4i — test-engineer (sonnet, medium) — stale frozen tests found by P4-I1a (D-128); re-freeze

**Goal.** Fix three test defects (D-128 (1)-(3)). The contract is unchanged. Each fix makes the test assert what the
approved contract says, and no expectation changes.
1. **C6 line end.** v1.47 DM5 (approved D-104) appends `device=<value>` at the end of the C6 INFO line. Six frozen
   tests still assert that the line ends with `mesh_source=<x>`:
   - tests/contract/kelpstep/test_g23_user_script.py:118;
   - tests/contract/kelpstep/test_g23_run_config.py:187, :193, :199, :223, :232.
   Change each to assert the `mesh_source=<x>` field as a whole field. Do not add device assertions: test_cx1_a owns
   the line end.
2. **Resume line.** tests/contract/runloop/test_g33_resume.py:73 expects exactly
   `KELP path: resumed from checkpoint {path} at step 360`. Per v1.34 CK11's test idea (amended D-106 (4); v1.54 RD2),
   the line gains `device=<value>`.
   - Read the CK11 / RD2 text for the exact form and position.
   - Assert that form with `device=cpu` (this test runs on the CPU path).
   - If the contract does not fix the exact form, stop and report it as a contract question; do not guess.
3. **The AS2 digits bug.** tests/contract/gpu/test_g44_plan.py:90 checks "MERGE_SPEC v1.51 AS2" inside `digits(msg)`,
   which strips spaces. Match that one part against the raw message; keep `digits` for the numbers.

Then:
- run the changed files once each:
  - kelpstep test_g23_run_config.py and test_g23_user_script.py: on main they PASS before your change and must still
    pass (the C6 line on main has no device= yet);
  - runloop test_g33_resume.py: on main it will now FAIL on the resume-line test only (the implementation comes in
    P4-I1a2). Record that;
  - gpu test_g44_plan.py: stub (main has no _device.py);
- re-freeze (`verify_manifests.py freeze tests`, then `check`).

The ids are unchanged; do not rename tests.

Commands (main checkout, through orchestra/bin/run):
- CPU files, one at a time under the machine lock:
  `python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py machine --exclusive -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <file>`.
- The gpu file with the gpu lock command and ORCHESTRA_GPU_LOCK=held.
- No full suites, no `gates`.

**Files to read.** orchestra/briefs/_common.md; DECISIONS D-104, D-106, D-121, D-128; MERGE_SPEC DM5, C6, CK11, RD2,
AS2; the files above.
**Files you may write.**
- the four test files named above;
- tests/MANIFEST.sha256.
**Tests that must pass.** As stated above; verify_manifests check OK.
**Attempt budget.** 3 runs per file. **Dependencies.** main 8a0a3530.
**Out of scope.** src/, contracts, check.py, other tests.
**Report.** Your final message is the report (section 8 template). Include before / after per assertion (file:line),
the run results, the frozen count and the MANIFEST sha256. Hand it back exactly once.
