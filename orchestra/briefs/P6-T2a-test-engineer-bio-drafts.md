# P6-T2a — test-engineer: DRAFT contract tests for suite `bio` (G6.2, G6.3, G6.4, G6.6) — no freeze (D-272)

Read orchestra/briefs/_phase6.md first (shared rules, guard rule incl. its one exception).

## Goal
Write DRAFT contract tests for the CPU suite `bio` against MERGE_SPEC "Contract v1 (Phase 6 rows) — DRAFT r2" (final OK
pending), the gates.yaml / tolerances.yaml group P6 entries and the v1.95 stubs (src/parcels/gpu/bio/interfaces.py etc.):
- G6.2: tests/contract/bio/test_g62_growth.py, test_g62_lethal.py, test_g62_death.py
- G6.3: tests/contract/bio/test_g63_sun.py, test_g63_migration.py
- G6.4: tests/contract/bio/test_g64_random_walk.py, test_g64_kz_file.py, test_g64_well_mixed.py
- G6.6: tests/contract/bio/test_g66_config.py, test_g66_wc.py, test_g66_output.py, test_g66_recruitment.py
Each test cites its contract row and tolerance entry; tolerances are read from tolerances.yaml P6 (never hard-coded
anew; the three approved ones are sun_times abs 120 s, growth_closed_form rel 1e-12, rw_well_mixed rel 0.07 with the
naive-scheme negative test, D-270 F4: never changed). Analytic references (growth closed form, lethal counter with reset
and D = 0, migration bounds / no overshoot / floor rule, reflection fold, sub-step counts, RNG key chain, Kz cleaning)
are computed inside the tests by an independent code path (not the fork). Fixtures: F-SUN and F-KZ from STAGING
(~/data/staging/p6/sun/, ~/data/staging/p6/kz/; see orchestra/reports/P6-O1-oracle-keeper.md): read the fixture root
from ONE constant / conftest helper (e.g. tests/contract/bio/_biolib.py `P6_FIXTURE_ROOT`), so switching to
~/data/golden/p6/ at CP2 is a one-line change. For RW4 sub-steps use a c_curv small enough for n > 1 on kz_curved (P6-O1:
c_curv < ~4.5 at dt 1200 s). All biology numbers are test inputs you choose and record in the test.
NOT in this task: G6.1 (temperature: the F-T fixture is on hold for a contract question), G6.5 / G6.7 / G6.10 (suite
`biogpu`, next task P6-T2b), G6.8 / G6.9 (reports).
Then: make sure check.py knows suite `bio` (gates.yaml `suites` draft entry; extend check.py only if needed, you own it),
and run `orchestra/bin/run python tests/check.py stub-failures` (or the suite) to show that EVERY new test FAILS or SKIPS
on the stubs (NotImplementedError), with no collection errors. Do NOT run `freeze-ids`, do NOT run
`verify_manifests.py freeze`, do NOT edit tests/MANIFEST.sha256 (D-272: the freeze waits for CP2).

## Files to read
orchestra/contracts/MERGE_SPEC.md Phase 6 part (from "## Contract v1 (Phase 6 rows) — DRAFT r2", ~l. 5178; read by
offset); orchestra/contracts/gates.yaml (`suites` and group P6, end of file); orchestra/contracts/tolerances.yaml group P6
(end of file); src/parcels/gpu/bio/interfaces.py; src/parcels/kelp/io/interfaces.py (OUTPUT_BIOLOGY_*);
src/parcels/kelp/run/interfaces.py (pending notes); orchestra/reports/P6-O1-oracle-keeper.md; tests/check.py; one existing
contract test dir as a style model (e.g. tests/contract/runloop/ conftest and a test).

## Files you may write
tests/contract/bio/ (new), tests/check.py (only if needed for the new suite). Nothing else (no manifests).

## Tests that must pass
None pass yet by design: every new test must FAIL or SKIP on the stubs (record the stub-failure output). Existing suites
untouched.

## Attempt budget
5 runs of the stub-failure check. If you near your turn limit: stop and return what is done and left.

## Dependencies
main at the commit with P6-T1c (or 8735403c + the uncommitted run/interfaces.py docstrings: read-only for you).

## Out of scope
G6.1, biogpu, reports; any contract / tolerance change (a contract gap: report it); freezing; golden.

## Report path
Final message; conductor saves orchestra/reports/P6-T2a-test-engineer.md: files and test ids, contract rows covered,
stub-failure result (counts, file), test inputs chosen, contract gaps found, guard-rule exception uses.
