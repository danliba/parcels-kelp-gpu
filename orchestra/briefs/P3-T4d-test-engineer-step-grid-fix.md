# P3-T4d — test-engineer — D-093 test defect in test_g31_step_grid (dt = 7), re-freeze

Goal: fix tests/contract/runloop/test_g31_step_grid.py::test_record_times_with_spacing_86401_refused_for_dt_above_1 per
D-093. For record times (0, 86400, 172801) and dt = 7, only Δ_0 = 86400 offends (86401 = 7·12343), so the test must not
require "86401" there. Either drop dt values that divide 86401 (keep dt > 1 cases that do not, e.g. 2, 1200, -1200), or for
each dt compute the offending (k, Δ_k) set per R30 and assert the message names each one. Keep the "refused for any dt > 1"
claim (every dt > 1 still raises before any step). No other test change.
Then `check.py freeze-ids runloop` (ids change only if the parametrisation changes), `python3 -I
orchestra/bin/verify_manifests.py freeze tests`, `verify_manifests.py check` clean.
Verify: `orchestra/bin/run python tests/check.py suite runloop --task P3-T4d -k test_g31_step_grid` on main (the merged code
passes R30), and the case still fails on a stub (run `check.py stub-failures runloop` is NOT required; state why the fixed
case still fails on a check_step_grid that raises NotImplementedError: class stub).
Files to read: orchestra/briefs/_common.md; DECISIONS D-093; MERGE_SPEC v1.35 R30; the test file.
Files you may write: tests/contract/runloop/test_g31_step_grid.py, tests/contract/expected_ids/runloop.json,
tests/MANIFEST.sha256, ~/.orchestra-results/.
Attempt budget: 2 runs. Dependencies: P3-B2a merged into main.
Out of scope: everything else.
Report: final message (conductor saves orchestra/reports/P3-T4d-test-engineer.md).
Git: do not commit. No Co-Authored-By trailers (CLAUDE.md). Literal absolute paths.
