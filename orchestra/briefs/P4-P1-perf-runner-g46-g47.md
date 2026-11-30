# P4-P1 — perf-runner — G4.6 bench case 1 (GPU vs CPU) and G4.7 10 M stress (report gates)

**When.** After P4-V1 (VERIFY) is done; nothing else runs on the machine meanwhile (the conductor holds back other runs).
Main is at the phase head (src/ identical to 5d05285c, where gates P4a / P4 passed). Wyatt's fork is NOT part of this
task (D-147: a separate step after the human's environment approval).

**Read.** MERGE_SPEC rows BR1-BR6 (grep "^| BR"), AS6 (grep "^| AS6 "), OPEN-65 (grep "^| OPEN-65 "); tolerances.yaml
P4.G4.6 report_contents and P4.G4.7 report_contents (grep); bench/README.md (commands, contenders, caveats);
orchestra/perf/P0-G0.3-cpu-baselines.md (the G0.3 rows to quote); orchestra/perf/P4-smoke-gpu.md.

**G4.6 (BR1-BR5, OPEN-65 (a)).** Case 1 (W10, 10 days, RK4 3-D, dt 1200 s, output every 4 h), json dir
/home/danliba/parcels-gpu/orchestra/perf/P4-G4.6 :
1. Warm-up 1k x 1 day for fork_gpu and fork_cpu (not reported).
2. fork_gpu and fork_cpu on the full ladder 1k, 10k, 100k, 1M, 2M (`bench.py sweep`; the sweep stops a contender at its
   first kill / timeout / failure, record it).
3. parcels_stock and kelp at N = 1k and 100k only (drift and clock check; quote the G0.3 rows with the mark
   "time.time, N9-2" and give the measured ratio at the two re-run points).
4. BR3 fields per run, BR4 environment block, BR5 accuracy line (from the G4.1 day10 GPU run, no extra run: quote
   gpu results seq 75 extras), the CPU / GPU crossover N (fork_gpu vs fork_cpu, and vs KELP all-core).
Report: orchestra/perf/P4-G4.6-bench-case1.md and .json (one bench JSON per run). Every duration by time.perf_counter.

**G4.7 (AS6, BR6).** 10,000,000 particles, W10, dt 1200 s, 2 simulated days, output every 4 h, all released at t = 0,
PARCELS_KELP_CAPACITY=12500000, GPU build.
- FIRST the AS6 precheck: free disk for the output (~30 B per particle per output step -> ~4 GB) and host memory for
  Parcels' per-particle data plus the host mirror (~51 B / particle + Parcels' data), from the values at run time (host:
  ~10 GB RAM + 8 GiB swap, D-107; measure Parcels' per-particle bytes from the 1M / 2M fork_gpu runs of G4.6).
  If either is short: STOP before the run and report the numbers (human checkpoint, ORCHESTRA section 10 item 4).
- Then the run (machine lock exclusive, then gpu lock; under the memory cap), and every AS6 / BR6 reported field.
Report: orchestra/perf/P4-G4.7-stress.md and .json.

**Commands.** As bench/README.md (from the main checkout root; `orchestra/bin/run python bench/bench.py run|sweep ...`).
For the 10 M run, use bench.py if it supports the scenario (N 10,000,000, --days 2); otherwise stop and report what is
missing (the conductor then briefs an integration task) — do not write scripts.
**Files you may write.** orchestra/perf/P4-G4.6*, orchestra/perf/P4-G4.7*, and run outputs under /home/danliba/bench-runs/.
No code changes. Do not commit.
**Rules.** One run at a time; never kill processes other than through the bench's own wall limit; no `gates`.
**Report.** Final message: the two report files, a short table of the headline numbers (ns / particle-step per contender
and N, crossover N, 10 M time per simulated day, VRAM / host peaks), anything that stopped or failed. Hand it back once.
