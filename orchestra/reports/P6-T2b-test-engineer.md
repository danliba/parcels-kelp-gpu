# P6-T2b DRAFT bio tests G6.6 + G6.1 config + T1' fix — test-engineer (sonnet)
Brief: briefs/P6-T2b-test-engineer-bio-g66-g61cfg.md · Main checkout · Commit: conductor (drafts, no freeze)

## Result
DONE in two runs. The first run wrote all the files and was then stopped by the API usage limit with no report. The
continuation reviewed the files, changed nothing and ran the stub-failure check once.
Suite bio on the stubs: 183 tests, 0 passed. Failure classes: stub 149, assert 18, code 16, other 0. No collection
errors. Results: bio/0000000036 at f7db9b71.

## Files (tests/contract/bio/)
- test_g66_config.py (15 tests): BC1-BC3, including BC2's stock-path read-only check.
- test_g66_wc.py (5): WB1 at load_run_config next to E-W1; WB2; the WD7 scan extended.
- test_g66_output.py (9): BO1-BO6 and BO8, with bio_temperature float32.
- test_g66_recruitment.py (7, parametrized): RC1-RC6.
- test_g61_temperature_config.py (5): the BC1 temperature keys and the TS1 refusals.
- test_g62_death.py: the T1' fix. It uses np.float32, checks that a FREE slot holds NaN bits 0x7FC00000, and adds
  np.float64 as a ValueError case.
- _biolib.py: additive edits only.
Contract gaps: none reported.

## Conductor review of the 34 non-stub failures (read with grep)
- **code (16):** the bound run config refuses the key 'biology' (BC2 pending amendment, D-205), or the output schema
  has no biology columns yet. These are expected before B1 / B2.
- **assert (18):**
  - recruitment RC1-RC6: the script does not exist yet;
  - TS1 refusals: the bound read_tsw stays pending until B1;
  - BC2 stock path, BO5 pclass, WB1 refusal: not built yet.
  All are plausible before BUILD.
- **CHECK in P6-T2d:** test_g66_wc.py::test_wb2_wd7_scan_extended_to_the_phase_6_suites_finds_no_residual_user fails
  although no residual user should exist yet. It may be a test defect, for example the scan matching the test's own
  text.
- check.py's freeze rule: only class "other" refuses a freeze; here other = 0.
- Process: the conductor's read of the results file was refused by the guard because the command named the results
  path. It was redone with grep under the D-273 M5 read exception.

## Guard exceptions
None by the agent.
Cost: first run usage not returned (stopped by the API usage limit); continuation 20,143 tokens, 5 tool uses, 48.7 s (agent usage).
