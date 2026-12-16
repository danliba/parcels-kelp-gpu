# P5X-T7c1 — test-engineer: continue T7 attempt 2, step 1 of 2: check the edits, CPU suites (D-262, D-263)

## Goal
Continue P5X-T7 attempt 2 (brief orchestra/briefs/P5X-T7-test-engineer-test-switch.md; read it in full). The first agent
stopped at its 120-turn limit without a report. Its work is the uncommitted edits to 50 files under tests/contract/ in
the main checkout. This is NOT a new attempt: keep those edits.
1. Write the draft report orchestra/reports/P5X-T7-test-engineer-draft.md FIRST, with a "Progress" section, and add one
   line to it after each step below (what was done, result, next step). If you stop early, the next agent continues from it.
2. **Check the edits against T7 brief items 1-5** (WD5 helper split; TF1-TF46 switch, parity vs default helper; metadata
   asserts; fixture paths F-C2 / F-W2 / F-B2 / F-G2; CL1-CL5 and WD6). Use `git diff -- tests` to see the edits. For every
   item: done / partly done / missing. Finish what is missing or wrong. Do not rewrite edits that are already right.
3. **Runloop**: the first agent ran `tests/check.py suite runloop --task P5X-T7` on these edits. Read its logged result
   (latest P5X-T7 runloop line in ~/.orchestra-results/attempts.jsonl and the matching JSON under
   ~/.orchestra-results/runloop/); do NOT rerun it. Classify every failure. Exception: if step 2 changes a file the
   runloop suite uses (tests/contract/runloop/**, p2lib.py or another helper it imports), do not rerun yourself; list
   the changed files and the affected runloop tests in the draft and your summary; the conductor reruns runloop once
   before step 2 (D-263).
4. **CPU suites**, one at a time: `orchestra/bin/run python tests/check.py suite kelpstep --task P5X-T7`, then `output`,
   `stream`, `wfield`. Classify every failure: expected WD2 refusal case that needs P5X-I3 (name the test) or a real
   failure (cause).
5. Stop there. Do NOT run the GPU suite, do NOT refreeze; that is step 2 (P5X-T7c2).

## Files to read
The T7 brief and the files it lists; orchestra/reports/P5X-O1b-oracle-keeper.md (fixture paths).

## Files you may write
tests/contract/**, tests/check.py (only if needed), orchestra/reports/P5X-T7-test-engineer-draft.md.

## Contract sections
MERGE_SPEC v1.81 WC, WD1-WD7, PX1-PX5, TF1-TF46, CL1-CL5 (approved, D-260 / D-261).

## Tests that must pass
kelpstep, output, stream, wfield on main (without P5X-I3): all pass except the WD2 refusal cases that need P5X-I3.
Runloop: classify the logged result.

## Attempt budget
5 per failure signature (counting the first agent's runs).

## Dependencies
a7c7f1a2 (golden frozen, D-262); d533cf89 (CL1-CL5 approved). The stash "t7-interrupted" (attempt 1) must not be
applied, popped or read.

## Out of scope
src/; contracts; golden data (read only, ~/data/golden/p5x is immutable); tolerances (never change one); the GPU suite;
the refreeze; commits. A test that cannot follow the contract: stop and report it as a contract question.

## Report path
Draft in orchestra/reports/P5X-T7-test-engineer-draft.md (kept up to date); final message = the step-1 summary: item
check (1-5), files changed in this step, runloop classification, each suite's pass / fail counts with every failure
classified, and whether any runloop test is affected by this step's changes.
