# P5-P1p profiled soak (PW9 host-time profile) — perf-runner — DONE
Brief: spawn prompt (conductor, 2026-12-05, human request) · commit 4969aaf7 (src = 4e8eb57e), checkout prof-4969aaf7
Cost: 127,390 tokens, 17 tool uses, 5,649 s (from the agent's returned usage). File orchestra/perf/P5-PW9-soak-host-profile.md.
- 32 days full rate, --profile: ok (flags false; SK6 not run < 33 d). Execute 2,024 s over 2,304 steps; profiler
  overhead not resolvable (−0.35 % vs the unprofiled G5.8 soak, same days).
- Ranking (share of sampled host time in execute): (a) user-kernel round trip 88.7 % (0.779 s/step; of which GPU wait
  inside 567 s, _timed_transfer subtree 1,542 s); (i) other 6.7 %; (h) launch / wait 3.5 %; (e) output writes 0.42 %;
  (g) record loads 0.35 %; (b) id->slot map 0.19 % (3.8 s); (d) release write incl. queue pop 0.12 % (2.5 s);
  (c) queue membership 0.06 % (1.2 s); (f) sweeps not matched.
- Steady state days 28-32: execute 1.405 s/step vs step kernel 0.400 s/step.

## Conductor notes
1. The three P3-AUDIT 9.3 sites are measured and negligible after SB2: together 7.5 s of 2,024 s (0.37 %). Output
   writes (main thread) 8.4 s, daily releases 2.5 s.
2. The HD2 (iv) user-kernel round trip dominates (89 %): D-199's condition holds -> architect proposal for a built-in
   GPU-side lifetime, then the human.
3. Largest item in "other": particleset.py l. 528-530 `_warn_outputdt_release_desync` (called from
   ParticleSet.execute, l. 451), a Python generator over every release time on each execute call: 87.9 s (4.3 %,
   ≈ 2.7 s per daily execute, O(N_total)). A result-neutral PW9 host fix (vectorised test, same warning) independent
   of the lifetime question; it touches src/parcels/_core (shared with CPU).
