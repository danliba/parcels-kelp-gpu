# P3-T4e — test-engineer — D-094 test defect in test_g33_restart_keys (capacity), re-freeze

Goal: fix tests/contract/runloop/test_g33_restart_keys.py::test_two_releases_of_three_then_restart_then_add_three_gives_ids_6_7_8
per D-094. Its first segment runs with no capacity (SL5 default N0 = 6, kept across the resume by CK11), so the post-resume add of
3 particles must raise at their release write (SL5). Give the first segment a capacity of at least 9: change
`with _rl.run_env(tmp_path):` to `with _rl.run_env(tmp_path, 10):` (as the sibling test_the_high_water_mark_survives_a_restart).
No other test change. The node ids do not change.
Then `orchestra/bin/run python tests/check.py freeze-ids runloop` (expect no diff), `python3 -I orchestra/bin/verify_manifests.py
freeze tests`, and `verify_manifests.py check` clean.
Verify: main does NOT yet contain P3-B2b (checkpoint functions raise NotImplementedError), so do not run the suite expecting a
pass. Run `orchestra/bin/run python tests/check.py suite runloop --task P3-T4e --budget 2 -k test_two_releases_of_three` once and
confirm it fails only with NotImplementedError from write_checkpoint (the stub). The conductor runs the full runloop suite on
the merged P3-B2b tree afterwards.
Files to read: orchestra/briefs/_common.md; DECISIONS D-094; MERGE_SPEC v1.33 SL5, v1.34 CK11; the test file; tests/contract/runloop/_rl.py (run_env).
Files you may write: tests/contract/runloop/test_g33_restart_keys.py, tests/contract/expected_ids/runloop.json,
tests/MANIFEST.sha256, ~/.orchestra-results/.
Contract sections: v1.33 SL5, v1.34 CK11 (unchanged).
Tests that must pass: verify_manifests check; the case above fails only on the stub.
Attempt budget: 2 runs. Dependencies: a5fa9f78 (P3-T4d) on main.
Out of scope: everything else; src/.
Report: final message (conductor saves orchestra/reports/P3-T4e-test-engineer.md).
Git: do not commit. No Co-Authored-By trailers (CLAUDE.md). Literal absolute paths (/home/danliba/parcels-gpu/...).
