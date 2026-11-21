# P1-T1c Contract v1: fold in the human's approval — architect (opus, high)
Brief: briefs/P1-T1c-architect-contract-v1-approved.md · Main checkout · Commits: none (contract committed at end of step 3)
Cost: 220,531 tokens, 126 tool uses, 646 s (rerun; conductor, from agent usage). First session ended on an expired
login with no edits (usage not returned).
## Result
PASS — items 1-6 done; no number, gate, kind, suite, test prefix, gpu flag, report path or signature changed.
Conductor checks: YAML parses (tolerances version "contract v1, approved 2026-11-21 (D-042)"); gates P0/P1/P2b/P4b
unchanged in ids, kinds, suites, prefixes; stubs import; remaining "DRAFT"/"pending" strings are change-log history only.
## What changed
1. Draft marks removed in MERGE_SPEC.md, tolerances.yaml (23 status lines), gates.yaml, both interfaces.py.
2. Resolution columns in v1.0 / v1.11: as recommended except OPEN-4 (below), OPEN-10 = (b) proxy, OPEN-14 = (A);
   OPEN-16 resolved (float64 golden).
3. OPEN-4: v1.5 W1/W5/W6 state the true floor H = zw[nlev-1] + e3b (partial bottom cell); seam W == 0 at k >= nlev in
   every option; Fix_W reproduction as written, floor reported. tolerances P1.G1.4 surface_and_floor_zero gates the
   fork's output and adds exact checks (column_depth == zw[nlev-1] + e3b; interface_depth d[k] == zw[k] for k < nlev,
   d[nlev] == H; w_at_seam(...)[k >= nlev] == 0 for all 4 combinations; partial_bottom columns counted separately);
   fixw_reproduction_day: floor values reported (count non-zero, median, max), not gated. NEW behaviour:
   surface_fix (and w_at_seam FIXW) raises ValueError if d[nlev] != H or d[0] != 0 at a wet column (D-044).
4. OPEN-14 (A) normative in v1.17 M4/M7/M8 (libdevice float64, no fast intrinsics; PTX check for cos/sin/lg2/ex2
   .approx added as a test idea for G4.3; revisit only in Phase 8 tuning).
5. OPEN-10: G1.3 proxy = coastal surface T columns with vosaline < 34.0 PSU at W10 record 0, labelled
   "river-mouth proxy (coastal, vosaline < 34.0 PSU, record 0)", with the column count.
6. OPEN-15: P2.G2.1 per_step reason states it amends D-020/D-021 for per-step separation and codes on the edge sets.
## Inputs changed for step 3
Test-engineer: test_g14_surface_floor checks as in item 3 (+ fixw_reproduce at k = 0 only); test_g14_linear uses
interface_depth / column_depth as d, H; test_g14_fixw_day reports floor values ungated; optional ValueError test for
surface_fix; G1.3 proxy label. Oracle-keeper: record cell 13's z (depthw expected; else a finding); keep Fix_W floor values
as computed; no new KELP golden for G2.1.
## Contract issues
none
## Out of scope, noticed
Did not add a DECISIONS entry for the surface_fix precondition (brief forbade DECISIONS edits); conductor wrote D-044.
