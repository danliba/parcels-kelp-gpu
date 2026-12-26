# P6-T2m — test-engineer — two frozen-test errors (N1, N2)

**DRAFT, NOT TO BE SPAWNED before the human answers N1 (and N2). Drop the part that is not approved.**

Read orchestra/briefs/_phase6.md first (incl. the D-285 mismatch rule), then orchestra/reports/P6-B12-merge-checks.md and
the failure section of orchestra/reports/P6-B12c-integration-engineer.md.

## Goal
1. **N1**, tests/contract/bio/test_g66_config.py: in `_stock_run`, replace only that run's own output path in the returned
   log messages by a fixed placeholder. Everything else stays exact, including the order and number of messages. Name BC2
   in a comment.
2. **N2**, tests/contract/bio/test_g63_migration.py::test_dv1_only_feeding_larvae_migrate: start lengths 1.0 / 2.5 / 5.0 mm
   for the larvae of stages 1 / 2 / 3, so that GR4 keeps the stages (hatch 2.0, feeding 3.0 mm). The expected values
   [200.0, 200.0, 10.0] and every other test of the file stay as they are. Name GR4 and BS8 (6), (7) in a comment.

## Where to work
Your own harness worktree (from main): first ONE test-only commit on top of main. Then, to run the tests,
`git merge --no-edit p6-b12-merge`. Do not freeze. Never reset.

## Files you may write
The two test files above (Edit tool). Nothing else.

## Tests (`orchestra/bin/run python tests/check.py suite bio --task P6-T2m`, ORCHESTRA_LOCK_TIMEOUT=21600)
- `-k "g66_config or g63_migration"`: g66_config 104/104; test_dv1_only_feeding_larvae_migrate passes; the only failures are
  the sun-table placeholders of task 3.
- If a corrected test still fails, do not loosen it: report it.

## Attempt budget / dependencies / contract / out of scope
- Budget: 5 attempts per failure signature. Dependencies: 3b740c1e, contract v2.00.
- Contract: BC2; GR4, BS8, DV1. Out of scope: src/, contracts, tolerances, golden data, any other test.

## Rules / report
- One command per Bash call. Python only via orchestra/bin/run. No heredoc scripts, no `sed -i`. Never kill a process.
- A guard refusal means stop and report it; never retry it with another command.
- No co-author trailers, no push.
- Final message (section 8) for orchestra/reports/P6-T2m-test-engineer.md: commit sha, old and new text, results ids.
