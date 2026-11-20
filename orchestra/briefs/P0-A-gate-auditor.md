# P0-A Phase 0 audit — gate-auditor (opus, high)
Goal: independent review of Phase 0 before the gate. Write orchestra/reports/P0-AUDIT.md with the ORCHESTRA.md section 8
audit checklist, evidence per item (file:line, commit, results-JSON path), and a verdict PASS / PASS-WITH-ISSUES (each
issue with severity: blocker / major / minor) / FAIL.
Scope: the Phase 0 diff `git diff 4aa36e2e..HEAD` (no earlier gate tag exists; 4aa36e2e is the last commit before Phase 0;
8b6f3998 is the human's guard fix, infra). Gates of phase P0 in orchestra/contracts/gates.yaml (G0.1, G0.2, G0.4
automated part, G0.5, G0.5b, G0.6, G0.7); G0.3 and G0.4p are deferred to P2b (D-012) and are not judged now.
Inputs (read only these; no conversation history exists for you):
- Contract: orchestra/contracts/{MERGE_SPEC.md, tolerances.yaml, gates.yaml}; orchestra/DECISIONS.md (D-001..D-022);
  orchestra/RISKS.md; orchestra/STATUS.md (for v0.4 list and logs).
- Task reports: orchestra/reports/P0-*.md (architect r1..r5, T1, T1b, T1c, T2, T3, T5, T6, V).
- Results: ~/.orchestra-results/{harness,data,mesh}/*7699c04c87-main.json (VERIFY) and attempts.jsonl.
- Manifests: `python3 -I orchestra/bin/verify_manifests.py check`; tests/MANIFEST.sha256, tests/golden/MANIFEST.sha256,
  orchestra/bin/INFRA.sha256.
- Code: tests/check.py, tests/contract/**, tools/**, oracle/**; data under ~/data/derived/p0 and ~/data/golden/p0 (read only).
Checklist to cover, at minimum:
1. Contract compliance per MERGE_SPEC section (crop rule incl. rule 4 / R, schema, D-016 deepest level, layout, windows,
   piece, subsets) — spot-check the derived files, not only the tests.
2. Each P0 test can fail and actually exercises its claim: Phase 0 has no stubs (ORCHESTRA.md section 7: the stub-failure
   rule starts in Phase 1); judge from the skip-on-absent-data runs and the tests' own assertions; look for tests that
   pass vacuously (empty samples, skipped branches, prefixes in gates.yaml that match nothing).
3. Manifests unchanged since freeze; every re-freeze explained by an approved decision (D-016, D-018); no tolerance or gate
   edit outside approved decisions (compare tolerances.yaml/gates.yaml history in git log -p).
4. check.py evidence hygiene (kexpr/dataset filtering) and whether `check.py gates P0` would accept stale or partial evidence.
5. Independence: R-001 common mode (adapter shared by oracle and fork) — is oracle/fixw_mesh.py really independent of
   tools/ and of the tests' author; do the G0.5 tests compare against KELP's own reader and the raw files.
6. Golden: provenance (dt 1200 s, 4 h output, release set D-020/D-021, W convention D-019, deletions D-022), sanity, and
   whether anything from superseded runs (dt 300 s, old release set) could survive in ~/data/golden/p0.
7. Behaviour that would only fail on real data, on the GPU or over long horizons (note for later phases).
8. Process deviations to judge, not fix: D-001 (contract step in Phase 0), D-012 deferrals, D-014 (no chattr; delegated
   golden approval), D-015, test-engineer maxTurns hit, worktree base 6befcc70 instead of main, guard heuristics findings,
   P0-V spawned before its brief was committed.
Rules: you may write only orchestra/reports/P0-AUDIT.md. Use Bash for read-only commands and for running
`orchestra/bin/run python tests/check.py ...` if you need fresh evidence (allowed; it writes results JSON only). Do not edit
any other file, do not commit. Literal absolute paths if a Bash command writes anything.
Report: orchestra/reports/P0-AUDIT.md; return its verdict and issue list as your final message.
