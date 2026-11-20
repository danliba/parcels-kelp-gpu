> DEFERRED until after Phase 2 (D-012, human 2026-11-20): CPU baselines (G0.3). Not spawned in Phase 0; brief to be refreshed before use.

# P0-T8 CPU baselines, case 1 (G0.3) — perf-runner (haiku, low)
Goal: run the bench/ commands from the P0-T4 report under `lock.py machine --exclusive` on a quiet machine:
stock Parcels 1 core; KELP all cores (D-004: no OceanTracker; fork builds not run in Phase 0); 10 real days; counts 1k, 10k, 100k, 1M, 2M (stop a contender at the
first count that exceeds 2 h or memory; record it). Record numbers and the environment block in orchestra/perf/P0-baselines.md
and raw JSON in orchestra/perf/P0/. No code changes.
Commands: <filled in after P0-T4 merge>.  Files you may write: orchestra/perf/**.
Attempt budget: 1 rerun per failed command.  Dependencies: P0-T4 merged, P0-T5 done.
Report: orchestra/reports/P0-T8-perf-runner.md.
