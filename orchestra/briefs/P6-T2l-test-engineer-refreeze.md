# P6-T2l — test-engineer — refreeze the tests manifest (contract v2.00 + P6-T2k; D-296)

## Goal
Contract v2.00 (a84c6edd) and P6-T2k's test commit (93bd68b4, merge a8d3b47a) are on main. In the MAIN checkout
/home/danli/parcels-gpu:
1. `python3 -I orchestra/bin/verify_manifests.py check`: expect exactly eight mismatches, all "tests: changed":
   - tests/contract/bio/: test_g61_temperature.py, test_g61_temperature_config.py, test_g66_output.py
   - tests/contract/biogpu/: test_g65_growth_lethal_bitwise.py, test_g65_kernel.py
   - orchestra/contracts/: MERGE_SPEC.md, gates.yaml, tolerances.yaml
   Anything else: stop, do not freeze, report.
2. `python3 -I orchestra/bin/verify_manifests.py freeze tests`
3. `python3 -I orchestra/bin/verify_manifests.py check`: must print "manifests OK".
Do not commit; the conductor commits.

## Files to read / write
- Read: this brief, orchestra/briefs/_phase6.md.
- Write: tests/MANIFEST.sha256 only, through the freeze command.

## Contract / tests / budget / dependencies / out of scope
- Contract: ORCHESTRA.md section 9 (manifests). Tests: the check in step 3. Budget: 1 attempt. Dependency: a8d3b47a.
- Out of scope: any test edit, freeze-ids (before gate P6), freeze golden, freeze infra, src/, contracts, commits.
- A guard refusal means stop and report it; never retry it with another command. One command per Bash call.

## Report path
Final message; the conductor saves it with the P6-T2k report. Give the output of all three commands.
