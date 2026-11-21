# P1-V Phase 1 VERIFY: full suite on main — test-engineer (sonnet, medium), main checkout
Goal: run every contract suite on main at the Phase 1 head (the commit after 1f5a2653 or later, clean tree) with no overrides (no -k,
no PYTEST_ADDOPTS, no ORCHESTRA_DERIVED/RAW/GOLDEN/P0_DATASET), producing the results JSON the P0 and P1 gates use.
Commands (from /home/danliba/parcels-gpu, in order):
1. `git status --short` (must print nothing; otherwise stop) and `python3 -I orchestra/bin/verify_manifests.py check`
   (must print "manifests OK"; otherwise stop); `env | grep -E '^(PYTEST_|ORCHESTRA_(DERIVED|RAW|GOLDEN|P0_DATASET))'`
   must print nothing.
2. `orchestra/bin/run python tests/check.py suite harness --task P1-V`
3. `orchestra/bin/run python tests/check.py suite data --task P1-V`
4. `orchestra/bin/run python tests/check.py suite mesh --task P1-V`
5. `orchestra/bin/run python tests/check.py suite conversion --task P1-V`
6. `orchestra/bin/run python tests/check.py suite wfield --task P1-V`
Report per suite: passed / failed / skipped counts against the expected-id counts (harness 52, data 35, mesh 13,
conversion 87, wfield 29), every failure or skip with its one-line reason, elapsed time, results JSON path, and the
recorded "extra" values of the conversion suite's north_edge_nan_to_zero (records 0, 10) and the wfield floor-value
statistics. Run each suite once; if one fails, run it a second time and report both (flakiness). Do not fix anything,
edit no file, do not freeze, do not commit.
Files you may write: none (check.py writes results). Attempt budget: 2 runs per suite.
Dependencies: P1-T4, P1-T5, P1-T6 merged.
Report path: final message -> orchestra/reports/P1-V-test-engineer.md.
