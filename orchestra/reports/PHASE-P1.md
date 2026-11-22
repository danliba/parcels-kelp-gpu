# Phase 1 — Conversion layer and W: PASS-WITH-ISSUES (proposed; human decides at checkpoint 3)
Date 2026-11-21 .. 2026-11-22 · Gate commit 6d0324d8 (main) · Cost 1,998,025 subagent tokens recorded (P1-A lost on the
full disk without usage, and the first P1-T1c session (expired login): not counted; conductor not counted)
Agents and models: architect (opus, high) · test-engineer (sonnet, medium) · oracle-keeper (sonnet, medium) ·
integration-engineer (sonnet, medium) · numerics-engineer (sonnet, high; no Opus escalation needed) · data-clerk
(haiku, low) · gate-auditor (opus, high) · conductor (opus, medium).

## Gate table (generated: PHASE-P1.generated.md)
| Gate | Kind | Result | Evidence |
|---|---|---|---|
| G1.1 | P | PASS | conversion @ 6d0324d8c8 (87/87) |
| G1.2 | P | PASS | data @ 6d0324d8c8 (35/35; G1.2 is gated through G0.5 / G0.5b, D-030) |
| G1.3 | R | REPORT | orchestra/reports/P1-G1.3-w-comparison.md (+ .json) — judged below |
| G1.4 | P | PASS | wfield @ 6d0324d8c8 (29/29) |
| G1.5 | R | REPORT | orchestra/reports/P1-G1.5-mercator.md (+ .json) — judged below: **yes** |
Gate file: ~/.orchestra-results/gates-P1-6d0324d8c8.json. `check.py gates P1` was run on a clean tree, with no
PYTEST_* or ORCHESTRA_* overrides and manifests OK before the run. It re-ran conversion, data and wfield at the gate
commit; the code is identical to VERIFY (fce05fe0).

## Numbers
- Suites at 6d0324d8 (gate run): conversion 87 passed in 13.9 s, data 35 in 243.7 s (53 s at VERIFY; cold cache,
  no change), wfield 29 in 44.6 s. VERIFY at fce05fe0: harness 52/52, mesh 13/13. G0.1 warm times on ext4: harness
  16.1 s, data 8.1 s, mesh 4.6 s against the 60 s limit, so P0 issue I2-5 (49 s on /mnt/t) is resolved by the move.
- Stub failures before BUILD: 87/87 conversion and 29/29 wfield failed on the stubs. The auditor re-ran the frozen
  tests on an exported stub tree: all fail with NotImplementedError, none skip.
- Audit mutation check: a one-ulp change in a fixture fails 4 conversion and 3 wfield tests. 11 of 15 code mutants are
  caught; the 4 survivors are I2-1 and I2-2.
- Attempts (generated table): no task exhausted its budget. P1-T3 had 5 failing runs (2 signatures) while it wrote
  the tests. P1-T5 ran 22/29 in its worktree because 7 tests need P1-T4's decode_land; it was 29/29 after the merge.
- Cost per task (tokens): T0 69,241 · T1 201,305 (maxTurns, nothing written; D-026) · T1a 151,279 · T1b 135,762 ·
  T1c 220,531 · T1d 115,621 · T1e 187,344 · T2 90,868 · T3 244,858 · T3b 31,427 · T4 85,430 · T5 84,859 ·
  T6 91,566 · T7 15,865 · V 14,161 · W0 9,444 + 9,206 (rerun) · audit P1-A2 239,258 (P1-A: not returned).

## What was built
- Contract v1 (orchestra/contracts/MERGE_SPEC.md v1.1–v1.21, tolerances.yaml P1/P2/P4/P4b, gates.yaml), interface
  stubs src/parcels/{kelp,gpu}/interfaces.py with explicit binding (D-046).
- src/parcels/kelp/_conversion.py (P1-T4): layout detection, F-point nodes, index mapping, partial cells from the
  derived mesh, land decoding (L1–L4 incl. north-edge rule), face fluxes and cell volumes, exact against KELP's reader.
- src/parcels/gpu/_wfield.py (P1-T5): continuity W (KELP order), column depth / interface depth (true floor),
  surface_fix, Fix_W reproduction as written, w_at_seam with the four W7 combinations.
- tests/check.py evidence rules (P1-T0; P0 audit I4-1/I4-2 closed); tests/contract/{conversion,wfield} (116 tests).
- ~/data/golden/p1 fixtures (KELP-reader arrays, KELP continuity W, Fix_W day) and oracle/fixture_*.py.
- tools/report_g13_w.py, tools/report_g15_mercator.py (P1-T6); outputs in ~/data/derived/p1/reports (P1-T7).

## Report gates: findings and proposed decisions
**G1.3, continuity W vs GLORYS W.** Continuity W (a) and GLORYS vovecrtz (b) agree to the precision of the file
almost everywhere. Over all 5.46 M wet interfaces at record 0: median |a−b| 6.7e-11 m/s, p95 2.9e-10 m/s, corr 1.0000,
p95/rms(b) 3.7e-6. The values are the same at every depth below 60 m and over the slope, the deep ocean and the
river-mouth proxy (88 columns, p95 1.8e-11), and they hold for every record 0–10. GLORYS W is therefore continuity W on
the same mesh, to float rounding.
- The only large differences, up to 4.8e-4 m/s at k ≤ 18, are at local (j 111–117, i 371). Those are the cells just
  west of the 7 rule-4 cells that the test crop made land (D-011). GLORYS W still carries the flux through the face
  that the derived mesh closed. This is an artefact of the test crop, not of the method. The same cells give the max
  surface residual and the max top-layer/shelf difference.
- Surface residual: the median of w[0] is 9e-8 m/s, outside those cells, about the size of GLORYS's own W(0) (rms 1.3e-7).
- Consequences of the four W7 combinations (audit I7-2; numbers in report section 6, record 0):
  - (continuity, residual), KELP: non-divergent on the fork's mesh to 1e-18. It is the only combination G2 parity can
    test. It needs no W file in the ring (one 3-D field fewer to stream and keep in VRAM in Phases 4–5). w[0] is the
    small residual, which particles at the surface see as KELP's surface handling.
  - (file, fixw), your W_YYYY-MMfc.nc practice: w[0] = 0 exactly, but it adds cell divergence (p95 1.1e-8, max 5.3e-5
    m/s). It needs W streamed and a per-column correction.
  - (file, residual), stock Parcels: equals continuity to 1e-10 except at the crop artefact. It needs W streamed.
  - (continuity, fixw), new: w[0] = 0 without the W file; cell divergence like (file, fixw).
- **Proposed:** production default `w_source = continuity`, `w_surface = residual`, the KELP combination. On this data it
  is indistinguishable from GLORYS W, it is exactly non-divergent, and it saves the W stream. If you want w[0] = 0 at
  the surface as in your Fix_W practice, (continuity, fixw) gives that without reading W. Re-run the G1.3 report once
  real forcing arrives (MERGE_SPEC v1.5 W8 needs your choice before the Phase 2 run config refuses keyless configs).
  Your decision.

**G1.5, Mercator regularity: yes.** m1 = 0 (F and T longitudes are constant per column and latitudes constant per row,
bit for bit). The largest relative deviation is m2 = 9.2e-5 (dlam spread, at (0, 0)), against the OPEN-9 threshold
1e-4. m3 is 6.2e-5 and m4 is 3.1e-5. The verdict holds, with a margin of about 9 % on m2. Proposed: accept "yes" for
the Peru box; any analytic-index cell search (Phase 2/4) must still fall back to, or be checked against, the general
search, because the margin is thin and real forcing could use another crop.

**Audit (orchestra/reports/P1-AUDIT.md): PASS-WITH-ISSUES, 0 blocker, 2 major, 12 minor.** My judgement on each:
- I2-1 (major): w_at_seam(FIXW) is not tested at interior interfaces. The current code is correct; this is a gap in
  the contract and the tests. Proposed: an architect amendment (w_at_seam(FIXW) == surface_fix bitwise at every point)
  plus a test-engineer test and re-freeze, before Phase 2 uses w_at_seam. This is a contract change, so it needs your
  approval.
- I3-1 (major, process): D-044, D-045 and D-046 item 2 were contract amendments after D-042 that I approved myself.
  None changed a number or a gate, but section 10 item 1 says every contract change is yours. Please ratify them (or
  reject them):
  - D-044: surface_fix refuses a non-true floor.
  - D-045: the Fix_W reproduction uses the notebook's z = −depthw_ps (signature change of fixw_reproduce).
  - D-046 item 2: north-edge V NaN decodes to 0 as KELP does, and is counted.
  From Phase 2 on I will stop at every amendment, including ones I judge consequential only.
- I8-1: D-043 extended your p0 golden delegation (D-014) to the p1 fixtures. Please confirm. The audit checked the
  fixtures (unmodified KELP, verified against wheel RECORD hashes; Fix_W as written).
- I7-1: fixed by the conductor. The G1.3/G1.5 JSON files are now next to the .md in orchestra/reports; their sha256
  equals the P1-T7 record. The PNGs stay in ~/data/derived/p1/reports (5 MB).
- I7-2: answered by the W7 consequences above.
- I8-3 (guard, yours): one `sed -i` on a relative src/ path inside the auditor's scratch copy was not blocked. No
  repository file was affected and manifests are OK. Please review how guard.py handles `sed -i` targets and relative
  paths after `cd`.
- The other minor issues are carried forward below.

## Issues carried forward (owner, phase)
- I2-1 w_at_seam(FIXW) interior test (architect + test-engineer, start of Phase 2, needs approval).
- I2-2 pin the L3 north-edge exception to V; a test for U/other edges (test-engineer, Phase 2 refreeze).
- I6-1 refuse packed forcing (int16 + scale/offset) and I6-2 refuse or widen float32 inputs to w_from_continuity /
  surface_fix (v1.17 M3) (architect, Phase 2 contract).
- I1-1 stale L3 text and docstring (architect, next amendment); I1-2 KELP BSD-3 notice in _conversion.py
  (integration-engineer, Phase 2; you judge the licence point).
- I4-1 env and data fingerprint in gate evidence (test-engineer, Phase 2); I5-1 script hashes in fixture provenance
  (oracle-keeper, next fixtures); I8-2 gates.yaml G1.4 note on the decode_land dependency (architect, text only).
- G1.3 report re-run on real forcing; G1.4b one-month Fix_W after the Phase 4 gate (D-027).
- From P0: I2-6 golden-content test before G2.1 (test-engineer, Phase 2); R-007 grid-edge search errors (G2.2);
  P-1 G0.3/G0.4p in P2b; P-4 guard selftest case for 8b6f3998 (yours).
- Stale worktrees: three merged P1 worktrees and a P0 branch (removal is yours).

## Decisions made (DECISIONS.md)
D-025..D-047. Test-data decisions (one line each, D-010): D-043 p1 fixtures approved by the conductor's sanity check.
Conductor contract-consistency decisions awaiting your ratification: D-044, D-045, D-046 item 2 (above). D-047: Phase 1
gate proposed PASS-WITH-ISSUES; I7-1 JSON placement fixed.

## Proposed next phase and questions for the human
1. Approve the Phase 1 gate (PASS-WITH-ISSUES). On approval I tag gate-P1 at this report's commit.
2. Choose the production W default (G1.3): proposed continuity + residual; alternative continuity + fixw.
3. G1.5: accept "Mercator regular: yes" for the Peru box, with the general-search fallback rule.
4. Ratify D-044, D-045, D-046 item 2 (I3-1), and confirm D-043 (I8-1).
5. Approve the I2-1 contract amendment and test as the first Phase 2 task, together with the Phase 2 contract items
   I6-1, I6-2 and I2-2.
6. Yours: review the guard (I8-3); remove the stale worktrees.
Then Phase 2 (KELP step inside Parcels, CPU) in a fresh conductor session. That is the end of your shortest path to
a working Parcels+KELP CPU run.
