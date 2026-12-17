# P6-T2b — test-engineer: DRAFT bio tests G6.6 + G6.1 config + the T1' fix in G6.2 death — no freeze

Read orchestra/briefs/_phase6.md first (shared rules, guard rule, edit exception, READ exception of D-273 M5).
EVERY Python command goes through orchestra/bin/run: never plain python3, never `sed -i` (P6-T2a2 used both for edits of
its own files; use the Write / Edit tools for file edits instead).

## Goal
The contract is approved with the targeted corrections of D-273 (MERGE_SPEC v1.96, uncommitted in the main checkout,
read it there). Write DRAFT contract tests for suite `bio`:
- G6.6: tests/contract/bio/test_g66_config.py (BC1-BC3, incl. BC2's stock-path read-only check: a config with a
  top-level `biology` key refused; no PARCELS_KELP_CONFIG / an unreadable file / no `biology` key: exactly as today),
  test_g66_wc.py (WB1 at load_run_config next to E-W1, WB2, the WD7 scan extended), test_g66_output.py (BO1-BO6, BO8 under
  T1': bio_temperature float32), test_g66_recruitment.py (RC1-RC6).
- G6.1 config: tests/contract/bio/test_g61_temperature_config.py (BC1 temperature keys, TS1 refusals).
- FIX in tests/contract/bio/test_g62_death.py::test_bs11_release_values_and_allocation: under T1' (D-273 M2, BS10, BO8) the
  temperature dtype is np.float32; np.float64 is a ValueError (stub docstring). Use np.float32 (l. ~148 / 153 / 157) and add
  np.float64 as a refusal case. This follows the human's decision; it is not a contract question.
Reuse tests/contract/bio/_biolib.py (P6-T2a2): tolerance(name) for every tolerance (read-only), P6_FIXTURE_ROOT, references.
Extend it only additively. Each test cites its row and tolerance entry; every biology number is a test input you record.
Then run `orchestra/bin/run python tests/check.py stub-failures` (suite bio) and show every bio test FAILS or SKIPS on the
stubs with no collection errors. No freeze-ids, no verify_manifests freeze, no manifest edits.

## Files to read
orchestra/reports/P6-T2a-test-engineer.md (P6-T2a2 section) and P6-T1d-architect.md; MERGE_SPEC.md Phase 6 part (by offset
from ~l. 5195): BC1-BC3, BS10, BS11, BS14, TS1, WB1, WB2, BO1-BO8, RC1-RC6, IF*, the test map; WD7 / E-W1 rows (search "E-W1",
"| WD7"); gates.yaml P6 + suites; tolerances.yaml P6; src/parcels/gpu/bio/interfaces.py, src/parcels/kelp/run/interfaces.py,
src/parcels/kelp/io/interfaces.py; tests/contract/bio/_biolib.py; an existing WD7 scan test (search tests/contract for
"WD7").

## Files you may write
tests/contract/bio/ (the files named above; _biolib.py additively). Not tests/contract/biogpu/ (another task writes it in
parallel), not tests/check.py unless needed, no manifests.

## Tests / budget / dependencies
Every bio test FAILS or SKIPS on the stubs (record the counts and results file) · 5 stub-failure runs · main 2b6f8e16 + the
uncommitted v1.96 contract and stubs (read-only for you). A runloop suite may be running: do not run other suites.

## Out of scope
G6.1 temperature / no-land tests and G6.2 no-land run test (they wait for the rebuilt F-T, next task); biogpu; G6.7-G6.9;
contract / tolerance edits (report gaps); freezing; golden.

## Report path
Final message; conductor saves orchestra/reports/P6-T2b-test-engineer.md: files and test ids, rows covered, stub-failure result,
test inputs, contract gaps, guard exceptions used.
