# P2b-T4 Benchmark harness, case 1 (G0.3) — integration-engineer (sonnet, medium)
Brief: briefs/P2b-T4-integration-bench-harness.md · Worktree branch: worktree-agent-a41d733fee44294be · Commits: 722cbb6d (merge 7690be0e)
## Result
PASS — harness written; smoke runs of stock Parcels, KELP and fork CPU (1k, 1 day) exit 0 and write their JSON.
## What changed
bench/bench.py (driver: run, sweep), bench/worker.py (one run inside the contender env), bench/release.py (30-point
release by the D-021 rule, seed 20131001, 300 m, round-robin; logic copied from oracle/golden_release_set.py),
bench/README.md (commands, caveats, memory note). fork_gpu wired, refuses ("not available until Phase 4").
Each worker under `lock.py machine --exclusive -- timeout -s KILL <limit> <run|run-oracle> python worker.py`; sweep stops
a contender at the first N that times out (default 7200 s), is killed / OOM, or fails. Outputs
/home/danliba/bench-runs/<contender>/<N>/.
## Tests (smoke, 1k particles, 1 day, warm second run)
| contender | total | setup | execute | peak RSS | alive / deleted |
|---|---|---|---|---|---|
| parcels_stock | 10.0 s | 6.6 s | 2.7 s | 2.36 GB | 1000 / 0 |
| kelp | 15.8 s | n/a | 14.9 s (whole run_tracking incl. load) | 1.49 GB | 1000 / 0 |
| fork_cpu | 25.8 s | 3.2 s | 21.7 s | 3.44 GB | 1000 / 0 |
Cold first runs slower (stock 31 s total, KELP 19 s, fork 34 s execute). ns per particle-step not comparable at 1k
(fixed / JIT cost). output_s null for all (writes inside execute). Governor and .wslconfig not readable on WSL2: JSON
records "not readable", MemTotal 8.09 GB, SwapTotal 2.1 GB. Fork version "unknown" (no dist metadata; commit recorded).
## Attempts
within budget (smoke runs).
## Contract issues
none
## Out of scope, noticed
Memory estimates (README): stock Parcels likely to exceed / thrash at 2M; KELP should fit at 2M; fork_cpu at risk
from ~1M (not swept in G0.3).
Cost: 58,271 tokens, 21 tool uses, 326 s (sonnet, medium).
