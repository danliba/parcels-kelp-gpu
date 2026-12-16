# P5X-T7c2 — test-engineer: continue T7 attempt 2, step 2 of 2: GPU suite, refreeze, report (D-262, D-263)

## Goal
Finish P5X-T7 attempt 2 (brief orchestra/briefs/P5X-T7-test-engineer-test-switch.md). Step 1 (P5X-T7c1) checked and
finished the test edits and ran the CPU suites; its state is in orchestra/reports/P5X-T7-test-engineer-draft.md. Read
that file first and add a line to its "Progress" section after each step below.
If step 1 changed a file the runloop suite uses, the conductor has already rerun runloop once on the current edits
(D-263; latest P5X-T7 runloop line in ~/.orchestra-results/attempts.jsonl) and it passed apart from expected WD2 refusal
cases; use that run as the runloop evidence in the report, not the first agent's run. Do not rerun runloop.
1. GPU suite under its lock: `orchestra/bin/run python tests/check.py suite gpu --gpu --task P5X-T7`. Classify every
   failure: expected WD2 refusal case that needs P5X-I3, a timing / throughput check, or a correctness failure (cause).
   A GPU test failing against a fixture made on the RTX 2060 stops the work (D-260): report it, do not refreeze.
2. Refreeze: `python3 -I orchestra/bin/verify_manifests.py freeze tests`; if test ids changed, update expected_ids
   (`orchestra/bin/run python tests/check.py freeze-ids <suites>`). Then run `python3 -I orchestra/bin/verify_manifests.py
   check` and quote its output.
3. Write the final report orchestra/reports/P5X-T7-test-engineer-draft.md (complete; the conductor saves it as
   P5X-T7-test-engineer.md), with everything the T7 brief's report needs: files changed; each TF row switched and its
   helper (parity / default); CL1-CL5 changes; TF10 F-C2 vs F-C slots finding; refreeze and expected_ids; each suite's
   pass / fail counts and every failure classified (runloop and CPU suites from step 1, GPU from this step); out-of-scope
   notes.

## Files to read
The T7 brief; the draft report; the P5X-T7c1 brief.

## Files you may write
tests/contract/** (only to fix a GPU-suite failure the T7 brief covers), tests/MANIFEST.sha256,
tests/contract/expected_ids/*, orchestra/reports/P5X-T7-test-engineer-draft.md.

## Contract sections
MERGE_SPEC v1.81 WC, WD1-WD7, PX1-PX5, TF1-TF46, CL1-CL5.

## Tests that must pass
gpu suite on main (without P5X-I3): all pass except the WD2 refusal cases that need P5X-I3.

## Attempt budget
5 per failure signature.

## Dependencies
P5X-T7c1 (its step-1 summary in the draft report); a7c7f1a2.

## Out of scope
src/; contracts; golden data (read only); tolerances; rerunning CPU suites (if a step-2 fix touches a CPU suite, list
the affected tests; the conductor decides); commits; the stash "t7-interrupted".

## Report path
orchestra/reports/P5X-T7-test-engineer-draft.md; final message = the full report text.
