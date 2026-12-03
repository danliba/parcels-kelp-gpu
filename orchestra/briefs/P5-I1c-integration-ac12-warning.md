# P5-I1c — integration-engineer (sonnet, high) — AC12 write-time WARNING; finish P5-I1 for merge

**Continuation of P5-I1b** (report orchestra/reports/P5-I1b-integration-engineer.md). All rules of
orchestra/briefs/P5-I1-integration-backend-stream-bench.md and D-180 A hold.

**Where.** Your OWN worktree. First `git merge worktree-agent-aebafe16d5c6b792f` (P5-I1b, head 91a7bf29), then
`git merge main` (main carries P5-T1m's AC12 wording and P5-T4f's test change; the spawn prompt gives the commit).

**Goal.**
1. AC12 as P5-T1m words it (MERGE_SPEC v1.77 AC12, read it first): the path source is each field's
   encoding["source"]; the write-time WARNING naming a forcing field without a source file (D-183), in
   kelp.io._io write_checkpoint (or where AC12 says). Adjust P5-I1b's forcing_paths if the wording differs from it.
2. Task suites (task id P5-I1; each check.py run its own plain command, nothing chained, no pipes):
   runloop (full; G3.3b), kelpstep (full), output (full), stream `--gpu -k "g53 or gb8 or g42b"`, and
   `orchestra/bin/run python -m pytest -q -p no:cacheprovider bench/test_release_case2.py`.
3. Commit as soon as runloop passes; then the other suites.

**Attempt budget.** 5 failing runs per signature (P5-I1b used 2 on c25100290f80).
**Report.** Final message = section 8 report: branch, commit, results file per suite. Saved as
orchestra/reports/P5-I1c-integration-engineer.md.
