# P5-T4t test-engineer: G4.2d BL-C and BL-F on the GPU (D-224 (2), P5-AUD1 A6)

- tests/contract/stream/test_g42d_builtin_lifetime_gpu.py: ID_SCENARIOS ["A","B","D","E"] -> ["A","B","C","D","E","F1"]
  (C: T = 600 s; F1 = BL-F: 100 released at t = 0, T = 1 day, one execute over 2 days); identity test also asserts the
  clocks after the last call are equal (as CPU cpu_identity); for F1 no ACTIVE slots and clock 72 at the end. Comparison
  unchanged (_bl.run_problems, expected_retirement_problems, abs 0 / rel 0, NaN by bit pattern). Nothing loosened.
  g42d_child.py, _bl.py, bl_driver.py unchanged (the driver already ran C and F1). F2 not added (BL-F is T = 1 day).
- expected_ids/stream.json: + gpu_identity...[C], [F1] (183 -> 185).
- Run: `check.py suite stream --gpu -k g42d`: 12 passed, 173 deselected (stream 0000000348, on a dirty tree, not gate
  evidence; lock wait 174 s; pytest 379.7 s).
- Freeze: verify_manifests.py freeze tests "froze 180 files"; check "manifests OK". Contracts were committed (551730c0)
  before the freeze.
- Stub run not done: src is the real implementation; a missing scenario would have raised KeyError, a missing id the
  expected-ids check.

Cost: 53,279 tokens, 23 tool uses, 908 s (recorded by the conductor).
