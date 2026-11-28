# P3-P1 fork CPU startup breakdown (D-074) — perf-runner (haiku, low)
Brief: briefs/P3-P1-perf-runner-startup-profile.md · Commit c89e51da · no code change
Cost: 73,946 tokens, 33 tool uses, 557 s.
Note: the agent's final hand-back was refused as a second report. This report is assembled by the conductor from
its outputs: orchestra/perf/P3-P1-startup-profile.{md,json} and /home/danliba/bench-runs/p3p1/ (driver.status: all 7 items exit 0).
## Result
PASS. All six items ran under the exclusive machine lock and exited 0.
## Findings
- The P2b "about 173 s fixed cost" is NOT startup. Execute takes 21.4 s for 1 day and 194.9 s for 10 days, so about 19 s
  per simulated day, and this cost is independent of N. Of the 195 s profiled at 10 days, about 160 s is the Python-level
  record blending done every step on the whole grid:
  - `_stage_vels` genexpr, gpu/step/_cpu.py:366: 116.5 s;
  - `_blend_record`, kelp/run/_run.py:720: 46.7 s.
- True fixed costs:
  - import 0.3-0.6 s (stock 2.1 s);
  - setup (fieldset, ParticleSet, K3) 2.8 s without the profiler;
  - forcing fillna/reads 14.5 s (profiled, 10 days);
  - convert_mesh 1.4 s, build_step_mesh 2.2 s.
- Numba cache: warm, with 7 index and 7 data loads and 0 misses. A cold compile costs about 37.5 s, once per checkout.
  orchestra/bin/run sets NUMBA_CACHE_DIR=$REPO/.numba_cache.
- Stock, 10 days, 1k: execute 41.7 s, setup 3.4 s.
## Candidate fixes (ranked by expected saving)
1. Blend the forcing records once per step in compiled code (vectorise `_stage_vels`/`_blend_record`). Expected saving is about 160 s per 10 days.
2. Cache the converted mesh and step mesh (about 4 s per run).
3. Avoid repeated fillna/netCDF reads (about 14 s per run).
## Conductor decision
D-083: defer all fixes to Phase 4. The startup number goes into the G4.6 report as D-074 (3) says.
