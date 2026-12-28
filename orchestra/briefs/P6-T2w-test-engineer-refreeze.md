# P6-T2w — test-engineer — refreeze the tests manifest (contract v2.02 + P6-T2t, T2u, T2v; D-308 to D-313)

## Goal
The merge of p6-b8-merge into main brings contract v2.02 and the tests of P6-T2t, P6-T2u and P6-T2v (Part A).
In the MAIN checkout /home/danli/parcels-gpu:
1. `python3 -I orchestra/bin/verify_manifests.py check`: expect exactly 21 mismatches, all in the tests manifest:
   - changed, contracts (3): orchestra/contracts/MERGE_SPEC.md, gates.yaml, tolerances.yaml
   - changed, tests/contract/bio (13): _biolib.py, test_g61_no_land_value.py, test_g61_temperature.py, test_g62_death.py,
     test_g62_growth.py, test_g62_lethal.py, test_g62_no_land_value_run.py, test_g63_migration.py, test_g64_kz_file.py,
     test_g64_random_walk.py, test_g64_well_mixed.py, test_g66_config.py, test_g66_output.py
   - changed, tests/contract/biogpu (4): _bglib.py, test_g65_growth_lethal_bitwise.py, test_g65_kernel.py,
     test_g65_temperature_bitwise.py
   - new (1): tests/contract/bio/test_g62_egg_development.py
   Anything else, or anything missing: stop, do not freeze, report.
2. `python3 -I orchestra/bin/verify_manifests.py freeze tests`
3. `python3 -I orchestra/bin/verify_manifests.py check`: must print "manifests OK".
Do not commit; the conductor commits.

## Files to read / write
- Read: this brief, orchestra/briefs/_phase6.md. Write: tests/MANIFEST.sha256 only, through the freeze command.

## Contract / tests / budget / dependencies / out of scope
- Contract: ORCHESTRA.md section 9 (manifests). Tests: the check in step 3. Budget: 1 attempt. Dependency: the merge of
  p6-b8-merge into main.
- Out of scope: any test edit, freeze-ids (bio and biogpu have no frozen id file yet), freeze golden, freeze infra, src/,
  contracts, commits.
- A guard refusal means stop and report it; never retry it with another command. One command per Bash call.

## Report path
Final message; the conductor saves it as orchestra/reports/P6-T2w-test-engineer.md. Give the output of all three commands.
