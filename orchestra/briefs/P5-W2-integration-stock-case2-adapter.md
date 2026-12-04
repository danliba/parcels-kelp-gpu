# P5-W2 — integration-engineer — stock Parcels adapter for case 2 (D-193; bench/ only, report only)

**Goal.** `bench/case2.py run --build stock` (contender id parcels_stock): stock Parcels in the oracle env
(orchestra/bin/run-oracle python, as bench/worker.py's parcels_stock contender does for case 1), 1 core,
AdvectionRK4_3D, on case 2 layout (a): the BC5 release file (per-particle release_t as the ParticleSet time if stock
supports it; else say what it does), M31 fieldset as case 1's stock adapter builds it (U, V and W from the files as
stock reads them), stop mode, dt 1200 s, 30 days, output every 4 h. Same locks (machine exclusive; no gpu lock needed),
wall limit, JSON fields as the kelp / wyatt builds (status, execute_s, wall_total_s, particle-steps on a stated basis
— released particle-steps as WY's, sum over released of floor((T − release_t)/dt) —, peak RSS tree, output bytes,
rows, n_deleted, not_matched_vs_bc1 list incl. R-010 (scheme) and R-011 (deletion below last depthw)). On a
GridSearchingError (R-007) the worker records status "error_grid_edge" with the particle's position and the step and
exits cleanly (no retry, no workaround such as nudging positions or catching and continuing). Bench test (no oracle
run) for argument handling and the JSON shape. Smoke: layout (a) 1k, 1 day (--days 1), output under
/home/danliba/oracle-scratch/p5w2/.
**Branch.** From main (src/bench/tests = 4e8eb57e); bench/ only; `git diff 4e8eb57e -- src tests` empty; commit on the
branch. The perf-runner runs it from your worktree; merge waits until after P5-P1's cold-read pair (D-189).
**Read.** bench/case2.py (kelp and wyatt builds), bench/worker.py (run_parcels), bench/README.md, MERGE_SPEC v1.68
BC1, BC5, BC7 (grep "^| BC"), RISKS R-007, R-010, R-011; DECISIONS D-192, D-193.
**Files you may write.** bench/case2.py (new build only; existing builds' behaviour unchanged), bench/worker.py if
needed (no change to existing contenders), bench/test_case2_stock.py, bench/README.md (a section).
**Tests.** `orchestra/bin/run python -m pytest bench -q` all pass. **Attempt budget.** 3.
**Rules.** One command per Bash call; no sleep / polling; never kill processes; a refused command: stop and report.
**Report.** Final message = section 8 report (branch, commit, tests, smoke JSON headline, precheck estimate per N for
1k, 10k, 100k, 1M: bytes per row, time from the smoke's rate); saved as orchestra/reports/P5-W2-integration-engineer.md.
