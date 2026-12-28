# P6-B8r perf-runner: the 30-day runs G1 and G2, the hatch run, and the PROVISIONAL report
Read orchestra/briefs/_phase6.md, D-308, D-309, D-310, and orchestra/reports/P6-B8i-integration-engineer.md first.

**Goal.** Three GPU runs of 40,000 passive larvae (release 2013-10-01 12:00 UTC) and the report made from them. Record numbers, no judgement.
**Checkout.** Run everything from the trial checkout /tmp/claude-1000/s/920900419791/scratchpad/wt-b8-trial (branch p6-b8-trial). It is not your
worktree: use it read-only, change and commit nothing in it. Record its commit; it must be clean.
**Write.** Only /home/danli/bench-runs/p6-expb/ (new folders g1, g2, hatch, report_g1g2; stop if one exists already) and your scratch folder.

**Steps** (each run in the background with run_in_background, no polling; the run command takes the machine lock itself, do not wrap it)
1. For g1 and g2 with --days 30, then hatch with --days 4, one after the other:
   - orchestra/bin/run python bench/expb/run_expb.py prepare bench/expb/run_X.toml /home/danli/bench-runs/p6-expb/X --days N
   - orchestra/bin/run python bench/expb/run_expb.py run /home/danli/bench-runs/p6-expb/X --device cuda --days N
2. orchestra/bin/run python bench/expb/report_g1g2.py --g1 .../g1/run_cuda --g2 .../g2/run_cuda --hatch .../hatch/run_cuda
   --out /home/danli/bench-runs/p6-expb/report_g1g2 ; record its peak memory (/usr/bin/time -v if present).
**Record per run.** wall time (total and execute), steps, peak GPU memory and the ledger, bio_nan_t_steps, output rows and file size, exit code.
**Stop.** If a run fails or refuses: keep its folder, report the full message, go on with the next run only if the cause cannot affect it.
Never change a setting, a script or a limit. After a guard refusal: log it, do not retry.
**Report** (final message): the numbers per run, the full text of report.md, the paths of the figures, slips and refusals. Budget: 2 attempts per
run for causes outside the code (lock timeout), 1 otherwise. Keep turns for the report.
