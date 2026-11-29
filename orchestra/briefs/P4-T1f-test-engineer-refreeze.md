# P4-T1f — test-engineer — re-freeze tests/MANIFEST.sha256 after P4-T1e (D-110)

**Goal.** MERGE_SPEC.md changed in P4-T1e (D-110 shim note, OPEN-67 text, D-106 (4), D-107 (5), D-109). Re-freeze the
tests manifest so `verify_manifests.py check` passes. Nothing else.

**Files to read.** /home/danliba/parcels-gpu/orchestra/DECISIONS.md D-110; orchestra/reports/P4-T1e-architect.md.

**Files you may write.** /home/danliba/parcels-gpu/tests/MANIFEST.sha256 only (via the freeze command).

**Steps** (single commands, literal absolute paths, from /home/danliba/parcels-gpu):
1. `python3 -I /home/danliba/parcels-gpu/orchestra/bin/verify_manifests.py check`: expect exactly 2 mismatches
   (orchestra/contracts/MERGE_SPEC.md and orchestra/contracts/gates.yaml, the latter from P4-T1e2, D-111). Anything
   else: stop and report.
2. Freeze the tests scope with the same freeze command as P4-T1d.
3. Re-run the check: "manifests OK" expected. Report the file count.

**Contract sections.** None to interpret. **Tests that must pass.** verify_manifests check. **Attempt budget.** 2.
**Dependencies.** P4-T1e. **Out of scope.** Any test or check.py edit (the shim test is P4-T4's).

**Report.** Final message (section 8 template); conductor saves orchestra/reports/P4-T1f-test-engineer.md.
