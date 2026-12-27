# P6-T2p — test-engineer — refreeze the tests manifest (contract v2.01 + P6-T2o; D-304)

## Goal
Contract v2.01 (c6cbb1da) and P6-T2o's test commit (1708a306) are on main. In the MAIN checkout /home/danli/parcels-gpu:
1. `python3 -I orchestra/bin/verify_manifests.py check`: expect exactly four mismatches, all "tests: changed":
   tests/contract/bio/test_g64_kz_file.py; orchestra/contracts/MERGE_SPEC.md, gates.yaml, tolerances.yaml.
   Anything else: stop, do not freeze, report.
2. `python3 -I orchestra/bin/verify_manifests.py freeze tests`
3. `python3 -I orchestra/bin/verify_manifests.py check`: must print "manifests OK".
Do not commit; the conductor commits.

## Files to read / write
- Read: this brief, orchestra/briefs/_phase6.md. Write: tests/MANIFEST.sha256 only, through the freeze command.

## Contract / tests / budget / dependencies / out of scope
- Contract: ORCHESTRA.md section 9 (manifests). Tests: the check in step 3. Budget: 1 attempt. Dependency: bcfb5c94.
- Out of scope: any test edit, freeze-ids, freeze golden, freeze infra, src/, contracts, commits.
- A guard refusal means stop and report it; never retry it with another command. One command per Bash call.

## Report path
Final message; the conductor saves it with the P6-T2o report. Give the output of all three commands.
