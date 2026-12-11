# P5-T4j — test-engineer (sonnet, medium) — re-freeze tests after P5-T1u (contract text only)

**Why.** P5-T1u (architect, 44bfa5fe, approved by the human in D-202) changed orchestra/contracts/MERGE_SPEC.md,
gates.yaml and tolerances.yaml after the last freeze (92bdb157, P5-T4i). `python3 -I orchestra/bin/verify_manifests.py
check` reports exactly three "MANIFEST MISMATCH: tests: changed" lines for those three files. No test file changed.
**Goal.** In the MAIN checkout (/home/danliba/parcels-gpu, no worktree):
1. `git diff --stat 92bdb157 HEAD -- orchestra/contracts tests` must list only the three contract files (no tests/ file).
   If anything else appears: stop and report.
2. `python3 -I orchestra/bin/verify_manifests.py freeze tests`, then `python3 -I orchestra/bin/verify_manifests.py check`.
   The check may still report golden-manifest lines only if the oracle-keeper (P5-O1b, running in parallel) is mid
   freeze; report them verbatim, do not act on them. A tests or infra mismatch after the freeze = stop and report.
3. Do not commit: the conductor commits tests/MANIFEST.sha256.
No test edits; no suite runs (no test file changed). Commands plain, one per Bash call.
**Files to read.** this brief; orchestra/reports/P5-T1u-architect.md (what changed).
**Files you may write.** tests/MANIFEST.sha256 via the freeze only.
**Contract sections.** none changed by you. **Tests that must pass.** `verify_manifests.py check`: no tests mismatch.
**Attempt budget.** 1. **Dependencies.** 44bfa5fe (P5-T1u), D-202. **Out of scope.** any test or contract edit.
**Report.** Final message = section 8 report (diff summary, freeze output, check output). Saved by the conductor as
orchestra/reports/P5-T4j-test-engineer.md.
