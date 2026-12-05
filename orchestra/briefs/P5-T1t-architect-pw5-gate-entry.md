# P5-T1t — architect — gate entry for PW5's table test

**Goal.** P5-T4i wrote tests/contract/gpu/test_pw5_tables.py (2 tests: every PW5 table entry equals the inline
expression bitwise on the Peru mesh; the plan's static bytes include pw5.node_sc / pw5.elem_geom / pw5.elem_n), gpu
suite, gpu true. No gate selects it (G4.1-G4.5 list test files by exact path). Add it to the gate that fits (P4 G4.4
covers plan bytes and statics; or a P5a entry if PW5's rule belongs to Phase 5): choose, say why, and add a dated note
to v1.76 PW5 naming the test. PW3 runs gates P4a / P4 / P5a / P5 for every change, so either placement is checked at
every PW merge. No tolerance number, kind or other gate changes; text only. YAML parseable.
**Read.** gates.yaml P4 G4.4, P5a; MERGE_SPEC v1.76 PW5, AS1; orchestra/reports/P5-B3a-numerics-engineer.md;
tests/contract/gpu/test_pw5_tables.py.
**Files you may write.** orchestra/contracts/gates.yaml, MERGE_SPEC.md (tolerances.yaml only if the gate entry needs a
tolerance reference). **Attempt budget.** 1. **Report.** Final message = section 8 report; saved as
orchestra/reports/P5-T1t-architect.md.
