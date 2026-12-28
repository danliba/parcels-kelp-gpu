# P6-T2t test-engineer report: tests for v2.02 (trilinear temperature, egg development, beaching recorded)
Brief: briefs/P6-T2t-test-engineer-trilinear-egg-tests.md · Saved by the conductor (condensed; the new egg file and the list of changed
assertions read). Branch p6-t2t-tests, tip **358519d5** (on 8266c00f). 16 files. Reason of every change: D-308. No tolerance changed. Not frozen.

## New or replaced
- test_g62_egg_development.py: D(T) at the nine temperatures; hatching within one step with G1 and G2 (times at 15, 16, 17 degC printed); every step
  bitwise against an independent recursion; F and the lethal clock independent; resume in mid egg stage, from columns and checkpoint.
- test_g61_temperature.py: the trilinear rule bitwise at 10^4 positions, at T points and in time; the linear field (limit: P6-T2u, D-313).
- test_g65_*: CPU = GPU bitwise for eggs through hatching (G1, G2; fails if none hatches) and for T between T points.
- Growth, lethal, death, config, output tests follow the new rules. Removed: KELP / T-cell comparisons and the poisoned-record tests (retired rule).

## Runs without the code (they must fail)
bio 59/237 (bio/0000000149); biogpu temperature and growth 10/22 (biogpu/0000000150). Causes sampled, not all 178 read: the unknown key
`egg_duration_a`, the old T-cell value; the sun tests lack task 3. The tests have not run against the new code yet: test faults are possible.

## Notes
- The engineer knew one number before the limit was applied: 1.07e-14 degC, its own reference against exact fractions. No result of the model code.
- Not tested: NaN bits where a land point is among the 8 on the CPU (boundary; brief), the refusal of a non-finite a exp(-c i) i^d.
- The retired files are unchanged; they fail or will fail with the new rule. Test ids changed: the freeze needs `freeze-ids`.

Guard check: no refusals. Slip: most edits of existing tests were made with Python rewrite scripts, some written with heredocs, against the
brief; only files it may write.
Cost: 234,100 tokens, 60 tool uses, 1,602.9 s.
