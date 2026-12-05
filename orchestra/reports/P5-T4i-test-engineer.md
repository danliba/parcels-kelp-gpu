# P5-T4i PW5 table contract test — test-engineer — written in main (commit + freeze pending P5-T1t)
Brief: briefs/P5-T4i-test-engineer-pw5-table-test.md · Cost: 40,644 tokens, 23 tool uses, 1,050 s (from the agent's
returned usage).
- New tests/contract/gpu/test_pw5_tables.py: (1) test_pw5_every_table_entry_equals_the_inline_expression_bitwise_on_
  the_peru_mesh (pw5_table_mismatches(G.gpu_step_mesh()) keys exactly node_sc / elem_geom / elem_n, each 0);
  (2) test_pw5_the_plan_static_bytes_include_the_three_tables (resolve_grid_backend("nemo").static_bytes of the host
  step mesh has pw5.* keys with nodes·2·8, elems·22·8, elems·4 bytes). expected_ids/gpu.json 263 -> 265.
- Stub failure on main (seq 0000000209): (1) AttributeError: no pw5_table_mismatches; (2) assert: plan lacks
  pw5.node_sc. gpu suite 263 passed, 2 failed (the new tests), 982 s.
- No gate selects the file (G4.1-G4.5 list exact paths) -> P5-T1t (architect) adds the gate entry; then one freeze.
- Freeze step (9,390 tokens, 4 tool uses, 109 s): 171 files; manifests OK; committed 92bdb157 (test + expected_ids +
  manifest; covers P5-T1s / P5-T1t contract text). main's gpu suite / P5a G4.4b are red on the 2 new tests until PW5
  merges (expected).
