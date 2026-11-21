# P1-T1d Contract v1 amendment: Fix_W's own z (cell 13) — architect (opus, high), main checkout   [D-045]
Context: P1-T2 (orchestra/reports/P1-T2-oracle-keeper.md, "OPEN-4 answers") found that Fix_W cell 13 uses
z = -depthw_ps (cell 7: ds_W.assign_coords(z=-depthw_ps, H=H_bottom)), where depthw_ps (cell 5) is the per-column,
per-interface depth = cumsum of e3t_full over z, shifted by one (z=1), fillna 0, on the raw mbathy (partial cell included),
not the W file's 1-D depthw that MERGE_SPEC v1.5 W6 and the fixw_reproduce stub assume. Consequences found by P1-T2:
depthw_ps[mbathy] == H_bottom bitwise at all 121,997 wet columns (same sequential float64 sum), so Fix_W's floor value is
exactly 0 and W_fixed(floor) = raw W (= 0 there); W_fixed and W_eta are NaN below the floor (k > mbathy_raw) and on land
columns (0/0); H_bottom's sum order is sequential left to right (single chunk). D-042 approved "reproduce Fix_W as
written"; this amendment makes the contract say what the notebook actually does.
Edit (text and the one stub; change-log line "P1-T1d, reason D-045" in each file):
1. MERGE_SPEC v1.5: W6 (Fix_W reproduction uses d = depthw_ps from cells 4-5 on mbathy_raw, H = H_bottom; floor value
   exactly 0 by construction as found, still reported not gated per D-042), the "Fix_W floor interface" paragraph
   (replace the depthw-based statement by the finding), v1.7 L4 / v1.9 if they mention depthw for the reproduction or
   claim "no NaN" (state: NaN below the floor and on land in W_fixed/W_eta, as written; comparisons at wet points only);
   v1.9 note that w_vd f4 corresponds to KELP's velocity_float32=True reader while u, v, w_cont are identical to the
   default reader (P1-T2 observation).
2. src/parcels/gpu/interfaces.py: fixw_reproduce takes the notebook's per-column depth instead of the 1-D depthw
   (e.g. depthw_ps (50, ny, nx) float64, or computes it from e3t_1d, e3t_ps, mbathy_raw like fixw_h_bottom; choose one,
   state the exact operation order of cells 4-5 and 7, 10-14, 18-19 and the NaN behaviour); fixw_h_bottom docstring:
   sum order sequential left to right (as found), drop the "1 float32 ulp allowed" remark only if the tolerance text
   does not depend on it (do not change the tolerance number).
3. tolerances.yaml P1.G1.4 fixw_reproduction_day and P4b.G1.4b: reason/quantity text only (depthw_ps; wet points
   k < mbathy_raw incl. k = 0; floor reported). No abs, rel, metric, subset or horizon change.
4. MERGE_SPEC v1.0 OPEN table: OPEN-4 resolution note "z = -depthw_ps (P1-T2), D-045".
Do not edit orchestra/DECISIONS.md (conductor writes D-045). Do not change any number, gate, suite or prefix; if you
believe one must change, stop and report it as OPEN.
Files to read: orchestra/reports/P1-T2-oracle-keeper.md; /home/danliba/data/golden/p1/fixw/PROVENANCE.json (cell
sources); orchestra/contracts/MERGE_SPEC.md v1.0, v1.5, v1.7, v1.9; tolerances.yaml P1.G1.4 and P4b;
src/parcels/gpu/interfaces.py; oracle/fixw_mesh.py.
Files you may write: orchestra/contracts/{MERGE_SPEC.md,tolerances.yaml}; src/parcels/gpu/interfaces.py.
Tests that must pass: none (no Bash); YAML stays valid. Attempt budget: one session. Dependencies: P1-T2 done.
Report path: final message -> orchestra/reports/P1-T1d-architect.md: every changed text/signature, new stub signature,
inputs changed for the test-engineer.
