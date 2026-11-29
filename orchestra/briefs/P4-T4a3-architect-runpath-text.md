# P4-T4a3 — architect (opus, high) — two D-054 clarifications after D-118

**Goal.** Both items are conductor-approved D-054 clarifications (they follow D-118 and RD2 -> RT6; no number, gate,
abs / rel / metric or expected-outcome change). Date them "2026-11-29, P4-T4a3, clarification (D-054), D-118" and keep
the old text visible.
1. tolerances.yaml P4.G4.1 run_path quantity (~:1478-1480).
   - (5) RT3: `PrefetchStats.loads` == F-C records/order.json `records_in_build_order`, optionally followed by exactly
     RT3's one next record.
   - (6) RT8: {r: 1} for every window record, plus at most that one record with count 1 on the GPU build.
   - Text only. Header / change-log line as your usual practice.
2. Resume load order (P4-T4a2 issue 2): in RD2 (and SR8's `loads` sentence if needed), state that the two cold loads
   at the first execute after a resume are made in RT6's order, idx_a then idx_b. A resumed set is a new set (CK11
   (5)), so its `loads` begins at the resume.
Log both in DECISIONS (append) as clarification (D-054).

**Files to read.** DECISIONS D-118, D-119; orchestra/reports/P4-T4a2-architect.md; MERGE_SPEC RT3, RT6, RT8, RD2,
SR8, CK11; tolerances.yaml P4.G4.1 run_path.
**Files you may write.** /home/danliba/parcels-gpu/orchestra/contracts/tolerances.yaml,
/home/danliba/parcels-gpu/orchestra/contracts/MERGE_SPEC.md, /home/danliba/parcels-gpu/orchestra/DECISIONS.md
(append). Not tests/, not stubs.
**Tests that must pass.** None run; tolerances.yaml stays valid YAML (the conductor parses it and checks the parsed
diff is text only). **Attempt budget.** One session. **Dependencies.** P4-T4a / P4-T4a2 (uncommitted; keep them).
**Out of scope.** Everything else; a test-engineer is editing tests/ in parallel.

**Report.** Final message (section 8 template), file:line before/after.
