# Phase 0 — Oracles, data and test harness: PASS-WITH-ISSUES
Date 2026-11-20 · Duration one working day (4aa36e2e .. 8858c86e) · Cost 1,649,224 subagent tokens (conductor not counted)
Agents and models: architect (opus, high) · test-engineer (sonnet, medium) · oracle-keeper (sonnet, medium) ·
integration-engineer (sonnet, medium) · data-clerk (haiku, low) · gate-auditor (opus, high) · conductor (opus).

## Gate table (generated: PHASE-P0.generated.md)
| Gate | Kind | Result | Evidence |
|---|---|---|---|
| G0.1 | P | PASS | harness @ 8858c86e74 |
| G0.2 | P | PASS | data @ 8858c86e74 |
| G0.4 | P | PASS | harness @ 8858c86e74 (automated part; probe part G0.4p deferred to P2b) |
| G0.5 | P | PASS | data @ 8858c86e74 |
| G0.5b | P | PASS | mesh @ 8858c86e74 |
| G0.6 | P | PASS | harness @ 8858c86e74 |
| G0.7 | P | PASS | harness @ 8858c86e74 |
G0.3 (benchmark baselines) and G0.4p (per-agent guard probes) are in gate group P2b (D-012), not judged now.
Gate file: ~/.orchestra-results/gates-P0-8858c86e74.json. Run on a clean tree with PYTEST_ADDOPTS and ORCHESTRA_* unset
(audit I4-1/I4-2); counts checked by hand: harness 45/45, data 35/35, mesh 13/13 (kexpr none, dataset peru).

## Numbers
- Suites at 8858c86e: harness 45 passed in 322 s, data 35 in 70 s, mesh 13 in 15 s. G0.1 warm harness 49.1 s of the 60 s
  limit (audit I2-5: little margin).
- Attempts: no task had a failing run (generated table); P0-T1 session 1 hit maxTurns 60, P0-A hit maxTurns 40.
- Derived data (~/data/derived/p0, 5.8 GB, 16 files): Peru crop 390 x 373 (0-based ys 1117..1506, xs 2232..2604);
  R = 7 cells made land; 1882 columns at mbathy = 49 with the exact D-016 identity; forcing bit-equal to raw (31 records,
  5 variables). Max |cumsum(e3t_0) - gdepw_0| 1.06 m.
- Golden (43 files): analytic cases (18/18 conductor check); KELP and stock Parcels W10, 10k particles, dt 1200 s, RK4,
  output 4 h. KELP 10k x 10 d 142 s, all 10000 alive. Stock Parcels 51 s; 116 deletions by day 10, all grid-search
  errors on grid edges (R-007), 0 surface, 0 out of bounds (D-019 addendum counts at day 1: 0/0, day 10: 0/0).
- KELP vs stock Parcels day 10, median / p95 horizontal: main 52 m / 0.54 km, edge_surface 73 m / 0.20 km,
  edge_bottom 2.1 km / 12.6 km (stock Parcels' bottom-cell W interpolation; report only).
- Cost per task (tokens): architect r1-r5 356,681 · T1 337,373 (2 sessions) · T1b 27,877 · T1c 9,755 · T2 32,340 ·
  T3 95,125 · T5 15,921 · T6 213,598 (3 runs; 2 superseded by D-018 and D-020/D-021) · V 10,546 ·
  audit 550,008 (P0-A 216,907 lost at maxTurns; A1 193,172; A2 139,929).

## What was built
- Contract v0 (orchestra/contracts/): MERGE_SPEC "Derived mesh for KELP (Phase 0)", tolerances.yaml, gates.yaml (P0, P2b).
- tests/check.py and tests/contract/{harness,data,mesh} (93 tests, frozen in tests/MANIFEST.sha256, re-frozen for D-016).
- oracle/: fixw_mesh.py (Fix_W.ipynb cells 3-6 verbatim, D-013), analytic_cases.py, golden_{release_set,kelp,parcels,
  parcels_wcheck,sanity,provenance}.py.
- tools/ (merged P0-T3): make_kelp_mesh.py (mesh adapter, D-003), crop_glorys.py, make_piece.py, p0_provenance.py.
- Data: ~/data/derived/p0 (crop, KELP mesh, W10/M31 forcing, test piece) and ~/data/golden/p0.

## Report gates: findings and proposed decisions
No R gates in P0. Audit verdict PASS-WITH-ISSUES (orchestra/reports/P0-AUDIT.md): 0 blocker, 2 major, 20 minor.
- I4-1 (major): check.py accepts partial evidence (PYTEST_ADDOPTS -k/--deselect not recorded; gates match test files,
  not expected test ids/counts). Shown in a scratch run: G0.7 passed with 2 of 3 tests.
- I4-2 (major): check.py does not record ORCHESTRA_DERIVED/RAW/GOLDEN; 4 old results files made on a scratch copy are
  labelled dataset "peru".
Neither affected the P0 evidence: the gate run above was on full test sets, real data, clean tree. Proposed: the
test-engineer fixes both in check.py as the first Phase 1 task (record and reject those variables; gates check the
expected test ids per gate), then re-freezes the tests manifest. This changes gate mechanics, so it needs your approval.

## Issues carried forward (owner, phase)
- I4-1, I4-2 check.py evidence (test-engineer, Phase 1 first task, pending approval). I4-3 no data hash in results,
  I4-4 dirty tree yes/no only, I3-1 tests/conftest.py and pyproject pytest options outside the tests manifest
  (test-engineer, Phase 1).
- I6-1 KELP golden has no t = 0 record (60 records, 4..240 h; Parcels 61): G2.1 must match by time (architect, contract v1).
- I2-6 G0.2 checks golden presence only: add a gated golden-content test before G2.1 (test-engineer, Phase 2).
- Edge_bottom tolerance for G2.1 (architect, contract v1).
- I1-1 land = fill 9.97e36 in T/S/W, NaN in U/V: state decoding in contract v1 (architect). I1-3 "1897" -> 1882 in
  MERGE_SPEC §4 / tolerances note (architect, text only).
- I2-5 G0.1 margin 49 / 60 s (watch; any change is a tolerance question for you).
- R-001 adapter common mode stays open until G1.x; R-006 analytic tolerances (Phase 3); R-007 grid-edge search errors
  (Phase 2, status codes G2.2).
- P-2 worktrees start from upstream 6befcc70 instead of main (infra, human, before Phase 1 engineering tasks); the P0-T3
  worktree is still present (removal is a delete; yours).
- P-1 G0.4p probes and G0.3 baselines in P2b; P-4 guard has no selftest case for 8b6f3998 (infra, human).
- Minor, no action now: I1-2, I2-1..I2-4, I5-1, I5-2, P-3 (P0-V continued past an untracked brief; evidence unaffected),
  P-5 (stale STATUS text, fixed).

## Decisions made (DECISIONS.md)
D-001..D-024. Test-data decisions (one line each, D-010):
- D-011 east edge: 7 coastal cells in the last column made land, permanently.
- D-014 golden not chattr'd; manifest is the protection; conductor's sanity check approves golden.
- D-017 piece carries rule-4 attributes; T5 re-hashes raw inputs.
- D-020/D-021 golden release set: open ocean deeper than 350 m, >= 24 cells (~2°) from every Peru-crop edge;
  9000 at 300 m + 500 at 10 m + 500 at D - 10 m; output every 4 h.
Other: D-002 real days, D-004 OceanTracker dropped, D-012 Phase 0 trimmed, D-016 deepest-level identity, D-018 dt 20 min,
D-019 stock Parcels reads W from file, D-022 delete-on-error with logged deletions, D-023 audit split, D-024 D-015 lifted.

## Proposed next phase and questions for the human
1. Approve the Phase 0 gate (PASS-WITH-ISSUES). On approval I tag gate-P0 at this report's commit.
2. Approve the check.py evidence fix (I4-1/I4-2) as the first Phase 1 test-engineer task, with a tests re-freeze.
3. Worktree base (P-2): fix the worktree creation to branch from local main before Phase 1 engineering tasks
   (infra; yours).
4. Optional: remove the stale P0-T3 worktree and orchestra_bootstrap_v031.zip (deletes; yours).
Then Phase 1 in a fresh conductor session (ORCHESTRA.md section 5), starting with the contract-v1 step: contract v1
picks up I1-1, I1-3, I6-1 and the edge_bottom question.
