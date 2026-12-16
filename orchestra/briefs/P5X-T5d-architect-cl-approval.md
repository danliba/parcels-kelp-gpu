# P5X-T5d — architect: mark v1.81 clarifications CL1-CL5 approved as decided (D-260)

## Goal
The human answered Q5X-15 on 2026-12-16 (D-260): CL1 adopted; CL2 option (a) (TF28's other file is FILE + FIXW via the
default helper, no exception); CL3 adopted; CL4 option (a) (_g42lib / _streamlib uploads switch to FIXW, P4.G4.3
launch_shape added to TF39); CL5 adopted. Mark the block "Clarifications CL1-CL5 — DRAFT 2026-12-14, P5X-T5c, pending
human" (MERGE_SPEC.md l. ~5106) and its DRAFT pointers at WD5, WD7, PX4, TF16, TF28, TF39 as "contract v1, approved
2026-12-16 (D-260)", with the chosen option settled (remove the not-chosen options CL2 (b), CL4 (b) from the rule text,
keeping a one-line record of what was decided). Add a change-log entry (as P5X-T4 did for v1.81, l. ~1235).

## Files to read
orchestra/contracts/MERGE_SPEC.md (the CL block, WD5, WD7, PX4, TF16, TF28, TF39, change log l. ~1206-1290);
orchestra/reports/P5X-T5c-architect.md; orchestra/DECISIONS.md D-259, D-260.

## Files you may write
orchestra/contracts/MERGE_SPEC.md; orchestra/DECISIONS.md (one entry D-261 for this pass).

## Contract sections
v1.81 CL1-CL5, WD5, WD7, PX4, TF16, TF28, TF39.

## Constraints
No number, tolerance, gate, test id or YAML change. If marking them approved needs anything beyond the decided options,
stop and report it as a contract question.

## Tests that must pass
None (text). gates.yaml / tolerances.yaml untouched.

## Attempt budget
1 pass.

## Dependencies
D-260 commit.

## Out of scope
Tests (P5X-T7 does the switch and refreeze); fixtures.

## Report path
orchestra/reports/P5X-T5d-architect.md (return it as your final message; the conductor saves it).
