# P4-T4f gpu contract notes from P4-T4d / P4-T4e — architect

Brief: orchestra/briefs/P4-T4f-architect-gpu-test-notes.md. Main checkout at HEAD 96093379. Nothing committed by the
agent.
Cost: 246,510 tokens, 79 tool uses, 683 s.

Conductor check:
- Only MERGE_SPEC.md and DECISIONS.md changed (plus the conductor's STATUS.md).
- Five rows were amended in place: FK11, AS3, AS5, LT1, CS1. The CS1 row carries the note on a backward run (dt < 0).
- The clarification markers are present.
- OPEN-69..74 were added.
- The only manifest mismatch is the expected tests-scope one on MERGE_SPEC.
- The contract draft is uncommitted until the checkpoint.

## Result
- 6 class (A) clarifications, D-125 (a)-(f): FK11 (2) py_func, FK11 (3) float atomics, CS1 with dt < 0, the AS3 INFO
  format, the LT1 kernel names, AS5 under WSL. The frozen tests need no change for any of them.
- 6 class (B) items, OPEN-69..74, for the human:

| OPEN | Note | Recommendation | Test impact |
|---|---|---|---|
| OPEN-69 | RR4: a 72-step run never changes bracket | (a) write the frozen two-call protocol (36 + 72 = 108 steps) into RR4 and into the prefetch_determinism horizon text | none |
| OPEN-70 | RT4 / RT6: reader hook | (a) a named reader hook in parcels.gpu.device, looked up at every read | stub + test change + re-freeze |
| OPEN-71 | RT4: record number in the reader-exception message | (a) the test checks record 3, if OPEN-70 (a); else (b) reduce the test idea | with OPEN-70 |
| OPEN-72 | RG3: typed-IR part untested | (b) drop it from the test idea (covered by F-R bitwise + PTX) | none |
| OPEN-73 | DS7 / BH7 plan patch points | (a) write the frozen convention (module tables in _device.py) into DS7 / BH7 | none |
| OPEN-74 | AS4 (2) step-boundary sampling | (a) the measuring process samples (baseline, sampler thread, after the run) | none |

- Note 7 (restart children at 2.5 M slots): no contract change; it is a test-cost / scheduling matter.

## Main finding (OPEN-70)
The frozen prefetch tests patch xarray `ImplicitToExplicitIndexingAdapter.get_duck_array` on the reader thread. The
fixture field set is `fillna(0.0)`-materialised (tests/contract/runloop/_rl.py:146), so a correct reader slices NumPy
arrays and never reaches that patch point. This finding comes from reading the code, not from a run.

Two tests are then likely to fail against a correct build:
- test_g42_prefetch.py::test_rt6_the_delayed_run_has_late_records_so_the_comparison_can_fail;
- test_g42_prefetch.py::test_rt4_a_reader_exception_is_raised_on_the_main_thread_naming_a_record.

In addition, the [delayed] case of test_rt7 would compare two undelayed runs. This must be decided before BUILD.

## Out of scope, noticed
- The `KernelInfo.py_func` stub docstring could take the D-125 (a) reading at the next stub edit.
