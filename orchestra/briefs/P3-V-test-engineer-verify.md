# P3-V Phase 3 VERIFY: full suite on main — test-engineer, main checkout

Goal: run every contract suite on main at the Phase 3 head with no overrides, producing the results JSON that the P0, P1,
P2a, P2, P3a and P3 gates use. The head is the clean commit named in the spawn prompt. "No overrides" means:
- no -k;
- no PYTEST_ADDOPTS;
- no ORCHESTRA_DERIVED, ORCHESTRA_RAW, ORCHESTRA_GOLDEN or ORCHESTRA_P0_DATASET.

Files to read: orchestra/briefs/_common.md; this brief.

Commands (from /home/danliba/parcels-gpu, in order, each as a separate Bash call):
1. Pre-checks. If any of these fails, stop and report:
   - `git status --short` must print nothing;
   - `python3 -I orchestra/bin/verify_manifests.py check` must print "manifests OK";
   - `env | grep -E '^(PYTEST_|ORCHESTRA_(DERIVED|RAW|GOLDEN|P0_DATASET))'` must print nothing.
2. Run `orchestra/bin/run python tests/check.py suite <s> --task P3-V`, one suite at a time, in this order:
   harness, data, mesh, conversion, wfield, kelpstep, output, runloop.
   - runloop is heavy and takes about 32 min. output takes about 7 min.
   - Run nothing else in parallel; the machine lock handles the ordering.

Report, per suite:
- passed / failed / skipped against the expected-id counts: harness 61, data 35, mesh 13, conversion 183, wfield 84,
  kelpstep 174, output 80, runloop 102;
- each failure or skip, with a one-line reason;
- the elapsed time and the results JSON path;
- the peak memory, and any memory warning check.py prints (non-heavy limit 1500 MB).

Also report:
- the recorded properties ("extra") the runloop and output JSONs hold for G3.1, G3.2a, G3.2b and G3.3 tests (copy them
  out, no interpretation);
- whether check.py recorded the tree as clean.

Run each suite once. If a suite fails, run it a second time and report both runs (flakiness).
Do not fix anything, edit no file under src/, tests/ or orchestra/contracts/, and do not commit.

Files you may write: ~/.orchestra-results/ (through check.py only).
Contract sections: none (verification only).
Tests that must pass: all 8 suites, full expected-id sets.
Attempt budget: 2 runs per suite.
Dependencies, all on main: P3-B1, P3-B2a and P3-B2b merged; P3-T4d and P3-T4e committed.
Out of scope: gates (`check.py gates` is the conductor's), fixes, freezes.
Report path: final message -> conductor saves orchestra/reports/P3-V-test-engineer.md.
Git: do not commit. Use literal absolute paths.
