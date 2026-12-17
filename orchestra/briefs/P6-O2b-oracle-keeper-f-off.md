# P6-O2b — oracle-keeper: F-OFF only (continuation of P6-O2; staging, no freeze)

Read orchestra/briefs/_phase6.md first (shared rules, guard rule incl. its one exception), then
orchestra/briefs/P6-O2-oracle-keeper-t-off.md (the F-OFF part is your task; F-T is NOT: it is on hold for a contract
question, do not touch ~/data/staging/p6/temperature/ or oracle/p6/p6_fixture_temperature.py).

## State left by P6-O2 (stopped by an API usage limit, no report)
- Detached worktree ~/bench-runs/p6-o2/wt at 09df13ab exists (reuse it).
- oracle/p6/p6_off_run.py (138 lines, uncommitted) was written but never run; ~/data/staging/p6/biology_off/ does not
  exist. Review the script against the F-OFF spec in the P6-O2 brief before running it; fix it if needed (it is new,
  yours to change).

## Goal
F-OFF as specified in P6-O2 (W10 10k + F-E coastal / edge starts, Wc = continuity + fixw, 72 steps of 1200 s, outputs
every 4 h, checkpoint at step 36 + resume, CPU and GPU, in the worktree), with its self-checks (statuses ⊂ {1, 3, 4};
resume == straight run bitwise; each build rerun bit-identical). Locks as in P6-O2. A failing self-check: stop and
report.

## Files you may write
oracle/p6/p6_off_run.py (and new oracle/p6/ helpers), ~/data/staging/p6/biology_off/, ~/bench-runs/p6-o2/. Nothing else.

## Attempt budget
3 runs per part. If you near your turn limit: stop, return what is done and left.

## Report path
Final message; conductor saves orchestra/reports/P6-O2-oracle-keeper.md (F-OFF part).
