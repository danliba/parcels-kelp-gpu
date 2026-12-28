"""RETIRED 2026-12-28 (G6.1 temperature_no_land_value). No test function is left in this file.

Reason: D-308 (the human replaced the T-cell rule, and with it the water-only temperature rule of D-273 M4, by trilinear
temperature) and D-312 (the human approved retiring the old T-cell tests).

What it tested (tolerances.yaml P6.G6.1 temperature_no_land_value, abs 0 / rel 0): on the CPU twin `sample_temperature`, at
the 2880 points of the F-T group coastal_bottom, that poisoning every land cell of the temperature records (NaN, +inf, the
file's _FillValue, 999.0) changes no bit of any result (tests test_no_land_value_coast_bottom,
test_no_land_value_single_record_each_poison, test_no_land_value_in_every_subgroup_and_class).

Last commit that holds the tests: 08ad2e97.
"""
