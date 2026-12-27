# P6-T2n — test-engineer — refreeze the tests manifest after P6-T2m (D-303)

## Goal
P6-T2m's test commit (0505842b) is merged into main. In the MAIN checkout /home/danli/parcels-gpu:
1. `python3 -I orchestra/bin/verify_manifests.py check`: expect exactly two mismatches, "tests: changed" for
   tests/contract/bio/test_g63_migration.py and tests/contract/bio/test_g66_config.py. Anything else: stop, do not freeze,
   report.
2. `python3 -I orchestra/bin/verify_manifests.py freeze tests`
3. `python3 -I orchestra/bin/verify_manifests.py check`: must print "manifests OK".
Do not commit; the conductor commits.

## Files to read / write
- Read: this brief, orchestra/briefs/_phase6.md.
- Write: tests/MANIFEST.sha256 only, through the freeze command.

## Contract / tests / budget / dependencies / out of scope
- Contract: ORCHESTRA.md section 9 (manifests). Tests: the check in step 3. Budget: 1 attempt. Dependency: 0505842b.
- Out of scope: any test edit, freeze-ids, freeze golden, freeze infra, src/, contracts, commits.
- A guard refusal means stop and report it; never retry it with another command. One command per Bash call.

## Report path
Final message; the conductor saves it with the P6-T2m report. Give the output of all three commands.
