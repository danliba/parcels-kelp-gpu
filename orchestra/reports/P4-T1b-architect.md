# P4-T1b — architect — Phase 4 contract rows, part B (DRAFT; saved by the conductor from the final message)

Status: part B written, DRAFT pending checkpoint 1. D-100 is pending. Nothing committed.
No existing number, tolerance, gate, suite flag or test path changed. All amendments to part A are dated.

## Rows (MERGE_SPEC.md)
- Header sentence: lines 46-50. Change log: about 307-334. Part B header: 2446.

| Section | Line | Rows |
|---|---|---|
| v1.57 open items | 2480 | OPEN-62..66 |
| v1.58 G4.1 comparison | 2493 | CR1-CR8. F-C is the fork CPU build at gate-P3; self-check gate-P2 == gate-P3 bitwise, else stop for the human. Match per particle_id; codes exact (R-009) |
| v1.59 G4.2 | 2511 | RR1-RR4 |
| v1.60 G4.4/G4.5 scenario and launch timing | 2525 | GS1 = 2.0 M particles, capacity 2.5 M, depth 4, in its own child process; LT1-LT3 |
| v1.61 G4.6/G4.7 reports | 2540 | BR1-BR6 |
| v1.62 biology room (D-103) | 2557 | BH1-BH7 |
| v1.63 carried items as rules | 2574 | see below |
| v1.64 part A open points | 2602 | PB1-PB6; SR1-SR8 (all 8 stub readings confirmed, SR7 extended by tracers) |
| v1.65 fixtures | 2625 | F-C, F-R |
| v1.66 gate map and BUILD split | 2638 | BUILD split at 2689 |

v1.62 biology room:
- `device_step(..., bio_hook=None)`; a no-op hook must leave G4.1 bit-identical;
- T and S are allocated iff named as tracers;
- RNG component ids 16-31 are for biology;
- reserved 68 B staging + 24 B biology, total 139 B per slot.

v1.63 carried items:
- MX1: the A1-2 mixing refusal;
- OV1-OV5: A7-1 in tests/check.py only, with a canonical and a scratch mode so the frozen nested-run harness tests
  keep passing; OV4 says no orchestra/bin change;
- SB1-SB3: no O(N) host work per step;
- CS1-CS3: capacity formula + `season_capacity`;
- PA5: the D-101 rule;
- N9: the profile first;
- plus a deferred list (A3-2 -> Phase 5).

v1.64 part A open points:
- PB1 `device_alloc`;
- PB2 `kernel_overload_count`;
- PB3 the ledger is reset by a child process;
- PB4 the FK12 RT1 text fix;
- PB5 `LaunchStats` / `kelp_launch_stats`;
- PB6 the biology names.

Dated amendments to part A:
- v1.45 PA1: the test file is test_g21b_parallel_allowlist.py, gate P4a G2.1b;
- OPEN-49 resolution cell: 139 B;
- v1.48 FK12;
- v1.49 byte table (+3 rows, total 139) and DS7;
- v1.50 RT1;
- v1.51 AS1 / AS4;
- v1.55 TM2 / TM3;
- v1.56 status cells.

## YAML
- tolerances.yaml:
  - P4 completed: new entries under G4.1-G4.7 (vram_peak abs 4500000000 as an integer; launch_time abs 0.5);
  - new P4a group: G0.1b, G0.6b, G2.1b, G2.3b, G3.1a, G3.3a (if OPEN-57), G0.1c (if OPEN-58);
  - proposal file names fixed; existing entries unchanged.
- gates.yaml:
  - new suite `gpu` (heavy true);
  - P4a (gpu false; G3.3a and G0.1c conditional);
  - P4: G4.1-G4.5 kind P, suite gpu, gpu true. G4.6 R (orchestra/perf/P4-G4.6-bench-case1.md) and G4.7 R
    (orchestra/perf/P4-G4.7-stress.md), both gpu true;
  - one D-101 sentence in the P3a G2.1a note.

## Stubs
- cuda/interfaces.py: + device_alloc, kernel_overload_count; device_step(bio_hook=). 29 names.
- device/interfaces.py: plan_device_memory(tracers=); DeviceMemoryPlan.tracers / .reserved_per_slot; LaunchStats;
  kelp_launch_stats; season_capacity. 10 names.
- rng/interfaces.py: COMP_BIO_FIRST 16, COMP_BIO_LAST 31 (unbound constants).

## New OPEN items

| Item | Question | Recommendation |
|---|---|---|
| OPEN-62 | Per-slot room split under D-103's 24 B | (a) 24 B is the whole Phase 6 allowance (biology + RNG + sampled tracers): 47 + 68 + 24 = 139 ≤ 140 ≤ 150. Reads B2's category lines as a split of the 140 B total; the SoA line exceeds its 56 B by 11 B once biology is allocated |
| OPEN-63 | Who produces F-C | (a) the oracle-keeper, oracle/p4_cpu_reference.py in a gate-P3 worktree |
| OPEN-64 | G4.5 gate unit | (a) every launch < 0.5 s by CUDA events, MAX_CHUNK 262,144; the per-step sum is reported |
| OPEN-65 | G4.6 re-runs | (a) fork GPU/CPU on the full ladder; stock and KELP re-run at 1k and 100k only |
| OPEN-66 | Season bookkeeping | (a) incremental host structures shared by both builds |

## BUILD split (v1.66)
P4-P0 perf-runner N9-1 profile FIRST -> P4-T2 oracle-keeper F-C, F-R -> P4-T3 test-engineer harness (A7-1, CX4,
peak_rss_tree, seq if OPEN-58) -> P4-T4 test-engineer gpu suite + P4a files (test_g21b; RD6 replacement in the frozen
test_g33_continuation.py, logged) -> P4-B1 numerics CPU RNG -> P4-B2 numerics on OPUS, fused kernel || P4-I1
integration (_device.py, the GPU run path, MX1, SB2, bench fork_gpu) -> P4-B3 integration end to end -> (P4-B4) ->
P4-P1 perf G4.6/G4.7 (Wyatt fork only after the WF3 environment checkpoint).

## Conductor checks
- Both YAML files parse.
- Parsed diff against HEAD:
  - gates.yaml: 3 additions (suites.gpu, P4a, P4) + the G2.1a note text;
  - tolerances.yaml: 20 additions, 0 changes or removals.
- Stubs import, numba.cuda is not loaded, and the AST bodies are stubs.
- No test imports the new modules, and tests/ is unchanged.

Cost: 83,887 tokens, 172 tool uses, 1528 s.
