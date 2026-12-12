# P5-T4t — test-engineer — G4.2d: add BL-C and BL-F to the GPU identity test (D-224 (2), P5-AUD1 A6)

**Goal.** MERGE_SPEC BL10 lists scenarios BL-A..BL-F "(CPU and GPU)", but tests/contract/stream/test_g42d_builtin_lifetime_gpu.py
ID_SCENARIOS = ["A", "B", "D", "E"] (l. 40). Add BL-C (T = 600 s, retired in its release step) and BL-F (all released at
t = 0, T = 1 day, run 2 days: the set empties; clocks after the call equal; BL5's GPU loop stop on an emptied set) to the
GPU identity test, exactly as the CPU G3.1b cpu_identity runs them (tests/contract/runloop/test_g31b_builtin_lifetime.py and
the shared tests/contract/runloop/_bl.py scenario(), which already defines C, F1, F2). Same compared values (every value
of P5b.G3.1b cpu_identity), abs 0 / rel 0. No other test changes; nothing loosened.
**Time box.** About 2 h tonight in total including the run (D-224 (2)). If it cannot be done in that time, stop and report
what is missing: the gate then goes PASS-WITH-ISSUES with this as the first Phase 5b item.
**Files to read.** MERGE_SPEC row BL10 and BL5 (grep "^| BL10", "^| BL5"); tolerances.yaml P5b G3.1b cpu_identity and
G4.2d gpu_identity; the two test files above, _bl.py, tests/contract/stream/scripts/g42d_child.py and g42e/other
scripts it uses; orchestra/reports/P5-T4l-test-engineer.md and P5-T4s for the freeze procedure.
**Files you may write.** tests/contract/stream/test_g42d_builtin_lifetime_gpu.py, tests/contract/stream/scripts/g42d_child.py
(only if the child needs the scenario), tests/contract/expected_ids/* for the new ids, tests/MANIFEST.sha256 (freeze),
your report.
**Contract sections.** BL5, BL10, P5b G4.2d gpu_identity. The architect (P5-T1z) is adding "BL-C, BL-F" to the G4.2d
gpu_identity quantity text in tolerances.yaml at the same time: before you freeze, check `git status --short
orchestra/contracts` in the main checkout is empty (the conductor commits the architect's edit); if it is not, wait
for it (ask nothing; re-check after your run) and freeze once it is committed.
**Tests that must pass.** In the main checkout (src = eebdf70c):
`ORCHESTRA_LOCK_TIMEOUT=43200 orchestra/bin/run python tests/check.py suite stream --gpu -k g42d` — all G4.2d tests
including the new ones (expect 10 + the new ids). Then `python3 -I orchestra/bin/verify_manifests.py freeze tests` and
`python3 -I orchestra/bin/verify_manifests.py check` -> OK. Heavy runs only through check.py (it takes the locks); no
plain pytest; one suite at a time; host memory under 10 GB.
**If a new test fails on eebdf70c:** do not change the code or loosen the test. Report the failure (message, which value
differs, at which step) — that is a finding for the human (the built-in lifetime is then not used for production).
Still freeze the tests as written (they are what the contract requires) and say so.
**Attempt budget.** 2 runs of the -k g42d subset. **Dependencies.** eebdf70c; d298e052 (T4s).
**Out of scope.** Any src/ change; other suites; CPU tests.
**Rules.** One command per Bash call; never kill processes; do not commit (the conductor commits). 
**Report.** Final message = section 8 report (diff summary, run ids, freeze output); saved by the conductor as
orchestra/reports/P5-T4t-test-engineer.md.
