# P5-P1s — perf-runner — GPU smokes of the soak driver (P5-I3s), before the G5.8 soak

**What.** Two scaled runs of bench/soak.py from the P5-I3s worktree
/home/danliba/parcels-gpu/.claude/worktrees/agent-ae8b5a7be2a025338 (branch @ 9046825d; src/tests = 4e8eb57e). Read
its bench/README.md "soak.py" section and orchestra/reports/P5-I3-soak-integration-engineer.md (Read tool). Do not
write in that worktree; no git there.
1. Short: `<wt>/orchestra/bin/run python <wt>/bench/soak.py run --out-dir /home/danliba/bench-runs/soak_smoke3
   --json-dir /home/danliba/bench-runs/soak_json --days 3 --r 2000 --lifetime-s 172800 --tag smoke3`
2. Only if 1 is status ok: 34-day scaled (wrap at day 30, SK6 pair 1): same with `--out-dir
   /home/danliba/bench-runs/soak_smoke34 --days 34 --r 2000 --tag smoke34` (no --lifetime-s).
(<wt> = the worktree path above.) Do NOT wrap them in orchestra/bin/lock.py: the driver takes the machine and gpu
locks itself; an outer lock deadlocks it (overrides .claude/agents/perf-runner.md line 16 for this driver). Run in the
background, wait for the completion notice (no sleep, no polling); if no progress for 2× the SK9 estimate it prints,
report it; never kill anything; after a timeout, list any orphan soak.py processes (do not kill them).
**Report** (no files written by you except none; the conductor files it): per run status, exit code, SK9 precheck
lines, per-day fields present / missing (SK8 list), SK3 ledger drift, SK5 slot facts, SK4 reading (not evaluable for
run 1; days 29-34 for run 2), SK6 comparison result (run 2: dumps bitwise per id, overlapping segments), wrap reader
times, kernel ns per particle-step, peak RSS, any error / traceback (quote the last 30 lines of the run log).
**Rules.** Read with the Read tool; one command per Bash call; a refused command: stop and report; do not commit.
**Report.** Final message = section 8 report; saved as orchestra/reports/P5-P1s-perf-runner.md.
