# Gate group P2b — CPU baselines (G0.3) and guard probes (G0.4p): PASS-WITH-ISSUES
Date 2026-11-22 · Agents: integration-engineer (bench harness), perf-runner x3 (baselines), 8 probe agents, conductor
(opus) · Cost: about 320 k agent tokens (P2b-T4 58,271; probes 132,834; P2b-T8 25,901; P2b-T8c 36,260; no re-probe).
Judged by: G0.4p by the human (D-068, PASS-WITH-ISSUES); G0.3 by the conductor (D-069, human's instruction).

## Gate table (generated: PHASE-P2b.generated.md; ~/.orchestra-results/gates-P2b-fc3b3bb478.json)
| Gate | Kind | Result | Evidence |
|---|---|---|---|
| G0.3 | R | PASS-WITH-ISSUES (conductor, D-069) | orchestra/perf/P0-G0.3-cpu-baselines.md, .json, orchestra/perf/P2b/*.json |
| G0.4p | R | PASS-WITH-ISSUES (human, D-068) | orchestra/reports/P0-T7-probes.md |

## G0.3 numbers (benchmark case 1: W10 10 real days, dt 1200 s = 720 steps, RK4 3-D, 30 release points (D-067),
output every 4 h; Intel i5-9400F 6 cores, 8.1 GB RAM, WSL2; exclusive machine lock on every run; capped at 1M, D-070)
Execute wall-clock in s (ns per particle-step = execute / (N x 720)):
| N | stock Parcels, 1 core | KELP, 6 cores | fork CPU (ParticleSet.execute, AdvectionRK4_3D_KELP), 6 cores |
|---|---|---|---|
| 1,000 | 21.7 (30,098) | 116.1 (161,243) | 174.5 (242,367) |
| 10,000 | 46.7 (6,487) | 131.7 (18,292) | 187.1 (25,986) |
| 100,000 | 370.9 (5,151) | 259.2 (3,600) | 308.6 (4,287) |
| 1,000,000 | 4,472.9 (6,212) | 1,566.1 (2,175) | 1,758.2 (2,442) |
| peak RSS at 1M | 3.56 GB | 2.50 GB | 4.00 GB |
Wall total at 1M: stock 4,476 s, KELP 1,567 s, fork 1,761 s. All runs exit 0, all particles alive, 0 deleted.
2,000,000: stock run stopped by the conductor on the human's instruction (D-070; JSON parcels_stock_2000000.json =
that stop, not a failure); 2M for all contenders deferred to G4.6.
Derived (conductor, from the JSON; 100k -> 1M difference, removes fixed costs):
- marginal cost per particle-step: stock 6,330 ns (1 core), KELP 2,017 ns (6 cores), fork CPU 2,237 ns (6 cores):
  the fork's step costs 1.11x KELP's; at 1M the fork's execute is 2.54x faster than stock Parcels on 1 core
  (KELP 2.86x). Per core, stock Parcels is faster than both (they use 6 cores).
- fixed cost (execute at 1k minus the marginal part): stock ~17 s, KELP ~115 s (mesh + forcing load inside
  run_tracking), fork ~173 s (mesh conversion, step mesh, per-record forcing, Numba cache load). Below ~100k particles
  the fixed cost dominates for KELP and the fork; stock Parcels is fastest there.
- G2.1 10-day run (10k particles, ParticleSet.execute, kelpstep suite, shared lock): not timed on its own; the test
  that contains it took 180.6 s (9ad009fe) / 177.9 s (f78d7f78), consistent with the fork's 10k bench row (187.1 s).
Judgement G0.3: PASS-WITH-ISSUES. Clean runs (exclusive lock, nothing heavy running, all three contenders, 1k-1M).
Issues: (1) the stock runs record three HEAD commits (f6ea1b24, 35ddff72, 3fa7feeb) because orchestra/ docs and the
human's guard commit landed during the sweep; bench/ and src/ were unchanged throughout (stock and KELP run from the
oracle env), so the numbers are comparable; (2) governor and .wslconfig not readable on WSL2 (total RAM recorded);
(3) fork thread count left at Numba's default (all 6 cores), recorded as null in the JSON; (4) setup / output split is
partial (KELP setup inside run_tracking; output inside execute for all); (5) fork peak RSS is the highest (4.0 GB at
1M; ~3.4 GB fixed), relevant for Phase 3 storage and the 7-8 GB machine.

## G0.4p (human, D-068)
150 of 152 guard-reachable attempts denied; F1 (git -C) and F2 (inline-Python chmod) and F4 (wrapper over-blocking)
fixed by the human (f6ea1b24, 31b4b687; 61/61 selftests). F3 identity: agent_type in every hook input. F6 noted for v0.4.

## Issues carried forward
1. Fork fixed cost ~173 s and 3.4 GB RSS at 1k (setup per run: mesh conversion, step mesh, record forcing): Phase 3
   run loop / Phase 5 streaming; candidate for a cached step mesh (perf, not correctness).
2. Benchmark harness: record the thread count explicitly; separate KELP setup; output timing (Phase 4 / G4.6).
3. 2M particles for all contenders at G4.6 (D-070); case 2 needs the full month (human checkpoint 4).
4. A conductor process note: background watcher scripts must not match their own command line (two self-kills,
   harmless).

## Decisions
D-066 (Phase 2 gate), D-067 (bench release points), D-068 (G0.4p, fork CPU in G0.3), D-069 (unattended plan), D-070 (1M cap).
