# P5-T4f — test-engineer (sonnet, medium) — logged frozen-test change for AC12 (D-183)

**Status: READY after P5-T1m (architect) is committed; the conductor gives the commit in the spawn prompt.**

**Goal.**
1. tests/contract/runloop/_forcing.py `fieldset_from_files`: keep each field's `encoding["source"]` after
   `.fillna(0.0)` (e.g. copy the opened variable's encoding["source"] onto the filled array), so the fieldset carries
   each forcing file's path as AC12 (P5-T1m wording) reads it. Edit tool only. Check, in scratch, that a fieldset built
   by the helper exposes the source the way the contract says the fork reads it (state how you checked).
2. One new test in tests/contract/runloop/test_g33b_forcing_identity.py for AC12's write-time WARNING (D-183, test idea
   as P5-T1m writes it): a checkpoint written from a fieldset with a field lacking a source file logs the WARNING naming
   that field. It must fail on main's stubs (no other).
3. AC6: `orchestra/bin/run python tests/check.py stub-failures runloop` (no "other"; state the changed and new tests'
   outcomes on main).
4. `orchestra/bin/run python tests/check.py freeze-ids runloop` (expected +1, 128 -> 129); show the diff.
5. Re-freeze: `python3 -I orchestra/bin/verify_manifests.py freeze tests`, then `... check` ("manifests OK").

**Files you may write.** tests/contract/runloop/_forcing.py, tests/contract/runloop/test_g33b_forcing_identity.py,
tests/contract/expected_ids/runloop.json (via freeze-ids), tests/MANIFEST.sha256 (via freeze); scratch
/home/danliba/oracle-scratch/p5t4f/.
**Rules.** Main checkout; do not commit. Edit / Write only for test edits; each command plain, nothing chained; Python
only via orchestra/bin/run (except verify_manifests). Never kill processes. A refused command: do not rephrase or split
it; stop and report it.
**Attempt budget.** 3 runs per command. **Report.** Final message = section 8 report (diffs, scratch check, stub table,
ids diff, freeze output). Saved as orchestra/reports/P5-T4f-test-engineer.md.
