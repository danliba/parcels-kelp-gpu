# P5X-T5d v1.81 clarifications CL1-CL5 marked approved — architect (opus, high)
Brief: briefs/P5X-T5d-architect-cl-approval.md · Main checkout · Cost: 65,622 tokens, 42 tool uses, 156 s.
## Result
PASS — CL1-CL5 marked contract v1, approved 2026-12-16 (D-260), in one pass; no contract question.
## What changed
- MERGE_SPEC.md: header sentence; change-log note on the P5X-T5c entry plus a new P5X-T5d approval entry; CL block
  heading / status paragraph / column heading; CL2 (b) and CL4 (b) removed from the rule text (one-line records kept);
  Recommendation cells end "Decided ..., human 2026-12-16 (D-260)"; six pointers (WD5, WD7, PX4, TF16, TF28, TF39)
  changed from DRAFT to approved; row rule text not edited (pointer + CL block state the rule in force, as P5X-T4 did).
- DECISIONS.md: D-261.
- Not touched: gates.yaml, tolerances.yaml, interfaces.py, code. No number, tolerance, gate, kind, suite, gpu flag,
  test path or id changed (conductor spot-check: the only numeric token in the diff, 5.0e-9 m/s, is an unchanged value
  on an extended line).
## Tests
None (text).
## Contract issues
none
## Out of scope, noticed
For P5X-T7: CL2 (a)'s role-swap file is written by the default helper with w_source = "file", w_file = <any path>,
w_surface = "fixw"; pass w_source / w_file as explicit overrides to the default helper rather than adding a helper
(WD5's explicit-pair rule still holds; the file is never read on resume, CK7).
