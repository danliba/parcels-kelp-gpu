# P6-T2u test-engineer report: the approved limit in the linear-field test (D-313)
Brief: briefs/P6-T2u-test-engineer-linear-limit.md · Saved by the conductor (diff read).
Branch p6-t2u-tests, commit **08ad2e97** (on 358519d5). Only tests/contract/bio/test_g61_temperature.py. Not merged, not frozen.

- test_ts2_linear_field now asserts: largest difference (exact fraction, from the float64 value) <= `abs` of temperature_linear, read from
  tolerances.yaml (1e-12). Docstrings corrected. Field, limit and tolerances.yaml unchanged (its words still say PROPOSED: next contract edit).
- Without the code the test stops at the earlier bitwise assertion; the limit runs for the first time on the trial branch p6-b8-trial.

Guard check: no refusals reported. Cost: 33,877 tokens, 7 tool uses, 64.0 s.
