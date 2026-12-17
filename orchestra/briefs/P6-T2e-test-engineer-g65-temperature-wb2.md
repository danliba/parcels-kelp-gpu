# P6-T2e — test-engineer: DRAFT biogpu G6.5 temperature test + the WB2 / WD7 fix done properly — no freeze

Read orchestra/briefs/_phase6.md first. EVERY Python command through orchestra/bin/run; never plain python3, never `sed -i`
(edit with Write / Edit). Never change a test so that a check (scan, guard, manifest) does not see something it is
meant to see.

## Goal
1. tests/contract/biogpu/test_g65_temperature_bitwise.py (test map G6.5 row "TS GPU vs CPU twin"; tolerance P6
   cpu_gpu_bitwise): the GPU temperature sampling == the CPU twin `sample_temperature` bitwise (NaN by bits, MB3) on F-T r2
   (~/data/staging/p6/temperature_r2/), including group coastal_bottom and the poisoned records of
   temperature_no_land_value, so the GPU's water-only result follows by bitwise equality (as the test map says). Reuse
   tests/contract/biogpu/_bglib.py and the F-T loaders in tests/contract/bio/_biolib.py (import, read-only; do not edit
   _biolib.py unless strictly needed, additively).
2. WB2 / WD7: P6-T2d made test_g66_wc.py::test_wb2_* pass its scan by splitting the word "residual" into fragments in
   tests/contract/bio/test_g66_config.py (l. ~456, the stock-path silent case "no_biology_key"). That hides a residual
   config from the scan; the conductor does not accept it. The silent case only needs a config WITHOUT a `biology` key
   ("no key is checked"): replace the fragments with a plain non-residual value (e.g. w_surface = "fixw"), remove the
   `_res` line and its comment, keep everything else. Then confirm the WD7 scan part of test_wb2 passes on the plain text.
3. `orchestra/bin/run python tests/check.py stub-failures biogpu` (gpu lock taken by check.py) and `... stub-failures bio`:
   other 0, passed on stubs 0 in both; report class counts and explain every non-stub failure of the files you touched.

## Files to read
orchestra/reports/P6-T2c-test-engineer.md, P6-T2d-test-engineer.md (incl. the conductor note), P6-O3-oracle-keeper.md;
MERGE_SPEC test map G6.5 rows, TS2-TS6, MB3, VG1a (grep / by offset); tolerances.yaml P6 cpu_gpu_bitwise,
temperature_no_land_value (Read / grep / sed -n); src/parcels/gpu/cuda/bio/interfaces.py, src/parcels/gpu/bio/interfaces.py;
tests/contract/biogpu/_bglib.py, tests/contract/bio/_biolib.py, test_g66_config.py, test_g66_wc.py.

## Files you may write
tests/contract/biogpu/test_g65_temperature_bitwise.py (new), tests/contract/biogpu/_bglib.py (additively),
tests/contract/bio/test_g66_config.py (the one fix above only). Do NOT touch tests/contract/biogpu/test_g610_biology_off.py
or the FOFF part of _bglib.py (F-OFF is being rebuilt; a later task reconciles it).

## Tests / budget / dependencies / out of scope
As above · 5 stub-failure runs per suite · main at the commit with the P6-T2d report · out of scope: G6.10 / F-OFF, contract
edits (report gaps), freezing, golden.

## Report path
Final message; conductor saves orchestra/reports/P6-T2e-test-engineer.md.
