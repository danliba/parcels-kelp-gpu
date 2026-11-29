# P4-T4a kelp_device in the io stub; RT3 build order; runloop note — architect (opus, high)
Brief: briefs/P4-T4a-architect-stub-rt3.md · main checkout · Commits: none (conductor commits)
Cost: 150,430 tokens, 55 tool uses, 398 s.

## Result
PASS-WITH-ISSUES. Items 1 and 3 are written. Item 2 is not a D-054 clarification, so it became a new row OPEN-68
(pending human); RT3 / RT8 / RT6 / v1.65 (8) are untouched. DECISIONS D-116 appended.
Conductor checks:
- git diff: interfaces.py, MERGE_SPEC, gates.yaml, DECISIONS only;
- stub AST: the only code difference is the OUTPUT_METADATA_KEYS assignment;
- import: 11 keys ending in kelp_device, numba.cuda not loaded;
- gates.yaml parses; the parsed diff is only suites.runloop.note.

## What changed
1. src/parcels/kelp/io/interfaces.py:
   - :250-253 OUTPUT_METADATA_KEYS gains "kelp_device" at the end (10 -> 11), with a dated comment :247-249;
   - :268-277 docstring;
   - :26-29 change log.
   test_g32a_schema.py:212 fails until P4-T4b updates tests/contract/output/_out.py.
2. MERGE_SPEC.md:2598, new v1.57 OPEN-68 (pending human); status :62-63; change log :404-416. Options:
   - (a) stop the RT3 lookahead at the end of the execute call, add `PrefetchStats.loads` (load order), test exact;
   - (b) RECOMMENDED: keep RT3, add `PrefetchStats.loads` at the END, RT6 states the setup order (idx_a then idx_b).
     The test expects order.json's `records_in_build_order`, optionally followed by exactly RT3's next record. RT8's
     test allows that one extra record with count 1;
   - (c) no new field: a monkeypatched load_record wrapper records the loads; comparison as (b);
   - (d) the order is not gated.
   Common to all: RT3's CPU side = F-C records/order.json, and v1.65 (8) wording aligned (clarification once decided).
3. gates.yaml :212-213: the runloop note says ~8.2 GB (text); header :7-8; change log :118-123.

## Tests
None run (no Bash).

## Attempts
1.

## Contract issues
1. OPEN-68 -> HUMAN. It blocks the order part of G4.1 test_g41_run_path.py (RT3) and maybe its RT8 part (P4-T4c), not
   P4-T4b.
2. There is no pointer to OPEN-68 in the RT3 row yet; add it in the pass that writes the decision.

## Out of scope, noticed
The RT3 lookahead makes the GPU `kelp_record_builds` timing-dependent when a window is not at the end of the file
(covered by OPEN-68).
