# Brief P5X-PL1 — integration-engineer: W from file vs continuity vs KELP, residual vs surface correction (PL-1 extended)

Decision: D-243 (human, 2026-12-13). It replaces D-242's PL-1 wording.

Do not assume that anything is wrong: neither the fork's surface correction nor KELP's residual. Investigate and explain.
This is analysis only. Run it after P5X-P3 step B has finished (one heavy job at a time).

## Goal
For October 2013 over the Peru box, on the **native C-grid** (W at the w-points of T cells; no regridding or
interpolation), produce the following.

### 1. The W variants (all positive down, m/s)
Fork variants, built with the fork's own `w_at_seam`:
- **F0** = file W, uncorrected: `vovecrtz`, negated.
- **F1** = file W with the fork's surface correction (fixw).
- **C0** = continuity W, uncorrected (`w_surface = residual`).
- **C1** = continuity W with the fork's surface correction (fixw; the production default).

KELP variant:
- **K** = KELP's own W. Compute it with KELP itself in the oracle environment, not with fork code. KELP's vertical reader
  is `.pixi/envs/oracle/lib/python3.13/site-packages/kelp/readers/nemo/_vertical.py` (around l. 118-151); see also
  `reader.py` l. 24 and l. 743.
- Run it as `orchestra/bin/run-oracle python <script>`.
- Report K − C0 (max |diff| and the number of differing values). If K and C0 are not equal to round-off, explain
  exactly why from the two codes.

### 2. Where
Vertical profiles at about 10 wet T columns:
- at least 2 coastal upwelling (first wet columns off the coast, e.g. near 5°S, 9°S, 14°S);
- 2 at the shelf break (around the 200 m isobath);
- 2 offshore (deep, e.g. near 85°W);
- one in the far north (about 3°S) and one in the far south (about 27°S) of the box.

Plus one zonal cross-shore section (e.g. near 12°S, from the coast to about 85°W). Pick each point from the mesh
(nlev, depth). List (j, i), lon, lat and floor depth H for each.

### 3. Time
The October 2013 monthly mean of the 31 daily records. For each profile also give the day-by-day range (min, median,
max over the 31 days) of the RMS differences.

### 4. Plots
- **Profiles:** one panel per point, depth downward. All five variants (F0, F1, C0, C1, K) on the same axes.
- **Section:** one panel per variant on a shared colour scale, plus difference panels C0 − F0, C1 − F0 and K − C0.
- **Residual and correction:** at the same points, plot
  - the surface value of the residual (KELP's / C0's w at the surface interface, k = 0);
  - the fork's correction profile corr[k] = ((H − d[k]) / H) · w[0].
  Both as vertical profiles. Also give one map of the surface residual over the box.
- **Map:** one map of the box with the profile points and the section line.

### 5. The residual vs the fork's correction (explain, with source lines)
- What exactly KELP's "residual" is. Cite KELP source lines: how KELP integrates the divergence, from which boundary,
  what value it leaves at the surface, and whether anything is applied afterwards.
- How the fork's surface correction is defined. Cite:
  - `src/parcels/gpu/_wfield.py` `surface_fix` l. 249-284 and `w_at_seam` l. 407-444;
  - the GPU twin `cuda/_nemo.py` `surface_fix_record_column_inplace` (l. 1223);
  - MERGE_SPEC W4, W5 (l. 1518-1519) and the Fix_W conflict notes (l. 1323).
- How the two relate. Expected (verify; do not assume): C0 = K; C1 = C0 − corr, with corr linear in depth from w[0] at
  the surface to 0 at the floor. Say whether file W (F0) has a non-zero surface value, and what Fix_W was designed to
  correct.

### 6. Magnitudes
Per profile and over the whole box (median and max over wet columns):
- typical (RMS over wet levels) and maximum |W| for each variant;
- the size of the surface divergence (the column-integrated horizontal divergence = the surface residual w[0]), the
  residual and the correction, in m/s and m/day, and as a fraction of the column's RMS W and max |W|.

Per profile, for each of C0 − F0, C1 − F0, C1 − C0, K − C0 (and F1 − F0):
- the amplitude (max |diff|, its depth);
- the RMS difference;
- the RMS difference relative to the RMS of F0;
- the number of wet levels with opposite sign, counting only levels where both |W| exceed 1 % of the profile's max |W|.
  This is a count, not a correlation. **No correlation statistics.**

### 7. Vertical structure
For each profile, describe:
- the depths of the sign changes;
- whether the extrema are at the same depths;
- the top 5 levels and the bottom 3 wet levels, with and without the correction.

### 8. Shape and sign
Per profile, list "follows in shape and sign: yes / no / unclear", with the facts behind it. Do not soften it.

If any variants differ beyond round-off, explain why from the equations and the code before anything else. **Do not
propose changes** to code, benchmarks, the README or the contract. A short "what this means" paragraph is enough.

## Files to read
- `src/parcels/gpu/_wfield.py`:
  - `w_from_continuity` l. 197;
  - `column_depth` l. 225, `interface_depth` l. 240;
  - `surface_fix` l. 249;
  - `w_at_seam` l. 407.
- `src/parcels/gpu/interfaces.py` l. 151, 186, 274.
- `parcels.kelp.interfaces.face_fluxes` and `face_velocities`.
- `src/parcels/gpu/cuda/_nemo.py` l. 1084-1305 (GPU W kernels; read only).
- `tools/report_g13_w.py`. Reuse its loading and `combos` logic (l. 255, 322-324, 345-346). It is hard-coded to the w10
  window at l. 211, so copy or import its logic rather than running it.
- `tools/p0_common.py` l. 27-30.
- `orchestra/contracts/MERGE_SPEC.md`:
  - l. 1222-1251 (box);
  - l. 1323 (Fix_W conflicts);
  - l. 1347-1352 (variables);
  - l. 1498-1524 (v1.5 W rows W1-W11).
- `bench/case2.py` l. 497-570 (how KELP is configured for case 2; read only).
- The KELP oracle package (above). The Fix_W notebook `/home/danliba/data/raw/Fix_W.ipynb` (what fixw was designed for).
- The earlier G1.3 report: `/home/danliba/data/derived/p1/reports/P1-G1.3-*`.

**Inputs:**
- `/home/danliba/data/derived/p0/forcing/m31/PSY4V3R1_peru_1d_20131001_20131031_grid_{U,V,W}.nc`
- `/home/danliba/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc` (or the derived mesh that `report_g13_w.py` and
  KELP use).

## Files you may write
Only under `/home/danliba/bench-runs/p5x-pl1-evidence/`:
- your analysis scripts: one for the fork env, one for the oracle env, exchanging data via `.npz`;
- a JSON of all numbers;
- PNG figures;
- `PL1-report.md`.

**Nothing in the repository.** No code, test, contract, benchmark or README change.

## Contract sections
MERGE_SPEC v1.5 W rows W1-W8 and the box rule. If the contract, the code and KELP disagree, report it under
"Contract issues"; do not fix it.

## Tests that must pass
None (report task). Sanity checks to run and report:
- F0 = −vovecrtz at wet levels;
- w = 0 at k ≥ nlev in every variant;
- C1 and F1 are 0 at the surface and at the floor;
- K vs C0 equality (see goal 1).

## How to run
- Run Python as `orchestra/bin/run python <script>` (fork) or `orchestra/bin/run-oracle python <script>` (KELP), from
  `/home/danliba/parcels-gpu`.
- One simple command per Bash call: no pipes, heredocs, `cd`, `&&` or redirection. Write files with the Write tool.
- Peak memory under 4 GB; process day by day if needed.
- Do not take the perf locks. The conductor starts you when the machine is free.

## Attempt budget
5 failing runs of a script with the same error, then write a diagnosis and stop. Wall time ≤ 2.5 h.

## Dependencies
main at the current head.

## Out of scope
- Any change to how the fork or KELP computes W.
- Regridding or interpolation.
- Correlation statistics.
- Other months.
- Any benchmark run.
- Proposals for benchmark, README or contract changes.

## Report
Return your task report (ORCHESTRA section 8 template) as your final message. Include:
- the magnitude table;
- the per-profile difference table;
- the residual-vs-correction explanation with source lines;
- the shape-and-sign list;
- the list of figure paths.

The conductor saves it as `orchestra/reports/P5X-PL1-integration-engineer.md`. Leave `PL1-report.md` and all figures
in the evidence directory.

## Addendum 1 (D-244, 2026-12-13)
- Top priority. Start now. Reading code and writing scripts needs no lock. Every run of an analysis script that reads
  the forcing files must be wrapped in the machine lock, held exclusive. Use this as one command:
  `orchestra/bin/lock.py machine --exclusive -- orchestra/bin/run python <script> ...`
  (or `... -- orchestra/bin/run-oracle python <script> ...`). It waits while a P5X-P3 timing run holds the lock, and
  keeps the next timing run from starting while yours runs. Small test runs on 1-2 days also take the lock.
- Standing rule D-244 (context only; it changes nothing in this task): the fork never runs particles on uncorrected W.
  Uncorrected W is allowed only in per-step parity tests against an uncorrected KELP.
