# P6-B6g perf-runner: first GPU run of the Exp B scripts, with DUMMY values
Read orchestra/briefs/_phase6.md first.

**Goal.** bench/expb/run_expb.py has run on the CPU only (reports/P6-B6p). Find out whether `--device cuda` works from start to end,
before the human gives the real settings. This is a smoke test: NO number from it is an Exp B result.

**Read.** reports/P6-B6p; bench/expb/run_expb.py, report_expb.py, test_expb.py (header and DUMMY), expb.example.toml.
**Write.** Only the new folder /home/danli/bench-runs/p6-expb-smoke/ (settings, prepared set, runs) and your scratchpad.
Nothing in the repo.

**Steps**, from the main checkout /home/danli/parcels-gpu (record its commit; do not change it):
1. `orchestra/bin/run python bench/expb/test_expb.py write-dummy <folder>/dummy.toml 40000`
2. `orchestra/bin/run python bench/expb/run_expb.py check <folder>/dummy.toml`
3. `orchestra/bin/run python bench/expb/run_expb.py prepare <folder>/dummy.toml <folder>/set --days 1`
4. `orchestra/bin/run python bench/expb/run_expb.py run <folder>/set --device cuda --days 1`
5. The same with `--device cpu`, after step 4 has ended, never at the same time.
6. The report script on the GPU run (usage in its header).
The run script takes the locks itself: do not wrap it in lock.py. If a lock is held, wait; never stop a process.

**Record.** For both runs from run.json: wall times, particle-steps/s, deaths by cause, host memory peak; for the GPU also plan and
ledger bytes, and whether the ledger's current bytes equal the plan's total. WARNING lines in parcels.log. Any other heavy process
seen (`ps`): the human may run an analysis here. As an observation, not a gate: are the two traj.parquet files equal per particle
and time (z, lon, lat, cause; exact, else the largest difference)?

**If something fails.** Save the full error and stop that step. Do not change a script, a setting or a limit to get past it.
**Budget.** 2 attempts per step, the second only for a mistake in your own command. **Dependencies.** main with 705b75eb.
**Out of scope.** Real Exp B values, astronomical mode (task 3), mixing (task 4), longer runs, speed claims.

**Working rules.** One command per Bash call; long runs in the background, wait for the notification, no polling. No heredocs, no
`sed -i`. After a guard refusal, do not retry with another command; log it.

**Report** (final message; the conductor saves it as reports/P6-B6g-perf-runner.md): commands, results, failures, guard refusals.
