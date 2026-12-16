# P5X-T8 — architect: CL3 scan interpretation for FIXW helpers (D-264)

## Goal
P5X-T7 implemented CL3 (MERGE_SPEC v1.81 "Clarifications CL1-CL5", approved D-260 / D-261) in the G2.3d WD7 scan with
one interpretation the conductor may not decide: the FIXW helpers `records01` (_g42lib), `m31_slots` and
`cpu_record_m31` (_streamlib) are checked at their definition (if one passed "RESIDUAL" the scan would flag its file);
their callers are NOT flagged. Reason given: flagging the names would make every caller a residual user, and those
callers are not on the ALLOWED list. Meanwhile the residual helpers `parity_config`, `PARITY`, `record_velocity`,
`step_inputs` are flagged at every caller (indirect names).
Answer: does this interpretation follow CL3 / CL4 / WD7 as approved? If yes, say so with the text that supports it. If
not, or if the text is silent, draft the minimal clarification (CL6-style wording) and options for the human, with a
recommendation. Do NOT edit MERGE_SPEC.md, gates.yaml or tolerances.yaml in this task: MERGE_SPEC is in the frozen tests
manifest and the gates are running on f323902c; put any draft wording in your report only.

## Files to read
orchestra/contracts/MERGE_SPEC.md (v1.81: WD1-WD7, TF39, CL1-CL5); orchestra/reports/P5X-T5c-architect.md
("Consequences for P5X-T7"); orchestra/reports/P5X-T5d-architect.md; orchestra/reports/P5X-T7-test-engineer.md (CL3
section); tests/contract/kelpstep/test_g23d_parity_refusal.py (the scan: ALLOWED, FUNCTION_LEVEL, indirect names,
planted cases); tests/contract/gpu/_g42lib.py (records01); tests/contract/stream/_streamlib.py (m31_slots,
cpu_record_m31); tests/contract/p2lib.py (record_velocity, record_velocity_fixw, _build_record_velocity).

## Files you may write
None in the repository (report only).

## Contract sections
MERGE_SPEC v1.81 WD5, WD7, PX4, TF39, CL1-CL5.

## Tests that must pass
None (no test change in this task).

## Attempt budget
1.

## Dependencies
f323902c (P5X-I3 + P5X-T7 merged).

## Out of scope
Any file edit; tolerances; gates; deciding the question (the human decides).

## Report path
Return as final message; conductor saves orchestra/reports/P5X-T8-architect.md. Include: verdict (follows / does not
follow / text silent), quoted contract lines, draft wording if any, options + recommendation, and whether a test change
would follow from each option.
