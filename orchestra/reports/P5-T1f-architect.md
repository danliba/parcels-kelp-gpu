# P5-T1f — architect — three follow-ups (D-165) (opus, high)
Brief: briefs/P5-T1f-architect-fixes.md · main checkout · committed by the conductor
Cost: 72,551 tokens, 34 tool uses, 138 s (architect, opus, high).

## Result
PASS — items 1-3 written, D-166 appended. Conductor: YAML and both stubs parse. No number, threshold, test id, gate
kind, suite, field or _CONTRACT_NAMES change; gates.yaml untouched.

## What changed
1. v1.69 FW5 statement + test idea: F-W recorded cycle order [28,29,30,0,1,2,3] from records_order.json; <= 1 extra =
   RT3 lookahead, never part of the order (RW1 wording).
2. stream stub ForcingFileId docstring: path recorded, excluded from the AC12 comparison; no whole-object ==.
3. Length rule: v1.77 AC12 statement + test idea (one entry more / fewer); v1.34 CK11 extension order of checks
   ((i) no key -> WARNING; (ii) length differs -> ValueError naming forcing with both lengths; (iii) size + sha256 per
   file); v1.77 P5a.G3.3b proposal row and tolerances.yaml P5a.G3.3b quantity. v1.78 test map row unchanged (lists AC12 only).
4. Change logs (MERGE_SPEC, tolerances.yaml, stub docstring); D-166.

## Out of scope, noticed
- CK11's test-idea column lists only the Phase 3/4 refusal cases; forcing cases are in AC12 and the CK11 note (consistent).
- forcing_file_identity stub docstring does not mention the length check (belongs to the resume path; left unchanged).
