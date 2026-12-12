# P5-T4r — test-engineer — freeze the P5-T4m3 G4.2d test edits in main
**Goal.** The conductor has merged branch p5-t4m3 (48e8a5f1, P5-T4m2 attempt-2 edits, D-210, D-211) into the main
checkout without committing: tests/contract/stream/_bllib.py and test_g42d_builtin_lifetime_gpu.py. Check the diff is
exactly the D-211 edits (orchestra/archive attempt-2 diff), then `check.py freeze-ids stream` if ids changed,
`verify_manifests.py freeze tests`, `verify_manifests.py check`. A collect-only of the stream suite is fine; do not run
heavy suites (the G4.2d tests passed 10/10 on bl-proof, 0000000280).
**Files you may write.** tests/MANIFEST.sha256, tests/contract/expected_ids/stream.json; report. Nothing else.
**Out of scope.** Any test edit. Main checkout; do not commit. One plain command per Bash call. No reset / stash.
Another test-engineer (P5-T4q) is reading in the main checkout; do not touch its files.
**Report.** orchestra/reports/P5-T4r-test-engineer.md.
