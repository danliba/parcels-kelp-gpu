# P4-P1 — perf-runner — G4.6 bench case 1 and G4.7 10 M stress (report gates)

Cost: 112,392 tokens, 59 tool uses, 8,236 s (hit its 30-turn limit once while the fork_cpu sweep ran; resumed itself).
Brief: orchestra/briefs/P4-P1-perf-runner-g46-g47.md. Main 08b282fb, clean; nothing killed, nothing committed by the agent.
Reports: orchestra/perf/P4-G4.6-bench-case1.md/.json, orchestra/perf/P4-G4.7-stress.md/.json; per-run JSONs
orchestra/perf/P4-G4.6/ (14 files); 10 M run JSON /home/danliba/bench-runs/P4-G4.7/fork_gpu_10000000.json.

## Headline (ns per particle-step from execute_s, 720 steps)
| N | fork_gpu | fork_cpu | parcels_stock (1 core) | kelp (all cores) |
|---|---|---|---|---|
| 1k | 11,379 | 253,982 | 27,956 | 157,138 |
| 10k | 1,324.7 | 26,844 | not run | not run |
| 100k | 276.3 | 4,378.7 | 4,986.7 | 3,500.3 |
| 1M | 178.4 | 2,320.0 | not run | not run |
| 2M | 174.7 | 2,301.1 | not run | not run |
- Crossover N = 1,000 (GPU faster at every N run) vs fork_cpu and vs KELP.
- Stock / KELP re-run vs G0.3 (time.time, N9-2), new/old execute: stock 1k 0.929, 100k 0.968; KELP 1k 0.975, 100k 0.972.
- G4.7: 10 M, 2 days, ok, n_alive 10,000,000; execute 310.8 s = 155.4 s per simulated day; wall 323.8 s; output 33.7 s.
  VRAM plan = ledger 1,080,713,468 B (108 B / particle); device-wide peak - baseline 1.10 GB of 6.44 GB. Host peak RSS
  6.21 GB. AS6 precheck passed (922 GB free; 10 GB RAM + 8 GiB swap; ~172 B / particle host slope).
- BR5 accuracy quoted from gpu seq 75 (G4.1 day 10): h max 3.9e-10, v max 0; edge_surface v 6.2e-15; edge_bottom 0.

## Agent's stops / gaps
1. First attempt of the stock / KELP runs failed at launch (run-oracle changes directory; relative bench path). Rerun
   with the absolute path, same arguments, all ok. Log /home/danliba/bench-runs/P4-P1-G46-chain.log.
2. Two read-only Bash calls blocked by the guard hook; read with the Read tool instead.
3. Not reported: BH6 dry plans with T and T + S; SB1 per-step host time beyond the derived figure; BUILD agents' model
   IDs (null; no task report records them).

## Conductor notes
- Bench case 1 has no diffusion and releases N particles round-robin on 30 points (verified:
  /home/danliba/bench-runs/fork_gpu/1000/release_1000.txt has 30 distinct positions; bench/README.md lines 4-5). So every
  run follows only 30 distinct trajectories, whatever N is. This is like-for-like across contenders and with G0.3, but on the
  GPU neighbouring threads read the same cells, which is an unusually favourable memory pattern. The absolute GPU
  ns / particle-step (~175 at 1M-2M, 216 at 10 M) is therefore optimistic for spread-out releases, and the G4.7 output
  size (141 MB, ~1.1 B per particle per output step, parquet compresses repeats) is not representative (AS6 estimate
  ~30 B). Flagged to the human; relevant to the Phase 5 performance item (cell sorting, profiling).
