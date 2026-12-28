# P6-T2z — test-engineer — expected ids of bio and biogpu, refreeze of the tests manifest (P6-T2x merged; D-316)

## Goal
In the MAIN checkout /home/danli/parcels-gpu (cd there), one command per Bash call:
1. `python3 -I orchestra/bin/verify_manifests.py check`: expect exactly 7 lines: 4 changed files in the tests manifest (tests/contract/biogpu/_bglib.py,
   scripts/run_child.py, test_g67_prototype_replay.py, test_g67_restart.py) and 3 new golden files (p6/prototype/release.npz, scenario.json, PROVENANCE.json; the
   golden freeze is the human's). Anything else: stop, freeze nothing, report.
2. `ORCHESTRA_LOCK_TIMEOUT=21600 orchestra/bin/run python tests/check.py freeze-ids bio biogpu`: the first id files of these suites; expected 232 and 68 ids. Another count:
   stop and report.
3. `python3 -I orchestra/bin/verify_manifests.py freeze tests`
4. The check of step 1 again: only the 3 golden lines may remain.
Do not commit; the conductor commits.

## Files to read / write
Read: this brief, orchestra/briefs/_phase6.md. Write, only through the two commands: tests/contract/expected_ids/{bio,biogpu}.json, tests/MANIFEST.sha256.

## Contract / tests / budget / dependencies / out of scope
ORCHESTRA.md section 9; tests/check.py's header. Budget: 1 attempt. Dependency: P6-T2x merged. Out of scope: any test edit, freeze golden, src/, contracts, commits. Other
jobs may hold the locks: wait, do not stop them. A guard refusal means stop and report; never retry it another way.

## Report path
Final message; saved by the conductor as orchestra/reports/P6-T2z-test-engineer.md. Give the output of all four commands.
