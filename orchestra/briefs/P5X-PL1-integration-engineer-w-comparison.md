# Brief P5X-PL1 — integration-engineer: W from file vs W from continuity (PL-1), analysis only

Decision: D-242 (human, 2026-12-13). Runs after P5X-P3 step B has finished (one heavy job at a time).

## Goal
Compare, for October 2013 over the Peru box, on the **native C-grid** (W at the w-points of T cells; no regridding,
no interpolation), these four W fields, all **positive down**, built with the fork's own `w_at_seam`:
1. FILE + RESIDUAL = W from the GLORYS/NEMO file (`vovecrtz`, negated), no surface correction;
2. FILE + FIXW = file W with the surface correction;
3. CONTINUITY + RESIDUAL = W from horizontal divergence, no surface correction;
4. CONTINUITY + FIXW = W from divergence with the surface correction (production default, MERGE_SPEC W8).

Report differences: (A) 3 − 1 (continuity vs file, both uncorrected); (B) 4 − 2 (both corrected); (C) 4 − 1
(production W vs the file's original W).

**Where:** vertical profiles at about 10 wet T columns, plus one cross-shore section.
- **Profile points:** at least 2 coastal-upwelling columns (first wet columns off the coast, e.g. near 5°S, 9°S, 14°S),
  2 at the shelf break (around the 200 m isobath), 2 offshore (deep water, e.g. near 85°W), and one each in the far
  north and far south of the box (e.g. near 3°S and near 27°S).
- Pick each point from the mesh (`mbathy`/`nlev`, depth) and list its (j, i), lon, lat and floor depth H.
- **Cross-shore section:** one zonal section, e.g. near 12°S, from the coast to about 85°W.

**Time:** the October 2013 monthly mean (31 daily records). For each profile also give the day-by-day RMS difference
range (min, median, max over the 31 days), so a single day cannot hide a disagreement.

**Per profile (for A, B and C), at wet interfaces only (k < nlev):**
- the amplitude of each field: max |W|, the depth of that maximum, and its sign;
- the RMS difference, in m/s and m/day;
- the RMS difference relative to the RMS of the reference field;
- the number of wet levels where the two fields have opposite sign, counting only levels where both |W| exceed 1 % of the
  profile's max |W|.

The last item is a count, not a correlation. **No correlation statistics of any kind.**

**Vertical structure:** describe, for each profile:
- the depths of the sign changes;
- whether the extrema sit at the same depths;
- the near-surface (top 5 levels) and near-floor (bottom 3 wet levels) behaviour, with and without the correction.

**Figures (PNG):**
- one panel per profile, depth on the y axis (downward), all 4 fields overlaid;
- the section, as 4 panels (one per field) plus panels for the differences (A) and (C), on a shared colour scale;
- a map of the box with the profile points and the section line.

**Fatal check (human's rule):** if the profiles do not clearly follow each other in shape and sign, the conductor stops
and tells the human. Finish the analysis and figures anyway; they are the evidence. In the report, list per profile
"follows in shape and sign: yes / no / unclear", with the facts behind it. Do not soften this.

## Files to read
- `src/parcels/gpu/_wfield.py`:
  - `w_from_continuity` l. 197;
  - `column_depth` l. 225, `interface_depth` l. 240;
  - `surface_fix` l. 249;
  - `w_at_seam` l. 407.
- `src/parcels/gpu/interfaces.py` l. 151, 186, 274 (public entry points).
- `parcels.kelp.interfaces.face_fluxes`, `face_velocities` (how fluxes are built from U, V and the mesh).
- `tools/report_g13_w.py`. Reuse its loading and its `combos` logic, l. 255, 322-324, 345-346. It is hard-coded to the
  w10 window at l. 211, so do not run it as is; import from it or copy its logic into your own script.
- `tools/p0_common.py` l. 27-30 (mesh and forcing paths; stem "m31").
- `orchestra/contracts/MERGE_SPEC.md`:
  - l. 1222-1251 (box crop rule);
  - l. 1347-1352 (variables);
  - l. 1498-1524 (v1.5 W rows W1-W11);
  - l. 1323 (Fix_W conflicts).
- Earlier G1.3 output for comparison: `/home/danliba/data/derived/p1/reports/P1-G1.3-*`.

**Inputs:**
- `/home/danliba/data/derived/p0/forcing/m31/PSY4V3R1_peru_1d_20131001_20131031_grid_{U,V,W}.nc`
- `/home/danliba/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc` (or the derived mesh that `report_g13_w.py` uses).

## Files you may write
Only under `/home/danliba/bench-runs/p5x-pl1-evidence/`: your analysis script(s), JSON of all numbers, PNG figures and
`PL1-report.md`. **Nothing in the repository** (no `src/`, `tests/`, `tools/`, `bench/`, contract or orchestra files).
Analysis only: do not change any code, test or contract.

## Contract sections
MERGE_SPEC v1.5 W rows W1-W8 (sign, true floor, continuity, file, residual, fixw, d / H, four combinations, defaults),
section 3 box rule. If the contract and the code disagree, report it under "Contract issues"; do not fix it.

## Tests that must pass
None. This is a report task: there is no gate and no test change. Sanity checks you must run and report:
- FILE + RESIDUAL equals −vovecrtz at wet levels;
- w = 0 at k ≥ nlev in all 4 fields;
- the FIXW fields are 0 at the surface and at the floor.

## How to run
- Run every Python command as `orchestra/bin/run python <script> ...` from `/home/danliba/parcels-gpu`.
- One simple command per Bash call: no pipes, heredocs, `cd`, `&&` or redirection. Write files with the Write tool.
- Keep peak memory under 4 GB (process day by day if needed; WSL limit 10 GB).
- Do not take the perf locks. Do not run while another heavy job is running; the conductor starts you when the machine
  is free.

## Attempt budget
5 failing runs of the analysis script with the same error, then write a diagnosis and stop. Wall time ≤ 2 h.

## Dependencies
main at the current head (W code merged since Phase 1; no new merge needed).

## Out of scope
- Any change to how the fork computes W.
- Regridding to A-grid or any interpolation.
- Correlation statistics.
- Other months.
- Runs of KELP, WY GPU (comparison) or stock Parcels.

## Report
Return your task report (ORCHESTRA section 8 template) as your final message, including a summary table per profile and
the fatal-check list. The conductor saves it as `orchestra/reports/P5X-PL1-integration-engineer.md`. Also leave
`PL1-report.md` and all figures in the evidence directory.
