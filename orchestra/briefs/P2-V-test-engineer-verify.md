# P2-V Phase 2 VERIFY: full suite on main — test-engineer (sonnet, medium, maxTurns 80), main checkout
Goal: run every contract suite on main at the Phase 2 head (clean tree; the commit named in the spawn prompt) with no
overrides (no -k, no PYTEST_ADDOPTS, no ORCHESTRA_DERIVED/RAW/GOLDEN/P0_DATASET), producing the results JSON the P0, P1,
P2a and P2 gates use.
Step 0 (only if the spawn prompt says the contract changed since the last freeze): `python3 -I
/home/danliba/parcels-gpu/orchestra/bin/verify_manifests.py freeze tests` (contract docstring/text clarifications only;
no test change); report the files whose hash changed. Do not commit (the conductor commits before step 1 if needed, and
then the tree must be clean).
Commands (from /home/danliba/parcels-gpu, in order):
1. `git status --short` (must print nothing except the untracked oracle/_search_copy.tmp; otherwise stop) and
   `python3 -I orchestra/bin/verify_manifests.py check` (must print "manifests OK"; otherwise stop);
   `env | grep -E '^(PYTEST_|ORCHESTRA_(DERIVED|RAW|GOLDEN|P0_DATASET))'` must print nothing.
2. `orchestra/bin/run python tests/check.py suite <s> --task P2-V` for s = harness, data, mesh, conversion, wfield, kelpstep.
Report per suite: passed / failed / skipped vs the expected-id counts (harness 52, data 35, mesh 13, conversion 161,
wfield 84, kelpstep 139), each failure or skip with a one-line reason, elapsed time, results JSON path; and from the
kelpstep JSON the recorded properties ("extra") of test_g21_per_step (bit-identical counts), test_g21_trajectory
(trajectory_main median / p95 / max of h and v at day 1 and day 10, codes identical counts, trajectory_edge codes) and
test_g23_user_script (run time). Run each suite once; if one fails, run it a second time and report both (flakiness).
Also note whether the untracked oracle/_search_copy.tmp makes check.py record the tree as dirty (report only).
Do not fix anything, edit no test, do not commit.
Files you may write: tests/MANIFEST.sha256 via freeze only (step 0). Attempt budget: 2 runs per suite.
Dependencies: P2-A1, P2-A2, P2-B1, P2-B2 merged; P2-T3c, P2-T3d committed; P2-T1f committed.
Report path: final message -> orchestra/reports/P2-V-test-engineer.md.
