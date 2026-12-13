# P5X-W1 — integration-engineer — stock case 2 driver: RecordGridEdge KeyError 'time' (D-193 ladder Part C)

**Goal.** The stock Parcels case 2 build (`bench/case2.py run --build stock`, P5-W2) fails on its first real grid-edge
hit: `KeyError: 'time'` at bench/case2.py RecordGridEdge (main l. 420: `np.asarray(particles.time)[hit]`; stock's
ParticleSetView has no field `time`). Fix it so the kernel records the code-52 particle id, position and time with the
field names stock Parcels (oracle env) actually provides, and add a bench test that runs RecordGridEdge on a real stock
ParticleSet (not a faked worker), so the path is exercised. Report-only benchmark code; no model change.

**Read.** bench/case2.py (stock worker, RecordGridEdge, error_grid_edge handling), bench/test_case2_stock.py,
orchestra/reports/P5-W2-integration-engineer.md, orchestra/reports/P5-P0d-C-perf-runner.md, the failing log
/home/danliba/bench-runs/case2/stock_a_1000/run.log, stock Parcels' particle-set view in the oracle env
(.pixi/envs/oracle/lib/python3.13/site-packages/parcels/_core/particlesetview.py and the particle class).

**Files you may write.** bench/case2.py, bench/test_case2_stock.py (bench/ only), on your branch worktree. No src/,
tests/, contract. Do not merge.

**Tests that must pass.** `orchestra/bin/run pytest bench` on the branch (all pass, new test included). No GPU and no
month run: one stock 1k 1-day smoke under the driver's own locks only if the conductor says the machine is free (ask in
your report instead; do not start it yourself).

**Attempt budget.** 2. **Dependencies.** main (P5-W2 merged at 01a181d3). **Out of scope.** Other builds, figure
scripts, the ladder runs themselves. **Rules.** Python via orchestra/bin/run; read files with the Read tool; edit with
Write / Edit (no patch scripts through the run wrapper); a refused command: stop and report. Final message: section 8
report; saved as orchestra/reports/P5X-W1-integration-engineer.md.
