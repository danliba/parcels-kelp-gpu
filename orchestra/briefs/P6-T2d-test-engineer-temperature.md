# P6-T2d — test-engineer: DRAFT temperature tests on the rebuilt F-T (G6.1, G6.2 no-land run) + one check — no freeze

Read orchestra/briefs/_phase6.md first. EVERY Python command through orchestra/bin/run; never plain python3, never `sed -i`
(edit with Write / Edit).

## Goal
F-T is rebuilt and all 8 self-checks pass (~/data/staging/p6/temperature_r2/; orchestra/reports/P6-O3-oracle-keeper.md,
both parts; PROVENANCE.md there describes the arrays). The approved contract is committed (main, MERGE_SPEC v1.96 + D-275:
TS1-TS6, KD1-KD5, VG1, VG1a, the test map rows G6.1 / G6.2; tolerances.yaml P6 temperature_rule (parts (i) / (ii)),
temperature_time, temperature_land, temperature_no_land_value, no_land_value_run). Write DRAFT tests in tests/contract/bio/:
- test_g61_temperature.py: TS2-TS6 on the CPU twin `sample_temperature` against F-T: part (i) bitwise == KELP where KELP
  reads a water cell; part (ii) bitwise == the contract value (t_contract) at KD1-KD5 / O, the NaN constant by bits; the
  time blend (TS3) on synthetic records; TS4 land / failure count; counts per class reported.
- test_g61_no_land_value.py::test_no_land_value_coast_bottom: the human's test (D-273 M4) on group coastal_bottom with the
  poisoned records VG1a / tolerances describe (land cells set to NaN, +inf, _FillValue, 999.0: the result never changes
  and never equals a land value).
- test_g62_no_land_value_run.py::test_no_land_value_run_coast_bottom: the run-level test on the CPU run path with the
  release table coastal_bottom_release.npz (as the test map row says).
Use _biolib.py's P6_FIXTURE_ROOT (point the F-T path at `temperature_r2`; one constant) and tolerance(name); extend
_biolib.py additively.
ALSO: test_g66_wc.py::test_wb2_wd7_scan_extended_to_the_phase_6_suites_finds_no_residual_user fails on the stubs with an
AssertionError although no residual user should exist yet. Find out why; if it is a test defect (e.g. the scan matches
test text), fix it; if it is a real finding, report it without changing the test's intent.
Then `orchestra/bin/run python tests/check.py stub-failures bio`: no "other" class, no test passing on the stubs; report the
class counts and explain every non-stub failure of the new files.

## Files to read
The contract rows above (MERGE_SPEC by offset / grep); tolerances.yaml P6 (Read / grep / sed -n); orchestra/reports/
P6-O3-oracle-keeper.md, P6-T2a-test-engineer.md, P6-T2b-test-engineer.md; ~/data/staging/p6/temperature_r2/PROVENANCE.md;
src/parcels/gpu/bio/interfaces.py; tests/contract/bio/_biolib.py, test_g66_wc.py.

## Files you may write
tests/contract/bio/ (the three new files, _biolib.py additively, the test_wb2 fix). Not tests/contract/biogpu/ (another task).

## Tests / budget / dependencies / out of scope
As above · 5 stub-failure runs · main ca4f50b6 · out of scope: biogpu (G6.5 temperature comes after P6-T2c), contract
edits (report gaps), freezing, golden.

## Report path
Final message; conductor saves orchestra/reports/P6-T2d-test-engineer.md.
