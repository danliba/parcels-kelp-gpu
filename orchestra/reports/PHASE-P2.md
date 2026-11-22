# Phase 2 — KELP step inside Parcels (CPU): PASS-WITH-ISSUES (proposed; human decides at checkpoint 3)
Date 2026-11-22 · Duration 1 day (contract approval to gate) · Agents: architect, oracle-keeper, test-engineer,
gate-auditor (opus / claude-opus-5-5 for architect and auditor; sonnet / claude-sonnet-5-5 for the others), conductor
(opus) · Cost: about 3.09 M agent tokens recorded (21 agent runs; P2-T2d and the first-session conductor not returned).
Largest: P2-T3 397 k, P2-T1b 261 k, P2-AUD1 258 k, P2-T1d 254 k, P2-T1c 248 k, P2-B1 241 k, P2-B2 218 k.

## Gate table (generated: PHASE-P2.generated.md; gates at clean f78d7f78, nothing else running)
| Gate | Kind | Result | Evidence |
|---|---|---|---|
| G2.1 | P | PASS | kelpstep @ f78d7f785b (~/.orchestra-results/gates-P2-f78d7f785b.json) |
| G2.2 | P | PASS | kelpstep @ f78d7f785b |
| G2.3 | P | PASS | kelpstep @ f78d7f785b |
| P2a G1.1a | P | PASS | conversion @ f78d7f785b (~/.orchestra-results/gates-P2a-f78d7f785b.json) |
| P2a G1.4a | P | PASS | wfield @ f78d7f785b |
Evidence run: kelpstep/20261122T144005713509Z-f78d7f785b-main.json, exit 0, 139 tests, dirty false, fingerprint stable.
VERIFY (P2-V, clean 9ad009fe): harness 52, data 35, mesh 13, conversion 161, wfield 84, kelpstep 139, all first run.

## Numbers
- G2.1 per_step: 11 start states x 10,000 particles, 110,000 / 110,000 bit-identical to KELP, 0 code mismatches.
- G2.1 trajectory (10k particles, 10 looped days, dt 1200 s, through ParticleSet.execute): day 1 and day 10
  h and v median / p95 / max = 0.0 m (tolerances 0.01 / 0.1 / 1.0 m h, 0.001 / 0.01 / 0.1 m v); codes identical at all
  60 output times for main, edge_surface, edge_bottom. The fork reproduces KELP bit for bit.
- G2.2: 108 designed edge cases (S1-S10; one natural knife-edge S3, margins 2.7e-5 / 6.6e-5 m) match KELP's codes and
  positions; 52 / 61 never occur.
- G2.3: user script differs from stock in one token (AdvectionRK4_3D_KELP); runs with no config (defaults continuity +
  fixw, mesh inferred from the fieldset). Production default vs test parity W: max vertical difference 6.5e-4 m (1 step).
- Performance (not gated): Numba cold compile ~12.5 s; warm step 0.16 s per 10k particles; step mesh build 1.5 s.

## What was built
- parcels.gpu.step (P2-B1): KELP's element set, grid-hash exact-nearest search (verbatim Numba port, 41 functions),
  exact C-grid interpolation kernels (verbatim), RK4 3-D step driver; no fastmath, no FMA, KELP's cos per call site.
- parcels.kelp.run + front end (P2-B2): run config (TOML / env / defaults, mesh-source order D-053), SoA with stable
  particle ids, time bracket and payload, per-record forcing from Phase 1 functions, status derivation, T/S/W reader,
  AdvectionRK4_3D_KELP kernel detection, user-kernel writes (v1.30); stock Parcels path unchanged (256 unit tests pass).
- P2a: packed-forcing refusal in the conversion (P2-A1); float64 refusal for the seam-W functions (P2-A2).
- Contract v1.23-v1.31 (Phase 2 rows), p2 fixtures (F-S, F-P, F-B, F-E; ~/data/golden/p2, frozen), 139 kelpstep tests.

## Report gates: findings and proposed decisions
None in Phase 2 (all gates P).

## Audit (orchestra/reports/P2-AUDIT.md): PASS-WITH-ISSUES, 0 blocker, 1 major, 20 minor, 3 notes
- A6-1 major (gate tool, not results): `check.py gates` uses suite runs it starts itself without the fingerprint /
  reject check and re-runs a suite per gate (tests/check.py:305-307). This session: the first gate computation hit an
  OOM kill (exit -9 run, 0 tests) and showed G2.3 FAIL; it fails safe (no false PASS). The final evidence above is a
  single clean, complete, stable run. Proposed: test-engineer fixes A6-1 and A6-3 as the first Phase 3 task.
- A6-2 / A9-3: machine.lock shared mode with 7 GB WSL RAM (kelpstep ~3.3 GB; two OOM kills in dmesg); no quiescence
  rule for VERIFY / GATE (conductor wrote files during VERIFY, P-8 repeat). Infra (human): memory budget or exclusive
  lock for heavy suites, .wslconfig memory; ORCHESTRA v0.4 quiescence rule.
- Test coverage gaps for Phase 3 (minor): A1-1 no fastmath/FMA probe test; A2-4 no K1/K2/K9 tests; A4-1 G2.1 never
  exercises a failure on W10; A4-2 NaN at OUTSIDE positions would pass; A4-3 vacuous deletion check, F5 counter missing;
  A9-1 stub-failure records do not check the failure reason (the three BUILD-time test defects slipped through).
- Code (minor): A2-1 FILE W time axis; A2-2 read_tsw stricter at row/col 0; A2-3 / A1-2 tracer room (TR3 cache, TR1
  local coordinates) needs small refactors before Phase 6; A3-1 message text.
- A7-1 common mode: every Phase 2 reference is KELP (fork ported from KELP); independent checks come in Phase 3 (G3.2b
  analytic, R-001, R-006).
- A9-2 Co-Authored-By trailers in 19 of 31 Phase 2 commits (engineer and earlier conductor commits) contrary to
  CLAUDE.md; the harness's attribution reminder conflicts with CLAUDE.md.

## Issues carried forward (owner, phase)
1. A6-1, A6-3, A9-1 check.py evidence (test-engineer, Phase 3 first task).
2. A1-1, A2-4, A4-1..A4-3 tests (test-engineer, Phase 3 contract step).
3. OPEN-30, OPEN-31 (human now; then architect + engineers, Phase 3).
4. A2-1, A2-2, A3-1 (integration, Phase 3); A1-2, A2-3 tracer room (Phase 4 contract step, TR5).
5. R-009 knife-edge S3 on the GPU; A1-3 AVX-512 libm parity; A8-3 cache memory and exact-nearest search on the GPU (Phase 4).
6. PL-1 W comparison figures (before Phase 6).
7. Infra (human): memory / lock policy, quiescence rule, Co-Authored-By policy, remove oracle/_search_copy.tmp.

## Decisions made (DECISIONS.md)
D-048..D-054 (human), D-055 (clarif.), D-056 (S3 search), D-057 (human), D-058..D-061 (conductor / clarif.),
D-062, D-063 (test defects fixed during BUILD), D-064 (clarif. P2-T1f), D-065 (P2-B3 not spawned), OPEN-30, OPEN-31.

## Questions for the human (checkpoint 3)
1. Gate: approve Phase 2 as PASS-WITH-ISSUES? Recommended: yes; conductor then tags gate-P2 at the approved commit.
2. Ratify the conductor-approved items: clarifications D-055, D-058, D-059, D-060, D-061, D-064; test fixes D-062, D-063;
   D-065. Recommended: ratify all (each changes no number, tolerance, gate or expected outcome; audit A5-1 notes D-064
   items 2 and 4 add behaviour no test pins yet: tests in Phase 3).
3. OPEN-30 (dt_to_next < dt: KELP falls back to a steady step and warns; the fork raises mid-run). Recommended (a):
   refuse at run setup (K3) unless dt divides the record spacing and the start lies on the dt grid of a snapshot.
4. OPEN-31, corrected by the audit (A8-2): a NaN / inf start written by a user kernel makes kelp_rk4_step raise
   (scipy cKDTree "'x' must be finite") for the whole call, aborting the run for all particles. Recommended: the step
   treats a non-finite start as in no element (OUTSIDE / INTERPOLATION_FAILED for that particle only), contract text +
   test in the Phase 3 contract step.
5. Infra: (a) memory policy for test runs on 7 GB (exclusive machine lock for kelpstep and gates, or more WSL memory);
   (b) Co-Authored-By: CLAUDE.md says avoid; the harness reminder asks for it; which wins for agents?
   (c) remove oracle/_search_copy.tmp.
6. Next phase: Phase 3 (run loop and storage) in a fresh conductor session, first task check.py A6-1/A6-3/A9-1.
