# P0-T6 Stock Parcels and pure KELP golden runs — oracle-keeper (sonnet, medium), three runs
Brief: briefs/P0-T6-oracle-keeper-model-golden.md (dt 20 min D-018; release set D-020/D-021; output 4 h; D-019, D-022)
Worktree branch: none (main checkout) · Commits: none (conductor commits)
Cost (conductor, from agent usage): run 1 (dt 5 min, stopped on D-018) 88,610 tokens · 31 tool uses · 618 s;
run 2 (old release set, superseded by D-020/D-021) 52,558 tokens · 23 tool uses · 706 s;
run 3 (this result) 72,430 tokens · 31 tool uses · 733 s. Total 213,598 tokens · 85 tool uses · 2057 s. Model sonnet, effort medium.

## Result
PASS — KELP and stock Parcels golden on W10 (10k and 1k/1-day), golden manifest frozen (43 files), verify_manifests OK,
data suite 35/35 (G0.2 PASS). Approved under D-014 after the conductor's independent sanity check (below).

## What changed
- oracle/golden_release_set.py (rewritten, D-020/D-021), oracle/golden_kelp.py, oracle/golden_parcels.py (delete-on-error
  kernel + deletion log, D-022), oracle/golden_parcels_wcheck.py, oracle/golden_sanity.py, oracle/golden_provenance.py.
- /home/danliba/data/golden/p0/kelp/: PROVENANCE.json, release_points.json, release_set.csv, release_set.txt (the two
  stray copies now hold the 10k set); kelp/w10_10k/ and kelp/short_1k_1d/: kelp_config.yaml, kelp_run.log,
  kelp_runtime.json, kelp_traj.nc, release_points.json, release_set.csv, release_set.txt.
- /home/danliba/data/golden/p0/parcels/: PROVENANCE.json, w_sign_check.json; parcels/w10_10k/ and parcels/short_1k_1d/:
  parcels_deletions.csv, parcels_run.log, parcels_runtime.json, parcels_traj.parquet, release_points.json,
  release_set.csv, release_set.txt.
- /home/danliba/data/golden/p0/compare/: sanity_w10_10k.json, sanity_short_1k_1d.json. analytic/ untouched.
- tests/golden/MANIFEST.sha256 (43 files).
Pinned: KELP e72e3b76 (kelp-tracker 1.1.0); Parcels 6befcc70 (4.0.4.dev7); Python 3.13.18, numpy 2.5.4.

## Tests
- verify_manifests freeze golden -> 43 files; check -> manifests OK.
- `check.py suite data --task P0-T6`: 35/35 — ~/.orchestra-results/data/20261120T220233671885Z-a9bd215701-dirty-main.json.

### Run 3 facts
- Release set: 94944 eligible cells (lat -28.203..-1.000, lon -99.083..-72.083); 9000 main at 300 m, 500 edge_surface
  at 10 m, 500 edge_bottom at D - 10 m; 1k: 900/50/50; seed 20131001; 10k release_set.txt sha256 a4a96d4f...92f8,
  1k 3211bd6c...4bc8.
- dt 1200 s, RK4, W10; KELP output_freq 12, Parcels outputdt 14400 s.
- W check (R-008 resolved): run 2's 2.46 m came from a bottom-cell particle: stock Parcels interpolates W linearly to the
  face below the seafloor, where W is NaN -> 0 (mean W ~0.68e-3 over the hour); reproduced exactly (dz -2.4577 m). On the
  9000 main particles uniform W = +1e-3 m/s moves every particle 3.60004 m shallower in 1 h (max dev 3.7e-5 m, float32
  z). Sign: nemo_to_sgrid negates W (_flip_w_to_positive_down, convert.py:321, :393); file passed unmodified. Golden
  particles in a bottom cell see the same weakened W in stock Parcels (not corrected).
- Time alignment: elapsed s since 2013-10-01T12:00; KELP first record at 14400 s (no t = 0), Parcels includes t = 0.
- KELP: 10000 alive at day 1 and day 10, failure_reason 0 everywhere.
- Stock Parcels deletions (D-019 addendum: surface/out-of-bounds report-only; D-022):
  | Time | surface hit/cross | out of bounds | grid_search | other | total | by set |
  |---|---|---|---|---|---|---|
  | day 1 (24 h) | 0 | 0 | 11 | 0 | 11 | 11 main |
  | day 10 (240 h) | 0 | 0 | 116 | 0 | 116 | 109 main, 3 edge_surface, 4 edge_bottom |
  Short 1k/1 day: 1 deletion (grid_search, 85200 s, lon -88.0416641, on a grid edge). All grid_search = R-007 pattern.
- KELP vs Parcels separation (report-only; particles present in both; haversine R = 6371 km):
  | Day | Set | n | horiz median / p95 (km) | vert median / p95 (m) |
  |---|---|---|---|---|
  | 1 | main | 8989 | 0.0048 / 0.0138 | 0.0029 / 0.032 |
  | 1 | edge_surface | 500 | 0.0070 / 0.0183 | 0.0003 / 0.0029 |
  | 1 | edge_bottom | 500 | 0.120 / 1.52 | 2.13 / 82.5 |
  | 10 | main | 8891 | 0.052 / 0.54 | 0.019 / 0.158 |
  | 10 | edge_surface | 497 | 0.073 / 0.20 | 0.005 / 0.049 |
  | 10 | edge_bottom | 496 | 2.10 / 12.6 | 41.0 / 196 |

### Conductor's independent sanity check (D-014)
Script: scratchpad sanity_t6.py + cons.py (read golden + derived mesh only). Release set: 9000/500/500; 24-cell edge
distance (jc 24..365, ic 24..348 of 390x373); all wet, D > 350 m (min 363.5); inside the target box; no R cell (|R| = 7);
column depths equal the mesh; depths 300 / 10 / D-10; .txt equals .csv; identical for KELP and Parcels. KELP: 60 outputs
4 h apart, no NaN, status all 1, failure_reason 0. Parcels: 61 outputs 0..240 h, no NaN; conservation holds with
"deleted before t" (7 outputs have one particle written and deleted at the same output time; no record after deletion;
no particle missing); deletions 11 (day 1) / 116 (day 10), all grid_search, same split by set; day-10 main separation
median 0.0518 km, p95 0.542 km, vertical median 0.0185 m — matches the agent.

## Attempts
Run 3: data suite 1 of 5.

## Contract issues
none (G2.1 tolerance for the edge_bottom set belongs to contract v1).

## Out of scope, noticed
- Parcels x, y, z are float32 in the parquet; KELP positions float64 (comparisons cast to float64).
- Deletion log position = position when the kernel saw the error, not the last 4 h record.
- Edge_bottom divergence is driven by stock Parcels' bottom-cell W interpolation (W -> 0 at the below-seafloor face).
