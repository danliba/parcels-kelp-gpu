# Phase 3 — run loop, output, checkpoint/restart (G3.1-G3.3) and P3a: PASS-WITH-ISSUES (human, D-096; tag gate-P3)

Date: 2026-11-29.
Agents: architect ×9 sessions, test-engineer ×8, oracle-keeper ×4, perf-runner, numerics-engineer, integration-engineer
×2, gate-auditor ×2, conductor.
Cost: about 3.31 M agent tokens returned. Not returned: P3-T1a session 1, P3-T2, P3-T4c (all lost to session ends).
The audit took 591 k tokens (P3-AUD1 290,308; P3-AUD2 300,784).
Decision: the gate is the human's (checkpoint). Unattended run under D-075 up to here.

## Gate table
Generated: PHASE-P3.generated.md. The gates were run at the clean 08e5e565 on the P3-V evidence, with no re-runs.
Later commits touch orchestra/ only.

| Gate | Kind | Result | Evidence |
|---|---|---|---|
| G3.1 slots, releases, step grid | P | PASS | runloop 102/102, 20261129T010654449532Z |
| G3.2a output file and metadata | P | PASS | output 80/80, 20261129T010018040659Z |
| G3.2b status counts, F-M, F-E, F-A | P | PASS | same output record |
| G3.2c reported quantities | R | acceptable (conductor) | orchestra/reports/P3-G3.2c-reported.md |
| G3.3 checkpoint / restart | P | PASS | runloop record above |
| P3a G0.1a, G0.6a | P | PASS | harness 61/61, 20261129T001834181933Z |
| P3a G1.1b | P | PASS | conversion 183/183 |
| P3a G2.1a, G2.2a, G2.3a | P | PASS | kelpstep 174/174 |

Gate files: ~/.orchestra-results/gates-P3-08e5e56528.json and gates-P3a-08e5e56528.json.
VERIFY: all 8 suites passed with every expected id, a clean tree and no overrides (P3-V report). There was one harness
flake on the first run (see A7-2).

## G3.2c in brief
- F-M: every written position equals KELP's float32 value. The separations (max 0.424 m h, 2.4e-4 m v) are exactly the
  float32 rounding of KELP's float64 positions; the auditor reproduced every median, p95 and max.
- ALIVE -> OUTSIDE transitions: fork equals KELP in every day and group.
- The (3, 2) knife-edge count is 2 (R-009).
- F-A:
  - fork, KELP and stock each match their closed form to < 1 µm;
  - fork vs stock: median 31 m, max 61 m. This is KELP's metric factor of 0.071 % (R-010, accepted in D-078).
- Peak RSS: runloop 5.1 GB, output 4.6 GB.

## Audit (orchestra/reports/P3-AUDIT.md): PASS-WITH-ISSUES
There are no blockers and no majors: 20 minor issues and 2 observations.
- 10 planted mutants (M1-M10) were all caught.
- Every contract and freeze change traces to an approved decision.
- No existing tolerance or gate changed. The only number added is thread_count (abs 0), from D-091.
- The fixtures were re-derived independently.

Minor issues:
- Run path: A1-1 to A1-4 (A1-4: "a later call starts at the run clock" is not written in the contract).
- A2-1: the "-dirty" schema difference.
- Checkpoint / resume: A3-1 to A3-3 (A3-2: resume does not hash forcing or W-file content).
- Tests: A5-1 to A5-3.
- Decision wording: A6-1 to A6-3 (D-090, D-092 and a gates.yaml note).
- A7-1: unrecorded ORCHESTRA_* variables.
- A7-2: wall-clock steps.
- A8-1: F-A PROVENANCE text.
- Memory: A9-1 and A9-2.
- A10-1: the leftover worktree and branches.

Observations:
- N9-1: the kelpstep peak rose by 1.3-2.0 GB after P3-B2a.
- N9-2: the wall clock and the monotonic clock differ by 4.2 % on this host.

## Frozen-test changes after the P3-T4c freeze (human request)
Detail: orchestra/reports/P3-frozen-test-changes.md, and audit item 4 (independent).

| change | before -> after | why | conductor | auditor |
|---|---|---|---|---|
| D-093 test_g31_step_grid (dt 2/7/1200/-1200) | assert "86401" -> assert every R30-offending Δ_k | for dt 7, 86401 = 7·12343, so only 86400 offends; the old test was unpassable | equivalent | equivalent; stricter for dt 7 |
| D-094 test_g33_restart_keys | first segment capacity default (6) -> 10 | SL5 / CK11 fix capacity, so the add of 3 must raise; the old test was unpassable | equivalent | equivalent on ids; stricter on capacity-from-file (mutant M2) |

None loosened a check. Both are conductor decisions, waiting for the human's ratification.

## Fork CPU startup profile (P3-P1, D-083; D-075 asks for it)
- The "173 s fixed cost" is per-step record blending, about 19 s per simulated day, independent of N:
  - `_stage_vels` 116.5 s;
  - `_blend_record` 46.7 s of the 195 s at 10 days.
- True fixed costs:
  - import 0.3-0.6 s;
  - setup 2.8 s;
  - forcing reads 14.5 s;
  - convert_mesh 1.4 s;
  - build_step_mesh 2.2 s;
  - cold Numba compile about 37.5 s, once per checkout.
- The fix goes to Phase 4 (D-084: per-particle time interpolation on the GPU, prefetch in numba-cuda, D-095).

## Decisions to ratify
Taken by the conductor under D-054 / D-075 / ORCHESTRA s5:
- D-076, D-077, D-080, D-081, D-082 (fixtures; test data D-010);
- D-083 (startup fix deferred to Phase 4);
- D-086, D-089, D-092 (test interpretations);
- D-088, D-090 (contract clarifications; see A6-1: D-090 changed the written T = 0 expected pair by adding "attainable");
- D-093, D-094 (test defects).

Human decisions recorded in this phase: D-078, D-084, D-085, D-087, D-091, D-095.

## Issues carried forward
1. Memory (A9-1, A9-2, N9-1):
   - the non-heavy suites data (1.7 GB), conversion (3.6 GB) and wfield (5.0 GB) exceed the 1500 MB limit;
   - this host has 12 GB RAM and only 3 GB swap (8 GB was planned);
   - changing the heavy flags is a contract change: the human decides;
   - profile the kelpstep rise before Phase 4.
2. Host clock (A7-2, N9-2): the WSL wall clock steps back about 1.4 s every about 32 s and runs 4.2 % off the monotonic
   clock. Fix it before Phase 4 timing and benchmark work. Evidence ordering and G0.6a use the wall clock.
3. Contract text for the next architect pass: A1-4 (start at the run clock), A6-2 (parallel=True removal not
   test-enforced), A6-3 (G2.1a note), A3-1 (vacuous CK12 test), A3-3 (resume cross-checks).
4. Phase 5: A3-2 (resume does not verify forcing or W-file content); A1-3 (codes 40 and 41 vs the output write and the
   clock); per-step costs that grow with the number of particles (run.lookup, np.isin on the queue).
5. A7-1: record or reject ORCHESTRA_FORK_PACKAGE, ORCHESTRA_LOCKDIR and ORCHESTRA_PIXI_ENV in check.py (test-engineer).
6. A8-1: F-A PROVENANCE text (oracle-keeper, cosmetic).
7. A10-1: the P3-B2b worktree (locked by the harness) and 8 merged worktree-agent-* branches remain. Removal is the
   human's.
8. R-010 (metric factor) and R-011 stay open into Phase 4 (G4.1 reference = this CPU build).
