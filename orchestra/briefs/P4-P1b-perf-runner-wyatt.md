# P4-P1b — perf-runner — Wyatt Sieminski's fork (wyatt_gpu) on bench case 1 (D-147, D-153, D-155)

**When.** Now: main 70ad64a6 (wyatt_gpu contender merged, P4-W2). Nothing else runs on the machine meanwhile.
Comparison candidate only: its numbers never gate (WF3, BR2).

**Read.** orchestra/reports/P4-W2-integration-engineer.md; bench/README.md (wyatt_gpu section); orchestra/DECISIONS.md
D-147 (grep "^## D-147" and read that entry); orchestra/perf/P4-G4.6-bench-case1.md; MERGE_SPEC rows BR3-BR5, WF3
(grep "^| BR", "^| WF").

**Runs** (bench case 1, 10 days, `bench.py run`, one run at a time, from /home/danliba/parcels-gpu;
the 1k x 1 day smoke is already done in P4-W2 and is quoted, not repeated):
1. Cold: wyatt_gpu at N = 1k, 10k, 100k, 1M, each the first run of that N in a fresh process, json dir
   /home/danliba/bench-runs/P4-P1b/cold .
2. Warm: the same N again in a new process right after its cold run, json dir
   /home/danliba/parcels-gpu/orchestra/perf/P4-G4.6 (this is the series the figure plots).
3. 2M (warm, same json dir) ONLY if the 1M VRAM peak (max_memory_reserved) is <= 4.5 GB; otherwise record "not run"
   with the 1M figure.
Stop the ladder at the first kill / timeout / failure (record it; default wall limit). Do not change any code.

**Then.**
- Re-run the figure unchanged:
  `orchestra/bin/run python orchestra/perf/plot_g46.py orchestra/perf/P4-G4.6 orchestra/perf/P2b orchestra/perf/P4-G4.6-benchmark.png`;
  look at the PNG (Read tool).
- Append a section "Wyatt Sieminski's fork (comparison candidate, not gated)" to orchestra/perf/P4-G4.6-bench-case1.md:
  a table per N (execute_s cold / warm, ns per particle-step, setup_s, VRAM allocated / reserved peak, host peak RSS,
  status), the speedup of fork_gpu over wyatt_gpu per N (warm), the environment (torch 2.14.1+cu126, fork SHA bc714add,
  NoPrefetcher), and the not-like-for-like caveats from P4-W1 / P4-W2 (stock scheme AdvectionRK4_3D, eager torch ops,
  float32 output). Change no existing number or line in the report.

**Files you may write.** orchestra/perf/P4-G4.6/wyatt_gpu_*.json (via bench.py), orchestra/perf/P4-G4.6-benchmark.png,
orchestra/perf/P4-G4.6-bench-case1.md (appended section only), /home/danliba/bench-runs/. No code; do not commit.
**Rules.** Python only through orchestra/bin/run; never kill processes other than through the bench's wall limit; no `gates`.
**Attempt budget.** 2 failing runs per N.
**Report.** Final message: per-N table (cold / warm execute_s, ns / particle-step, VRAM, status), fork_gpu over wyatt_gpu
speedups, whether 2M ran, anything that stopped or failed. Hand it back once. Saved as orchestra/reports/P4-P1b-perf-runner.md.
