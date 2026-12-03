# P5-I1c — integration-engineer (sonnet, high) — AC12 write-time WARNING; finish P5-I1 for merge

**Continuation of P5-I1b** (report orchestra/reports/P5-I1b-integration-engineer.md). All rules of
orchestra/briefs/P5-I1-integration-backend-stream-bench.md and D-180 A hold.

**Where.** Your OWN worktree. First `git merge worktree-agent-aebafe16d5c6b792f` (P5-I1b, head 91a7bf29), then
`git merge main` (main carries P5-T1m's AC12 wording at 01430b7f; P5-T4f's test change comes later, see 1c).

**Goal.**
1. AC12 as P5-T1m words it (MERGE_SPEC v1.77 AC12, read it first): the path source is each field's
   encoding["source"]; the write-time WARNING naming a forcing field without a source file (D-183), in
   kelp.io._io write_checkpoint (or where AC12 says). Adjust P5-I1b's forcing_paths if the wording differs from it.
1b. parcels.FieldSet.from_sgrid_conventions drops encoding["source"] (conductor check: it survives
   parcels.convert.nemo_to_sgrid, but fs.U.grid._ds[U/V/W].encoding and fs.U.data.encoding are empty afterwards).
   Carry each variable's encoding["source"] through it (metadata only; no effect on results; D-185). You may write the
   file that holds from_sgrid_conventions under src/parcels/ (name it in your report). Commit, then run kelpstep and
   output in full first (no test change affects them).
1c. Main gets P5-T4f's g33b change (fixture on F.fieldset_from_files) a little later. Before runloop: `git log main
   --oneline -5`; if a commit naming P5-T4f is there, `git merge main` and run runloop; if not, report with everything
   else done and say so (the conductor runs a short follow-up).
2. Task suites (task id P5-I1; each check.py run its own plain command, nothing chained, no pipes):
   runloop (full; G3.3b), kelpstep (full), output (full), stream `--gpu -k "g53 or gb8 or g42b"`, and
   `orchestra/bin/run python -m pytest -q -p no:cacheprovider bench/test_release_case2.py`.
3. Commit as soon as runloop passes; then the other suites.

**Attempt budget.** 5 failing runs per signature (P5-I1b used 2 on c25100290f80).
**Report.** Final message = section 8 report: branch, commit, results file per suite. Saved as
orchestra/reports/P5-I1c-integration-engineer.md.
