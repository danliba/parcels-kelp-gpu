# P5-I3 soak driver (G5.8) — integration-engineer — CODE DONE, GPU smokes pending (merge after the cold-read pair)
Brief: briefs/P5-I3-integration-soak-driver.md · Branch worktree-agent-ae8b5a7be2a025338 @ 9046825d (base main,
src/bench/tests = 4e8eb57e). Cost: attempt 1 87,580 tokens / 15 tools / 210 s (stopped: guard refusal of a bundled
read command against its brief; recorded); attempt 2 117,298 / 39 / 370 s. Total 204,878 tokens.
- bench/soak.py (run / chain / worker / resume), bench/test_soak.py (24), README section; bench 45 passed (branch);
  branch check 3 files, 0 outside engineering paths; src / tests diff empty. No GPU run.
- SK1 (g54_child pattern; day-0 one-step execute; splits 30.5 / 32.5 / 61.5 / 63.5; draw_case2_starts; age float64 +
  SL7 lifetime kernel with an int32 deletion array; cycle mode; async output), SK2 (2,475,000 enforced unscaled), SK3 /
  SK5 ported pure functions, SK4 soak reading per D-191 (flag only), SK6 (checkpoints 30.5 / 61.5, resume children 2
  days, dumps and overlapping segments bitwise), SK8 per-day fields, SK9 precheck (exit 4 if short).
- Stated approximations: releases / sweeps from SK5's written_by / room_writes rule; reader timing on the U file
  only; particle-steps per day from the mean of ACTIVE + PENDING at the day's two ends (stated in the JSON); timeout
  -s KILL kills only the chain's direct child (check for orphans after a timeout).
- SK9 for the real run: 1.219e10 particle-steps, GPU ≈ 53 min (band 36-102 min); disk 7.26 GB; host need 6.14 GB vs
  9.27 GB available.
- Smokes (conductor schedules, gaps): `--days 3 --r 2000 --lifetime-s 172800 --tag smoke3`; `--days 34 --r 2000
  --tag smoke34` (wrap + SK6 pair 1). Not yet verified on the GPU: launch stats, PrefetchStats, resume, async output.
