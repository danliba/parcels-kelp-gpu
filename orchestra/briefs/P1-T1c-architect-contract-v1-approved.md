# P1-T1c Contract v1: fold in the human's approval — architect (opus, high), main checkout   [D-042]
Goal: turn the approved draft into contract v1 (final). Edit only what the approval requires:
1. Remove every "draft, pending human (checkpoint 1)" / "-- DRAFT" mark in MERGE_SPEC.md, tolerances.yaml and gates.yaml;
   status "contract v1, approved 2026-11-21 (D-042)". Change-log line in each file.
2. OPEN tables (MERGE_SPEC v1.0 and v1.11): add a "Resolution" column: as recommended, except as below; OPEN-16 resolved
   (conductor check: ~/data/golden/p0/kelp/w10_10k/kelp_traj.nc stores lon, lat, z as float64; no new golden).
3. OPEN-4 (human): reproduce Fix_W as written; compare at wet W points only; report floor values without gating them.
   AND: the intended behaviour, and the fork's, is W = 0 at the true floor including partial cells. Make the contract say
   this unambiguously: the fork's surface fix (src/parcels/gpu/interfaces.py surface_fix / w_at_seam) uses the true
   column depth (partial bottom cell from the derived mesh) so that W = 0 exactly at the true floor; G1.4
   surface_and_floor_zero applies to the fork's output; fixw_reproduction_day applies to the Fix_W-as-written oracle
   output at wet points, floor values reported. If the stubs' docstrings or signatures say otherwise, fix them (you own
   interfaces.py). Check G1.4 correction_linear for consistency with this.
4. OPEN-14 (human): option (A) is the contract (fastmath off; FMA contraction off on the GPU, proven by the probe kernel
   and a PTX scan for fma/mad; IEEE div/sqrt; libdevice transcendentals); "revisit only in tuning" (Phase 8). Remove the
   alternatives from normative text (keep them in the OPEN table history).
5. OPEN-10 (human): G1.3 uses the labelled salinity proxy (coastal surface cells, vosaline < 34.0 PSU, record 0).
6. OPEN-15 amends D-020/D-021 for per-step and codes on the edge sets: state it in tolerances.yaml P2 G2.1 reason.
Do not change any number, gate, suite or file prefix beyond what items 3-6 require; list every such change in the report.
Do not edit orchestra/DECISIONS.md (the conductor already set D-027..D-041 to approved and wrote D-042/D-043).
Files to read: orchestra/DECISIONS.md D-027..D-043; orchestra/reports/P1-T1a-architect.md, P1-T1b-architect.md;
orchestra/contracts/{MERGE_SPEC.md,tolerances.yaml,gates.yaml}; src/parcels/gpu/interfaces.py,
src/parcels/kelp/interfaces.py.
Files you may write: orchestra/contracts/{MERGE_SPEC.md,tolerances.yaml,gates.yaml}; src/parcels/{kelp,gpu}/interfaces.py.
Tests that must pass: none (no Bash); YAML must stay valid (the conductor parses it). Attempt budget: one session
(maxTurns 120). Dependencies: D-042. Out of scope: anything not in items 1-6.
Report path: final message -> orchestra/reports/P1-T1c-architect.md (conductor saves): changes per item, any number or
signature changed, inputs for the oracle-keeper and test-engineer briefs that changed since P1-T1a/b.
