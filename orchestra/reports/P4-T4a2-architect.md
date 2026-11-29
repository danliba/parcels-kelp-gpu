# P4-T4a2 write OPEN-68 (b) (D-118) — architect (opus, high)
Brief: briefs/P4-T4a2-architect-open68-b.md · main checkout · Commits: none (conductor commits)
Cost: 82,469 tokens, 51 tool uses, 293 s.

## Result
PASS-WITH-ISSUES. All six items are written; D-119 appended. Conductor checks:
- device stub AST: the only code difference is the PrefetchStats class;
- fields pinned, cold, late_count, late_total_s, late_max_s, missing, wait_s, transfers, loads (last); frozen True;
- importing the stub leaves numba.cuda out of sys.modules.

## What changed
- MERGE_SPEC:
  - OPEN-68 status (:62-67) and resolution (:2620) say decided (b);
  - change log :423-441;
  - RT3 :2411: pointer, plus a test idea using `kelp_prefetch_stats(pset).loads` == order.json
    `records_in_build_order`, optionally followed by exactly RT3's next record (2 cycle / 7 backward);
  - RT6 :2414: setup order idx_a, then idx_b, which are the first entries of `loads`;
  - RT8 :2416: GPU dict may hold exactly one extra key with count 1; Counter(loads) == kelp_record_builds;
  - HD4 :2326; SR8 :2757 (ordered field list);
  - v1.65 F-C (8) :2769 (clarification; F-C unchanged).
- src/parcels/gpu/device/interfaces.py: change log :33-36, docstring :157-180, new last field `loads:
  tuple[int, ...]` :191 (no default, frozen).

## Tests
None run (no Bash).

## Attempts
1.

## Contract issues
1. tolerances.yaml P4.G4.1 run_path quantity :1478-1480 still has the pre-D-118 wording for (5) RT3 / (6) RT8. The
   change is text only. Conductor: D-054 clarification, to P4-T4a3.
2. The order of the two cold loads at resume (RD2 -> RT6) is not stated. Reading: idx_a, then idx_b. Conductor: D-054
   clarification, to P4-T4a3.

## Out of scope, noticed
none
