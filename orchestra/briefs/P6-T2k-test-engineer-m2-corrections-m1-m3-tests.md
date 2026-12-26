# P6-T2k — test-engineer — six test corrections (D-296 M2) and the new M1 / M3 tests

Read orchestra/briefs/_phase6.md first (incl. the D-285 mismatch rule). Then read D-296 in orchestra/DECISIONS.md (the test
-> clause list), MERGE_SPEC v2.00 (its section; BS5, BS6 test ideas, AC12 (v), BS12, BC3, BO3, O3, O4, TS4) and the failure
table in orchestra/reports/P6-B12b-integration-engineer.md.

## Goal
1. **Six corrections, nothing looser.** The human: "correct the six tests to match the contract, naming the clause for
   each in the log; no tolerance changes." Name the clause in a comment at each change.
   - bio/test_g66_output.py, the two test_bo3_* tests that failed: the row at t = t_release expects exactly (4, 0) (O3 /
     O4, BO3). Every later row keeps its present expectation.
   - bio/test_g61_temperature.py::test_ts4_dry_ring_...: the row at release expects exactly (4, 0); every row after release
     stays ALIVE 1 with reason NONE (TS4 readings (i), (ii)).
   - biogpu/test_g65_kernel.py: `_table()` omits empty lists, as `_biolib.bio_table()` does (BC3).
   - Same file, neutral-settings runs: release the W10 10k set plus the 27 F-E "S2" starts exactly as BS6's test idea
     states, in both runs. The identity test covers every particle, so its expected count becomes the enlarged one.
     test_neutral_biology_columns_are_as_predicted FAILS if no larva is OUTSIDE at step 72 (the human's condition).
     Update the docstrings that name the release set.
2. **New tests, in the files the contract names:**
   - M1 in biogpu/test_g65_growth_lethal_bitwise.py: "State after a death" (BS6 test idea). It fails if no larva is DEAD.
   - M3 in bio/test_g61_temperature_config.py: AC12 (v)'s test idea, all its cases. Resume reads the saved path, so use a
     symbolic link in tmp_path that you re-point. Never write under ~/data.

## Where to work
- Your own harness worktree (from main), never the main checkout. First ONE test-only commit on top of main.
- Then, to run: `git merge --no-edit 3dcfe63c` and
  `git apply /home/danli/parcels-gpu/orchestra/archive/P6-IF12-stub-b12.diff` (left uncommitted).
- Do NOT freeze any manifest. If you must amend the test-only commit, make a new branch from main; never reset.

## Files you may write
The four test files above; tests/contract/bio/_biolib.py or tests/contract/biogpu/_bglib.py only for a small shared helper.

## Tests (`orchestra/bin/run python tests/check.py suite ... --task P6-T2k`, ORCHESTRA_LOCK_TIMEOUT=21600)
- bio, `-k "g66_output or g61_temperature"`; biogpu --gpu, `-k "g65_kernel or g65_growth_lethal"`.
- Expected on 3dcfe63c: the six corrected tests PASS. The new M1 test and the M3 refusal cases FAIL, because their code is
  being built in parallel (P6-B12d, P6-B12e): show that each fails for exactly that reason. The B4 combined test still
  fails.
- If a corrected test still fails, do not loosen it: report it.

## Attempt budget / dependencies / out of scope
- Budget: 5 attempts per failure signature. Dependencies: v2.00, 3dcfe63c.
- Out of scope: src/, contracts, tolerances, golden data, any other test.

## Rules / report
- One command per Bash call. Python only via orchestra/bin/run. No `sed -i`, no heredoc scripts. Never kill a process:
  the human runs a separate analysis on this laptop.
- A guard refusal means stop and report it to the conductor; never work around it. D-267 / D-273 M5 exceptions as in
  _phase6.md.
- No co-author trailers, no push.
- Final message (section 8) for orchestra/reports/P6-T2k-test-engineer.md: the test-only commit's sha, a table test ->
  clause -> old and new expectation, results ids, failures with reasons, the number of larvae OUTSIDE at step 72, questions.
