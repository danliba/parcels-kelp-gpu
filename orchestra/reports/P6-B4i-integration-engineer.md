# P6-B4i integration-engineer: random walk (constant Kz and Kz file) in the run path
Brief: briefs/P6-B4i-integration-engineer-kz-run-path.md. The agent stopped at its 80-turn limit, after its last suite and before
its report. WRITTEN BY THE CONDUCTOR from the commit, the results files and the agent's log; the agent did not confirm it.
Branch worktree-agent-ae745a491931afa20, commit **ae6474fd** (on main f72e7825 + 7ccc5cef + 0bef2c44), worktree clean. NOT MERGED.

## What was built (diff read by the conductor: 4 files, +159 / -14)
- `_run.py`: the "not built yet" refusal is gone; KZ2's checks at the configuration check, each naming `kz_file`; Kz records in the
  CPU cache (KZ8); the Kz sums in the biology counts; a warning for capped columns with constant Kz.
- `_device.py`: Kz ring parallel to the record ring, "kz" in the plan's tracers (KZ7); the reader thread reads, cleans and counts
  sub-steps, the main thread uploads.
- `_devrun.py` (allowed by the conductor for this only): waits for the Kz slots' ready events, records their released events.
- `_io.py`: `kz_file` last in the checkpoint's forcing identity, file mode only (D-298 Q3).

## Results (all on ae6474fd, clean tree; read by the conductor from the results files)
| Suite | Result | Results id |
|---|---|---|
| bio | 225/227; fails: test_sn1_host_times (S1), test_rw4_substeps_equal_the_literal (R2) | 0000000131 |
| biogpu | 57 passed, 4 prototype skips (F-PROTO) | 0000000133 |
| gpu (full) | 274/274, with the 0.5 s limit test (LT1) | 0000000135 |
| runloop | 187/187 | 0000000137 |
| stream | 185/185 | 0000000138 |
0000000136 (stream) is void: started without --gpu, it ran no test.
The three Kz resume tests that waited for this task now pass. `verify_manifests.py branch`: 0 files outside engineering paths.

Diagnostic (scratch, CPU, not a test result): synthetic Kz file, checkpoint at step 80: resumed == unbroken bitwise; wrong
variable, missing file and wrong time axis are refused with `kz_file` named.
Dry memory plan, 2.5 M particles, 50 x 390 x 373, ring depth 4, without the static arrays: 764,035,040 B without Kz,
882,738,560 B in file mode (29,675,880 B more per record).

## Not covered
Kz through the GPU run path (plan == ledger, resume, GPU == CPU): no suite above drives it. P6-T2r runs the tests of P6-T2q that do
not need T1; the four that capture wait for T1.

## Questions
None new. R1 to R3 (P6-B4n), S1 and T1 stay open, so task 4 is parked (D-305).

Guard check: ONE refusal. A Python one-liner that read an earlier results file (runloop/0000000123) for test durations was read as a
write to it. Not retried; nothing written. Slip: a co-author trailer was removed by amending the agent's own unshared commit.
Cost: 287,688 tokens, 154 tool uses, 8,267.1 s (mostly waiting for locks and suites).
