# P6-T2y — test-engineer — refreeze the tests manifest (tasks 3 and 4, contract v2.03; D-315)

## Goal
In the MAIN checkout /home/danli/parcels-gpu, on main 80d937b2 or a later docs-only commit. Use the absolute script path, one command per Bash call:
1. `python3 -I /home/danli/parcels-gpu/orchestra/bin/verify_manifests.py check`: expect exactly 10 mismatches, all in the tests manifest:
   - changed: orchestra/contracts/MERGE_SPEC.md, gates.yaml, tolerances.yaml; tests/contract/bio/_biolib.py, scripts/g64b_sweep.py,
     test_g64_random_walk.py; tests/contract/biogpu/_bglib.py, test_g65_random_walk_bitwise.py
   - new: tests/contract/biogpu/test_g65_run_path_kz.py, test_g65_run_path_sun.py
   Anything else, or anything missing: stop, do not freeze, report.
2. `python3 -I /home/danli/parcels-gpu/orchestra/bin/verify_manifests.py freeze tests`: must name /home/danli/parcels-gpu/tests/MANIFEST.sha256.
3. The check of step 1 again: must print "manifests OK".
Do not commit; the conductor commits.

## Files to read / write
Read: this brief, orchestra/briefs/_phase6.md. Write: tests/MANIFEST.sha256 only, through the freeze command.

## Contract / tests / budget / dependencies / out of scope
ORCHESTRA.md section 9. Budget: 1 attempt. Dependency: 80d937b2. Out of scope: any test edit, freeze-ids, golden, infra, src/, contracts, commits.
A guard refusal means stop and report; never retry it another way.

## Report path
Final message; saved by the conductor as orchestra/reports/P6-T2y-test-engineer.md. Give the output of all three commands.
