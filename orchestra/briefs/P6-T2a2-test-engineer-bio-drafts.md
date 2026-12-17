# P6-T2a2 — test-engineer: DRAFT contract tests for suite `bio`, G6.2 / G6.3 / G6.4 (restart of P6-T2a) — no freeze

Read orchestra/briefs/_phase6.md first (shared rules, guard rule, its edit exception and the NEW READ exception of D-273 M5).
This restarts P6-T2a (blocked by a guard refusal on a read-only YAML load; orchestra/reports/P6-T2a-test-engineer.md lists
what it had already read and the contract gaps it noticed). The human answered (D-273 M5): tests may read tolerances.yaml
through a test helper; a read-only command refused only for naming a protected path may be redone with Read / grep /
`sed -n`.

## Goal
The contract is approved (D-273 M1). Write DRAFT contract tests for the CPU suite `bio`, for the rows NOT touched by the
running architect task P6-T1d (it edits TS / BO8 / BS14 / VG5a / BC / WB1 and OPEN-P6 marks; not GR, LT, SN, DV, RW, KZ):
- G6.2: tests/contract/bio/test_g62_growth.py, test_g62_lethal.py, test_g62_death.py
- G6.3: tests/contract/bio/test_g63_sun.py, test_g63_migration.py
- G6.4: tests/contract/bio/test_g64_random_walk.py, test_g64_kz_file.py, test_g64_well_mixed.py
Rules (unchanged from P6-T2a): each test cites its contract row and tolerance entry; tolerances come from tolerances.yaml
group P6 through ONE helper (tests/contract/bio/_biolib.py, read-only), never hard-coded anew (approved and never changed:
sun_times abs 120 s, growth_closed_form rel 1e-12, rw_well_mixed rel 0.07 with the naive-scheme negative test, D-270 F4).
Analytic references (growth closed form, lethal counter with reset and D = 0, migration bounds / no overshoot / floor rule,
reflection fold, sub-step counts, RNG key chain, Kz cleaning of fill and negative values) are computed inside the tests by
an independent code path, not the fork. Fixtures F-SUN and F-KZ from staging (~/data/staging/p6/sun/, ~/data/staging/p6/kz/;
orchestra/reports/P6-O1-oracle-keeper.md), root in ONE constant in _biolib.py (`P6_FIXTURE_ROOT`) so the switch to
~/data/golden/p6/ at CP2 is one line. RW4 sub-steps: c_curv small enough for n > 1 on kz_curved (c_curv < ~4.5 at dt 1200 s).
Every biology number is a test input you choose and record in the test.
Then run `orchestra/bin/run python tests/check.py stub-failures` (or the suite) to show EVERY new test FAILS or SKIPS on the
stubs (NotImplementedError from an interfaces.py), with no collection errors. Do NOT run freeze-ids, do NOT run
verify_manifests.py freeze, do NOT edit tests/MANIFEST.sha256 (freeze at CP2).

## Files to read
orchestra/reports/P6-T2a-test-engineer.md (what was read, gaps); MERGE_SPEC.md Phase 6 part (~l. 5178 to the end, by offset:
GR*, LT*, SN*, DV*, RW1-RW8, KZ1-KZ9, MB*, RNG rows, test map ~l. 5520); gates.yaml `suites` + group P6; tolerances.yaml group
P6; src/parcels/gpu/bio/interfaces.py; tests/check.py; tests/contract/conftest.py and tests/contract/runloop/_rl.py (style);
an existing tolerances.yaml reader (tests/contract/p0lib.py) as the helper model.

## Files you may write
tests/contract/bio/ (new: _biolib.py, the G6.2-G6.4 files, a conftest if needed), tests/check.py only if needed.

## Tests that must pass
None pass by design: every new test FAILS or SKIPS on the stubs; existing suites untouched.

## Attempt budget
5 runs of the stub-failure check. Near your turn limit: stop and return what is done and what is left.

## Dependencies
main c475089d (approved r2 + P6-T1c docstrings). P6-T1d runs in parallel on the contract; if a row you test changes
under you, report it, do not chase it.

## Out of scope
G6.1, G6.6 (next task, after P6-T1d), biogpu (G6.5, G6.7, G6.10), reports; contract / tolerance edits (report gaps);
freezing; golden.

## Report path
Final message; conductor saves orchestra/reports/P6-T2a-test-engineer.md (appended as P6-T2a2): files and test ids, rows
covered, stub-failure result (counts, results file), test inputs chosen, contract gaps, guard exceptions used.
