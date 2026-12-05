# P5-T1t PW5 gate entry — architect — DONE (gate addition pending human, D-201)
Brief: briefs/P5-T1t-architect-pw5-gate-entry.md · Cost: 113,373 tokens, 54 tool uses, 376 s (from the agent's
returned usage). YAML parse OK (conductor, parse.py use 10); P5a suites now gpu, harness, kelpstep, output, runloop,
stream (gatesuites.py use 11).
- New gate P5a G4.4b (kind P, suite gpu, gpu true) selecting tests/contract/gpu/test_pw5_tables.py; tolerances
  P5a.G4.4b table_identity / static_bytes (abs 0, rel 0, restating PW5 bitwise and AS1); dated notes in v1.76 PW5 and
  the v1.78 gate map; file-name exception (not test_g44b_*) recorded. Placed in P5a (Phase 5 rule; closed P0-P4 gates
  keep their membership).
- Sequencing: G4.4b fails on main until PW5 merges; no other PW merge between the freeze and PW5's merge.
- Open for the audit: P5-B3a's object.__setattr__ on the frozen StepMesh.
