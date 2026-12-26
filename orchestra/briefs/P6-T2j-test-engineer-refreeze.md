# P6-T2j — test-engineer — refreeze the tests manifest after P6-T2i (D-293)

## Goal
P6-T2i's test changes (aa694e50) are merged into main. In the MAIN checkout /home/danli/parcels-gpu:
1. `python3 -I orchestra/bin/verify_manifests.py check`: expect exactly two mismatches, "tests: changed" for
   tests/contract/gpu/test_g43_ptx_scan.py and tests/contract/biogpu/test_g65_kernel.py. Anything else: stop, do not
   freeze, report.
2. `python3 -I orchestra/bin/verify_manifests.py freeze tests`
3. `python3 -I orchestra/bin/verify_manifests.py check`: must print "manifests OK".
Do not commit; the conductor commits.

## Files to read / write
- Read: this brief, orchestra/briefs/_phase6.md.
- Write: tests/MANIFEST.sha256 only, through the freeze command.

## Contract / tests / budget / dependencies / out of scope
- Contract: ORCHESTRA.md section 9 (manifests). Tests: the check in step 3. Budget: 1 attempt. Dependency: aa694e50.
- Out of scope: any test edit, freeze-ids, freeze golden, freeze infra, src/, contracts.
- A guard refusal means stop and report it. One command per Bash call.

## Report path
Final message; the conductor saves it with the P6-T2i report. Give the output of all three commands.
