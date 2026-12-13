# P5X-PL1 — integration-engineer: W from file vs continuity vs KELP; residual vs surface correction (PL-1, D-242/D-243)

Cost: pending (agent usage notification not yet received).
Evidence: /home/danliba/bench-runs/p5x-pl1-evidence/ (PL1-report.md, pl1_tables.md, pl1_numbers.json, 7 PNGs).
Conductor checks: viewed pl1_profiles_top200.png and pl1_map_surface_residual.png (consistent with the text); pl1_numbers.json has K-C0 entries.

# P5X-PL1: W from file vs continuity vs KELP, residual vs surface correction (October 2013, Peru box, native C-grid)

Analysis only. Nothing in the repository was written. All files are in `/home/danliba/bench-runs/p5x-pl1-evidence/`.
Full numbers: `pl1_numbers.json`, `pl1_where.json`, auto-generated tables (incl. every profile's vertical structure and
verdict details) `pl1_tables.md`.

Scripts: `pl1_kelp.py` (oracle env, KELP's own W), `pl1_fork.py` (fork env, F0 F1 C0 C1 + comparison with K), `pl1_explore.py`
(mesh only, point choice), `pl1_where.py`, `pl1_tables.py`, `pl1_plots.py`. Data: `pl1_monthly.npz` (monthly-mean fields, 5
variants), `pl1_points.npz` (31 days at the profile columns), `K_dayNN.npy` (KELP W, 31 x 58 MB; can be deleted).

## 1. Headline

1. K = C0 **bit for bit**: max |K - C0| = 0.0, 0 differing values out of 7,418,970 per day, on all 31 days (also K vs the raw
   `w_from_continuity` array before the seam masking: 0). KELP's mesh (nlev, area, e2u, e1v, zw, e3b) equals the fork's
   conversion exactly (all diffs 0).
2. F0 (file W) = C0 (continuity W) to float32 round-off at 121,236 of the 121,243 wet columns (median column
   RMS(C0 - F0)/RMS(F0) = 1.2e-6, p95 4.8e-6, max 4.0e-5 over those columns; median |C0 - F0| at the surface 1.5e-11 m/s).
   The file's own surface value F0[0] is non-zero in every wet column (0 of 121,243 exactly zero) and equals the continuity
   residual C0[0] (median ratio C0[0]/F0[0] = 0.999998).
3. The only columns where C0 and F0 differ beyond round-off are **7 columns**, (j = 111..117, i = 371), next to the 7
   rule-4 cells R (i = 372; wet in the raw mesh, landed in the derived mesh, `crop_rule4_n_landed` = 7). There the derived
   mesh closes the east face; the file W (computed by the model with the real east flux) is fine and C0 = K carries the missing
   flux as surface residual up to 2.09e-4 m/s monthly mean (18 m/day), daily up to 6.3e-4 m/s (54.6 m/day).
   Verified numerically: C0[0] - F0[0] = -(sum over k of raw u * e2u * e3u at the closed face)/area, matches to 1e-14 at 5
   of the 7 columns; at j = 114 and 115 it matches to 5e-7 and 1.8e-6 m/s (not explained; probable cause: the face
   thickness e3u at the closed land face, not checked).
4. Everywhere else the fork's surface correction is tiny against W (box median 0.2 % of the column RMS W, max 2.2 e-4 m/s
   only at those 7 columns), and C1 = C0 - corr holds to 7e-19 m/s box-wide on all days.

## 2. The variants and the sanity checks (31 daily records, box = whole 390 x 373 mesh, 121,243 wet columns)

- F0 = -float64(vovecrtz) at wet levels: max |F0 + vovecrtz| = 0.0 (0 wet levels with a land marker in the file W).
- w = 0 at k >= nlev, every variant, every day: 0 violations (F0 F1 C0 C1 K).
- C1 and F1 at k = 0 and at k = nlev: 0 non-zero values (every wet column, every day).
- corr = w0 - w1 against the explicit formula ((H - d)/H) * w[0]: max 7.3e-19 (continuity), 6.0e-19 (file) m/s (rounding of
  the subtraction).
- C0[0] against the column divergence sum(div)/area: max 1.1e-18 m/s.
- Definitions used: "wet levels" = interfaces k < nlev (k = 0 included, where C1/F1 are 0); RMS is the unweighted RMS over
  those interface values; depths are interface depths d[k]; "monthly mean" = mean of the 31 daily fields (the fixw correction is
  linear in w[0], so mean(C1) = C1 of the mean).

## 3. Points (j, i from the mesh; lon, lat of the T point; H = true floor depth)

| name | j,i | lon | lat | H m | nlev | role |
|---|---|---|---|---|---|---|
| N3S-shelf | 341,245 | -80.667 | -2.999 | 46.5 | 18 | far north (about 3S) |
| coast-5S | 317,239 | -81.167 | -4.994 | 27.2 | 14 | coastal upwelling, easternmost wet column |
| coast-9S | 269,269 | -78.667 | -8.963 | 13.5 | 10 | coastal upwelling |
| coast-12S | 232,287 | -77.167 | -11.995 | 14.0 | 10 | coastal upwelling (section coast end) |
| coast-14S | 207,297 | -76.333 | -14.024 | 98.9 | 22 | coastal upwelling |
| break-12S | 232,281 | -77.667 | -11.995 | 190.3 | 26 | shelf break (200 m) |
| break-14S | 207,295 | -76.500 | -14.024 | 192.3 | 26 | shelf break (200 m) |
| off-5S-85W | 317,193 | -85.000 | -4.994 | 4045.3 | 46 | offshore, deep |
| off-9S-85W | 269,193 | -85.000 | -8.963 | 4400.4 | 47 | offshore, deep |
| S27S-shelf | 40,362 | -70.917 | -27.022 | 181.8 | 26 | far south (about 27S), shelf break |
| rule4-j111 | 111,371 | -70.167 | -21.634 | 51.3 | 18 | EXTRA, found by the analysis (largest C0 - F0) |
| rule4-j117 | 117,371 | -70.167 | -21.168 | 8.0 | 7 | EXTRA, same family |

Section: j = 232 (lat -11.99), i = 193..287 (lon -85.00 .. -77.17), native T points, no interpolation.

## 4. Magnitudes

### 4a. Whole box, monthly-mean fields, median / max over the 121,243 wet columns

All five variants are the same to the digits shown (the differences are in the table of section 4d):

| quantity | median m/s | max m/s | median m/day | max m/day |
|---|---|---|---|---|
| column RMS of W over wet levels (F0 F1 C0 C1 K) | 1.13e-05 | 5.98e-04 | 0.98 | 51.7 |
| column max abs W (all variants) | 4.01e-05 | 3.04e-03 | 3.47 | 263 |
| surface residual abs C0[0] = K[0] = column-integrated divergence | 2.85e-08 | 2.09e-04 | 0.00247 | 18 |
| fork correction RMS over wet levels (continuity) | 2.50e-08 | 1.56e-04 | 0.00216 | 13.5 |
| fork correction max abs (= abs w[0]) | 2.85e-08 | 2.09e-04 | 0.00247 | 18 |
| file surface value abs F0[0] | 2.85e-08 | 1.70e-07 | 0.00247 | 0.0147 |
| file correction RMS over wet levels | 2.50e-08 | 1.27e-07 | 0.00216 | 0.011 |
| abs(F0[0] - C0[0]) | 1.46e-11 | 2.09e-04 | 1.3e-06 | 18 |

Fractions of the column's W (median / max over wet columns): abs w0 / RMS(C0) 2.25e-3 / 2.05; abs w0 / max abs C0 6.0e-4 /
1.0; correction RMS / RMS(C0) 1.97e-3 / 1.38; correction RMS / max abs C0 5.3e-4 / 0.75. For the file: abs F0[0] / RMS(F0)
2.25e-3 / 1.81; abs F0[0] / max abs F0 6.0e-4 / 1.0. (The maxima are all at the 7 rule-4 columns; without them the file and
continuity maxima agree: abs F0[0] max 1.7e-7.) Fractions relative to C1 / F1 (which have a smaller RMS at the 7 columns) are
in `pl1_tables.md`.

Day by day (min / median / max over the 31 days of the box statistic): median abs C0[0] 3.8e-8 / 8.5e-8 / 2.3e-7 m/s (the
monthly mean 2.85e-8 is smaller: the daily surface term oscillates); max abs C0[0] 1.0e-4 / 1.9e-4 / 6.3e-4 m/s; max abs
F0[0] 5.4e-7 / 7.9e-7 / 1.1e-6; median column RMS W 2.8e-5 / 2.95e-5 / 3.2e-5 m/s; median column max abs W 9.9e-5 / 1.0e-4 /
1.06e-4; median abs(F0[0] - C0[0]) 7.7e-11 / 7.8e-11 / 8.0e-11.

### 4b. Box, differences between variants (monthly mean, per column RMS over wet levels, median / max over columns)

| pair | RMS diff median | RMS diff max | max abs diff median | max abs diff max |
|---|---|---|---|---|
| C0 - F0 | 1.4e-11 | 1.5e-04 | 2.3e-11 | 2.1e-04 |
| C1 - F0 | 2.5e-08 | 2.4e-05 | 2.9e-08 | 4.0e-05 |
| C1 - C0 | 2.5e-08 | 1.6e-04 | 2.9e-08 | 2.1e-04 |
| K - C0 | 0 | 0 | 0 | 0 |
| F1 - F0 | 2.5e-08 | 1.3e-07 | 2.9e-08 | 1.7e-07 |

### 4c. Per profile (monthly mean), W RMS over wet levels / max abs, m/s

F0 F1 C0 C1 K agree to the digits shown at the 10 standard points (K = C0 exactly):

| name | RMS | max abs | residual C0[0] m/s (m/day) | F0[0] m/s | corr RMS m/s (m/day) | abs w0 / RMS(C0) | abs w0 / max abs(C0) | corr RMS / RMS(C0) |
|---|---|---|---|---|---|---|---|---|
| N3S-shelf | 2.12e-05 | 3.33e-05 | -1.50e-08 (-0.0013) | -1.50e-08 | 1.10e-08 (0.00095) | 7.1e-4 | 4.5e-4 | 5.2e-4 |
| coast-5S | 1.98e-05 | 2.94e-05 | 1.10e-08 (0.00095) | 1.10e-08 | 7.8e-09 (0.00067) | 5.6e-4 | 3.7e-4 | 3.9e-4 |
| coast-9S | 1.14e-05 | 2.16e-05 | 7.18e-08 (0.0062) | 7.18e-08 | 4.7e-08 (0.0041) | 6.3e-3 | 3.3e-3 | 4.2e-3 |
| coast-12S | 3.42e-05 | 6.33e-05 | 4.23e-08 (0.0037) | 4.23e-08 | 2.8e-08 (0.0024) | 1.2e-3 | 6.7e-4 | 8.2e-4 |
| coast-14S | 5.37e-05 | 7.94e-05 | 3.55e-08 (0.0031) | 3.55e-08 | 2.8e-08 (0.0024) | 6.6e-4 | 4.5e-4 | 5.2e-4 |
| break-12S | 1.30e-05 | 2.78e-05 | 3.12e-08 (0.0027) | 3.12e-08 | 2.6e-08 (0.0022) | 2.4e-3 | 1.1e-3 | 2.0e-3 |
| break-14S | 4.12e-05 | 6.65e-05 | 2.09e-08 (0.0018) | 2.09e-08 | 1.7e-08 (0.0015) | 5.1e-4 | 3.2e-4 | 4.2e-4 |
| off-5S-85W | 1.53e-05 | 7.94e-05 | 2.55e-08 (0.0022) | 2.54e-08 | 2.2e-08 (0.0019) | 1.7e-3 | 3.2e-4 | 1.5e-3 |
| off-9S-85W | 8.86e-06 | 2.03e-05 | -5.92e-08 (-0.0051) | -5.92e-08 | 5.2e-08 (0.0045) | 6.7e-3 | 2.9e-3 | 5.9e-3 |
| S27S-shelf | 4.87e-05 | 1.32e-04 | -1.70e-08 (-0.0015) | -1.70e-08 | 1.4e-08 (0.0012) | 3.5e-4 | 1.3e-4 | 2.8e-4 |

Extras (rule-4 neighbours), RMS / max abs: rule4-j111: F0 2.18e-5 / 3.97e-5, F1 2.18e-5 / 3.97e-5, C0 = K 1.69e-4 / 2.09e-4, C1
1.91e-5 / 3.67e-5; residual C0[0] -2.09e-4 m/s (-18 m/day), F0[0] -5.9e-9; correction RMS 1.56e-4 (13.5 m/day); abs w0 =
1.24 x RMS(C0), 1.0 x max abs. rule4-j117: F0 5.21e-6 / 8.20e-6, C0 = K 7.84e-5 / 1.26e-4, C1 7.23e-6 / 1.09e-5; residual +1.26e-4
(+10.9 m/day), F0[0] -5.6e-9; correction RMS 8.2e-5 (7.1 m/day); abs w0 = 1.6 x RMS(C0).

### 4d. Per profile: differences (monthly-mean profile)

Format: max abs diff m/s (depth of the max) / RMS diff m/s / RMS diff over RMS(F0) / wet levels with opposite sign (both abs W >
1 % of the larger of the two profile maxima; count, not a correlation) / day-by-day RMS diff (min - median - max over 31 days).

C0 - F0 (K - C0 is exactly 0 everywhere, 0 opposite-sign levels, daily RMS 0):

| name | max abs (depth) | RMS | RMS/RMS(F0) | opposite sign | daily RMS min - median - max |
|---|---|---|---|---|---|
| N3S-shelf | 1.46e-12 (20 m) | 1.01e-12 | 4.8e-8 | 0 of 17 | 3.8e-13 - 3.3e-12 - 1.2e-11 |
| coast-5S | 7.7e-13 (17 m) | 4.5e-13 | 2.3e-8 | 0 of 13 | 3.9e-13 - 1.3e-12 - 1.1e-11 |
| coast-9S | 2.3e-13 (0 m) | 1.3e-13 | 1.1e-8 | 0 of 9 | 1.9e-13 - 1.3e-12 - 6.5e-12 |
| coast-12S | 6.5e-13 (1 m) | 4.4e-13 | 1.3e-8 | 0 of 9 | 9.6e-13 - 2.5e-12 - 6.5e-12 |
| coast-14S | 1.9e-12 (1 m) | 1.1e-12 | 2.1e-8 | 0 of 21 | 2.6e-12 - 5.2e-12 - 1.9e-11 |
| break-12S | 2.1e-12 (6 m) | 1.2e-12 | 8.9e-8 | 0 of 25 | 2.5e-12 - 6.9e-12 - 3.4e-11 |
| break-14S | 7.6e-12 (17 m) | 5.7e-12 | 1.4e-7 | 0 of 25 | 4.2e-12 - 1.5e-11 - 3.4e-11 |
| off-5S-85W | 4.9e-11 (9 m) | 4.2e-11 | 2.7e-6 | 0 of 37 | 2.6e-11 - 9.2e-11 - 4.6e-10 |
| off-9S-85W | 5.8e-11 (71 m) | 5.0e-11 | 5.7e-6 | 0 of 46 | 2.2e-11 - 7.9e-11 - 2.5e-10 |
| S27S-shelf | 6.4e-12 (44 m) | 5.1e-12 | 1.1e-7 | 0 of 25 | 3.9e-12 - 1.1e-11 - 4.5e-11 |
| rule4-j111 | 2.09e-4 (0 m) | 1.51e-4 | 6.9 | 0 of 16 | 1.0e-5 - 1.3e-4 - 5.0e-4 |
| rule4-j117 | 1.26e-4 (0 m) | 8.07e-5 | 15.5 | 6 of 6 | 1.3e-5 - 8.7e-5 - 1.2e-4 |

C1 - F0 (the whole difference is the correction, except at the rule-4 columns); C1 - C0 and F1 - F0 are the same numbers to the
digits shown (C1 - C0 = -corr(C), F1 - F0 = -corr(F), and F0 = C0 up to 1e-11), opposite-sign counts all 0 at the standard
points:

| name | C1 - F0 max abs (depth) | RMS | RMS/RMS(F0) | opposite sign | daily RMS min - median - max |
|---|---|---|---|---|---|
| N3S-shelf | 1.50e-8 (0 m) | 1.10e-8 | 5.2e-4 | 0 of 17 | 2.8e-9 - 1.1e-7 - 3.8e-7 |
| coast-5S | 1.10e-8 (0 m) | 7.8e-9 | 3.9e-4 | 0 of 13 | 1.9e-8 - 1.1e-7 - 2.4e-7 |
| coast-9S | 7.18e-8 (0 m) | 4.7e-8 | 4.2e-3 | 0 of 9 | 4.4e-9 - 1.7e-7 - 5.1e-7 |
| coast-12S | 4.23e-8 (0 m) | 2.8e-8 | 8.2e-4 | 0 of 9 | 2.2e-9 - 8.4e-8 - 3.1e-7 |
| coast-14S | 3.55e-8 (0 m) | 2.8e-8 | 5.2e-4 | 0 of 21 | 1.4e-9 - 9.8e-8 - 4.2e-7 |
| break-12S | 3.12e-8 (0 m) | 2.6e-8 | 2.0e-3 | 0 of 25 | 4.5e-9 - 7.8e-8 - 3.0e-7 |
| break-14S | 2.09e-8 (0 m) | 1.7e-8 | 4.2e-4 | 0 of 25 | 3e-12 - 8.0e-8 - 3.8e-7 |
| off-5S-85W | 2.54e-8 (0 m) | 2.2e-8 | 1.5e-3 | 0 of 37 | 1.4e-8 - 1.2e-7 - 3.8e-7 |
| off-9S-85W | 5.92e-8 (0 m) | 5.2e-8 | 5.9e-3 | 0 of 46 | 6.4e-9 - 8.2e-8 - 2.5e-7 |
| S27S-shelf | 1.70e-8 (0 m) | 1.4e-8 | 2.8e-4 | 0 of 25 | 5.4e-9 - 1.2e-7 - 4.8e-7 |
| rule4-j111 | 2.73e-5 (27 m) | 1.41e-5 | 0.645 | 5 of 17 | 3.1e-6 - 1.8e-5 - 4.0e-5 |
| rule4-j117 | 3.14e-6 (4 m) | 2.15e-6 | 0.413 | 0 of 6 | 1.2e-7 - 2.2e-6 - 3.9e-6 |

At the extras: C1 - C0 is 2.09e-4 (0 m) / RMS 1.56e-4 / 7.16 x RMS(F0) / 5 of 17 opposite (j111) and 1.26e-4 / 8.2e-5 / 15.8 / 6 of 6
(j117); F1 - F0 is 5.9e-9 / 4.4e-9 (j111) and 5.6e-9 / 3.7e-9 (j117).

The day-by-day minimum of the correction RMS is small because the surface term changes sign during the month; the monthly mean
sets the table values.

## 5. The residual and the fork's correction, with source lines

KELP (`.pixi/envs/oracle/lib/python3.13/site-packages/kelp/readers/nemo/_vertical.py`):
- l. 118-125, 141-142: the fluxes u*e2u*e3u and v*e1v*e3v "are integrated upward from w = 0 at the sea floor"; "the surface
  value is the residual".
- l. 143-147: fu = u*e2u*e3u, fv = v*e1v*e3v; H = fu + fv; H[:, :, 1:] -= fu[:, :, :-1]; H[:, 1:, :] -= fv[:, :-1, :]: the net
  outflow of each T cell (east/north faces minus west/south).
- l. 148: H *= (k < nlev): zero below the floor.
- l. 149-150: w[:-1] = reverse cumulative sum over k of H, divided once by area; w[K] = 0. So w[nlev] = 0 (floor) and
  w[0] = sum over the column of the cell outflow / area. It is not forced to 0 at the surface; it is left as it comes out
  ("residual"), and equals -dη/dt-like surface tendency plus any non-closure.
- `reader.py` l. 720-750 (`_read_nemo_cgrid_3d`): u, v read with face_levels (land faces 0), w from l. 743-745, returned at l.
  746-750 after only a dtype cast; nothing is applied afterwards (no surface fix). Used with Fdrift3D, as `bench/case2.py` l. 521-534.

Fork:
- `w_from_continuity` (`src/parcels/gpu/_wfield.py` l. 197-221) is the same arithmetic in the same order (l. 215-220);
  agreement with K is bit for bit (section 1).
- `surface_fix` (`_wfield.py` l. 249-284): corr[k] = ((H - d[k]) / H) * w[0] for k <= nlev at wet columns (l. 280-282),
  w_fixed = w - corr (l. 283). H = true column depth zw[nlev-1] + e3b (`column_depth` l. 225-237), d = zw[k], d[nlev] = H
  (`interface_depth` l. 240-246); refuses d[nlev] != H (l. 270-273). So w_fixed[0] = 0 exactly and w_fixed[nlev] = 0 exactly.
- `w_at_seam` (l. 407-447): CONTINUITY or FILE (flip, NaN->0, 0 at k >= nlev, l. 433-444), then RESIDUAL leaves w, FIXW
  applies `surface_fix` (l. 445-446).
- GPU twin `cuda/_nemo.py` `surface_fix_record_column_inplace` (l. 1223): read as the same formula; not run here.
- MERGE_SPEC W2 (continuity, "w[0] is the residual ... not forced to 0"), W4 (residual = KELP), W5 (correction linear in d,
  not divergence-free, adds w(0)/H per unit depth), W6 (H and d), W7/W8 (production default continuity + fixw, parity
  combination continuity + residual). Fix_W conflict notes: section 5 of MERGE_SPEC (l. 1323 area) are consistent with what was found here.

Relation (verified, not assumed):
- C0 = K: exactly (same fluxes, same order, same mesh).
- C1 = C0 - corr, corr linear in depth from w[0] at the surface to 0 at the floor: identical to 7e-19 m/s box-wide, all days.
  Plots: `pl1_residual_vs_correction.png`; the residual is a depth-independent number per column (red), corr is the green dashed
  line, and C0 - C1 from the code (black dots) sits on it.
- The file W (F0) has a non-zero surface value in every wet column, and F0[0] = C0[0] (to 1e-6 relative; at the 7 rule-4
  columns the file is small and C0 is large). Fix_W (`/home/danliba/data/raw/Fix_W.ipynb`, markdown cell on "Correcting W
  for fixed sea surface"): the file's W at depthw = 0 is treated as dη/dt, W_η(z) = ((z+H)/H) dη/dt is removed so that
  W_fixed(0) = W_fixed(-H) = 0, i.e. the free-surface (moving-lid) term is removed to give a fixed-lid W for particle tracking.
  The numbers here say that term is 2.9e-8 m/s median (0.0025 m/day, 0.2 % of the column RMS W) in the monthly mean, and 8.5e-8 median
  daily.
- Whether the surface value is physically -dη/dt: not checked (SSH was not read); the match F0[0] = C0[0] and the fact that
  both are derived from the same U, V says the file W is, at the 1e-6 level, the continuity W of its own U, V.

## 6. Why C0 differs from F0 at the 7 columns (explained)

Rule 4 (MERGE_SPEC section 3, `crop_rule4_*` in the mesh): 7 cells (j = 111..117, i = 372) are wet in the raw ORCA mesh
and landed in the derived mesh; faces into them have face level 0, so u = 0 at the east face of T(j, 371) (v1.7 L3: finite raw
values at derived land faces become 0.0). The model's own W includes that flux; C0 (and KELP) do not. The missing flux/area
appears as an extra part of the column's divergence and, since w integrates up from the floor, as an error at every level
(largest at the surface). Verified: monthly mean C0[0] - F0[0] = (-1)*(closed east-face flux)/area: -2.0877e-4 vs -2.0877e-4 (j=111),
+2.9617e-5 vs 2.9617e-5 (112), 1.8276e-5 vs 1.8276e-5 (113), 9.3148e-5 vs 9.3148e-5 (116), 1.2637e-4 vs 1.2637e-4 (117);
-1.131e-5 vs -1.178e-5 (114) and -4.851e-5 vs -4.673e-5 (115) (mismatch 4.7e-7 and 1.8e-6, not explained).
Map: `pl1_map_surface_residual.png` (right panel).
At these columns fixw (C1) reduces the error against the file (RMS diff to F0 from 1.51e-4 to 1.41e-5 and 8.1e-5 to 2.2e-6) because the
closed-face flux error is nearly depth uniform; but C1 is not equal to F0 there (5 of 17 levels of opposite sign at j = 111).

## 7. Vertical structure (monthly means; full per-variant lists in `pl1_tables.md`)

Common to the 10 standard points:
- F0 = C0 = K and F1 = C1 to 3 digits at every level. Extremum depths and values are identical in all variants (depth of
  max abs W: N3S 20 m, coast-5S 14.6, coast-9S 10.5, coast-12S 10.5, coast-14S 31.8, break-12S 142.5, break-14S 27.2,
  off-5S 3405.6, off-9S 1344.7, S27S 100.5 m); the extremum value changes only in the fourth digit with fixw
  (e.g. coast-9S 2.16e-5 -> 2.17e-5, break-14S 6.65e-5 -> 6.66e-5).
- Sign changes (depth m): F0/C0/K have, in addition to the interior ones, a "sign change at 0.0 m" wherever the surface
  residual has the opposite sign to the W at k = 1 (N3S, coast-9S, coast-14S, break-12S 0.1 m, break-14S, S27S); fixw removes it
  because w[0] becomes 0 (C1 and F1 have 0 at the surface instead of a small opposite value). Interior sign changes: break-12S 163.0;
  break-14S 140.8, 160.5; off-5S 35.6, 1931.2, 2959.7; off-9S 159.4, 3892.2 (fixw shifts them by <= 0.5 m: 35.5, 1931.5, 2959.6;
  158.9, 3892.4); S27S 39.6, 166.5; N3S, coast-5S, coast-9S, coast-12S, coast-14S none in the interior.
- Top 5 levels (k = 0..4): the values differ between C0 and C1 only at k = 0 (w0 -> 0) and in the second digit at k = 1..4 at
  the 1e-8 level, e.g. N3S C0 [-1.505e-8, 2.561e-6, 5.220e-6, 7.984e-6, 1.088e-5] vs C1 [0, 2.576e-6, 5.235e-6, 7.998e-6, 1.089e-5];
  off-5S C0 [2.547e-8, 1.139e-7, 2.114e-7, 3.193e-7, 4.388e-7] vs C1 [0, 8.84e-8, 1.86e-7, 2.94e-7, 4.13e-7]. At the deep points
  (|W| at the top 1e-7) the correction is 10-25 % of the top-5 values: the top 5 levels change by 2e-8..6e-8 m/s of
  values of 1e-7..4e-7.
- Bottom 3 wet levels: differ from C0 to C1 by < 1.3e-8 m/s (the correction goes to 0 at the floor); e.g. off-9S C0 [8.550e-6, 4.051e-6,
  -1.225e-5] vs C1 [8.563e-6, 4.059e-6, -1.225e-5]; floor value 0 in all variants.

At rule4-j111 (nlev 18): F0 monotone negative, extremum -3.97e-5 at 10.5 m, no sign change; C0 = K negative at all levels, extremum
-2.09e-4 at the surface (k = 0), top 5 [-2.088e-4, -2.077e-4, -2.068e-4, -2.060e-4, -2.053e-4] vs F0 [-5.9e-9, -3.4e-6, -7.1e-6,
-1.10e-5, -1.52e-5]; bottom 3 wet C0 [-6.08e-5, -3.82e-5, -1.81e-5] vs F0 [-8.6e-6, -4.4e-6, -1.5e-6]; C1 has one sign change at 21.5 m,
extremum -3.67e-5 at 10.5 m, top 5 [0, -3.07e-6, -6.52e-6, -1.03e-5, -1.46e-5], bottom 3 [+1.86e-5, +1.91e-5, +1.31e-5] (F0 negative there).
At rule4-j117 (nlev 7): F0 negative at all levels (extremum -8.20e-6 at 7.2 m); C0 positive and the extremum at the surface
(1.26e-4), opposite sign to F0 at all 6 counted levels; C1 follows F0 in shape and sign (rel 0.41).

## 8. Shape and sign: "does it follow the file W (F0)?"

Rule (mine, applied to the monthly-mean profile; the numbers behind each entry are in the tables above and `pl1_tables.md`):
yes = 0 opposite-sign levels, the max-abs level within 2 levels and of the same sign, RMS diff / RMS(F0) < 0.5; no = opposite-sign
levels > 25 % of the counted ones, or opposite sign at the extremum, or RMS diff / RMS(F0) > 1; otherwise unclear.

| profile | C0 | C1 | K | F1 | facts |
|---|---|---|---|---|---|
| N3S-shelf | yes | yes | yes | yes | 0 of 17 opposite; extremum k = 12 in all; relative RMS 5e-8 (C0) / 5e-4 (C1) |
| coast-5S | yes | yes | yes | yes | 0 of 13; extremum k = 10; 2e-8 / 4e-4 |
| coast-9S | yes | yes | yes | yes | 0 of 9; k = 8; 1e-8 / 4e-3 |
| coast-12S | yes | yes | yes | yes | 0 of 9; k = 8; 1e-8 / 8e-4 |
| coast-14S | yes | yes | yes | yes | 0 of 21; k = 15; 2e-8 / 5e-4 |
| break-12S | yes | yes | yes | yes | 0 of 25; k = 24; 9e-8 / 2e-3 |
| break-14S | yes | yes | yes | yes | 0 of 25; k = 14; 1e-7 / 4e-4 |
| off-5S-85W | yes | yes | yes | yes | 0 of 37; k = 44; 3e-6 / 1.5e-3 |
| off-9S-85W | yes | yes | yes | yes | 0 of 46; k = 37; 6e-6 / 6e-3 |
| S27S-shelf | yes | yes | yes | yes | 0 of 25; k = 22; 1e-7 / 3e-4 |
| rule4-j111 | no | no | no | yes | C0/K: extremum at k = 0 (-2.09e-4) vs k = 8 (F0), RMS diff = 6.9 x RMS(F0), no opposite-sign level but the shape is a different one. C1: 5 of 17 opposite (bottom levels), relative RMS 0.64; F1 yes |
| rule4-j117 | no | yes | no | yes | C0/K: 6 of 6 opposite sign, relative RMS 15.5; C1 0 of 6, relative RMS 0.41 (the verdict "yes" by the rule; its extremum is 2 levels away from the F0 one, k = 5 vs 6); F1 yes |

Statements that follow from the numbers: the continuity W (and KELP's) follows the file W in shape and sign at all 10 standard
points and, per the box statistics, at 121,236 of 121,243 wet columns; it does not at the 7 rule-4 neighbour columns (up to 7-16 x
RMS(F0) in the monthly mean). fixw (C1/F1) changes nothing in shape or sign at the standard points beyond the top levels (the surface
value goes to 0 and the "sign change at 0 m" disappears); the change relative to W is 3e-4..6e-3 of RMS(F0).

## 9. What this means (short)

For October 2013 the file W and the continuity W are the same field (float32 round-off, 1e-6 relative), and KELP's W is the
continuity W exactly. The file's own surface value is not zero but equals the continuity residual, and is 0.2 % of the column RMS W in the median
(2.9e-8 m/s = 0.0025 m/day); the fork's linear correction removes exactly this surface term: the profile changes by at most that
amount at any level. The residual is only large at 7 columns at the east edge of the box (21.2-21.6S, i = 371) where the derived mesh closes
the east face by rule 4; there the residual (up to 2e-4 m/s monthly mean, 6e-4 daily) is a missing east-face flux, not a feature of the file W,
and fixw spreads part of it down the column in a linear form (an error removed from the surface, not the true structure).
The box-wide statistic outside the 7 columns shows the file/continuity match; the 7 columns are 0.006 % of the wet columns.
(No statement is made about particle effects; no run was done.)

## 10. Figures

- `pl1_map_points.png`: box, profile points, section line.
- `pl1_profiles_full.png`, `pl1_profiles_top200.png`: five variants per point, depth downward (the variants overlap).
- `pl1_profile_diffs.png`: C0 - F0, C1 - F0, K - C0, F1 - F0 vs depth, upper 200 m.
- `pl1_section_12S.png`: F0 F1 C0 C1 K on a shared scale, and C0 - F0, C1 - F0, K - C0 (own scales), 12S, 85W to the coast, upper 1000 m.
- `pl1_residual_vs_correction.png`: surface residual and the fork's correction profile at the 12 points (C0 - C1 and F0 - F1 as markers).
- `pl1_map_surface_residual.png`: C0[0], F0[0] over the box, and the zoom on the 7 columns.

## 11. Limits

- Monthly-mean profiles and fields for the tables; day-by-day only for the RMS ranges and the box ranges of section 4a.
- RMS is unweighted over interface values (not thickness weighted).
- The threshold of the opposite-sign count is 1 % of the larger of the two compared profiles' max abs W (the brief does not say which profile).
- The 7-column explanation is verified on the monthly mean and per day for the flux; two columns (j = 114, 115) have a left-over
  mismatch of <= 1.8e-6 m/s that I did not trace.
- Float32 round-off as the cause of the 1e-12..5e-11 column-by-column difference between C0 and F0 is the likely reading
  (the pattern in the section is column-to-column noise); not tested.
- The GPU twin in `cuda/_nemo.py` was read, not run.
