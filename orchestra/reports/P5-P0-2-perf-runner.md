# P5-P0-2 case 2 baseline Part 2 (CPU, parity) — perf-runner — DONE except BC10 parity (run 2 = P5-P0-2b)
Brief: briefs/P5-P0-perf-runner-case2-baseline.md · Fixed checkout /home/danliba/bench-runs/baseline-425a16e1 @ 425a16e1
Cost: run 1 111,431 tokens, 54 tool uses, 7,310 s (30-turn limit; final after its b 1M run ended); run 2 (P5-P0-2b) 287,902 tokens, 37 tool uses, 25,915 s (from the agent's returned usage)

## Run 1
- Precheck: free -m 9948 total / 8980 avail, swap 8192; df / 889 G avail.
- fork_cpu a 1M DONE (status ok, rc 0): /home/danliba/bench-runs/case2/json/case2_cpu_a_1000000.json; host used rose
  ~2.4 -> ~6.5 GB, no swap growth. fork_cpu b 1M started (detached), running at hand-back.
- Not done: c 1M, a/b/c 2M; CPU table; BC10 parity (no tool computes separations from the dumps; perf-runner writes
  no scripts -> P5-I2 integration builds bench/parity_case2.py); BC9 table; orchestra/perf files.
Conductor: P5-P0-2b (remaining CPU runs, CPU + BC9 tables, perf files with parity pending) and P5-I2 spawned.

## Run 2 (P5-P0-2b) DONE — all six CPU months status ok, rc 0; wrote orchestra/perf/P5-G5.6-bench-case2.md/.json
| CPU run | ns/p-step (execute / released steps) | execute_s | wall_total_s | peak RSS tree kB |
|---|---|---|---|---|
| a 1M | 3214.4 | 3587.34 | 3682.89 | 5,872,232 |
| b 1M | 3297.8 | 3680.34 | 3792.92 | 5,798,488 |
| c 1M | 2603.5 | 2905.55 | 3043.80 | 5,872,740 |
| a 2M | 3077.9 | 6869.79 | 7021.97 | 5,957,920 |
| b 2M | 3130.4 | 6986.99 | 7164.62 | 5,884,348 |
| c 2M | 2431.7 | 5427.60 | 5579.71 | 5,923,020 |
Pre-2M checks: available ≥ 8.9 GB, disk ≥ 880 G each time. BC9: every GPU row equals the CPU row (all six pairs, days
1/10/30). BC10 parity pending (P5-I2 tool). Speedup (CPU/GPU execute): a1M 12.0, b1M 12.2, c1M 12.1, a2M 12.0, b2M 11.7,
c2M 11.9.
Caveats: (1) cpu a 1M JSON records bench_commit 0d52c893 (bench_dirty true) and cpu b 1M 9ab1c088 (run 1 invoked the
driver via the main checkout). Conductor check: `git diff 425a16e1 <c> -- src bench tools tests` is empty for both, and the
dirt was uncommitted orchestra/ files only, so the code run is 425a16e1's. (2) The agent did not find ORCHESTRA.md (it is
at the repo root, not orchestra/); md section 9 environment block filled from run JSON fields, flagged in the md.

## Run 3 (P5-P0-2c) BC10 parity DONE
Cost: 85,733 tokens, 23 tool uses, 122 s (from the agent's returned usage)
bench/parity_case2.py (main e7240d0e, post-processing) on the six pairs; outputs /home/danliba/bench-runs/case2/parity/.
All 18 (pair, day) rows: unmatched 0, code disagreements 0, h/v median and p95 0; no threshold exceeded. Largest h max:
c 2M day 30 4.34e-4 m, c 1M day 30 3.90e-5 m; all others ≤ 1.11e-7 m; v max ≤ 2.6e-11 m. Bit-identical ≥ 99.85 % of
ALIVE-on-both everywhere. Perf md section 8 and json bc10_parity filled (conductor: diff removes only the "pending" line;
json parses).
