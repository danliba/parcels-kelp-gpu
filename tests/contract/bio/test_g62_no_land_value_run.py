"""RETIRED 2026-12-28 (G6.2 no_land_value_run). No test function is left in this file.

Reason: D-308 (the human replaced the T-cell rule, and with it the water-only temperature rule of D-273 M4, by trilinear
temperature) and D-312 (the human approved retiring the old T-cell tests).

What it tested (tolerances.yaml P6.G6.2 no_land_value_run, abs 0 / rel 0): the F-T coastal_bottom release table (2880 larvae,
72 steps of 1200 s, CPU build) run twice, on the W10 temperature crop and on a copy with 999.0 in every land cell; no bit of
any output column differed, no temperature of 900 degC or above appeared, and NaN temperatures matched the run's count
(test test_no_land_value_run_coast_bottom).

Last commit that holds the test: 08ad2e97.
"""
