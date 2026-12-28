# P6-T2s test-engineer report: R1, R2 and the capturing run-path tests (D-309)
Brief: briefs/P6-T2s-test-engineer-r1-r2-t1.md · Saved by the conductor (condensed; results files, diff and log checked).
Branch p6-t2s-tests, tip **e7eab5df** (on 543138b8). Trial p6-t2s-trial 14f0fef5 = that + ae6474fd (task 4). NOT MERGED, NOT FROZEN (D-310).

## Changes (logged change of frozen tests, reason D-309; no tolerance)
- R1: `substeps_reference`: a constant Kc is Kc at every W point, the floor included. File mode unchanged.
- R2: the one-level check runs on a small synthetic mesh for both settings; all earlier comparisons stay. Two injected faults make it fail.
- test_g65_run_path_kz.py: docstring; the kernel comparison also records how far the walk moves larvae (no assertion changed; beyond the brief).

## Results
| Run | Result | Results id |
|---|---|---|
| bio -k g64 | 28/28 | bio/0000000147 |
| biogpu -k run_path (the four capturing tests included) | 13/13 | biogpu/0000000148 |

Mixing works through the full GPU run: all 300 larvae moved in all 27,000 larva-steps, GPU = CPU bit for bit at every step. Constant Kz 1e-3
m2/s: mean step 1.24 m; theory for this scheme: sqrt(2 K dt) = 1.55 m, times 0.8 = 1.24 m (conductor). Test inputs, not a science result.
These results are with the temperature rule from before D-308.

Slips: it printed about 60 lines of the implementation of `kz_substeps` while checking its mesh fields; the expected values follow from RW4's
formula. Guard check: no refusal by the orchestra guard; one by the worktree isolation (a git history read), not retried, nothing written.
Cost: 105,814 tokens, 52 tool uses, 1,792.8 s.
