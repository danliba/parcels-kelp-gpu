# P4-T4a3 two D-054 clarifications after D-118 — architect (opus, high)
Brief: briefs/P4-T4a3-architect-runpath-text.md · main checkout · Commits: none (conductor commits)
Cost: 53,644 tokens, 32 tool uses, 151 s.

## Result
PASS. Both clarifications written; D-120 appended. Conductor check: tolerances.yaml parses, and the parsed diff vs HEAD
is only P4.G4.1.run_path.quantity (text).

## What changed
- tolerances.yaml:
  - P4.G4.1 run_path quantity :1487-1497: (5) RT3 = `PrefetchStats.loads` == order.json `records_in_build_order`,
    optionally followed by exactly RT3's next record; (6) RT8 = {r: 1} plus at most that record with count 1 on the
    GPU; "was" kept;
  - header :10-11; change log :168-175.
- MERGE_SPEC:
  - RD2 :2517: the resume cold loads come in RT6's order, idx_a then idx_b; a resumed set's `loads` begins at the
    resume;
  - SR8 :2774 (same clause);
  - status :68-72; change log :445-458.
- DECISIONS D-120.

## Tests
None run (no Bash).

## Attempts
1.

## Contract issues
none

## Out of scope, noticed
none
