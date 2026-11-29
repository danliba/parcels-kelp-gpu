# P4-T1d — test-engineer — re-freeze tests/MANIFEST.sha256 after the Phase 4 contract approval (D-104)

**Goal.** The Phase 4 contract (MERGE_SPEC.md, gates.yaml, tolerances.yaml) is approved (D-104) and the architect's
approval pass (P4-T1c) is done. Re-freeze the tests manifest so `verify_manifests.py check` passes. Nothing else.

**Files to read.** /home/danliba/parcels-gpu/orchestra/DECISIONS.md D-104; orchestra/reports/P4-T1c-architect.md.

**Files you may write.** /home/danliba/parcels-gpu/tests/MANIFEST.sha256 only (via the freeze command).

**Steps** (single commands, no chaining with inline Python; literal absolute paths):
1. `python3 -I /home/danliba/parcels-gpu/orchestra/bin/verify_manifests.py check` from /home/danliba/parcels-gpu:
   expect exactly 3 mismatches (MERGE_SPEC.md, gates.yaml, tolerances.yaml). Anything else: stop and report.
2. Freeze the tests manifest with the same freeze command used at P4-T0b (verify_manifests.py freeze for the tests
   scope; read its --help).
3. Re-run the check: "manifests OK" expected. Report the file count of the frozen manifest.

**Contract sections.** None to interpret. **Tests that must pass.** verify_manifests check. No suite run needed
(tests/ unchanged). **Attempt budget.** 2. **Dependencies.** P4-T1c. **Out of scope.** Any test or check.py edit.

**Report.** Final message (section 8 template); conductor saves orchestra/reports/P4-T1d-test-engineer.md.
