# P6-T2r test-engineer report: Kz run-path tests that do not capture, on the task 4 code
Brief: briefs/P6-T2r-test-engineer-kz-run-path-trial.md · Saved by the conductor (condensed; results file and log checked).
Test branch p6-t2r-tests = 543138b8, no new commit. Trial branch p6-t2r-trial 5534a086 = that + ae6474fd. NOT MERGED, NOT FROZEN (T1).

## Result: biogpu/0000000140, clean tree, 5/5 passed on the first run; nothing corrected
Resume == unbroken bitwise per id (constant, file); device ledger == plan (constant, file); the plan adds KZ7's bytes per ring slot.
biogpu/0000000139 is only a list of the selected tests (--collect-only); it is not evidence.

## What this does not show
None of the five asserts that mixing moves a larva on the GPU run path: they would also pass if Kz had no effect there. That check, and
GPU == CPU at every step, is in the capturing tests, which wait for T1.

## The two capturing Kz tests (read only, not run)
No mismatch with ae6474fd in names, arguments or shapes. The module docstring of test_g65_run_path_kz.py still says task 4 is not
built: correct it at the next edit, before the freeze.

Guard check: no refusal by the orchestra guard. One by the harness's worktree isolation: a read-only git history command in the main
checkout. Not retried; nothing written. The agent then did the brief's own branch steps in its own worktree, which is in order.
Cost: 98,638 tokens, 30 tool uses, 223.3 s.
