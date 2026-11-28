# P3-T4a — test-engineer — runloop suite (G3.1, G3.3) contract tests, no freeze

Goal: write the runloop suite of MERGE_SPEC v1.44 (every runloop row of the table): 
tests/contract/runloop/test_g31_slot_states.py, test_g31_releases.py, test_g31_add_ids.py, test_g31_no_move.py,
test_g31_slot_independence.py, test_g31_user_codes.py, test_g31_step_grid.py, test_g33_checkpoint_file.py,
test_g33_resume.py, test_g33_continuation.py, test_g33_restart_keys.py — each testing exactly the rows the table names
with the tolerance entry it names (tolerances.yaml P3.G3.1 / P3.G3.3). Tests run against the public interfaces only
(src/parcels/kelp/io/interfaces.py, src/parcels/kelp/run/interfaces.py, the Parcels front end), never against
implementations. They must FAIL or SKIP on the current stubs: run `orchestra/bin/run python tests/check.py
stub-failures runloop` and record the class counts (stub / assert / code / other; none "other"). Write
tests/contract/expected_ids/runloop.json via `check.py freeze-ids runloop`. DO NOT re-freeze tests/MANIFEST.sha256 (a
later P3-T4c freezes everything together after the output suite and fixture F-A).
Files to read: orchestra/briefs/_common.md; MERGE_SPEC.md v1.32-v1.37 (:1457-1628; SL1-SL12, CK1-CK13, R30, R31,
io/run interfaces v1.36, MP rules), v1.39 O13 and O6 (grep "| O13 |", "| O6 |"), v1.44 (:1781-1860), v1.24 K3/K5
(grep "| K3 |", "| K5 |"); gates.yaml `suites` (runloop) and P3 G3.1/G3.3 (:525-615); tolerances.yaml P3 (:1506-1905);
src/parcels/kelp/io/interfaces.py, src/parcels/kelp/run/interfaces.py; tests/contract/conftest.py, p2lib.py (helpers
to reuse: make_fieldset, make_pset, execute, kelp_env, write_config, snap), kelpstep/test_g21_trajectory.py and
test_g23_run_config.py (patterns for W10 executes and config); tests/check.py (suite/heavy handling, read only here).
Files you may write: tests/contract/runloop/** (incl. a helper module tests/contract/runloop/_rl.py if needed),
tests/contract/expected_ids/runloop.json, ~/.orchestra-results/. Do NOT edit conftest.py, p0lib/p1lib/p2lib.py,
check.py, other suites (another test-engineer task writes tests/contract/output/ and the P3a files in parallel); if
you need a conftest change, stop and report it.
Contract sections: v1.33 SL1-SL12, v1.34 CK1-CK13, v1.35 R30, v1.36, v1.44 runloop rows.
Tests that must pass: none yet (stubs). Every test must fail or skip on the stubs for the right reason (class stub or
assert), and must be able to pass on a correct implementation (no impossible assertion; flag ambiguity as a question).
Heavy runs only through check.py (it takes the exclusive machine lock; the oracle-keeper may be holding it for KELP
runs — wait, never bypass). Never start check.py from a test (MP3). WSL RAM ~7.9 GB.
Attempt budget: 4 stub-failure runs with distinct "other" failures, then stop and report.
Dependencies: commit 11d2110f (P3-T2 check.py evidence + heavy lock).
Out of scope: output suite, P3a files, freezing, src/, contract changes (ambiguities: questions in your report; pure
clarifications are recorded as proposed D-054 items for the conductor).
Report: final message (conductor saves orchestra/reports/P3-T4a-test-engineer.md): files and test ids per row, the
stub-failure record (counts by class, with any pass explained), expected ids count, open questions.
Git: do not commit. No Co-Authored-By trailers (CLAUDE.md). Literal absolute paths in Bash commands.
