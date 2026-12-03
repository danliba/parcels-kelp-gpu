# P5-T4d Phase 5 step-3 final freeze — test-engineer (sonnet, medium) — runs 1 and 2
Brief: briefs/P5-T4d-test-engineer-freeze.md · Main checkout · Commits: committed by the conductor (freeze commit)
Cost: run 1 111,660 tokens, 26 tool uses, 179 s; run 2 207,961 tokens, 127 tool uses, 9,196 s (from the agents'
returned usage)

## Result
DONE. Tests frozen: `verify_manifests.py freeze tests` "froze 170 files"; `check` "manifests OK" (re-checked by the
conductor). src/ and golden data untouched; run 2 made every test edit with Write / Edit (D-178).
For the conductor / human:
- Timing: test_g01_timing[data] failed once more on a quiet machine (warm 109.33 s vs 60 s, right after the heavy
  stub-failures / proof runs), then passed in a `-k` re-run (41.93 s) and in the gates harness run (77/77). Flaky;
  not counted as passed. Test and limit unchanged.
- G3.3b evidence REJECTED in the gates run: the tree changed during the 32-min runloop suite (the conductor wrote two
  BUILD briefs into orchestra/briefs/ meanwhile). The 12 g33b tests fail on the stubs anyway (expected before BUILD).
- stream expected ids 173, not 147: step 1 added 26 tests (SK5 1, AO4 5, G5.7 20).

Run 1 (stopped in step 1 on a guard false positive; see STATUS 2026-12-03): SK5 (3)/(4) in _looplib.py
(slot_facts, written_by, room_writes, leaked_slot_violations), scripts/g54_child.py, test_g54_looped_run.py (new
planted-violation test; non-vacuity: at least one write needed room). Checked unchanged in run 2.

## What changed (step 1, run 2; tests/contract/stream/)
- _boundarylib.py rewritten: F-B loader to the fixed layout (exact names, extra files reported, npz keys / dtypes,
  release_t all 0); reference_problems reads PROVENANCE structurally (code, sampler.commit 40-hex ≠ gate-P4, sampler
  fields, release_file, run_config, files, inputs, bc9_counts + both self-checks); partial-bottom by CV4 (cv4_partial);
  every BC9 count via kelp_element_lookup inside the cached run_gpu; new run_gb8 (W10 GPU, 100 particles, 2 steps, no
  F-B) and pure gb8_problems.
- test_g57_boundary_parity.py: 20 new tests (directory, bc9 form, 2 BC4, 2 reporting, counting self-test, 13 GB8).
  GB8 checks + non-vacuity use no `fb`: they fail on the stubs, never skip.
- AO4: writer_patch records writer instance, type, rows; counts other write paths. New write_call_problems + 5 tests
  in test_g53_async_output.py (one write_table per write on one instance; n-th call rows = n-th row group; thread;
  no other path; planted self-test).
- No change needed: AO6 (last write tested at raise_at=7), P5-T1i, P5-T1j, D-175.

## Step 2: regression-lock proofs
Scratch pytest plugin /home/danliba/oracle-scratch/p5t4d/plugins/p5t4d_break.py (patches helpers after collection;
via PYTEST_ADDOPTS through check.py; no repo file changed). Every file with tests passing on the stubs was broken
once; failing ids per file in break_g51.txt, break_g42b_g43a_g44a.txt, break_g53_g54_g57.txt, break_g32d.txt (all in
/home/danliba/oracle-scratch/p5t4d/). Files covered: test_g51_ring_loads, test_g51_time_interp,
test_g51_trajectory_wrap, test_g42b_reference_identity, test_g43a_dispatcher_options, test_g43a_ledger_scan,
test_g44a_context_reset, test_g53_async_output, test_g53_stock_readable, test_g53_writer_error, test_g54_looped_run,
test_g57_boundary_parity, output/test_g32d_stock_row_groups. Existing planted-defect self-tests also named in the
agent's report (ring_loads, time_interp, g42b, trajectory_wrap). g21c (24) and g33b (12) have no passing tests on the
stubs.

## Step 3: expected ids
| suite | before | after | change |
|---|---|---|---|
| kelpstep | 218 | 242 | +24 |
| output | 80 | 85 | +5 |
| runloop | 116 | 128 | +12 |
| stream | 55 | 173 | +118 (92 P5-T4b + 26 step 1) |

## Step 4: stub failures (stubfail_<suite>.txt)
| suite | tests | passed | stub | assert | code | other |
|---|---|---|---|---|---|---|
| stream | 173 | 71 | 56 | 32 | 0 | 0 |
| kelpstep | 242 | 218 | 7 | 17 | 0 | 0 |
| output | 85 | 85 | 0 | 0 | 0 | 0 |
| runloop | 128 | 116 | 0 | 12 | 0 | 0 |
Known failing stream tests (AC1 twin options, AC3 direct-reset frees) still fail. Passing stream tests all proven in
step 2.

## Step 5: timing
timing_harness.txt: 76/77, data warm 109.33 s (cold 110.7 s), harness 41.11 s, mesh 5.29 s. timing_harness_rerun.txt
(`-k test_g01_timing`): 3/3, data warm 41.93 s, harness 22.06 s, mesh 5.13 s. Quietness checked with `ps` (pgrep
pattern matched the agent's own command line).

## Step 6: freeze
froze 170 files; manifests OK.

## Step 7: gates P5a (gates_P5a.txt; ~/.orchestra-results/gates-P5a-ea14967531.json)
| row | result | note |
|---|---|---|
| G0.1d | PASS | harness 0000000143 |
| G2.1c | FAIL | 24 g21c tests fail (expected before BUILD) |
| G3.2d | PASS | output 0000000145, 85/85 |
| G3.3b | FAIL, evidence REJECTED | tree changed during the run (conductor's briefs); g33b fails on stubs anyway |
| G4.2b | PASS | stream 0000000147 |
| G4.2c | REPORT | orchestra/perf/P5-G4.2c-order.md |
| G4.3a | FAIL | only the AC1 compile-scan twin test |
| G4.4a | FAIL | only the AC3 direct-reset frees test |
Stream run 603.9 s: 85 failed, 71 passed, 14 skipped, 3 errors (the ao7 stock-readable tests; counted as stub).

## Attempts
Signature for timing: second quiet failure (see STATUS); within budget.

## Contract issues
None.

## Out of scope, noticed
1. Gates runs take ~80 min (runloop ~32, kelpstep ~13); any write under the checkout meanwhile rejects later suites'
   evidence.
2. The fb-dependent G5.7 code is only checked through planted self-tests until F-B exists; first real look at P5-B2.
3. GB8's verdict is P5-B2's.
