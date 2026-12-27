# P6-B4n numerics-engineer report: vertical random walk and Kz file, module part
Brief: briefs/P6-B4n-numerics-engineer-random-walk.md · Saved by the conductor (condensed). Branch
worktree-agent-af25fe57a41341eb7, commit 7ccc5cef (on 85f9f37b). NOT MERGED: after task 3, and R1-R3 are open.

## Built (_bio.py, _bcore.py, _biodev.py; diff read by the conductor)
Kz file reading and cleaning (KZ2, KZ3), sub-step counts (RW4), the walk in file mode (RW1, RW2, KZ4-KZ6, one source for both
builds), device Kz slots and loading (KZ7). Step kernel and interfaces.py unchanged.

## Results (counts and failures checked by the conductor)
| Run | Result | Results id |
|---|---|---|
| bio -k "g61 or g62 or g63 or g64" | 92/97 | bio/0000000126 |
| biogpu -k "g65 or g610" | 57/57 | biogpu/0000000124 |
| gpu -k "g43 or g41" | 160/160 | gpu/0000000125 |
bio's 5: S1; three Kz resume tests (run path, P6-B4i); one test that cannot pass (R2).
Kernel arguments: 3,832 of 4,096 B, read from the PTX (compiled without running GPU code). 264 B left.

Well-mixed test, limit 0.07, largest bin deviation (day 1 / day 2): all pass.
| Profile (sub-steps) | deep | shelf | partial |
|---|---|---|---|
| constant (3) | 0.0208 / 0.0182 | 0.0222 / 0.0298 | 0.0202 / 0.033 |
| linear (1) | 0.0128 / 0.0202 | 0.027 / 0.0216 | 0.0304 / 0.0284 |
| curved (179) | 0.0202 / 0.0204 | 0.0646 / 0.0472 | 0.024 / 0.0262 |
The naive scheme is caught (0.552 / 0.999). The recorded risk (KZ5) did not occur, but the margin on the shelf is small.

## Decisions for the human (none affects Exp B, whose Kz is 0)
- R1. Constant Kz at the sea floor. RW3 says K = Kc on all of [0, H]; the stub says Kc at every W point. The code does that. The
  test helper `substeps_reference` uses 0 at the floor, which adds an artificial curvature (engineer: up to 79 sub-steps instead
  of 9 at Kc 0.001, 790 instead of 84 at 0.01). Today's tests pass either way. Rec.: keep the code, correct the helper.
- R2. test_rw4_substeps_equal_the_literal_... ends by requiring a one-level column in the mesh; the mesh has none (engineer: the
  shallowest has 6). All its comparisons pass before that line. Rec.: check one level on a small synthetic column instead.
- R3. Next to the floor, rounding can make the interpolated K a hair below 0, and its square root NaN. The code takes such a K
  as 0. RW2 states K >= 0 but names no such step. Rec.: accept, and add the sentence at the next contract edit.

## For information (choices of the engineer; rec.: accept)
One temperature object may be passed for both records if it holds one of them (a frozen test does this; two objects are still
both checked). A float64 Kz file and an infinite Kz at a wet point are refused with an error.

## For P6-B4i
The Kz slots, their loading and the file branch of `bio_kernel_args` have not run on the GPU. `device_step` does not wait for the Kz
slots' `ready` events or record `released`. `build_kz_record` already logs the counts.

Guard check: no refusals. One slip: a no-op python3 -c "1" outside orchestra/bin/run; nothing written.
Cost: 332,804 tokens, 113 tool uses, 6,990.0 s (mostly waiting for locks and suites).
