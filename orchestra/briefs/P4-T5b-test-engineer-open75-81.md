# P4-T5b — test-engineer — apply OPEN-75, -76, -77, -78, -79, -81 to the frozen tests; re-freeze (D-142, D-143)

**Goal.** The human approved these as recommended (D-142). Each change makes the test assert what the contract says
(after P4-T5a's text, D-143). Do not rename tests; test ids stay the same (expected_ids unchanged), unless a change
truly needs a new id: then stop and report.
1. **OPEN-75** tests/contract/gpu/test_g43_ptx_scan.py:150-170 (test_fk11_4_self_test_fastmath_true_...): the planted
   fastmath=True kernel must be one whose fastmath the scan can see on numba-cuda 0.30.4 (a float32 math.cos -> fast
   libdevice call), or read the planted kernel's NVVM options / PTX. Follow FK11 as P4-T5a worded it. Evidence of why:
   orchestra/reports/P4-B2a2-numerics-engineer.md item 1.
2. **OPEN-76** tests/contract/gpu/conftest.py:62: HD3_FILTER = "error:.*Host array used in CUDA kernel:Warning" (numba
   prefixes the message with ESC[1m; warnings filters use re.match). Report item 2.
3. **OPEN-77** tests/contract/gpu/test_g41_wfield.py:119-120: drop the assertion that a float64 w_file_up raises; replace
   it with "a float64 w_file_up is accepted and equals the CPU result" if that fits the test cheaply. Contract W9
   (MERGE_SPEC :868) allows float32 or float64 w_file_up. (P4-B2d makes the GPU accept it.)
4. **OPEN-78** tests/contract/gpu/test_g44_soa.py:194-205: free dsoa in the test body (`del dsoa; gc.collect();
   synchronize()`) so the bytes can be seen freed. _free (:27-30) cannot drop the caller's reference.
5. **OPEN-79** tests/contract/gpu/test_g43_time_blend.py:144-165 (_host_from_fixture, test_fk4_2) and test_fk4_3 (:168 on,
   same start state): take the START state (lon, lat, z, status, failure_reason, elem0) from
   ~/data/golden/p2/kelp_step/start_h000.npz (already in tests/golden/MANIFEST.sha256:55); take alpha, dt, dt_to_next and
   u, v, w from F-C blend/start_h000_a037.npz. Evidence: orchestra/reports/P4-T2v-oracle-keeper.md.
6. **OPEN-81** tests/contract/gpu/_gs1_child.py (:5 docstring, :44 LIFE_S, :131 the lifetime kernel): delete only
   even-numbered particle ids at age >= 43200 s, exactly as D-143 words GS1. Check test_g44_vram.py and
   test_g45_launch_time.py (and _g45lib.py) for counts that follow from the old lifetime and align them with D-143.
   tests/contract/gpu/test_g41_run_path.py:46 / :93 already deletes even ids; leave it unless D-143 says otherwise.

**Then:** run each changed gpu file once (single-file command below; on main OPEN-77's file will fail only on the
float64 assertion until P4-B2d merges — record it). Do NOT run tests/contract/gpu/test_g45_jit.py (OPEN-80 pending). Then
re-freeze: `python3 -I orchestra/bin/verify_manifests.py freeze tests`, then `... check` (the freeze must include
P4-T5a's MERGE_SPEC / tolerances).
Single gpu files:
`python3 -I /home/danliba/parcels-gpu/orchestra/bin/lock.py gpu -- systemd-run --user --scope -q -p MemoryMax=8960M -p MemorySwapMax=4G orchestra/bin/run python -m pytest -q -p no:cacheprovider <file>`
with ORCHESTRA_GPU_LOCK=held for that command only. GS1-reading files (test_g44_vram, test_g45_launch_time) start the GS1
child: run them together in one command. No full suites, no `gates`; never kill processes.

**Files to read.** orchestra/briefs/_common.md; DECISIONS D-133..D-143; the files above; reports named above.
**Files you may write.** the test files named above (test_g43_ptx_scan.py, conftest.py, test_g41_wfield.py,
test_g44_soa.py, test_g43_time_blend.py, _gs1_child.py, and test_g44_vram.py / test_g45_launch_time.py / _g45lib.py only
if D-143 requires); tests/MANIFEST.sha256 (via the freeze).
**Attempt budget.** 3 runs per file. **Dependencies.** main after P4-T5a (D-143).
**Out of scope.** src/, contracts, check.py, orchestra/bin, test_g45_jit / OPEN-80.
**Report.** Final message (section 8): before / after per change (file:line), the run results per file, frozen count and
the MANIFEST sha256. Hand it back exactly once.
