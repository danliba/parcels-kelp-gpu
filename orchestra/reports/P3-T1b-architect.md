# P3-T1b — architect — Phase 3 contract part B (DRAFT, pending human checkpoint 1)
Cost: 157,559 tokens, 121 tool uses, 25.7 min.
Conductor checks: gates.yaml and tolerances.yaml parse; no existing YAML line removed (additions only); all five
interface modules import (parcels.kelp.io now 15 names); gpu/step and kelp/run interfaces code unchanged by AST;
MERGE_SPEC deletions are dated amendments of existing rows (S2, S12, I4, T4, PK4, K3, K5, K7, C6, F3, F5, U4 and
header text). Expected tests-manifest mismatch: MERGE_SPEC.md, gates.yaml, tolerances.yaml (re-freeze after approval).

## Rows (MERGE_SPEC.md)
- v1.38 OPEN-40..46 :1631-1644; v1.39 output O1-O14 :1646-1679 (O14 amends I4); v1.40 status counts SC1-SC7
  :1681-1699 (SC6 NaN rule, A4-2); v1.41 audit rows AU1-AU8 :1701-1718; v1.42 interfaces :1720; v1.43 fixtures F-M,
  F-A, F-O :1737-1781; v1.44 test map, gate map, BUILD split :1783 onward. D-072 pending (DECISIONS :788).
- gates.yaml: suites :154/:160 (runloop, output heavy), P3 :521, P3a :611. tolerances.yaml: P3 :1501, P3a :1901.

## OPEN items (architect recommends (a) for all)
- OPEN-40 output format: (a) stock Parquet (I4, G3.2a, G5.3 read as Parquet columns/metadata); (b) fork zarr; (c) both.
- OPEN-41 extras: (a) fork ParticleFile adds int8 kelp_status/failure_reason + fork metadata on the KELP path only; (b) also parcels_fork_commit on stock-path files; (c) user pclass Variables; (d) sidecar file.
- OPEN-42 unreleased particles' rows: (a) stock row selection (first row at release time, codes (4, 0)); (b) KELP layout, all particles every write.
- OPEN-43 KELP reference for G3.2b: (a) F-E through execute + new multi-step F-M; (b) F-E only; (c) F-M only.
- OPEN-44 interior analytic case: (a) new spherical synthetic NEMO case F-A (closed form, stock and KELP runs); (b) p0 planar goldens (KELP path cannot run them); (c) W10 interior vs stock golden (R report only).
- OPEN-45 audit tests: (a) new group P3a; (b) into closed P2/P2a gates; (c) into G3.x.
- OPEN-46 F5 build counter: (a) bound accessor kelp_record_builds, exact gate; (b) leave F5 informative.

## D-054 clarification
v1.26 F3: "W file time axis equals the fieldset's" = decoded record times equal element by element (A2-1); code fix AU6.

## Gate map
G3.1 runloop (SL rows, R30); G3.2a output (O rows); G3.2b output (SC rows, R31); G3.2c R gate (reported numbers,
orchestra/reports/P3-G3.2c-reported.md; new, optional); G3.3 runloop (CK rows). P3a: G0.1a (E1-E5), G0.6a (MP),
G1.1b (AU7, AU8), G2.1a (AU1, AU4, AU6), G2.2a (AU5), G2.3a (AU2). Order: gates P3a, then P3, G3.2c judged.
Tolerances exact except F-E positions 1e-6 m (as P2.G2.2) and F-A vs closed form 1e-5 m horizontal / 1e-6 m vertical.

## BUILD split
P3-T2 test-engineer check.py E1-E6 + MP1-MP6 (first; parallel with P3-T3) · P3-T3 oracle-keeper F-M, F-A, F-O ·
P3-T4 test-engineer runloop/output suites + P3a files, freeze · P3-B1 numerics R31 in _cpu.py · P3-B2a integration
_io.py, _run.py (R30, SL2-5, SL11-12, AU4, AU6-8), particleset/particlefile output · P3-B2b integration checkpoint
CK1-13 · P3-B3 integration end-to-end (only if needed).

## Fixtures
F-M ~/data/golden/p3/kelp_multistep (KELP run_tracking W10 10 d, 2000 particles released days 0-4, seed 20131101);
F-A ~/data/golden/p3/analytic_sphere (synthetic 60x30 1/12 deg, 5 levels, uniform u0, closed form + stock + KELP);
F-O ~/data/golden/p3/parcels_schema (stock float64 Particle + float32 age). Reused: p0/parcels/short_1k_1d, p2/kelp_edge.
