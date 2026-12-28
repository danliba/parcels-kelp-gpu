# P6-T2t test-engineer: tests for v2.02 (trilinear temperature, egg development, beaching recorded)
Read orchestra/briefs/_phase6.md, D-308, D-309, D-311 first.

**Goal.** Bring the Phase 6 tests in line with MERGE_SPEC v2.02, written from the contract while the code is built in parallel (P6-B8n).
A logged change of frozen tests, reason D-308.
**Start.** In your worktree: branch p6-t2t-tests at 8266c00f (branch p6-v202, the contract).
**Read.** MERGE_SPEC rows changed in v2.02 (TS2-TS4, GR3, GR4, GR7-GR9, MB4, BS1, BS9-BS11, BC1, LT4, BO1, IF5 (6)), the test map, gates.yaml and
tolerances.yaml group P6; reports/P6-T1q; the tests in tests/contract/bio and biogpu.
**Write.** tests/contract/bio/**, tests/contract/biogpu/** only.

**What**
1. New: test_g62_egg_development.py (tolerance entry egg_development): bio_exp and D(T) at the nine temperatures of D-308; hatching at constant T
   within one time step (15, 16, 17 degC must be readable from the output of the test); L = 2.2 mm plus that step's growth; F and the lethal
   counter independent; resume in mid egg stage.
2. test_g61_temperature.py: the trilinear rule bitwise against an independent scalar Python reference written from TS2's text; exact stored
   value at T points (weights 0); the linear field.
   **The tolerance 1.0e-12 of temperature_linear is NOT approved (D-311): record the largest difference (record_property), do not assert it.**
3. test_g65_*: CPU = GPU bitwise for trilinear T and for eggs through hatching, with G1 and G2 growth settings among the inputs. Non-vacuous: the test
   fails if no egg hatches.
4. The tests that become wrong (list in reports/P6-T1q): settings keys, T columns (fill whole levels), length 0 for eggs, cause 2 while alive.
   Keep what each test was for. No tolerance changes. Do not weaken an assertion to make room for the new rule: replace it by the new rule's.
5. test_g61_no_land_value.py, test_g62_no_land_value_run.py: leave the files as they are (retired in the gate lists; the human sees it first).
   They will fail or not collect with the new keys: list them, nothing more.
Do not write tests of boundary behaviour (coast, surface, floor): the human's decision.

**Now.** The code does not exist yet: the new tests must collect and fail for that reason. Commit in steps, core first (1-3), then 4.
**Working rules.** One command per Bash call; suites through `ORCHESTRA_LOCK_TIMEOUT=21600 orchestra/bin/run python tests/check.py suite ... --task P6-T2t`,
in the background, no polling; Edit / Write, no heredocs, no `sed -i`; no co-author trailer, no push, no refreeze; after a guard refusal do not
retry with another command, log it. Your turns are limited (about 80): keep some for the report.
**Budget.** 3 attempts. **Out of scope.** src/, contracts, recruitment, tasks 3 and 4 (their tests come later).
**Report** (final message; reports/P6-T2t-test-engineer.md): commits, per file what changed and by which clause, results ids, what fails and why.
