# P5-W2 stock Parcels case 2 adapter — integration-engineer — DONE (report only; merge after the cold-read pair, D-189)
Brief: briefs/P5-W2-integration-stock-case2-adapter.md · Branch worktree-agent-a6888478978d89ae2 @ 17fc9469
(base main, src/bench/tests = 4e8eb57e). Cost: attempt 1 60,529 tokens / 15 tools / 161 s (stopped: guard refusal of a
scratchpad patch script via the run wrapper, recorded); attempt 2 55,412 / 24 / 487 s. Total 115,941 tokens.

## Change
bench/case2.py `run --build stock` (contender parcels_stock; run-oracle; threads 1; PARCELS_KELP_* removed; machine
lock exclusive, no gpu lock): case 1's fieldset (U, V, W from files), per-particle t = release_t, one execute,
AdvectionRK4_3D; deletes code 60 only (R-011); RecordGridEdge logs code 52; GridSearchingError (R-007) -> status
error_grid_edge with id / position / step, exit 1, no nudging or continue. particle_steps_released as WY's.
Existing builds unchanged. bench/test_case2_stock.py (8), README section. bench 31 passed (branch). Branch check:
3 files, 0 outside engineering paths; `git diff 4e8eb57e -- src tests` empty. All edits by Write / Edit.

## Smoke (layout a, 1k, 1 day; /home/danliba/oracle-scratch/p5w2/json/case2_parcels_stock_a_1000.json)
ok; execute 22.26 s, setup 37.6 s, wall 372.5 s (incl. lock wait); peak RSS tree 5.75 GB; 34 released, 2,448
particle-steps, 272 rows, 28 B/row, n_deleted 0. Release file sha256 1a466b84…b47d (scratch).
Rate NOT usable for extrapolation (fixed per-execute cost dominates 2,448 p-steps): the 1k month is the first ladder
run and gives the rate for later prechecks. error_grid_edge path tested with a faked worker only.

## Notes
- Peak RSS 5.75 GB already at 1k (fieldset in memory, oracle env): larger N must be prechecked against 10 GB RAM.
- Agent did not write the report file (conductor saved this).
