# P0-V Phase 0 VERIFY: full suite on main — test-engineer (sonnet, medium)
Goal: run every Phase 0 suite on main at the phase head (5ec7a6c9 or later, clean tree) with no overrides
(no ORCHESTRA_DERIVED, ORCHESTRA_P0_DATASET or -k), producing the results JSON the gate uses.
Commands (from /mnt/t/Parcels-kelp/parcels-gpu, in order):
1. `git status --short` (only orchestra_bootstrap_v031.zip may be untracked; otherwise stop) and
   `python3 -I orchestra/bin/verify_manifests.py check` (must print "manifests OK"; otherwise stop).
2. `orchestra/bin/run python tests/check.py suite harness --task P0-V`
3. `orchestra/bin/run python tests/check.py suite data --task P0-V`
4. `orchestra/bin/run python tests/check.py suite mesh --task P0-V`
Report per suite: passed / failed / skipped counts, every failure or skip with its one-line reason, elapsed time and the
results JSON path. Run each suite once; if a suite fails, run it a second time and report both (flakiness check). Do not
fix anything, edit no file, do not freeze, do not commit.
Files you may write: none (results JSON are written by check.py). Attempt budget: 2 runs per suite.
Dependencies: all Phase 0 BUILD tasks committed (T1, T1b, T1c, T2, T3, T5, T6).
Report path: final message -> orchestra/reports/P0-V-test-engineer.md.
