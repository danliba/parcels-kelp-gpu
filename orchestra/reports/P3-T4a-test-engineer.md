# P3-T4a runloop suite (G3.1, G3.3) — test-engineer (sonnet, medium)
Brief: briefs/P3-T4a-test-engineer-runloop.md · Worktree branch: none (main checkout) · Commits: at the step-3 commit (P3-T4c)
Cost: 294,193 tokens, 86 tool uses, 1826 s.
## Result
PASS. 102 tests are written and none passes on the stubs. Classes: stub 79, assert 20, code 3, other 0. Not frozen (P3-T4c).
## What changed
- New files under tests/contract/runloop/:
  - helpers: _rl.py, scripts/ck13_driver.py;
  - test_g31_{slot_states 10, releases 12, add_ids 9, no_move 7, slot_independence 4, user_codes 4, step_grid 13};
  - test_g33_{checkpoint_file 17, resume 10, restart_keys 5, continuation 11}.
- expected_ids/runloop.json: 102 ids.
## Tests
Final stub-failure run: ~/.orchestra-results/runloop/20261128T190744040349Z-37bd046b15-main.json, 330 s, peak RSS about 6.4 GB.
The 3 "code" failures are Phase 2 ValueErrors in kelp/run/_run.py:
- two from "add after first execute";
- one from "single-record fieldset needs a time axis".
P3-B2a removes all three.
## Attempts
2 of 4 stub-failure runs. Run 1 had 1 "other" and 1 test passing on the stubs, both test defects, both fixed.
## Contract issues
- Q1 SL8 (3): "a freed slot's next particle has an id larger than every id assigned before" cannot hold in the SL8 scenario,
  because the queue order (release_step, id) writes the added ids 600-649 before the day-5 ids 500-599. The test asserts the row's
  stated consequence instead: an id never reappears in a slot after leaving it, and no id is in two slots. This needs an
  architect text pass (D-054).
- Q2-Q10 are interpretations the conductor accepts (D-086). R30 and SL12 say "naming ... this row", so requiring "R30" / "SL12"
  is per the text. The single-record cycle case is in R30's own test column.
## Out of scope, noticed
- Memory: 6.4 GB peak on the stubs, on a 7.9 GB VM. ck13_driver subprocesses add memory on a correct implementation, so
  peak_rss_mb must be watched in BUILD/VERIFY.
- Runtime: about 15 min for continuation on a correct implementation.
- The auto-mode classifier denied one chained command, and a plain retry worked.
