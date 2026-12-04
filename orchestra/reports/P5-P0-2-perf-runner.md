# P5-P0-2 case 2 baseline Part 2 (CPU, parity) — perf-runner — run 1 PARTIAL
Brief: briefs/P5-P0-perf-runner-case2-baseline.md · Fixed checkout /home/danliba/bench-runs/baseline-425a16e1 @ 425a16e1
Cost: run 1 110,679 tokens, 54 tool uses, 3,656 s (30-turn limit) (from the agent's returned usage)

## Run 1
- Precheck: free -m 9948 total / 8980 avail, swap 8192; df / 889 G avail.
- fork_cpu a 1M DONE (status ok, rc 0): /home/danliba/bench-runs/case2/json/case2_cpu_a_1000000.json; host used rose
  ~2.4 -> ~6.5 GB, no swap growth. fork_cpu b 1M started (detached), running at hand-back.
- Not done: c 1M, a/b/c 2M; CPU table; BC10 parity (no tool computes separations from the dumps; perf-runner writes
  no scripts -> P5-I2 integration builds bench/parity_case2.py); BC9 table; orchestra/perf files.
Conductor: P5-P0-2b (remaining CPU runs, CPU + BC9 tables, perf files with parity pending) and P5-I2 spawned.
