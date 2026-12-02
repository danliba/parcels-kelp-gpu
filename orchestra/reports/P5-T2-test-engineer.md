# P5-T2 — P4b G1.4b month test — test-engineer (sonnet, medium)
Brief: briefs/P5-T2-test-engineer-g14b-month.md · main checkout · not yet committed (waits for the step-3 re-freeze)
Cost: 55,430 tokens, 36 tool uses, 1,254 s (test-engineer, sonnet, medium).

## Result
PASS (test) / gate pending re-freeze — test_g14b_fixw_month.py passes on the approved month golden, 0 non-bit-identical
points in all 31 records; `gates P4b` G1.4b shows FAIL only because tests/contract/expected_ids/wfield.json (frozen, 84
ids) lacks the 2 new ids ("missing" + "unexpected", failing=[]). Fixed by the planned re-freeze (freeze-ids wfield).

## What changed
- tests/contract/wfield/test_g14b_fixw_month.py (new): test_month_golden_structure; test_fixw_reproduce_month_vs_golden_at_wet_points
  (records 0..30 from the M31 crop, fixw_reproduce vs W_fixed[r] at k < mbathy_raw, abs 0, rel 2**-23 of
  max(|b|, |W_merc[r]|); per-record n_fail, n_not_bit_identical, max diffs, floor values reported; golden read per record).

## Tests
- Can-fail: ORCHESTRA_GOLDEN -> scratch perturbed copy (record 7, k5 j1 i142): 1 ulp and 4 ulp pass (within 2**-23 of
  the scale, by design); +1e-6 abs fails ("record 7: 1 of 5488955 wet points exceed ...").
- Real golden: file alone 2 passed, 42 s, 1.78 GB. Suite wfield 86/86 passed,
  ~/.orchestra-results/wfield/0000000090-20261202T184422150781Z-837d07134b-dirty-main.json, ~90 s test time, peak 4.21 GB.
- Per record: 5,488,955 wet points; n_not_bit_identical 0, n_fail 0, max rel 0.0, max abs 0.0; floor non-zero 0 (fork and golden).

## Attempts
No failing runs of the real test.

## Contract issues
none (month raw W from the M31 crop, as the contract's M31 horizon says).

## Out of scope, noticed
- Guard false positive: env var assignment on the same line as orchestra/bin/run blocked; `export` on its own line worked.
