# P5-O1b3 — oracle-keeper (sonnet, medium) — F-B PROVENANCE.md: approval and scope (D-204)

**Status.** Spawn only after the gates-P5 run at 14635059 has ended (no golden file changes under a running suite).
~/data/golden/p5 is still writable (re-lock by the human later); this is the ONLY sanctioned write there (D-204).
**Goal.** Edit ~/data/golden/p5/cpu_boundary/PROVENANCE.md only (rewrite it with Write, all other content unchanged):
1. Replace the sentence "The fixture is UNLOCKED and UNAPPROVED." with: "Approved by the human 2026-12-11 (D-204) as a
   fork-built parity reference: status codes, start band and boundary counts are independently checked (P5-O1c band
   mask; P5-O1d stock KELP codes and BC9-style counts); traj.parquet is a regression reference only (fork-built,
   common-mode with the GPU build; not independently checked). Immutable flag to be re-applied by the human."
2. Add a section "## Approval and scope (D-204)" at the end, repeating that statement and naming what each check covers
   and that traj.parquet / positions are regression-only.
3. Do not touch PROVENANCE.json or any data file, cpu_wrap/, gpu_ref/.
4. `python3 -I orchestra/bin/verify_manifests.py freeze golden`, then `... check` (expect manifests OK; if the check lists
   tests-manifest contract files from the architect's P5-T1v, report them verbatim and do not act).
No chattr, no tests, no commit. One plain command per Bash call; Write only. A refused command: stop and report.
**Files to read.** this brief; ~/data/golden/p5/cpu_boundary/PROVENANCE.md; orchestra/DECISIONS.md D-204.
**Files you may write.** ~/data/golden/p5/cpu_boundary/PROVENANCE.md; tests/golden/MANIFEST.sha256 via freeze only.
**Tests that must pass.** verify_manifests check: no golden mismatch. **Attempt budget.** 1.
**Dependencies.** P5-O1b2 (14635059), D-204, gates-P5 run at 14635059 ended. **Out of scope.** any other file.
**Report.** Final message = section 8 report (diff of PROVENANCE.md, new sha256, freeze / check output). Appended by
the conductor to orchestra/reports/P5-O1b-oracle-keeper.md.
