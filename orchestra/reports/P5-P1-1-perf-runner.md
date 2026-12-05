# P5-P1-1 BC8 re-check — perf-runner — DONE: early baseline stands
Brief: briefs/P5-P1-perf-runner.md Part 1 · B = 425a16e1, C = 4e8eb57e (fixed checkouts)
Cost: run 1 39,229 tokens / 9 tools / 27,909 s (deadlocked: outer lock.py per the agent definition l. 16; killed with
the human's OK); run 2 112,125 / 97 / 2,448 s (from the agents' returned usage).
- Env block identical (not void). 30 probes, interleaved, ns_per_particle_step_released.
- Medians B / C: 100k 702.34 / 671.58 (ν 0.247), 1M 313.94 / 308.58 (ν 0.033), 2M 298.36 / 295.29 (ν 0.035): all in
  band -> early baseline stands; B medians = baseline probe figures (OPEN-103 (a)); ratios 0.975 / 0.977 / 0.962.
- Section and json key bc8_recheck added by the conductor (agent had no Edit tool).
- Agent noted: gates-P5a G0.1d PASS with exitstatus 1 (test_g01_timing warm [data] 80.3 s > 60 s in that run; the
  G0.1 timing re-measure on a quiet machine is already a gate item, D-180 D); 100k B r3 outlier (GPU state P3).
