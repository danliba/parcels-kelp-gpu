# P5-P1s soak driver GPU smokes — perf-runner — DONE (both ok)
Brief: briefs/P5-P1s-perf-runner-soak-smokes.md · P5-I3s worktree @ 9046825d (src/tests = 4e8eb57e)
Cost: 76,863 tokens, 12 tool uses, 414 s (from the agent's returned usage).
- smoke3 (3 d, R 2000, lifetime 2 d): ok, 126 s; all SK8 day fields present; SK3 drift 0 B; SK5 clean; SK4 not
  evaluable; SK6 not run; late 0; peak RSS tree 5.8 GiB. JSON /home/danliba/bench-runs/soak_json/soak_gpu_3d_smoke3.json.
- smoke34 (34 d, R 2000, lifetime 29 d): ok, 237 s; 35 samples complete; SK3 0 B; SK5 clean; SK4 evaluable (B =
  median RSS 29-31 = 4.26 GB; max part 6.75 MB at day 30; slope −2.0 MB/day; flags false); SK6 pair 30.5 -> 32.5:
  68,000 ids, 0 differences bitwise, overlap segments equal; wrap reads 0.20 s; output 68 writes, 2.37 M rows, 45 MB.
  FLAG late_count TRUE: 6 late record loads on days 7-10 (record reads up to 3.41 s, largest wait 2.35 s; late
  total 7.5 s). Not interpreted by the agent.
- Conductor note: the late loads are first reads of records 7-10 (reads 1-3.4 s vs ≈ 0.2 s elsewhere): likely those
  files were not in the page cache, at a tiny population where a day's compute (≈ 1 s) is shorter than a cold read.
  Relevant to G5.2 (DW1 "GPU never waits") and to the real soak; the real soak (≈ 2 M particles) has far longer days.
  Reported, not judged now.
