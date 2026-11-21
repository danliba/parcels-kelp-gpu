# P1-T2 Phase 1 fixtures — oracle-keeper (sonnet, medium)
Brief: briefs/P1-T2-oracle-keeper-p1-fixtures.md · Main checkout · Commits: with the step-3 bundle (conductor)
Cost: 90,868 tokens, 20 tool uses, 279 s (conductor, from agent usage)
## Result
PASS — fixtures per MERGE_SPEC v1.9 in /home/danliba/data/golden/p1/ (968 MB); KELP bit-equality with read_velocities
for u, v, w at records 0 and 10; golden manifest frozen (49 files). Approved under D-043 after the conductor's check (D-045).
## What changed
- oracle/fixture_kelp_reader.py, oracle/fixture_fixw.py (new); oracle/README.md one line each; tests/golden/MANIFEST.sha256
  (+6 lines, freeze). KELP e72e3b76 (kelp-tracker 1.1.0), run-oracle only; deterministic (2 runs, identical sha256).
| File | Bytes | sha256 |
|---|---|---|
| kelp_reader/static.npz | 252,351,872 | bd81281cf01ec0f2956b4e4d942d98983df891e93251ed6d561326ba0ffb1a34 |
| kelp_reader/rec000.npz | 321,782,266 | 635b180c6f12b5ce10b2bf2d6173365f473bb1b2d335b25f75c6feffc2bea3b8 |
| kelp_reader/rec010.npz | 321,782,270 | 40f562d94aafee2d3c21acb4fa3d91f974054318ab2840e8de60ea3278437be2 |
| kelp_reader/PROVENANCE.json | 4,448 | 27d3c83fa0baabdd3e0f120586b4bd5fc1f2481e3e7275bd8e5c88126799af09 |
| fixw/fixw_20131001_peru.nc | 118,432,984 | 4f81df7eac2bbd2059dc15578afec551f05fd6f006568fda31d5746498fa05d3 |
| fixw/PROVENANCE.json | 7,982 | 968c59281515960b53d2a2333e7d65007fca4fecf57b6a6383b1f8c5f78d57f1 |
## Tests (self-checks)
- kelp_reader: ny 390, nx 373, n_wet 121,243 (agent wrote K = 49; arrays have K = 50 levels, conductor check). All floats
  finite; w_cont[nlev:] == 0 at wet columns and 0 on land; volume > 0 at wet cells; 110,964 shallower partial-bottom
  columns all with volume[nlev-1] < area*dzw[nlev-1]; 1,209 deeper (mbathy = 49, D-016). |w_cont[0]| wet: rec 0 median
  9.10e-8, p99 4.19e-7, max 4.77e-4 m/s; rec 10 median 1.69e-7, p99 4.98e-7, max 1.59e-4 m/s. w_vd f4 from KELP's
  velocity_float32=True reader; u, v, w_cont identical to the default (f8) reader used by the p0 golden.
- fixw: no inf; max |finite| 8.09e-3; raw slice 1,784,545 fill values decoded first, 0 NaN; W_fixed[depthw = 0] == 0 at
  all 121,997 wet columns; all 5,488,955 wet points (k < mbathy_raw) finite; mbathy_raw 6..49 at wet columns.
  W_fixed, W_eta hold 1,662,548 NaN (below floor and land columns, as the notebook computes them; kept, not zeroed);
  deta_dt NaN at 23,473 land columns.
- Conductor's independent check (D-043): continuity W recomputed from flux_u/flux_v/area/nlev == w_cont bit for bit;
  w_cont below floor all 0; volume > 0 at wet cells; fixw W_fixed == float32(W_merc - W_eta) exactly at wet points.
## OPEN-4 answers (cell sources in fixw/PROVENANCE.json)
1. Cell 13: W_eta = (ds_W.z + ds_W.H) / (ds_W.H) * deta_dt; cell 7: ds_W.assign_coords(z=-depthw_ps, H=H_bottom):
   z = -depthw_ps (per column, cells 4-5, partial cell included), NOT the file's depthw -> finding (D-045, P1-T1d).
2. No explicit floor mask; depthw_ps[mbathy] == H_bottom bitwise at all wet columns, so W_eta(floor) = 0 exactly and
   W_fixed(floor) = raw W (0 everywhere). Floor values: count 121,997, non-zero 0.
3. H_bottom: xarray nan-skipping sum over one 50-long chunk = sequential left-to-right float64; reproduced with the same
   expression (chunks={}), asserted equal to an explicit loop and to the cumsum's last element.
4. Output name: W_fixed (cell 14), renamed vovecrtz (cell 16), float32 (18), written W_YYYY-MMfc.nc (19); fixture keeps W_fixed.
5. Fill: opened mask_and_scale=False; value == float32(_FillValue) or NaN -> NaN; then cell 12 fillna(0).
## Attempts
2 of 3 per script (dry run to scratch, then golden).
## Contract issues
- Fix_W z (above): contract W6 and the fixw_reproduce stub assume depthw -> P1-T1d.
- "no NaN in any fixture array" (brief) vs notebook as written: NaN kept below floor/land; comparisons at wet points.
- v1.9 "velocity dtype" w_vd f4 only matches KELP's non-default velocity_float32=True.
## Out of scope, noticed
depthw stored f8 (widened from f4); x, y 1-based global (y 1118..1507, x 2233..2605). R-001: kelp_reader fixtures share
the derived mesh with the fork; the fixw fixture uses raw zgr and raw W only (independent).
