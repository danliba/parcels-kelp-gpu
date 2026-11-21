# MERGE_SPEC — the contract between the Parcels fork and KELP

Status: contract v1, approved 2026-11-21 (D-042). Contract v0 (Phase 0) was written by the architect (P0-T0) under
D-001; contract v1 (Phase 1, parts A and B below) adds the full table of ORCHESTRA.md section 6. Every change is
marked with date and reason.

Change log
- 2026-11-20 contract v0 (Phase 0): section "Derived mesh for KELP (Phase 0)" created. Reason: D-001, D-002, D-003,
  D-004; decisions D-005..D-009.
- 2026-11-20 contract v0 (Phase 0) amendment (P0-T0 architect, re-run). Reason: the human approved OPEN-1..OPEN-9 as
  proposed and D-005..D-009, with D-005 amended for the east edge (option a). The conductor found 7 wet T cells in
  the last forcing column (0-based global x = 2604, ~70.08°W, ~21.2-21.6°S, Chilean coast), so rule 4 as first
  drafted would have refused. Changes: section 1 C8 and new C10; section 3 rule 4 and its test idea; section 4
  (mbathy carries the modification, new variable mbathy_raw, rule-4 attributes, raw zgr dtypes stated as float64);
  section 5 row 7 (dtype) and new row 9; section 6 PROVENANCE content; section 7 piece rule (derived mask);
  section 8 new subset rule4.
- 2026-11-20 contract v0 (Phase 0) amendment (P0-T0 architect, final pass). Reason: D-011 (east edge option a is
  permanent; the option (c) data request is dropped). Change: section 3 rule 4, last sentence only (the data-request
  wording replaced by the D-011 statement). The rule, R, the |R| == 7 test idea and all other text are unchanged.
- 2026-11-20 contract v0 (Phase 0) amendment (P0-T0 architect, r4). Reason: D-016 (deepest wet level mbathy = 49;
  approved 2026-11-20, human). Changes: section 4 new paragraph "Deepest wet level"; section 5 new row 10. The
  derivation of every variable and all other text are unchanged.
- 2026-11-21 contract v1 part A (Phase 1) DRAFT (P1-T1a architect). Reason: D-026; proposed D-027..D-032 (pending
  human). Changes: new part "Contract v1 (Phase 1 rows)" (v1.0-v1.10); section 4 "Deepest wet level": the count
  "1897" corrected to 1882 (audit I1-3, text only; no rule, value or test changed). The "Deferred to contract v1"
  table below is superseded for the rows covered by v1.1-v1.6.
- 2026-11-21 contract v1 part B (seam rows) DRAFT (P1-T1b architect). Reason: D-026; proposed D-033..D-041 (pending
  human). Changes: new part "Contract v1 (seam rows)" (v1.11-v1.21: OPEN-12..OPEN-20, status codes, storage,
  identity, RNG, time, GPU math mode, package identity, memory budget, plan items 1/3/4/6, tracer placement). Part A
  text unchanged. With part B the "Deferred to contract v1" table is superseded for every row except those v1.21
  leaves to the Phase 2 contract step.
- 2026-11-21 contract v1, approved 2026-11-21 (D-042) (P1-T1c architect). Reason: the human's approval at
  checkpoint 1 (D-042). Changes: every "DRAFT" / "draft, pending human (checkpoint 1)" / "proposed ... (pending
  human)" mark of parts A and B replaced by the approved status; OPEN tables v1.0 and v1.11 get a "Resolution"
  column (OPEN-16 resolved: the KELP golden stores lon, lat, z as float64); OPEN-4 (human): v1.5 W1, W5, W6 and the
  floor paragraph state that the fork's seam W is exactly 0 at the true floor H = zw[nlev−1] + e3b (partial bottom
  cell included) and that Fix_W as written is compared at wet points only, floor values reported; OPEN-14 (human):
  v1.17 is option (A) only, alternatives removed from the normative text (kept in the v1.11 table), revisit only in
  tuning (Phase 8); OPEN-10 (human): G1.3 uses the labelled salinity proxy (tolerances.yaml P1.G1.3); v1.20 items 1,
  3, 6 updated to match; in V3, K4, v1.12, v1.13 and v1.21 "recommended" became "approved" and the options not chosen
  are marked "not adopted"; v1.21 notes OPEN-16 resolved. No number, gate, suite or file prefix changed.
- 2026-11-21 contract v1 amendment (P1-T1d architect), reason D-045. The oracle-keeper (P1-T2, fixw/PROVENANCE.json)
  found that Fix_W cell 13 uses z = −depthw_ps (cell 7; cells 4-5: per column, per interface, cumsum of e3t_full on
  the raw mbathy, partial cell included), not the W file's 1-D depthw that v1.5 W6 expected. D-042 ("reproduce Fix_W
  as written") now names that z. Changes: v1.0 OPEN-4 resolution note; v1.3 V1 last-but-one sentence (the
  reproduction's z); v1.5 header, W6 (reproduction part and test idea) and the "Fix_W floor interface" paragraph (floor
  value exactly 0 by construction, NaN below the floor and on land, as written); v1.7 L4 (NaN in the golden); v1.8
  header and table (`fixw_reproduce` takes depthw_ps; new stub `fixw_depthw_ps`); v1.9 fixw listing and the
  paragraph after it (depthw_ps; NaN), new velocity-dtype note (w_vd f4 = KELP velocity_float32=True). The fork's
  seam W (W1, W5, W6 seam part) is unchanged. No number, gate, suite or file prefix changed.
- 2026-11-21 contract v1 amendment (P1-T1e architect), reason D-046 (P1-T3 "Contract issues"; item 1 pre-approved
  by the human 2026-11-21: "record the chosen module names in MERGE_SPEC"). Changes: v1.8 table gains the
  implementation module per interfaces file, new paragraph "Implementation modules and binding" (rule, __init__.py);
  v1.7 L1 and L3: the open north-edge faces V[:, ny−1, :] decode a raw NaN at k < face level to 0.0 and count it
  (no refusal there; every other L3 case unchanged), and the T/W wet-point refusal is exercised from Phase 2 (no
  Phase 1 interface has both the T/W values and the mesh); v1.1 H6 pointer to L3; v1.5 header and W2:
  w[:K] = (reverse cumsum over k of div) / area, one division after the sum; v1.6 header and new row P6: KELP's values of e3b,
  e3t, e3u, e3v and volume at land, frame and below-floor points. Interfaces docstrings and the binding block
  updated accordingly. No number, gate, suite, test path or file prefix changed.

## Deferred to contract v1 (stated so nobody assumes them)

contract v0 (Phase 0), 2026-11-20, reason: P0-T0 brief "out of scope: Phases 1+".

| Item (ORCHESTRA.md section 6) | Status in v0 | Why Phase 0 does not need it |
|---|---|---|
| Horizontal grid mapping, velocity location, vertical `s`, units, W, partial cells on the Parcels side, status codes, storage, identity, RNG, time owner, package identity, memory budget | v1 | Phase 0 runs stock Parcels and KELP unchanged on the derived data; no seam exists yet |
| GPU math mode (fastmath, FMA contraction, transcendental functions, bit-identical vs tolerance at G4.1/G4.2) | v1, must be decided before Phase 4 tests are frozen | No Phase 0 gate runs GPU numerics; G0.6 uses the GPU lock only |
| Plan inconsistencies 1-6 | v1 (each a DECISIONS entry) | Item 4: G0.2 holds no Ichthyop golden runs, consistent with ORCHESTRA's deferral to Phase 6. The others concern Phases 1-5 |

## Derived mesh for KELP (Phase 0)

contract v0 (Phase 0), 2026-11-20, reason: D-001, D-003 (adapter is tools/make_kelp_mesh.py, run by the data-clerk).

### 1. Conventions

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| C1 | Global ORCA indices | Global indices are 1-based (Fortran) in the files: the raw forcing `x`/`y` coordinate values (y = 1118..1554, x = 2126..2605) and every derived file's `x`/`y` coordinates and `orca_*_1based` attributes. In code, arrays are 0-based: g0 = g1 − 1. The raw forcing box starts at 0-based (y, x) = (1117, 2125). | For 5 random crop cells, raw hgr glamt at 0-based (ys + jc, xs + ic) equals the crop's glamt[jc, ic], and the crop's x[ic] == xs + ic + 1. |
| C2 | Crop is positional | KELP uses no coordinate values: mesh and forcing must have the same (ny, nx), and cell (jc, ic) is the same physical cell in every derived file. Crop-local (jc, ic) ↔ global 0-based (ys + jc, xs + ic) ↔ raw-forcing local (ys + jc − 1117, xs + ic − 2125). | x and y coordinate arrays are identical in mesh and all forcing crops; glamt of the mesh equals nav_lon of the grid_T crop at 4 corner cells within float32 rounding of nav_lon. |
| C3 | Staggering | NEMO and KELP use the same staggering: in each crop T(j,i) is the cell centre, U(j,i) its east face, V(j,i) its north face, F(j,i) its north-east corner. One identical slice is used for T, U, V and F. | glamu[j,i] lies strictly between glamt[j,i] and glamt[j,i+1]; gphiv[j,i] between gphit[j,i] and gphit[j+1,i]; F(j,i) is NE of T(j,i). |
| C4 | Elements and frame | KELP makes an element of T(j,i) only for j ≥ 1 and i ≥ 1 (corners F(j−1,i−1), F(j−1,i), F(j,i), F(j,i−1)). Crop row 0 and column 0 are a frame: their F points are the SW corners and their U/V values the west/south faces of the first element row/column. The frame is never a release region. | KELP `_nemo_cgrid_elem_ji` has no j = 0 or i = 0 entry. A wet element at (1, 1) has 4 finite corners and finite west/south face values where wet. |
| C5 | Vertical levels | k is 0-based (0 = surface, 49 = deepest of K = 50). `mbathy` = `bottom_level` = number of wet levels (1-based index of the bottom wet level; 0 = land). Wet ⇔ k < mbathy. The bottom wet cell is k = mbathy − 1. | For a column with mbathy = m: tmask[m−1] = 1, tmask[m] = 0 (if m < 50), e3t_0[m−1] == e3t_ps. |
| C6 | Depth sign and units | Depths, thicknesses and interfaces are in metres, positive down, relative to the rest surface (η = 0). zw = r_[0, cumsum(e3t_1d)] (KELP, reader.py:421), not gdepw_1d. Horizontal scale factors are in metres; glam/gphi are degrees east/north. | zw[0] == 0, zw increasing; the column depth of a known coastal column equals the sum of its e3t_0. |
| C7 | Velocity and tracer units and signs | The crops are copied unchanged: vozocrtx, vomecrty in m/s, positive towards increasing i / j (grid-relative; the grid is aligned with E/N in this region). vovecrtz in m/s, positive up (NEMO), not read by KELP (it computes its own W, positive down). votemper in °C, vosaline in PSU. float32, land = NaN. | The crop value equals the raw value at one cell per variable, including sign; NaN on a land face. |
| C8 | Land | Forcing land is NaN in the files. KELP turns NaN into 0 (_layout.py:211), zeroes u/v on faces the derived mask calls land (reader.py:202-206) and sets temp/salt to NaN at land T points (reader.py:767-772). The mesh mask comes from the derived mbathy only (raw mbathy with rule 4 of section 3 applied; amended 2026-11-20, D-005). Forcing NaN pattern = tmask / umask / vmask from the raw mbathy; it differs from the derived masks exactly on the rule-4 points (tolerances G0.5 mask_consistency). | A face between a wet and a land cell is NaN in grid_U, and umask = 0 there. |
| C9 | Time | Records are daily means stamped 12:00 UTC (time_counter copied unchanged). The run clock starts at record 0 = 2013-10-01T12:00:00. There is no extrapolation beyond the first or last record. | Crop time_counter[0] decodes to 2013-10-01T12:00, W10 time_counter[10] to 2013-10-11T12:00. |
| C10 | Crop-edge land (added 2026-11-20, D-005 amended) | Every T cell of the crop's last column (0-based global x = 2604, ~70.08°W) is land in the derived mesh at all levels (mbathy = 0), so the east raster edge, which KELP treats as open, is a closed wall. Raw wet cells there (7, ~21.2-21.6°S) keep their raw mbathy in `mbathy_raw`; the forcing keeps its raw finite values there. Units: mbathy and mbathy_raw are level counts (int16). | At one rule-4 cell: mesh mbathy == 0, mbathy_raw == raw zgr mbathy > 0, tmask[:, j, −1] == 0, raw grid_T votemper[0] finite, KELP temp NaN and KELP u on its west face 0.0. |

### 2. Time windows (D-002, amended; D-008 for M31)

| Window | Records | Times (12:00 stamps) | Run length | Used by |
|---|---|---|---|---|
| W10 | 0-10 (11 records) | 2013-10-01 12:00 .. 2013-10-11 12:00 | 10 days = 864000 s | golden runs (G0.2), tests, benchmark case 1 (G0.3), accuracy after 10 days |
| M31 | 0-30 (31 records) | 2013-10-01 12:00 .. 2013-10-31 12:00 | at most 30 days = 2592000 s (no record after 10-31 12:00) | benchmark case 2, Phase 5 |
| F1 | 0 only | 2013-10-01 12:00, held constant | any | only tests that need a frozen field on purpose. Taken from W10 record 0; there is no separate file. |
| PIECE | 0-2 (3 records) | 2013-10-01 12:00 .. 2013-10-03 12:00 | at most 2 days | G0.1 test piece only |

### 3. Peru box crop rule (D-005, amended 2026-11-20)

Target: T cells between 30°S and 0°, from 100°W east to the coast, inside the raw forcing box
(0-based global y 1117..1553, x 2125..2604). The crop is one rectangular slice in global 0-based indices,
rows ys..ye and columns xs..xe inclusive. The same slice is used for T, U, V and F and for the mesh and every forcing
file. The crop tool computes the slice from the raw hgr. This region is Mercator-regular, but the rule does not rely
on that: row and column tests use the min/max over the slice.

1. South: ys = 1117 (first forcing row) is the frame row. The first element row is 1118 (about 29.88°S). The
   forcing does not reach 30°S with a frame row, so the target's south edge is the second forcing row and there is no
   southern margin (approved 2026-11-20, human). The south edge is an open boundary: particles crossing it leave the
   domain.
2. North: j0 = the largest row with max over the slice's columns of gphit ≤ 0.0. Then ye = j0 + 12 (12-cell
   margin, about 1° at 1/12°; approved 2026-11-20, human). ye must be ≤ 1553. The north edge is an open boundary.
3. West: i0 = the smallest column with min over the slice's rows of glamt ≥ −100.0. The first element column is
   i0 − 12 (12-cell margin) and xs = i0 − 13 (frame column).
4. East (amended 2026-11-20, D-005 option a; reason: the last forcing column has 7 wet T cells at about
   21.2-21.6°S, Chilean coast, measured by the conductor, so the first rule "last column must be land, else refuse"
   would have refused): xe = 2604 (0-based global, 1-based 2605, ~70.08°W), the last forcing column. KELP treats the
   raster edge as open (_mesh.py:217-222: the last column's U face level is the cell's own level), so a wet cell
   there would get an open east face instead of a coast wall. Therefore the derived mesh makes every wet T cell of
   the crop's last column land at all levels: for every row j in ys..ye with raw mbathy[j, xe] > 0, the derived
   mbathy[j, xe] := 0. Call this set of columns R. The crop tool computes R from the raw zgr (it does not hard-code
   7 cells) and records it (section 4 and 6). Everything derived from mbathy (tmask, bottom_level, top_level, e3t_0,
   e3u_0, e3v_0) is computed from the modified mbathy. The forcing crops are not modified; they keep the raw finite
   values on R and its faces. The mask check (tolerances G0.5 mask_consistency) reports R and its faces as the
   only expected mismatch set; any other mismatch fails and goes to the human as a finding. Consequence: the coast
   at 21.2-21.6°S is a wall at 70.08°W, a few km west of the true coast. Option (a) is permanent (amended
   2026-11-20, reason D-011): the data end at the coast, and the 7 landed cells are a one-cell sliver south of the
   nursery zones (6-16°S); RISKS.md R-003 accepted.
5. Faces and corners: every element T(j,i) (crop-local 1 ≤ j ≤ ny−1, 1 ≤ i ≤ nx−1) has its west face U(j,i−1),
   east face U(j,i), south face V(j−1,i), north face V(j,i) and F corners F(j−1,i−1), F(j−1,i), F(j,i), F(j,i−1),
   all inside the slice. U of the last column (land wall by rule 4) and V of the last row (open boundary) are kept
   as read in the forcing.
6. Recorded values: ys, ye, xs, xe (0-based and 1-based), j0, i0, (ny, nx) and the R list go into PROVENANCE.json
   and the files' attributes. The slice is about 373 columns wide (x 1-based ≈ 2233..2605); this is informative,
   not tested.

Test ideas (test_g05_crop_rule.py): recompute the slice from raw hgr by rules 1-3 and compare with PROVENANCE;
rule 4: recompute R = {j : raw zgr mbathy[j, 2604] > 0, ys ≤ j ≤ ye} and compare with PROVENANCE "crop_rule4_landed"
(1-based j, i and raw mbathy) and with the mesh (mbathy == 0 and mbathy_raw == raw mbathy on R; mbathy ==
mbathy_raw elsewhere; tmask[:, :, −1] == 0 everywhere); assert |R| == 7 with all gphit in −21.7..−21.1 (the
conductor's measurement of 2026-11-20; a different R is a finding for the human, not an automatic update); KELP's
U face levels of the last column are all 0; KELP's elem_ji covers rows 1..ny−1 and columns 1..nx−1 only; the F
corners of the element at (ny−1, nx−1) are finite.

### 4. Adapter output schema (tools/make_kelp_mesh.py, D-006)

File: `~/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc` (NETCDF4, uncompressed or zlib level ≤ 4, no
`_FillValue` on any variable, no scale/offset). Dims: `z` = 50, `y` = ny, `x` = nx (no `t` dim; KELP squeezes).

All raw zgr fields are float64 except mbathy (int16), measured by the conductor 2026-11-20 (amended 2026-11-20;
the v0 draft assumed float32 for hdept/hdepw). The data-clerk records the raw dtypes in PROVENANCE.json.

"Rule 4" below is section 3 rule 4 (D-005 amended); R is its set of landed columns.

| Variable | Dims | dtype | Source / derivation | Carries the rule-4 modification? |
|---|---|---|---|---|
| x | (x) | int32 | 1-based global ORCA i (xs+1 .. xe+1) | no |
| y | (y) | int32 | 1-based global ORCA j (ys+1 .. ye+1) | no |
| glamt, gphit, glamu, gphiu, glamv, gphiv, glamf, gphif | (y, x) | float64 | raw hgr, sliced, values unchanged | no |
| e1t, e2t, e1u, e2u, e1v, e2v, e1f, e2f | (y, x) | float64 | raw hgr, sliced, values unchanged (must be > 0) | no |
| mbathy | (y, x) | int16 | raw zgr, sliced, then rule 4: 0 on R | **yes** |
| mbathy_raw | (y, x) | int16 | raw zgr mbathy, sliced, unchanged (added 2026-11-20, so the original level count of R is kept). Not read by KELP. | no (holds the original) |
| e3t_ps, e3w_ps, hdept, hdepw | (y, x) | float64 (as in raw zgr) | raw zgr, sliced, values unchanged. Not read by KELP on the 3-D path (reader.py:467) | no: raw values kept on R, so raw-only checks (G0.5b brackets) still see the true bathymetry |
| e3t_1d, e3w_1d, gdept_1d, gdepw_1d | (z) | float64 | raw zgr 1-D `e3t_0`, `e3w_0`, `gdept_0`, `gdepw_0`, renamed (the name e3t_0 is now the 3-D field), values unchanged (already float64) | no |
| tmask | (z, y, x) | int8 | tmask[k] = 1 if k < mbathy else 0 (derived mbathy) | yes (0 at all levels on R) |
| bottom_level | (y, x) | int32 | = mbathy (0 on land) | yes (0 on R) |
| top_level | (y, x) | int32 | = 1 if mbathy > 0 else 0 (no cavities) | yes (0 on R) |
| e3t_0 | (z, y, x) | float64 | e3t_1d[k] everywhere, except e3t_0[mbathy−1] = e3t_ps where mbathy ≥ 1 | yes (R is land: e3t_1d at every level, no e3t_ps) |
| e3u_0 | (z, y, x) | float64 | min(e3t_0[k, j, i], e3t_0[k, j, i+1]) at every k (NEMO partial-step rule) | yes (computed from the modified e3t_0; faces touching R are land) |
| e3v_0 | (z, y, x) | float64 | min(e3t_0[k, j, i], e3t_0[k, j+1, i]) at every k | yes (as e3u_0) |

Neighbours i+1 and j+1 at the crop's last column and row come from the global zgr (the adapter derives on the
slice extended by one row north and one column east, then drops the extension). They are never extrapolated. Rule 4
applies to the crop's last column only, not to the extension column.

Global attributes (KELP reads the layout and vertical ones below; the draft said "the first five" for a list of six):
`VertCoord = "zps"` (KELP _refuse_unsupported_vertical: must be zco or zps; also the marker that the vertical grid
has partial steps), `ln_zps = 1` (int32), `IsfCav = 0` (int32), `Iperio = 0`, `Jperio = 0`, `NFold = 0` (int32;
a regional crop: no E-W periodicity, no fold; Jperio = 1 would be refused, Iperio = 1 would only add a note).
Do not write `NFtype`. Provenance: `contract = "MERGE_SPEC contract v0 (Phase 0)"`, `crop_rule = "D-005 (amended
2026-11-20, east edge option a)"`, `orca_j0_1based = ys+1`, `orca_i0_1based = xs+1`, `orca_global_shape = [3059,
4322]`, `source_hgr_sha256`, `source_zgr_sha256` (must match ~/data/raw/README.md), `tool = "tools/make_kelp_mesh.py"`,
`tool_git_commit`. Rule 4 (added 2026-11-20): `crop_rule4_n_landed` (int32, |R|), `crop_rule4_j_1based`,
`crop_rule4_i_1based`, `crop_rule4_mbathy_raw` (int32 arrays of length |R|, same order as PROVENANCE.json).

What KELP does with it (reader.py:400-506): tmask is present, so it is used (bottom_level/top_level/e3t_1d are the
fallback and must agree with it). zw = r_[0, cumsum(e3t_1d)]. e3t_0, e3u_0, e3v_0 present → zps path, e3b =
e3t_0[nlev−1]. _check_zps_rule must pass. e2u/e1v are present → model face widths. The layout is regional. KELP
sees R as land (nlev 0), so the last column's east faces have face level 0, a closed wall.

Deepest wet level (added 2026-11-20, reason D-016): the maximum mbathy in GLORYS is 49 (global, measured by the
conductor); NEMO level jpk = 50 (k = 49) is always land. In a column with mbathy = 49 the deepest wet cell k = 48 is
stretched to the true bathymetry: e3t_ps == hdepw − gdepw_1d[48] exactly (0 m at all 1882 such Peru columns; count corrected 2026-11-21, audit I1-3, text only), up to
~2 × e3t_1d[48] (measured max 2.02). The derivation does not change: e3t_0[48] = e3t_ps as for every bottom cell, and
e3u_0/e3v_0 take the min as everywhere. At mbathy < 49, e3t_ps ≤ e3t_1d[mbathy−1] (ratio ≤ 1.0 measured) and the
identity holds only to 0.082 m. KELP takes e3b = e3t_0[nlev−1] without a special case and accepted such cells in the
test-engineer's synthetic run. G0.5b (tolerances.yaml schema, hdept_hdepw_brackets) checks the identity exactly at
mbathy = 49 and keeps the approved bounds for mbathy < 49. Not test-data specific: the real forcing uses the same mesh.

### 5. Derivation vs KELP's _check_zps_rule vs Fix_W — conflicts stated, not silently chosen

| # | Point | KELP (_vertical.py:44, reader.py:430-444) | Fix_W.ipynb cells 4-6 | Contract (D-006) |
|---|---|---|---|---|
| 1 | Wet levels | wet ⇔ k < nlev (tmask), contiguous from the surface | wet ⇔ z+1 ≤ mbathy | same: k < mbathy. No conflict. |
| 2 | Bottom cell | e3b = e3t_0[nlev−1] | e3t_ps where z+1 = mbathy (also for mbathy = 1) | e3t_0[mbathy−1] = e3t_ps. No conflict. |
| 3 | Above the bottom | e3t_0 must equal e3t_1d within 1e-3 rel | e3t_0 (1-D) | exactly e3t_1d. No conflict. |
| 4 | Below the bottom and on land | value unused for T; NaN would become 0 | NaN | **Conflict in representation.** The contract follows NEMO's mesh_mask convention: e3t_1d (finite) below the bottom and on land. Reasons: KELP converts NaN to 0, and a 0 below the bottom would make `_partial_level` mark the first land level of every full-bottom face as partial with thickness 0. KELP is validated on NEMO-native files, which carry e3t_1d there. G0.5b compares wet cells only. |
| 5 | Faces | e3u = min(e3t(i), e3t(i+1)) at the face's bottom level; reference above. Checked on interior faces only. | does not compute faces | NEMO rule (min) at every level, which equals KELP's rule wherever KELP checks. The crop-edge faces, which KELP does not check, are computed from the global neighbour and checked in G0.5b faces. |
| 6 | Column depth | floor = zw[nlev−1] + e3b, zw from cumsum(e3t_1d) | H_bottom = Σ e3t_full | Same terms. Exact equality needs the same summation order, which is not guaranteed (tolerances G0.5b column_depth_fixw). |
| 7 | Bathymetry | not used when 3-D (depth2d skipped, reader.py:467) | not used | **Conflict with the brief.** The invariant is against hdepw (column depth), not hdept (bottom T depth). It is not exact, because NEMO's gdepw differs from cumsum(e3t_1d): measured max 1.06 m at k = 39 (~1810 m), max relative 1.1 % at shallow levels (conductor, 2026-11-20; D-007; tolerances approved 2026-11-20). hdept/hdepw are float64 in the raw file. |
| 8 | e3t_ps on land | not read | masked out | ignored. NEMO 3.x writes e3t_0(mbkt)·tmask, which is 0 on land. The data-clerk confirms. |
| 9 | Rule-4 cells R (added 2026-11-20, D-005 amended) | land (nlev 0), since it reads the derived tmask; faces to R have level 0 | wet (Fix_W uses the raw mbathy) | **Deliberate difference.** The derived mesh makes R land (section 3 rule 4). G0.5b excludes R from the adapter-vs-Fix_W value comparisons and checks the wet-set difference = E_T exactly; raw-only checks keep R using mbathy_raw. |
| 10 | Deepest wet level, mbathy = 49 (added 2026-11-20, D-016) | e3b = e3t_0[nlev−1], no special case; accepted cells with e3t_ps up to ~2 × e3t_1d[48] in the test-engineer's synthetic run | e3t_ps where z+1 = mbathy, no special case | No conflict in the derivation: e3t_0[48] = e3t_ps (row 2). mbathy max is 49 in GLORYS (level jpk = 50 always land); cell k = 48 is stretched to the bathymetry, e3t_ps == hdepw − gdepw_1d[48] exactly, up to ~2 × e3t_1d[48]. The G0.5b bounds e3t_ps ≤ e3t_1d[mbathy−1]·(1 + 1e-3) and hdepw ≤ gdepw_1d[m] + s hold only for mbathy < 49; at mbathy = 49 both are replaced by that identity (abs 0, rel 0). |

### 6. Derived file names and layout

```
~/data/derived/p0/
  MANIFEST.sha256                     sha256 of every file below (data-clerk; G0.5 verifies)
  PROVENANCE.json                     inputs (path, sha256 = ~/data/raw/README.md), tools + git commit, slices
                                      (Peru and piece, 0- and 1-based), raw dtypes of the zgr variables, env versions,
                                      created_utc, and "crop_rule4_landed": list of {j_1based, i_1based, j0, i0,
                                      mbathy_raw, glamt, gphit} for every cell of R (added 2026-11-20, D-005 amended)
  mesh/PSY4V3R1_peru_mesh_mask.nc
  forcing/m31/PSY4V3R1_peru_1d_20131001_20131031_grid_T.nc   votemper + vosaline (from T_ and S_2013-10.nc)
  forcing/m31/PSY4V3R1_peru_1d_20131001_20131031_grid_U.nc   vozocrtx
  forcing/m31/PSY4V3R1_peru_1d_20131001_20131031_grid_V.nc   vomecrty
  forcing/m31/PSY4V3R1_peru_1d_20131001_20131031_grid_W.nc   vovecrtz (Phase 1; KELP never reads grid_W)
  forcing/w10/PSY4V3R1_peru_1d_20131001_20131011_grid_{T,U,V,W}.nc   records 0-10, bit-equal subset of m31
  piece/PSY4V3R1_piece_mesh_mask.nc                          sub-slice of the Peru mesh file (adapter not re-run)
  piece/PSY4V3R1_piece_1d_20131001_20131003_grid_{T,U,V,W}.nc       records 0-2, sub-slice of w10
```

KELP finds grid_U and grid_V by swapping the `grid_T` token in the basename (reader.py:244), so each basename holds
`grid_T` exactly once. The forcing crops keep raw variable names, dtypes, attributes, `time_counter`, the depth
coordinates (deptht/depthu/depthv/depthw), `nav_lon`/`nav_lat`, and `x`/`y` (1-based global). They are not modified
by rule 4. Each file carries the same provenance attributes as the mesh. Dataset selector for the suites:
`ORCHESTRA_P0_DATASET=peru|piece` (default peru; the gates use peru). Golden outputs (D-009, approved 2026-11-20):
`~/data/golden/p0/{parcels,kelp,analytic}/`, each with a PROVENANCE.json.

### 7. G0.1 test piece (D-008)

A sub-slice of the Peru crop, 32 × 32 T cells (row 0 and column 0 are its frame), records 0-2 (window PIECE);
approved 2026-11-20 (human):
- rows: jc = the Peru-crop row whose median gphit is closest to −12.0. Piece rows jc−15 .. jc+16.
- columns: ie = the smallest Peru-crop column with tmask[0, rows, ie] == 0 for all piece rows (all land), where
  tmask is the derived mask of the Peru mesh file, i.e. with rule 4 applied (amended 2026-11-20). Piece columns
  ie−31 .. ie. Near 12°S the coast lies near 77°W, far west of 70.08°W, so the piece contains no cell of R; the
  test asserts this (piece mbathy == piece mbathy_raw).
- It contains open west/north/south edges, coast, shelf partial bottom cells and slope/trench columns down to the
  deep levels near 12°S off Callao.
- mesh: the Peru mesh file sliced, including mbathy_raw (e3u_0/e3v_0 at the piece's last column/row stay as
  derived from the true neighbour). Forcing: the W10 crop sliced, records 0-2.
- Size: about 32·32·50·3·4 B ≈ 0.6 MB per 3-D variable, so the suites' I/O is negligible against the 60 s limit.
Test idea: the piece equals the Peru crop at the recorded offset, bit for bit; KELP loads the piece mesh in zps mode.

### 8. Sampled subsets (used by tolerances.yaml)

All masks here are the derived masks (rule 4 applied) unless a subset says otherwise.
- edges: frame row/col, first and last element row/col, the column i0 (100°W) and the row j0 (0°).
- coast: wet surface T cells with at least one land T cell in their 8-neighbourhood (surface).
- partial_bottom: wet columns with e3t_ps < e3t_1d[mbathy−1]·(1 − 1e-4), sampled at k = mbathy−1, and at the
  first land level k = mbathy where < 50.
- interior: wet element cells that are not coast and not on an edge line.
- rule4 (added 2026-11-20, D-005 amended): every point of E_T, E_U, E_V (tolerances.yaml header): the T points of
  R at k < mbathy_raw and the U/V faces that are wet in the raw mask and land in the derived mask. Sampled
  completely, no RNG.
- RNG: numpy.random.default_rng(20131001). The drawn indices are stored in the results JSON for replay.

## Contract v1 (Phase 1 rows)

contract v1 part A (Phase 1), 2026-11-21, P1-T1a architect. Reason: D-026 (contract v1 in two sessions; this part
covers the ORCHESTRA.md section 6 rows horizontal grid, velocity location, vertical, velocity units, W, partial cells,
plus land decoding I1-1 and plan item 5). Status of every subsection: **contract v1, approved 2026-11-21 (D-042)**
(amended 2026-11-21, P1-T1c, reason D-042: was "draft, pending human approval at checkpoint 1"). Decisions
D-027..D-032 (DECISIONS.md, approved 2026-11-21, D-042). Nothing here changes a Phase 0 gate or tolerance. Part B
(P1-T1b) adds the remaining rows.

### v1.0 Open items (part A)

Written 2026-11-21 (P1-T1a); resolved 2026-11-21 by the human at checkpoint 1 (D-042), column "Resolution" added
2026-11-21 (P1-T1c, reason D-042). The columns "Options" and "Recommended" are kept as the record of the question;
the normative text of v1.1-v1.9 and the P1 tolerances/gates follows the "Resolution" column.

| OPEN | Question | Options | Recommended | Resolution (human, 2026-11-21, D-042) |
|---|---|---|---|---|
| OPEN-1 | Halo/padding scope of the conversion (G1.1 "incl. halo") | (a) regional layout only (no halo, no padding row/column: pad_cols = pad_row = False, c0 = 0, ni = 0); periodic/folded layouts refused and the refusal tested; (b) implement KELP's canonical halo/fold copies now | (a): the Peru crop has no halo; (b) has no Phase 1 data to test against | (a), as recommended |
| OPEN-2 | Is continuity W exactness a P gate? ORCHESTRA's G1.1 names fluxes and volumes only, G1.4 the surface fix | (a) P entry in G1.4 (wfield, test_g14_continuity_w.py, abs 0 vs fixture w_cont); (b) report only in G1.3 | (a): every later W check depends on it | (a), as recommended |
| OPEN-3 | w_source / w_surface: which W may get the fix, production default | (a) continuity + residual (KELP); (b) file + fixw (the human's W_YYYY-MMfc.nc practice); (c) continuity + fixw; (d) file + residual (stock Parcels) | Keep all four in the contract (one function, two enums); tests and golden parity use (a); the human picks the production default after G1.3 | As recommended: all four kept; tests and golden parity use continuity + residual; the production default is the human's choice after G1.3 (still open until then, v1.5 W8) |
| OPEN-4 | Fix_W's z and its floor value | d = the W file's depthw (gdepw_1d) or zw = cumsum(e3t_1d); floor interface compared or not | Reproduction uses depthw (the oracle-keeper confirms cell 13 and records it); compare at wet W points k < mbathy_raw only; report the floor values (they are not 0 in Fix_W unless masked) | Reproduce Fix_W **as written** (the notebook's own z and H_bottom, recorded by the oracle-keeper; depthw expected); compare at wet W points k < mbathy_raw only; report the floor values without gating them. The intended behaviour, and the fork's, is **W = 0 at the true floor including partial cells**: the fork's `surface_fix` / `w_at_seam` use the true column depth H = zw[nlev−1] + e3b (partial bottom cell from the derived mesh), so W = 0 exactly at d = H (v1.5 W1, W5, W6). G1.4 surface_and_floor_zero gates the fork's output; G1.4 fixw_reproduction_day gates the Fix_W-as-written reproduction at wet points. Note 2026-11-21 (P1-T1d, reason D-045): the notebook's z is **z = −depthw_ps** (cells 4-5 and 7, per column, partial cell included; found by P1-T2, fixw/PROVENANCE.json), not the expected depthw; floor value 0 by construction, still reported, not gated (v1.5 W6 and floor paragraph) |
| OPEN-5 | Fill decoding before the Fix_W golden | (a) decode 9.96921e36 → NaN first (v1.7 L2), then cells 10-19; (b) run on the file as is | (a): cell 12's fillna(0) presumes NaN land; (b) puts 1e37 into land columns | (a), as recommended |
| OPEN-6 | G1.2 (mesh adapter passes KELP's zps checks) | (a) gate = re-run of tests/contract/data/test_g05_mesh_kelp.py at the Phase 1 commit; (b) mark G1.2 "n/a, gated in G0" with no test | (a): no new code, regression evidence at the P1 commit; the fork adds no adapter (v1.6 P1) | (a), as recommended |
| OPEN-7 | Units seen by user kernels | (a) Parcels' degrees/s on spherical meshes; (b) m/s everywhere on the KELP path | (a): user-facing API unchanged; the KELP path is SI internally (v1.4) | (a), as recommended |
| OPEN-8 | Owner and lifetime of s | (a) kernel-local per step, state carries z in metres (KELP); (b) s persisted in the particle state | (a): bit-compatible with the oracle; (b) changes depth semantics at partial cells | (a), as recommended |
| OPEN-9 | G1.5 "yes" thresholds | values in tolerances.yaml P1.G1.5 | as written (1e-6° for separability, 1e-4 relative for spacing and scale factors) | As written, as recommended |
| OPEN-10 | G1.3 "river mouths" | (a) a list of mouths (lat, lon) from the human; (b) a proxy: coastal surface cells with vosaline < 34.0 PSU at record 0 | (a) if the human gives a list before the G1.3 run, else (b) labelled as a proxy | (b): the labelled salinity proxy (coastal surface cells, vosaline < 34.0 PSU, W10 record 0); no list of mouths (test data). tolerances.yaml P1.G1.3 |
| OPEN-11 | Plan item 5 timing (D-027) | one day now (G1.4), the month in a new gate G1.4b in group P4b (after the Phase 4 gate, before Phase 5 tests are frozen) | as proposed | As proposed (D-027) |

### v1.1 Horizontal grid (row 1)

Written 2026-11-21 (P1-T1a), reason D-026; D-029. Contract v1, approved 2026-11-21 (D-042). Sources: KELP _layout.py:31-89,
_mesh.py:16-140 and 204-224; Parcels convert.py:328-416, _sgrid/core.py:36-62. Indices crop-local 0-based (C2).

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| H1 | Layout (regional) | The Peru crop has the KELP layout `NemoCgridLayout(raw_shape=(ny, nx))`: halo_cols = halo_row = periodic = False, fold = None, so pad_cols = False, pad_row = False, shape = raw_shape (no padding row or column added), c0 = 0, ni = 0 (not periodic), J = ny − 1. The canonical raster is the raw raster; KELP's `nemo_cgrid_to_canonical` only turns NaN/inf into 0 (no copies). Halo: none. A periodic or folded (global ORCA) layout is refused by the fork in Phase 1 (OPEN-1). | `detect_layout(mesh)` returns these values; KELP's layout label from the fixture equals "no fold; unjoined raster edges (open where wet): S, N, E, W"; a synthetic mesh with Iperio = 1 or NFold = 1 is refused with a message naming the attribute. |
| H2 | Nodes | SGRID nodes of `nemo_to_sgrid` are (glamf, gphif) on dims (y, x), renamed lon/lat, degrees east/north. Node (y = j, x = i) is F(j, i) of the crop: identity mapping, no offset, float64 values copied. KELP's nodes are the same F points (only those used by a kept element). | For 200 sampled wet elements, fork lon[j, i] == mesh glamf[j, i] == KELP NE corner lon of element (j, i) (fixture F2_lon), bit for bit; same for lat. |
| H3 | Elements | KELP element (j, i) = wet T cell, 1 ≤ j ≤ ny − 1, 1 ≤ i ≤ nx − 1, corners SW = F(j−1, i−1), SE = F(j−1, i), NE = F(j, i), NW = F(j, i−1). Parcels node-cell (yi, xi) has corners (yi, xi), (yi, xi+1), (yi+1, xi+1), (yi+1, xi) in that order (CGrid_Velocity px/py, _xinterpolators.py:228). Mapping: **j = yi + 1, i = xi + 1**. The sets coincide: 0 ≤ yi ≤ ny − 2, 0 ≤ xi ≤ nx − 2. | For the sampled elements, the 4 Parcels corners at (yi, xi) = (j−1, i−1) equal KELP's F0..F3 (SW, SE, NE, NW) lon/lat in that order; `kelp_elem_to_sgrid_cell` and its inverse round-trip on all elements. |
| H4 | SGRID padding | face_dimensions `x_center:x (padding: low)`, `y_center:y (padding: low)`: n_faces = n_nodes (get_n_faces). Face index x_center = i is T column i, which lies between node columns i − 1 and i; x_center = 0 (and y_center = 0) is the LOW padding face = the frame column (row) of C4, which has no node to its west (south) and no element. vertical `depth_center:depth (padding: high)`: T level k lies between W interfaces k and k + 1. | sizes: x_center == x == nx, y_center == y == ny; glamt[j, i] lies between glamf[j, i−1] and glamf[j, i] for 5 sampled cells with i ≥ 1. |
| H5 | Frame and dry ring | Row 0 and column 0 are the frame (C4): no element; U(j, 0) and V(0, i) are the west / south faces of the first element column / row and are read. KELP adds ONE ring of dry zero-velocity elements (8-neighbourhood of the wet region) after the wet ones; the conversion layer delivers the wet elements only (`elem_ji` = KELP elem_ji[:n_wet]); the ring and what happens beyond it belong to the kernel and the status-code table (part B). | `ConvertedMesh.elem_ji` equals the fixture's wet elem_ji (same order, np.nonzero order of the wet mask); no element has j = 0 or i = 0. |
| H6 | Open raster edges | S, N, W edges are open where wet (KELP: "unjoined raster edges (open where wet)"); the E edge is closed by rule 4 (land). Face levels: fu[:, :-1] = min(lev(i), lev(i+1)), the last column takes its own level; fv likewise for the last row (_mesh.py:220-223). So the north faces of the last row V(ny−1, i) carry the read flux (open), the east faces of the last column U(j, nx−1) have face level 0 (wall). GLORYS masks V(ny−1, i) by the outer neighbour outside the crop, so the raw file can hold NaN there at k < face level; v1.7 L3 decodes it to 0.0 and counts it (added 2026-11-21, P1-T1e, reason D-046). | face_levels_u[:, −1] == 0 everywhere; face_levels_v[−1, :] == nlev[−1, :]; fork face levels equal the fixture's at every cell. |
| H7 | dtypes | Index arrays int64 (elem_ji), level counts int32; coordinates and metrics float64 as in the derived mesh. | dtype assertions in test_g11_index_mapping. |

### v1.2 Velocity location (row 2)

Written 2026-11-21 (P1-T1a), reason D-026; D-029. Contract v1, approved 2026-11-21 (D-042). Sources: _mesh.py:24-27, 241-245;
nemo_cgrid.py:183-186; convert.py:358-367, 395-408.

Mapping table (record t, level k, crop-local (j, i); "elem" = KELP element):

| Quantity | KELP raster | SGRID variable and dims after `nemo_to_sgrid` | SGRID index | Physical position | Role for elem (j, i) |
|---|---|---|---|---|---|
| u (vozocrtx, m/s, +i) | u[k, j, i] | U (time, depth_center, y_center, x) | U[t, k, y_center = j, x = i] | east face of T(j, i): lon of F column i, lat of T row j | east face of elem (j, i); west face of elem (j, i+1) |
| v (vomecrty, m/s, +j) | v[k, j, i] | V (time, depth_center, y, x_center) | V[t, k, y = j, x_center = i] | north face of T(j, i) | north face of elem (j, i); south face of elem (j+1, i) |
| F corner | glamf/gphif[j, i] | lon/lat (y, x) | (y = j, x = i) | NE corner of T(j, i) | NE corner of elem (j, i) |
| W (vovecrtz, file) | w[k, j, i], k = 0..K | W (time, depth, y, x) (dims not renamed by nemo_to_sgrid) | W[t, k, y = j, x = i] | top interface of T(k, j, i), horizontal position of T(j, i) | top of level k of elem (j, i) |

Fluxes of elem (j, i), positive towards +i / +j (nemo_cgrid.py:183-186): west U0 = u[j, i−1]·e2u[j, i−1], east
U1 = u[j, i]·e2u[j, i], south V0 = v[j−1, i]·e1v[j−1, i], north V1 = v[j, i]·e1v[j, i] (times e3u / e3v in 3-D, v1.6).
No index shift and no averaging anywhere: the SGRID index equals the raster index for U, V and W. Velocities are
grid-relative (+i, +j), which is E/N in the Peru box (C7); no rotation is applied.

Notes. (1) `nemo_to_sgrid` renames only U's y and V's x; T, S and W keep (y, x), so stock Parcels places them on node
dims. The fork's KELP path does not use that placement: T/S are T-cell values of elem (j, i) (KELP
sample_field_nemo_cgrid) and W is on the raster of the table. Tracer sampling is Phase 2 (part B or later; not a
G1 gate). (2) Stock Parcels' `CGrid_Velocity` offsets are not part of this contract; the test-engineer pins which U
indices it reads for node-cell (yi, xi) (expected U[yi+1, xi] and U[yi+1, xi+1] under LOW padding, i.e. the west and
east faces of elem (yi+1, xi+1)); a different result is a finding for the architect, not an automatic update.

Cell-level test idea (test_g11_index_mapping): a synthetic grid_U/grid_V with u[k, j, i] = 1e4·k + 100·j + i + 0.25
(unique, exact in float32 for the piece) goes through `nemo_to_sgrid` and `face_velocities_from_sgrid`; the result
equals `face_velocities` from the files bit for bit and, for 50 sampled elements, the west/east/south/north values
are the codes of (j, i−1), (j, i), (j−1, i), (j, i). Then the real W10 record 0 at the sampled cells equals the
fixture's u, v.

### v1.3 Vertical (row 3)

Written 2026-11-21 (P1-T1a), reason D-026; D-032. Contract v1, approved 2026-11-21 (D-042). Sources: nemo_cgrid.py:11-32;
_vertical.py:91-115; reader.py:720-745; convert.py:321-325, 406.

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| V1 | Interfaces | Level k is 0-based, K = 50 (C5). The seam's interfaces are KELP's zw (K+1,) = r_[0, cumsum(e3t_1d)], metres, positive down, float64 (C6). The W file's depthw coordinate (= gdepw_1d) and the SGRID `depth` node coordinate built from it are NOT used for s or metres on the KELP path (they differ from zw by up to 1.06 m, D-007). The Fix_W reproduction uses neither depthw nor zw: it uses Fix_W's own per-column interface depth depthw_ps (v1.5 W6; amended 2026-11-21, P1-T1d, reason D-045: was "uses depthw, because Fix_W does"). Parcels' SGRID has 50 W nodes (interfaces 0..49) and no node for interface 50; interface 50 is the floor of level 49, which is always land (D-016), so nothing is lost. | ConvertedMesh.zw == fixture zw bit for bit; zw[0] == 0; len(zw) == 51; the report lists max abs(zw[:50] − depthw). |
| V2 | s coordinate | s = k + zeta, dimensionless; k = the level containing the particle, zeta ∈ [0, 1] the fraction of that cell's own thickness e3t[k, j, i] (partial bottom cell included), measured from its top interface. s grows downward (with depth). Inside a cell dzeta/dt = Wflux/Vol with W positive down. | For a wet cell (k, j, i): z = zw[k] → s = k; z = zw[k] + 0.5·e3t[k, j, i] → s = k + 0.5 (Phase 2 kernel test). |
| V3 | Who owns s | The kernel owns s (parcels.gpu, KELP numerics). s is local to one step: z → s with the start cell at step start, s → z with the end cell at step end, as KELP (nemo_cgrid.py:17-18). Every interface outside the kernel (particle state, output, user kernels, the conversion layer) carries depth z in metres positive down, which is Parcels' convention after `_flip_w_to_positive_down` (convert.py:321). OPEN-8 (a), approved 2026-11-21 (D-042); s is not persisted in the particle state. | Phase 2: one step of a particle at rest in a zero field returns the same z bit for bit; a side-face crossing into a thinner bottom cell keeps s and changes z (KELP behaviour). |
| V4 | Metres from s | z = zw[k] + zeta·e3t[k, j, i] with e3t the "shrunk" partial-cell thickness (KELP `nemo_partial_cells: shrunk`, the mode used by every oracle run, kelp_dump.py:25). Depth in metres therefore jumps at a side face between cells of different bottom thickness (bottom level only). "porous" is not supported in v1. | z at s = nlev (floor) equals column depth H = zw[nlev−1] + e3b. |
| V5 | Clamps | s is clamped at the surface only (s ≥ 0); never at the bottom (a level at or below a column's floor is land, zero velocity). This holds for every `w_surface` option (v1.5). | Phase 2: a particle at s = 0 with an upward residual W stays at s = 0. |

### v1.4 Velocity units at the kernel boundary (row 4)

Written 2026-11-21 (P1-T1a), reason D-026; D-032. Contract v1, approved 2026-11-21 (D-042). Sources: nemo_cgrid.py:51, 183-214;
reader.py:738.

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| K1 | Conversion → kernel | Only SI quantities cross: u, v, w in m/s (u +i, v +j, w positive down), face fluxes in m³/s, volumes in m³, areas m², lengths and depths m. No degrees/s quantity crosses the boundary; Parcels' spherical-mesh conversion (degrees/s via deg2m·cos(lat)) is not applied on the KELP path. | The conversion outputs have the units attribute listed in the interfaces docstrings; a synthetic 1 m/s east face gives flux = e2u·e3u m³/s. |
| K2 | Velocity precision | Face velocities are the stored float32 values widened exactly to float64 (KELP casts to the velocity dtype and back, reader.py:738); every product after that is float64. | fixture u == float64(float32 raw) at the sampled faces (abs 0). |
| K3 | Kernel → state | The kernel converts m to degrees itself (KELP: "m/s, converted in the integrator") and updates lon/lat in degrees east/north and z in m positive down. On the KELP path it uses KELP's constants (kelp.core.geometry METERS_PER_DEG_LAT, DEG2RAD; r_earth from the mesh config, None in all oracle runs), copied as literals into the fork (the fork never imports kelp), not Parcels' deg2m = 1852·60. The oracle-keeper records the constant values in the fixture (v1.9). | fork constants == fixture constants (exact). |
| K4 | User kernels | Parcels-API sampling in user kernels (`fieldset.UV[...]`) keeps Parcels' convention (degrees/s on a spherical mesh). OPEN-7 (a), approved 2026-11-21 (D-042). | Phase 2: sampling UV at a T-cell centre returns m/s ÷ (deg2m·cos lat) of the KELP-path value. |

### v1.5 W (row 5)

Written 2026-11-21 (P1-T1a), reason D-026; D-028. Contract v1, approved 2026-11-21 (D-042); W1, W5, W6 and the floor
paragraph amended 2026-11-21 (P1-T1c, reason D-042 OPEN-4: the fork's W is 0 at the true floor including partial
cells); W6 (reproduction part) and the floor paragraph amended again 2026-11-21 (P1-T1d, reason D-045: Fix_W's z is
−depthw_ps); W2 operation order stated as sum first, then one division (2026-11-21, P1-T1e, reason D-046). Sources: _vertical.py:118-151; reader.py:720-750; convert.py:321-325, 393; Fix_W.ipynb cells 10-14 and
18-19 as summarised in the P1-T1a brief (notebook not opened by the architect); cells 4-7, 10, 12-14, 16, 18-19 as
quoted verbatim in ~/data/golden/p1/fixw/PROVENANCE.json (P1-T2, D-045). The G1.3 choice of w_source / w_surface is the human's after
the report.

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| W1 | Seam W | w (K+1, ny, nx) float64, m/s, **positive down**, on the interfaces of v1.3 V1: w[k] is the top interface of level k, w[K] the bottom of level K−1. Interface nlev of a wet column is the **true floor**: it lies at the column depth H = zw[nlev−1] + e3b (v1.3 V4; e3b = e3t_0[nlev−1], the partial bottom cell of the derived mesh), which differs from zw[nlev] at a partial bottom cell: shallower where e3t_ps < e3t_1d[nlev−1], deeper where the deepest wet cell k = 48 is stretched (mbathy = 49, section 4, D-016) (amended 2026-11-21, D-042 OPEN-4). w = 0 **exactly** at the true floor and at every interface below it (k ≥ nlev), on land columns and on the frame row/column (KELP's nlev raster is 0 there), in every `w_source` / `w_surface` option (W2-W5). | For a wet column: w[nlev] == 0.0 and w[nlev+1:] == 0.0 exactly, for each of the four options; at every wet column interface_depth[nlev] == column_depth == zw[nlev−1] + e3b, and at the columns of the partial_bottom subset (section 8) this is < zw[nlev] (G1.4 surface_and_floor_zero; at mbathy = 49 columns it may be > zw[49]). |
| W2 | `w_source: continuity` | KELP's rule (_vertical.py:143-151) on the v1.6 fluxes, in this operation order: div = flux_u + flux_v; div[:, :, 1:] −= flux_u[:, :, :−1]; div[:, 1:, :] −= flux_v[:, :−1, :]; div := 0 at k ≥ nlev (KELP multiplies div by the boolean mask k < nlev; for finite fluxes this equals assigning 0.0 up to the sign of zero, and every comparison treats −0.0 == 0.0); **w[:K] = (reverse cumsum over k of div) / area**: first the sequential float64 accumulation c[K−1] = div[K−1], c[k] = c[k+1] + div[k] for k = K−2 down to 0 (= np.cumsum(div[::-1], axis=0)[::-1]; the levels below the floor add zeros), then **one** division c[k] / area[j, i] per point; never the cumsum of div / area (a different rounding; amended 2026-11-21, P1-T1e, reason D-046: P1-T3 found sum-then-divide bit-exact with the fixture); w[K] = 0. Every cell is exactly non-divergent; the surface value w[0] is the residual (≈ −dη/dt plus the model's own non-closure; not forced to 0). | Fork `w_from_continuity(fixture fluxes)` == fixture w_cont, abs 0 (OPEN-2, G1.4 continuity_w). |
| W3 | `w_source: file` | GLORYS vovecrtz (m/s, **positive up**, 50 interfaces = depthw) decoded by v1.7 (fill → NaN → 0), then **negated** at the seam (as stock Parcels, convert.py:321, `_flip_w_to_positive_down`), on interfaces 0..49 at the same (k, j, i) (v1.2 table); w[50] = 0; w := 0 at k ≥ nlev (derived mesh: so R and the frame are 0). Not divergence-free on the fork's mesh. | At 5 sampled wet interfaces: seam w == −float64(raw vovecrtz); at a rule-4 point seam w == 0 while the raw value is finite. |
| W4 | `w_surface: residual` | Leave w[0] as computed (KELP behaviour); the kernel clamps s ≥ 0 (v1.3 V5). | w_at_seam(..., RESIDUAL)[0] == w[0]. |
| W5 | `w_surface: fixw` | Fix_W.ipynb surface fix written for positive-down W and depth d (m, positive down): correction(d) = ((H − d) / H)·w(0), w_fixed = w − correction, for 0 ≤ d ≤ H. This is cells 13-14 (W_eta = ((z + H)/H)·deta_dt with z = −d, deta_dt = W at depthw = 0, W_fixed = W_merc − W_eta) with both W and z negated, an identical formula. w_fixed(0) = 0 exactly (H/H = 1). On the seam d and H are those of W6, so at the true floor (interface nlev) d = H exactly, the correction is ((H − H)/H)·w(0) = 0 exactly and w_fixed(true floor) = w(true floor) = 0 exactly (W1), also at partial bottom cells (amended 2026-11-21, D-042 OPEN-4). The correction is linear in d. It is not divergence-free: it adds w(0)/H per unit depth, the uniform column stretching that Fix_W attributes to dη/dt. | Surface: w_fixed[0] == 0.0; floor: w_fixed[nlev] == 0.0; linearity: tolerances P1.G1.4 correction_linear. |
| W6 | d and H in `fixw` | **On the seam (the fork's `surface_fix`, `w_at_seam`)**: H = the true column depth zw[nlev−1] + e3b (KELP floor, v1.3 V4; `column_depth`), with e3b the partial bottom cell thickness from the derived mesh; d = zw[k] for k < nlev and d = H at k = nlev (`interface_depth`), never zw[nlev] or depthw[nlev] at the floor; `surface_fix` refuses (ValueError) inputs with d[nlev] ≠ H at a wet column. So W = 0 exactly at the true floor including partial cells (W1, W5; amended 2026-11-21, D-042 OPEN-4). **In the Fix_W reproduction** (`fixw_reproduce`, G1.4, G1.4b; an oracle reproduction, never the seam W) Fix_W is reproduced as written (OPEN-4, D-042): d = **depthw_ps**, the notebook's own z of cell 13 with the sign removed (cell 7: z = −depthw_ps, H = H_bottom; found by P1-T2, fixw/PROVENANCE.json), **not** the W file's 1-D depthw (amended 2026-11-21, P1-T1d, reason D-045: was "the W file's depthw expected"). depthw_ps (50, ny, nx) float64, m positive down, is Fix_W cells 4-5 on the raw mbathy m = mbathy_raw (`fixw_depthw_ps`): e3t_full[k] = e3t_1d[k] for k + 1 ≤ m − 1, e3t_ps for k + 1 = m, NaN for k + 1 > m (cell 4); c = cumsum over k of e3t_full (sequential left to right, float64), NaN where k + 1 > m; shifted down one level, fillna(0.0), NaN where k > m (cell 5). So depthw_ps[0] = 0, depthw_ps[k] = c[k−1] for 1 ≤ k ≤ m (partial bottom cell e3t_ps included at k = m), NaN for k > m; on land columns (m = 0) 0 at k = 0 and NaN below. H = H_bottom = Σ e3t_full on the raw mbathy (cell 6, `fixw_h_bottom`; NaN skipped, sequential left to right in k, as found by P1-T2), so the rule-4 cells R are wet there. Both sums add the same values in the same order, so **depthw_ps[m] == H_bottom bitwise** at every wet column (P1-T2: all 121,997), and Fix_W's floor value is exactly 0 by construction on record 0 (floor paragraph below); it is still reported, not gated (D-042). | fixw_reproduce on record 0 matches the golden at wet points k < mbathy_raw (tolerances P1.G1.4 fixw_reproduction_day); fixw_depthw_ps[mbathy_raw] == fixw_h_bottom bitwise at every wet column and the floor values of a and b are reported (results JSON, not gated); surface_fix with d, H from interface_depth / column_depth gives w_fixed[nlev] == 0.0 at every wet column (P1.G1.4 surface_and_floor_zero). |
| W7 | Which W gets `fixw` | Fix_W applies it to the GLORYS file W. Applying it to continuity W is a real alternative (it removes the continuity residual w[0] the same way), so the combinations are: (continuity, residual) = KELP; (file, fixw) = the human's W_YYYY-MMfc.nc practice; (file, residual) = stock Parcels; (continuity, fixw) = new. OPEN-3. | — |
| W8 | Defaults | Test and golden-parity configuration: **continuity + residual** (the only combination KELP reproduces; required for every oracle comparison in G2). Production default: OPEN-3, decided by the human after G1.3. The config keys are `w_source ∈ {continuity, file}` and `w_surface ∈ {residual, fixw}` (MERGE_SPEC v1.8 enums WSource, WSurface). | A run config without the keys is refused until the human sets the production default (then the default applies). |

Fix_W floor interface (OPEN-4, resolved by the human 2026-11-21, D-042; paragraph amended 2026-11-21, P1-T1c, and
2026-11-21, P1-T1d, reason D-045): Fix_W's z is −depthw_ps (W6), not the W file's depthw (P1-T2 finding). The notebook
does not mask the floor, but at the floor interface k = mbathy_raw of a wet column depthw_ps == H_bottom bitwise
(the cumsum of cell 5 and the sum of cell 6 add the same e3t_full values left to right in float64), so
W_eta(floor) = ((−H + H)/H)·deta_dt = 0 exactly (signed zero possible, irrelevant to every comparison) and
W_fixed(floor) = float32(W_merc(floor)), the raw W there. On record 0 that raw W is 0 at every floor, so all 121,997
floor values of the golden are 0 (P1-T2). Below the floor (k > mbathy_raw) depthw_ps is NaN, and on land columns
(mbathy_raw = 0) H_bottom = 0 and deta_dt is NaN, so W_eta and W_fixed are **NaN** there (NaN operands or 0/0), as
written; the golden keeps them NaN (1,662,548 points in W_fixed and in W_eta on record 0; deta_dt NaN at 23,473 land
columns), and every comparison with it is made at wet points only. The P1-T1c statement that the floor value is
−((H − depthw[mbathy]) / H)·deta_dt ≠ 0 described a z the notebook does not use and is withdrawn (D-045). Two
different objects, two different gates:
- Fix_W as written (`fixw_reproduce`, oracle reproduction): compared with the golden only at wet W points
  k < mbathy_raw (including k = 0); the floor values k = mbathy_raw are reported (results JSON: count of non-zero
  floor values, median / max |value|), **not gated** (D-042; 0 non-zero on record 0 as found; tolerances P1.G1.4
  fixw_reproduction_day, P4b.G1.4b); the NaN points (k > mbathy_raw, land columns) are outside the compared set.
- The fork (`surface_fix`, `w_at_seam`): the intended behaviour is W = 0 at the true floor including partial cells.
  The fork uses the true column depth H = zw[nlev−1] + e3b (partial bottom cell from the derived mesh) and d = H at
  interface nlev (W6), so its seam W is exactly 0 at the true floor and below in every option (W1, W5); gated by
  tolerances P1.G1.4 surface_and_floor_zero (abs 0) and consistent with P1.G1.4 correction_linear (the line is 0 at
  d = H).

### v1.6 Partial cells (row 6)

Written 2026-11-21 (P1-T1a), reason D-026, D-003; D-031. Contract v1, approved 2026-11-21 (D-042); row P6 added
2026-11-21 (P1-T1e, reason D-046: the fixture holds KELP's values at land, frame and below-floor points and G1.1 gates
every point, so the rule must be in the contract). Sources: _vertical.py:74-115; _mesh.py:57-69, 162-168, 212-238;
reader.py:419-444, 739-745.

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| P1 | Source (no fork-side adapter) | The fork reads the derived mesh file `~/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc` (section 4; made by tools/make_kelp_mesh.py, run by the data-clerk, D-003). There is **no mesh adapter in src/** in Phase 1: the conversion layer reads e3t_0, e3u_0, e3v_0, e3t_1d, mbathy, tmask, e1t, e2t, e2u, e1v, glamf, gphif from that file and never the raw GLORYS mbathy / e3t_ps. Common mode (RISKS.md R-001): the oracle (KELP) and the fork read the same adapter output, so an adapter error is invisible to G1.1; G0.5b (independent formulas) stays the only independent check and must keep passing. | test_g11_cell_volumes opens only the derived mesh (asserts the raw zgr path is never opened, by monkeypatching the opener). |
| P2 | Compact partial levels | The fork reproduces KELP's compact form, not the raw 3-D e3*_0: per face one partial level kb = the first k with abs(e3 − Δzw[k]) > 1e-4·Δzw[k] (−1 if none) and its thickness (`_partial_level`), and per cell kb = nlev − 1 with thickness e3b = e3t_0[nlev−1]; the 3-D thicknesses are then the reference layers Δzw with level kb replaced (`nemo_cgrid_thickness`). Where the zps rule holds (checked by KELP and G0.5b), this equals e3u_0 / e3v_0 / e3t_0 at wet levels. Units m, float64. | fork e3u, e3v, e3t == fixture at every point of the partial_bottom and rule4 subsets (abs 0). |
| P3 | Fluxes | flux_u = (u·e2u)·e3u, flux_v = (v·e1v)·e3v, float64, m³/s, in this order, positive towards +i / +j; e2u / e1v are the model face widths (both present in the derived mesh, so KELP uses the model's own continuity, _mesh.py:48-52). | G1.1 face_fluxes. |
| P4 | Volumes | volume = area·e3t, area = e1t·e2t (one float64 product each), m³; the partial bottom cell has its own thickness ("shrunk", v1.3 V4). | G1.1 cell_volumes; at a partial-bottom cell volume < area·Δzw[nlev−1]. |
| P5 | Levels | nlev (KELP's nlev raster) = derived mbathy at wet element cells, 0 on land, on R and on the frame row/column. Face levels use the full derived mbathy (frame included), v1.1 H6. | fork nlev == fixture nlev; fork face levels == fixture face levels. |
| P6 | Values at every point, incl. land, frame and below the floor (added 2026-11-21, P1-T1e, reason D-046) | Notation: mb = the derived mbathy of the mesh file (= tmask.sum over k, KELP reader's `nlev`, reader.py:423; full raster, frame included, 0 on land and on R); nlev = P5's raster (0 on the frame although mb may be > 0 there); Δzw[k] = zw[k+1] − zw[k] (np.diff of v1.3 V1's zw, float64; equals e3t_1d[k] only to rounding). All m, float64, (ny, nx) or (K, ny, nx). **e3b** (reader.py:433-435, _mesh.py:164-166): e3b[j, i] = e3t_0[mb−1, j, i] wherever mb ≥ 1, **including the frame row/column** (where nlev = 0; e.g. P1-T3's e3b = 249.65 at (0, 0)); e3b = 0.0 where mb = 0 (land, R). **e3t** (`nemo_cgrid_thickness(zw, where(nlev > 0, nlev − 1, −1), e3b)`, _vertical.py:91-115): e3t[k, j, i] = Δzw[k] at every point, except e3t[nlev−1, j, i] = e3b[j, i] at cells with nlev ≥ 1 (no tolerance test: the cell's kb is always nlev − 1, so a full bottom cell carries e3t_0[nlev−1] bit for bit, not Δzw); so land, R, the frame (despite its e3b) and every level k ≥ nlev hold Δzw[k]. **volume** = area·e3t at every point (area = e1t·e2t everywhere, so land / below-floor volumes are area·Δzw[k] > 0). **e3u** (`_partial_level`, _vertical.py:74-88, then `nemo_cgrid_thickness`): per face (j, i), every face incl. land faces, the frame and the last column, independent of the face level: kbu = the first k in 0..K−1 with abs(e3u_0[k, j, i] − Δzw[k]) > 1e-4·Δzw[k] (float64, as written), −1 if none; e3u[k, j, i] = Δzw[k] for k ≠ kbu and e3u_0[kbu, j, i] at k = kbu (kbu ≥ 0). Consequences: a land face (face level 0) next to a wet partial cell carries that cell's partial thickness at kbu (the min rule of section 4 picks it); a face whose e3u_0 is within 1e-4 of Δzw at every level (land columns, where e3t_0 = e3t_1d, section 5 row 4; full bottom cells) is Δzw[k] at every level. **e3v**: the same with e3v_0 and kbv. | fork e3b, e3t, e3u, e3v, volume == fixture at every point (G1.1 cell_volumes, abs 0, the wet / land-or-below-floor split reported); at (0, 0): e3b == e3t_0[mb−1, 0, 0] ≠ 0 while nlev == 0 and e3t[:, 0, 0] == Δzw; at an R cell: e3b == 0.0, e3t == Δzw; at a land U face west of a partial wet cell: e3u[kbu] == e3u_0[kbu] < Δzw[kbu]. |

### v1.7 Land decoding (audit I1-1)

Written 2026-11-21 (P1-T1a), reason audit I1-1, D-026; D-031. Contract v1, approved 2026-11-21 (D-042); L1 and L3
amended 2026-11-21 (P1-T1e, reason D-046: open north-edge faces; T/W wet-point refusal from Phase 2). Sources:
_layout.py:209-211; _mesh.py:217-224; reader.py:187-207; tests/contract/p0lib.py:360-367 (decode_fill); tolerances
P0.G0.5 forcing_kelp nan_rule. Corrects C7/C8 and _common.md ("land already NaN"), which hold for U and V only.

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| L1 | U, V | vozocrtx / vomecrty mark land as NaN (no fill value). Decoding: NaN → land → 0.0 (as KELP, _layout.py:211), then 0.0 on every face at k ≥ its face level (derived mask; this also zeroes the finite raw values on E_U / E_V). A value equal to 9.96921e36 in U or V is an error. A NaN at a derived wet face (k < face level) is refused by L3, except on the open north edge V[:, ny−1, :], where it becomes 0.0 and is counted (L3; amended 2026-11-21, P1-T1e, reason D-046). | Raw grid_U record 0 holds no 9.96921e36; at a raw-NaN face fork u == 0.0; at an E_U point fork u == 0.0 while raw is finite. |
| L2 | T, S, W | votemper, vosaline and vovecrtz mark land with the NetCDF float32 default fill 9.96921e36 (NC_FILL_FLOAT = 9.969209968386869e36), not NaN. Whether xarray masks it depends on the _FillValue attribute, which the human's fix_fill_attrs.py edited; the conversion therefore never relies on xarray masking: it opens with mask_and_scale=False and decodes value == float32(_FillValue) if the attribute exists, else value == float32(NC_FILL_FLOAT), and NaN, as land (same rule as p0lib.decode_fill, plus the default fill). T, S: NaN at derived land T points (incl. R and the frame), as KELP (reader.py:767-772). W: land → 0.0, then 0.0 at k ≥ nlev (v1.5 W1, W3). | Synthetic [fill, NaN, 1.0] → [NaN, NaN, 1.0] for kind T and W; the number of fill values in raw T record 0 on the crop equals the raw-land T count (k ≥ mbathy_raw). |
| L3 | Refusal | Any ±inf, any non-fill value with abs > 1e30, or a land marker at a derived wet point (T: k < nlev at an element cell; U/V: k < face level; W: k < nlev), raises ValueError naming variable, record and (k, j, i). Finite raw values at derived land points (the rule-4 sets E_T, E_U, E_V) are allowed and masked. **Open north edge (amended 2026-11-21, P1-T1e, reason D-046)**: the faces V[k, ny−1, i] (north faces of the last row; their outer neighbour T(ny, i) lies outside the crop) have face level mb[ny−1, i] (mb = derived mbathy, v1.6 P6), the cell's own level (H6), but GLORYS's vmask also uses the outer neighbour, so the raw file holds NaN there at min(mb[ny−1, i], mb_outer) ≤ k < mb[ny−1, i] wherever the outer cell is shallower. There, and only there, a raw **NaN** at k < face_levels_v[ny−1, i] is decoded to 0.0 as KELP does (_layout.py:211; _read_raster keeps the 0.0) and counted, not raised, in `face_velocities` and `face_velocities_from_sgrid` alike; the fill value, a non-fill |value| > 1e30 and ±inf at these faces are refused as everywhere. P1-T3 found 42 such points in 33 columns on W10 records 0 and 10. The count per record goes to the results "extra" (key `north_edge_nan_to_zero`, informative, not gated); it is a property of the raw record and face_levels_v, so the conversion suite computes it itself and `face_velocities` keeps its signature (the Phase 1 suite is frozen and does not record it yet; it is added at the next authorized change of the conversion suite). Other edge face classes under H6: the east faces of the last column U[:, :, nx−1] also have their outer neighbour outside the crop (and outside the forcing box), but rule 4 makes the last column land, so face_levels_u[:, nx−1] = 0 and no point k < face level exists: no exception there. The frame faces U[:, :, 0], V[:, 0, :] and every interior face have both neighbour cells in the crop, and their face level min(mb, mb) is GLORYS's own mask (the derived mbathy differs from the raw one only on R, whose faces have level 0), so L3 applies unchanged; V[:, ny−1, nx−1] has level 0. Every other L3 case is unchanged. **T/S/W wet points (added 2026-11-21, P1-T1e, reason D-046)**: no Phase 1 interface holds both the T/S/W values and the mesh (`decode_land` takes no mesh; `fixw_reproduce` and `w_at_seam` take W already decoded), so the T/S (k < nlev at an element cell) and W (k < nlev) parts of the refusal are exercised from Phase 2, where the reader of T/S/W with the mesh is in scope (the Phase 2 contract step names the function and its test). No Phase 1 test plants a marker at a wet T or W point; Phase 1 tests the U/V part and the value checks of `decode_land`. | A planted 1e31 or a NaN at a wet interior face in a scratch copy raises; E_T values pass; the unedited W10 V records 0 and 10 do not raise, and the fork v at their north-edge NaN points is 0.0 == fixture; a planted 1e31 at V[k, ny−1, i] with k < face level still raises; the count `north_edge_nan_to_zero` per record is recorded (from the next suite change). From Phase 2: a NaN or the fill at a wet T or W point raises. |
| L4 | Fix_W input | Fix_W cell 12 (`vovecrtz.fillna(0)`) assumes land is NaN. The Fix_W golden is computed on W decoded by L2 first (OPEN-5); without decoding the fill would enter deta_dt and W_eta on land columns. With decoding, the golden's W_fixed and W_eta are NaN below the floor (k > mbathy_raw) and on land columns, and deta_dt is NaN on land columns, as the notebook computes them (z = −depthw_ps NaN, or H_bottom = 0 giving 0/0; kept, not zeroed); W_merc has no NaN (cell 12). Comparisons with the golden are made at wet points k < mbathy_raw only (amended 2026-11-21, P1-T1d, reason D-045: states the golden's NaN, which a "no NaN in any fixture array" check would wrongly reject). | The golden PROVENANCE states the decoding; the golden has no value > 1e30 and no inf; its NaN in W_fixed / W_eta lie exactly at k > mbathy_raw or mbathy_raw = 0 (P1-T2 self-check). |

### v1.8 Phase 1 interfaces

Written 2026-11-21 (P1-T1a), reason D-026. Contract v1, approved 2026-11-21 (D-042); the docstrings of
`column_depth`, `interface_depth`, `surface_fix`, `fixw_reproduce` and `w_at_seam` amended 2026-11-21 (P1-T1c, reason
D-042 OPEN-4: true floor; no signature changed); `fixw_reproduce` signature changed (depthw (50,) replaced by
depthw_ps (50, ny, nx)), new stub `fixw_depthw_ps`, docstring of `fixw_h_bottom` amended 2026-11-21 (P1-T1d, reason
D-045: Fix_W's z is −depthw_ps; sum order sequential as found). Implementation module per file and the binding rule
added 2026-11-21 (P1-T1e, reason D-046; human 2026-11-21: "record the chosen module names in MERGE_SPEC"); docstrings
of `w_from_continuity`, `face_velocities`, `face_velocities_from_sgrid`, `decode_land`, `cell_volumes` and
`ConvertedMesh` amended in the same change (v1.5 W2, v1.6 P6, v1.7 L3; no signature changed). Stubs only
(signatures, shapes, dtypes, units, `raise NotImplementedError`) plus the binding block at the end of each file; no
`__init__.py` yet (the guard allows the architect interfaces.py only; the directories import as namespace
subpackages; engineers add `__init__.py` in BUILD, rule below).

| File | Owner | Implementation module (added P1-T1e, D-046) | Contents | Gate |
|---|---|---|---|---|
| src/parcels/kelp/interfaces.py | integration-engineer | src/parcels/kelp/_conversion.py (`parcels.kelp._conversion`), integration-engineer | `KelpLayout`, `ConvertedMesh`, `detect_layout`, `convert_mesh` (derived mesh → KELP-layout statics), `kelp_elem_to_sgrid_cell` / `sgrid_cell_to_kelp_elem` (v1.1 H3), `decode_land` (v1.7), `face_velocities` (files → u, v), `face_velocities_from_sgrid` (nemo_to_sgrid dataset → u, v, v1.2), `face_fluxes`, `cell_volumes` (v1.6) | G1.1 |
| src/parcels/gpu/interfaces.py | numerics-engineer | src/parcels/gpu/_wfield.py (`parcels.gpu._wfield`), numerics-engineer | `WSource`, `WSurface` (v1.5 W8), `KelpReaderFixture` + `load_kelp_reader_fixture` (v1.9 format), `w_from_continuity` (W2), `column_depth`, `interface_depth` (W6), `surface_fix` (W5), `fixw_h_bottom` (Fix_W cells 4-6 on mbathy_raw), `fixw_depthw_ps` (Fix_W cells 4-5 on mbathy_raw, W6; added P1-T1d, D-045), `fixw_reproduce` (Fix_W cells 7, 10, 12-14, 18, W6; was "cells 10-19"; takes depthw_ps since P1-T1d, D-045), `w_at_seam` (W3, W4) | G1.4, G1.4b; G1.3 input |

Implementation modules and binding (added 2026-11-21, P1-T1e, reason D-046). The frozen Phase 1 tests import the
interfaces modules and call the contract names on them (`pytest.importorskip("parcels.kelp.interfaces")`,
`ki.face_fluxes(...)`), and engineers may not edit interfaces.py. So each interfaces.py ends with a binding block
(written by the architect, part of the contract):
1. The contract names of a file are the explicit tuple `_CONTRACT_NAMES` in it: exactly the classes and functions of
   the "Contents" column (kelp: 11 names; gpu: 12 names). Module constants and type aliases (`NC_FILL_FLOAT32`,
   `F64`, `F32`, `I32`, `I64`) are not bound; they keep the interfaces file's values.
2. If the implementation module does not exist (`importlib.util.find_spec` returns None), nothing happens: the stubs
   stay and the tests fail with NotImplementedError.
3. If it exists, it is imported **unguarded**: any error raised while importing it propagates (never masked, never
   turned into the stubs).
4. Every contract name must be defined by the implementation module, else ImportError naming the missing names. A
   bound object must not be the stub itself (the implementation must not import its interfaces module, which would
   make the import order-dependent; it defines the classes and functions itself, sharing helpers through other
   private modules if needed). Each implementation object must match its stub, else ImportError: a function has the
   same parameter names, kinds and defaults (a Numba dispatcher is checked through `py_func`); a dataclass is a
   dataclass with the same field names in the same order, the same defaults and the same `frozen` flag, and carries every public
   attribute of the stub (e.g. `KelpLayout.pad_cols`, `shape`, `c0`, `ni`); an enum has the same members (name and
   value) in the same order.
5. Then every contract name in interfaces is rebound to the implementation object. Names the implementation defines
   beyond the list are not reachable through interfaces, so no contract name is added or removed silently; adding or
   removing a contract name is a contract amendment (architect) that edits `_CONTRACT_NAMES` and the stubs together.
`__init__.py`: the engineers add src/parcels/kelp/__init__.py and src/parcels/gpu/__init__.py in BUILD (integration-
engineer and numerics-engineer respectively); until then the namespace subpackages work. Each `__init__.py` is empty
or imports only `.interfaces`; it never imports the implementation module directly and never imports `kelp` (v1.18
PK3). The implementation modules are CPU NumPy references in Phase 1 (all G1 gates gpu: false). A module-level skip
caused by an ImportError of the binding (`pytest.importorskip` catches ImportError) leaves the suite's expected ids
uncollected, which check.py reports as "missing", so the gate fails; it is never a pass.

Path reason: `parcels.kelp` is the data side of the seam (Parcels/SGRID → KELP raster); `parcels.gpu` is the
numerics side, which later holds the kernels. Neither imports the `kelp` package (KELP is reached through fixtures
only). Phase 1 implements CPU NumPy references; all G1 gates have gpu: false.

### v1.9 Phase 1 fixtures (oracle-keeper)

Written 2026-11-21 (P1-T1a), reason D-026 (the W task starts from oracle arrays, ORCHESTRA.md Phase 1). Contract v1,
approved 2026-11-21 (D-042); fixtures approved by the conductor's sanity check (D-043). Produced in
the oracle env via `orchestra/bin/run-oracle`, listed in the golden manifest, each directory with a PROVENANCE.json
(inputs with sha256 from ~/data/derived/p0/MANIFEST.sha256 and ~/data/raw/README.md, KELP version, script path and
git commit, env versions, created_utc). Dataset: the Peru crop; window W10. npz files are written with `np.savez`
(uncompressed, fast load within the 60 s suite limit). Estimated size about 1 GB in total (about 60 MB per
(K, ny, nx) float64 array).

```
~/data/golden/p1/
  kelp_reader/PROVENANCE.json
  kelp_reader/static.npz    e2u, e1v, area (ny, nx) f8; nlev (ny, nx) i4 (KELP _nemo_cgrid_nlev_raster);
                            face_levels_U, face_levels_V (ny, nx) i4; zw (K+1,) f8; e3b (ny, nx) f8;
                            kbu, kbv (ny*nx,) i4 and e3u_c, e3v_c (ny*nx,) f8 (KELP compact partial levels);
                            e3u, e3v, e3t (K, ny, nx) f8 (nemo_cgrid_thickness; e3t with kb = nlev-1, e3 = e3b);
                            volume (K, ny, nx) f8 = area * e3t; elem_ji (n_wet, 2) i8 (wet part); n_wet () i8;
                            F0..F3_lon/_lat (n_wet,) f8 (SW, SE, NE, NW corners); shape (2,) i8;
                            info (JSON str: layout_label, KELP version, constants METERS_PER_DEG_LAT, DEG2RAD)
  kelp_reader/rec000.npz    record () i8; u, v (K, ny, nx) f8 (KELP _read_raster with face_levels, cast to the
  kelp_reader/rec010.npz    velocity dtype and back, reader.py:733-738); flux_u, flux_v (K, ny, nx) f8 = u*e2u*e3u,
                            v*e1v*e3v (KELP's expression); w_cont (K+1, ny, nx) f8 (nemo_cgrid_w_from_continuity);
                            w_vd (K+1, ny, nx) f4 (the VelocityField w); info (JSON str)
  fixw/PROVENANCE.json      states: Fix_W cells used, the z coordinate used in cell 13 (OPEN-4; found: z = -depthw_ps,
                            D-045), fill decoding (OPEN-5)
  fixw/fixw_20131001_peru.nc   NETCDF4, dims (depthw = 50, y, x) on the Peru crop slice, raw W record 0
                            (2013-10-01 12:00): W_fixed f4 (cells 14, 18-19, positive up, the notebook's output
                            variable name recorded in attrs), W_merc f4, W_eta f8, deta_dt f4 (y, x),
                            H_bottom f8 (y, x), depthw f8 (depthw), mbathy_raw i2 (y, x), x/y 1-based global.
                            depthw is the W file's 1-D coordinate, NOT the z of cell 13; depthw_ps is not stored
                            (the fork computes it with fixw_depthw_ps). W_fixed, W_eta NaN at k > mbathy_raw and
                            on land columns, deta_dt NaN on land columns, as written (v1.7 L4). (P1-T1d, D-045)
  fixw/W_2013-10fc_peru.nc  the same for all 31 M31 records (G1.4b; due after the Phase 4 gate, D-027)
```

Velocity dtype (note added 2026-11-21, P1-T1d, reason D-045, P1-T2 observation): "the velocity dtype" of w_vd (f4)
is that of KELP's reader with `velocity_float32=True`, which is not KELP's default; u, v (and so flux_u, flux_v) and
w_cont are identical to those of the default (float64) reader used by the p0 golden, because u, v are float32 file
values either way and w_cont is the float64 intermediate (P1-T2: u, v, w_cont equal bit for bit). No test or
tolerance changes with this note.

How the KELP arrays are made: the script loads the mesh with `NemoReader.load_mesh` (cgrid, shrunk, as
kelp_dump.py), opens the W10 crop with `open_dataset` (Fdrift3D), and reproduces `_read_nemo_cgrid_3d`'s steps with
KELP's own functions (`_read_raster`, `nemo_cgrid_thickness`, `nemo_cgrid_w_from_continuity`) to keep the float64
intermediates; it asserts that its w cast to the velocity dtype equals `read_velocities(...).w` bit for bit, and u, v
likewise (else it stops: the fixture would not be KELP's). Fix_W arrays: the formulas of cells 7, 10, 12-14 and
18-19 run by the oracle-keeper (alongside oracle/fixw_mesh.py, cells 3-6, for depthw_ps and H_bottom on the raw
mbathy; amended 2026-11-21, P1-T1d, reason D-045: was "for H_bottom" only) on the raw W_2013-10.nc box, decoded per
v1.7 L2, then sliced to the Peru crop (the fix is per column, so slicing before or after is identical). GLORYS W for G1.3 is
the existing derived crop forcing/w10/..._grid_W.nc (no new fixture).

### v1.10 Left to part B

Written 2026-11-21 (P1-T1a), reason D-026; contract v1, approved 2026-11-21 (D-042). All items below are decided in
part B (v1.12-v1.21) except those v1.21 leaves to the Phase 2 contract step. Not decided here: status codes (incl. R-007; the dry ring of v1.1 H5 and
the open edges of H6 need rows there), particle storage (must carry z in metres, v1.3 V3, unless OPEN-8 goes the
other way), identity, RNG, time (incl. I6-1), package identity, memory budget, **GPU math mode** (fastmath, FMA
contraction, transcendental functions; it decides whether the GPU W of `w_from_continuity` and `surface_fix` can be
bit-identical to the CPU reference: the reverse cumsum and the (H − d)/H·w(0) product are FMA-contractible), plan
items 3, 4, 6, and the G2.1 metrics. Tracer placement for Phase 2 (v1.2 note 1) is also left open.

## Contract v1 (seam rows)

contract v1 part B, 2026-11-21, P1-T1b architect. Reason: D-026 (contract v1 in two sessions; this part covers the
ORCHESTRA.md section 6 rows status codes, particle storage, particle identity, RNG, time, GPU math mode, package
identity, memory budget, and plan items 1 (as a metric), 3, 4, 6). Status of every subsection: **contract v1,
approved 2026-11-21 (D-042)** (amended 2026-11-21, P1-T1c, reason D-042: was "draft, pending human (checkpoint 1)").
Decisions D-033..D-041 (DECISIONS.md, approved 2026-11-21, D-042). Builds on part A (v1.0-v1.10), which it does not
change. Nothing here changes a Phase 0 or Phase 1 gate or tolerance.

### v1.11 Open items (part B)

Written 2026-11-21 (P1-T1b); resolved 2026-11-21 by the human at checkpoint 1 (D-042), column "Resolution" added
2026-11-21 (P1-T1c, reason D-042). Numbering continues part A's v1.0. The columns "Options" and "Recommended" are
kept as the record of the question (for OPEN-14 they are the only place the rejected alternatives are kept); the
normative text of v1.12-v1.21 and the P2/P4 tolerances follows the "Resolution" column.

| OPEN | Question | Options | Recommended | Resolution (human, 2026-11-21, D-042) |
|---|---|---|---|---|
| OPEN-12 | After S2/S3 (OUTSIDE), v1.12 | (a) KELP semantics: no exception, frozen in its slot, written with its codes; `state` 51/60 visible to a following user recovery kernel for that step; (b) stock Parcels: unhandled 51/60 raises | (a): G3.2b requires KELP's status counts; (b) would abort runs KELP completes | (a), as recommended |
| OPEN-13 | Spatial dtype with Parcels' float32 default `Particle`, v1.13 | (a) KELP path SoA always float64; pclass dtype only for Parcels-visible arrays and output; (b) refuse float32 pclass | (a): keeps G2.3 (only the kernel name differs) and G2.1 precision | (a), as recommended |
| OPEN-14 | GPU math mode, v1.17 | (A) fastmath off, FMA contraction off (proved by probe and PTX scan), IEEE div/sqrt, libdevice transcendentals; G4.1 tolerance, W field and RNG hash/uniforms exact, G4.2 reruns exact; (B) as (A) plus fork-owned cos/log/sin on both fork builds: G4.1 exact, G2.1 per-step loses exactness vs KELP; (C) fastmath on | (A): keeps the fork CPU bit-compatible with KELP (the oracle) and still gates every transcendental-free part exactly. Must be decided before Phase 4 tests are frozen | **(A)** is the contract: fastmath off; FMA contraction off on the GPU, proven by the probe kernel and a PTX scan for fma/mad; IEEE div/sqrt; standard libdevice transcendentals. (B) and (C) are not part of the contract. Revisit only in tuning (Phase 8), by a new DECISIONS entry |
| OPEN-15 | G2.1 edge sets (edge_surface, edge_bottom). D-020/D-021 (human) made them report-only for the golden context | (a) gate per-step separation and codes on the edge sets (fork vs KELP must agree there too), report their day-10 metrics; (b) report-only entirely; (c) gate day 10 as the main set | (a): surface clamp and partial bottom cells are where seam errors (s ownership, e3t) show; day-10 report-only respects D-020/D-021. Amends their "report-only" for per-step only: needs the human | (a), as recommended: amends D-020 / D-021 for per-step separation and codes on the edge sets only (stated in tolerances.yaml P2.G2.1) |
| OPEN-16 | Precision of the KELP golden positions used by G2.1 | (a) if ~/data/golden/p0/kelp stores lon/lat/z in float64, use it; if float32 (ulp ≈ 0.85 m in lon), the oracle-keeper re-produces a float64 G2.1 golden with the same config; (b) keep a float32 golden and add abs = 1 float32 ulp to the day-10 thresholds | (a): the thresholds of v1.20 item 6 are below float32 resolution | **Resolved** (conductor check): ~/data/golden/p0/kelp/w10_10k/kelp_traj.nc stores lon, lat, z as float64, so (a) applies with the existing golden; no new golden |
| OPEN-17 | Plan item 3, Phase 5 done-criterion | (a) Phase 5 gate = G5.1-G5.4; G5.5 deferred to Phase 8; G5.5-proxy R report (223 days on M31 cycled, reloaded from disk) in Phase 5; (b) G5.5 in Phase 5 with the real season (human supplies ~24 GB) | (a), unless the human can supply the data before Phase 5 tests are frozen | (a), as recommended (D-039) |
| OPEN-18 | Tracer placement (T, S, W on node dims after nemo_to_sgrid), v1.21 | (a) KELP path samples KELP's T-cell values; Parcels-API sampling unchanged (shift documented); (b) fork re-registers T, S, W on centre dims | (a); exact sampling rule in the Phase 2 contract step | (a), as recommended; exact rule in the Phase 2 contract step |
| OPEN-19 | Memory budget numbers, v1.19 | capacity margin 25 % (2.5 M slots), ring depth 4 (min 3), peak VRAM cap 4.5 GB of 6 GB | as proposed | As proposed (D-041) |
| OPEN-20 | Integer-second dt and step-aligned release times on the KELP path, v1.16 T3, T5 | (a) refuse otherwise in v1; (b) allow any float dt (clock exactness lost; accumulated vs multiplied clocks may differ) | (a): every oracle run uses dt = 1200 s and daily releases | (a), as recommended |

### v1.12 Status codes (row 7)

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason D-026, RISKS R-007; D-033. Sources: E/kelp/core/particles.py:18-60 (ParticleStatus, FailureReason); E/kelp/numerics/nemo_cgrid.py:442-491
(3-D C-grid step); src/parcels/_core/statuscodes.py (StatusCode, AllParcelsErrorCodes); DECISIONS D-022.

Two stored codes per particle on the KELP path (v1.13): `kelp_status` (KELP ParticleStatus) and `failure_reason`
(KELP FailureReason, sticky). Parcels' `state` (int32, transient, not written) keeps its kernel-loop role and is
**derived** from the stored pair after each KELP step by this table; it is never the source of truth on the KELP path.

| # | Event (KELP 3-D C-grid step) | KELP ParticleStatus | KELP FailureReason | Parcels StatusCode on the KELP path | Position after the step | Cell-level test idea (G2.2 unless noted) |
|---|---|---|---|---|---|---|
| S1 | Normal step, start, all 4 RK4 stage points and end point inside a (wet or dry-ring) element | ALIVE 1 | NONE 0 | Success 0 (EndofLoop 1 internally, as stock Parcels) | new lon, lat, z | interior particle: (1, 0, 0) and position within tolerances P2.G2.1 per_step |
| S2 | A stage point 2..4 (or the start point) is in no element, so interpolation fails (`ok_n` false; nemo_cgrid.py:460-475) | OUTSIDE 3 | INTERPOLATION_FAILED 1 | ErrorInterpolation 51 | reverted to the step's start (lon, lat, z unchanged bit for bit) | particle 0.3 cell inside the open north edge moving north fast enough that stage 2 leaves: (3, 1, 51), position == start |
| S3 | All stages inside, end point in no element (`domain_failed`) | OUTSIDE 3 | OUT_OF_BOUNDS 2 | ErrorOutOfBounds 60 | reverted to the step's start | particle whose stage points stay inside but whose end point crosses the open edge: (3, 2, 60) |
| S4 | Already OUTSIDE (sticky) | OUTSIDE 3 | unchanged | the code of S2/S3 is set once, in the step of the transition; later steps skip the particle (KELP `alive_mask`), its `state` stays Success | frozen | step 2 after S3: position, status and reason unchanged, kernel not evaluated for it |
| S5 | Surface: s0 + d < 0 | ALIVE 1 | NONE 0 (SURFACE_HIT 3 is reserved, never set) | Success 0; **ErrorThroughSurface 61 is never produced on the KELP path** | s clamped to 0 (z = 0), v1.3 V5 | particle at 10 m with upward w: z == 0.0 exactly, (1, 0, 0) |
| S6 | Bottom: w = 0 at the floor (v1.5 W1), no clamp (v1.3 V5) | as the oracle (ALIVE expected) | NONE 0 (BOTTOM_HIT 4 reserved, never set) | Success 0 | as KELP | particle 1 m above the floor of a partial cell with downward w above it: codes and z equal the KELP fixture; z <= column depth H |
| S7 | Land, coast and dry ring (v1.1 H5): KELP's mesh has the wet elements plus ONE ring of dry zero-velocity elements; a point in a ring element is in the domain, its velocity is 0 | ALIVE 1 | NONE 0 | Success 0 | unchanged (zero velocity) | particle released in a ring element: position unchanged bit for bit after 3 steps, (1, 0, 0); a particle released deeper inland (no element) follows S2 at its first step (fixture decides) |
| S8 | Open raster edges (v1.1 H6): S, N, W edges open where wet, E edge a wall (rule 4) | exit through an open edge is S2 or S3; the E wall has zero normal flux, so no exit there | — | 51 or 60 | reverted | one designed particle per open edge (S, N, W) and one moving east at the rule-4 wall (stays ALIVE) |
| S9 | Exact grid edge (R-007): lon or lat equal bit for bit to a node (glamf, gphif) value or on the segment between two nodes, incl. x = −79.708336 of P0-T6 run 2 | ALIVE 1 | NONE 0 | Success 0; **ErrorGridSearching 52 is never produced on the KELP path** | as KELP | particles on an element edge, on a node (4 elements meet) and at the P0-T6 point: same element chosen as KELP (`find_containing_elements`, tie-break pinned by the fixture), same codes and position after 3 steps |
| S10 | Not yet released (delayed release, v1.13 slot state PENDING) | NOT_RELEASED 4 | NONE 0 | not executed (no code set; Parcels' state stays Success) | frozen at its release position | particle with release at step 3: unchanged for steps 0-2, ALIVE from step 3 |
| S11 | BEACHED (reversible on other KELP paths) | BEACHED 2 | NONE 0 | Success 0 | — | not produced by `nemo_cgrid3d_step`; the fork never sets it in v1; a static test asserts no code path writes 2 |
| S12 | User kernel: `particle.state = StatusCode.Delete` (30), StopExecution 40/41, Repeat 20 | unchanged | unchanged | Parcels semantics unchanged (Delete frees the slot after the particle's final output, v1.13) | — | Phase 3 (G3.1) |
| S13 | Time outside the field interval (ErrorOutsideTimeInterval 70) | — | — | the KELP path checks the run window at setup and raises ValueError (as KELP `run_tracking` in stop mode, tracking.py:2676-2678); 70 remains for user-kernel sampling | — | a run whose end time lies after the last record is refused before the first step |

Rules.
- One to one: the pairs (ALIVE, NONE), (OUTSIDE, INTERPOLATION_FAILED), (OUTSIDE, OUT_OF_BOUNDS), (NOT_RELEASED, NONE),
  (BEACHED, NONE) are the only pairs the KELP path writes; each maps to exactly one Parcels state (Success, 51, 60,
  not executed, Success). Parcels codes 52 and 61 never occur on the KELP path; Parcels' own error exceptions
  (`AllParcelsErrorCodes`) are not raised by the KELP kernel.
- What happens after S2/S3 is OPEN-12 (a), approved 2026-11-21 (D-042): KELP semantics: no exception, the particle
  stays in its slot, frozen, written with its codes until the end of the run, so status counts equal KELP's (G3.2b);
  a user recovery kernel placed after the KELP kernel sees `state` 51/60 for that one step and may delete it. (Not
  adopted: (b) stock Parcels semantics, an unhandled 51/60 raises at the end of the step.)
- Reverse direction (G3.2b on the interior analytic case, and stock Parcels context reports): stock 60 ↔ (OUTSIDE,
  OUT_OF_BOUNDS); stock 51 ↔ (OUTSIDE, INTERPOLATION_FAILED); stock 61 and 52 have no KELP counterpart (stock 52 is
  R-007, not physics; stock 61 is the clamp S5).
- dtypes: `kelp_status` int8 (codes 1-4), `failure_reason` int8 (0-4, KELP "fits in int8"), Parcels `state` int32
  (unchanged). Output (Phase 3): both KELP codes are written (int8); Parcels' `state` is not (to_write=False, as stock).

### v1.13 Particle storage (row 8)

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason D-026, D-032 (z in metres, OPEN-8);
D-034. Sources: E/kelp/core/particles.py:153-200 (ParticleState); src/parcels/_core/particle.py:123-175
(default Particle); src/parcels/_core/particleset.py:128-140, 193-229 (create, add). The layout is the same on the CPU
build (NumPy arrays, Phase 2) and the GPU build (device arrays, Phase 4), so one test checks both.

Device SoA: one contiguous 1-D array per field, length `capacity` (v1.19), indexed by slot `p`. No array of structs,
no per-particle Python objects in the hot path.

| # | Field | dtype | Units, sign | Meaning | Cell-level test idea |
|---|---|---|---|---|---|
| ST1 | `particle_id` | int64 | — | stable identity (v1.14); −1 in a FREE slot | after a release into slots {7, 3, 9}, ids are {n, n+1, n+2} in release order whatever the slots |
| ST2 | `lon`, `lat` | float64 | degrees east / north | position (Parcels `x`, `y`) | a KELP state loaded into the SoA and back is bit-identical |
| ST3 | `z` | float64 | m, positive down, 0 = rest surface | depth (Parcels `z`, attrs positive "down"); **not s** (v1.3 V3, OPEN-8) | after one step at rest in a zero field z is bit-identical |
| ST4 | `t_release` | float64 | s since the clock origin (v1.16) | release time; `release_step` = t_release / dt (exact integer, v1.16 T5) | a particle with t_release = 3·dt becomes ACTIVE at step 3 |
| ST5 | `kelp_status`, `failure_reason` | int8, int8 | codes of v1.12 | KELP pair (KELP stores status as int32; values identical, compared by value) | values ⊂ {1, 2, 3, 4} × {0, 1, 2} |
| ST6 | `slot_state` | uint8 | — | FREE 0, PENDING 1, ACTIVE 2, RETIRED 3 (below) | transition test below |
| ST7 | `elem` | int32 | — | containing-element hint (KELP `elem`, −1 unknown); a hint only: results must not depend on it | a run with every `elem` reset to −1 before each step equals the run with hints, bit for bit |
| ST8 | `state` | int32 | Parcels StatusCode | Parcels kernel-loop state, derived (v1.12) | — |
| ST9 | user variables | as declared | as declared | Parcels `Variable`s of the user's particle class, one array each | a user float32 variable keeps float32 |

Not stored on the device by default: u, v, w diagnostics (KELP's optional `u, v, w`, float64 m/s; written only if
the user asks), Parcels `dx, dy, dz` (unused on the KELP path), `nearest_node` (KELP recomputes it every step,
nemo_cgrid.py:449, so a carried value changes nothing).

Slot states and transitions (G3.1 "no particle moves in memory during a run"):
- FREE → PENDING: a release writes a new particle into a FREE slot (lowest free slot first; the choice of slot must
  not change any result, v1.14). PENDING → ACTIVE: at step `release_step` (KELP NOT_RELEASED → ALIVE).
- ACTIVE → RETIRED: the user deletes it (Delete 30), or its lifetime ends (Phase 3). An OUTSIDE particle stays ACTIVE
  under OPEN-12 (a) (written every output step, as KELP).
- RETIRED → FREE: after its final output record is written (Phase 3/5, asynchronous output). Only then may a release
  reuse the slot; `particle_id` is never reused.
- Particle data never moves between slots during a run. Compaction and sorting (Phase 4) build index lists over
  slots; they never permute the SoA.

dtype rule (OPEN-13). Parcels' default `Particle` has float32 x, y, z (particle.py:178); KELP and the contract need
float64. (a, approved 2026-11-21, D-042) the KELP path stores lon, lat, z as float64 in its SoA whatever the user's
particle class; the class's spatial dtype applies only to the Parcels-visible arrays and to the output (float32 by
default, as stock Parcels), so a stock script runs unchanged (G2.3); G2.1 compares the float64 state, not the written
output. (Not adopted: (b) the KELP kernel refuses a float32 particle class; G2.3 would then need
`get_default_particle(np.float64)` in the script, which breaks "only the kernel name differs".) Precision note: float32 longitude in this box has an ulp of 2^-17 deg
≈ 0.85 m at the equator, coarser than every G2.1/G4.1 threshold.

### v1.14 Particle identity (row 9)

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason D-026; D-035.
Sources: src/parcels/_core/particle.py:164-171 (particle_id int64, cf_role trajectory_id); particleset.py:221-226
(add offsets ids by max + 1); E/kelp/numerics/diffusion.py:203-215 (RNG key uses the particle index).

| # | Convention | Statement | Cell-level test idea |
|---|---|---|---|
| I1 | Identity | Each particle has one `particle_id` (int64, ≥ 0), Parcels' variable with attrs long_name "Unique identifier for each particle" and **cf_role "trajectory_id"**. It is assigned once at creation and never changes, never depends on the slot, and is never reused in a run (including after the slot is freed). | permute the slot assignment of a 10k set (seeded shuffle): every per-id result after 10 steps is bit-identical (G4.2 on the GPU, a CPU twin in Phase 3) |
| I2 | Assignment | Ids are 0, 1, 2, ... in creation order: within one release in the order of the release arrays, across releases cumulative (as `ParticleSet.add`: offset = max id + 1). A restart keeps ids (checkpoint, G3.3). | two daily releases of 3 particles give ids 0-2 and 3-5; after a restart the next release starts at 6 |
| I3 | KELP correspondence | KELP has no id: its particle index i (position in the ParticleState arrays) plays that role, and the KELP RNG keys on it. For every oracle comparison the fork's particle_id k is KELP's index k: the fork creates the golden release set in the golden's array order. | load the G2.1 release set: fork particle_id == arange(10000) and (lon, lat, z) at id k equal KELP's release_lon/lat/z[k] bit for bit |
| I4 | Output | The trajectory dimension of the output is indexed by particle_id (stock Parcels zarr layout, G3.2a); the output never exposes slots. | written trajectory ids == sorted ids of particles ever released |
| I5 | Keys | Every per-particle key (RNG, v1.15; sort keys, Phase 4) uses particle_id, never the slot index. Ids < 2^63, so the cast to uint64 for the RNG is exact. | static check: no RNG call site passes a slot index (grep plus a test that a slot-shuffled set draws identical numbers per id) |

### v1.15 RNG (row 10)

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason D-026 (ORCHESTRA row: "KELP's scheme,
unchanged"); D-035. Source: E/kelp/numerics/diffusion.py:153-257.

| # | Convention | Statement (types, units) | Cell-level test idea |
|---|---|---|---|
| G1 | Scheme | KELP's keyed SplitMix64 chain unchanged (`_splitmix64`, `_philox_uint64`): h = k0; h = sm(h ^ k1); h = sm(h ^ k2); h = sm(h ^ k3); h = sm(h ^ k4), with Vigna's constants 0x9E3779B97F4A7C15, 0xBF58476D1CE4E5B9, 0x94D049BB133111EB and shifts 30, 27, 31, all in uint64 with wrap-around. Counter-based: no generator state is stored, so nothing is checkpointed and slot order cannot matter. | fork hash == KELP hash (fixture of 10^6 key tuples incl. keys ≥ 2^63 and 0) bit for bit, CPU and GPU |
| G2 | Key tuple | (k0, k1, k2, k3, k4) = (seed, realization_id, particle_id, step_i, component_id), each cast to uint64 before any operation. seed: the run's integer seed; realization_id: 0 for a single run (KELP's ensemble index otherwise); particle_id: v1.14 (never the slot); step_i: the global step index of v1.16 T4 (counted from the run start, continued across restarts); component_id: COMP_HORIZONTAL 0 (zonal + meridional pair), COMP_VERTICAL 1. ORCHESTRA's "(seed, particle, step, component)" is this tuple with realization_id = 0. | swapping any two keys changes the output (KELP docstring); a restart at step 360 draws the same numbers at step 361 as the unbroken run |
| G3 | Uniforms | u1 = float64(h >> 32 & 0xFFFFFFFF)·2^-32 + 2^-33, u2 = float64(h & 0xFFFFFFFF)·2^-32 + 2^-33. Exact in float64 (33 significant bits), so bit-identical on every device under any rounding mode. | u1, u2 of the fixture tuples bit-identical CPU and GPU |
| G4 | Normals | Box-Muller: r = sqrt(−2·log(u1)), g1 = r·cos(2π·u2), g2 = r·sin(2π·u2), 2π = 2.0·math.pi in float64. g1 is the zonal kick, g2 the meridional; `_standard_normal` discards g2. These use log, sqrt, cos, sin: their CPU/GPU agreement is set by the math mode (v1.17 M4). | fixture normals vs fork: CPU abs 0; GPU per tolerances P4.G4.2 rng_normals |
| G5 | Integer pitfalls | No signed/unsigned mixing in the hash: in Numba, int64 op uint64 promotes to float64, which would silently break the chain; every key and constant is uint64 before XOR, shift or multiply. | a key tuple with k2 = 2^63 + 1 hashes to the fixture value (a float64 promotion cannot) |
| G6 | Where it is used | KELP's 3-D C-grid step refuses diffusion (nemo_cgrid.py:438-441), so the G2.1 and G4.1 trajectories draw no random numbers. The RNG is contracted now for later diffusion and for the direct generator checks of G4.2 ("RNG draws identical on CPU and GPU"). | — |

### v1.16 Time (row 11)

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason D-026, audit I6-1, D-018, D-021;
D-036. Sources: E/kelp/tracking.py:2661-2720 (`_index_to_sim_time`, `_resolve_time_bracket`);
nemo_cgrid.py:446-447 (`_make_stage_vels`); src/parcels/_core/particle.py:130-136 (t float64 seconds); section 1 C9.

| # | Convention | Statement (sign, units) | Cell-level test idea |
|---|---|---|---|
| T1 | Clock owner | The fork's run loop (Parcels `ParticleSet.execute`) owns the clock. Time t is float64 seconds since the clock origin = the time of forcing record 0 (C9: 2013-10-01T12:00:00 for W10/M31), increasing forward. The KELP kernel never keeps its own clock; it receives (t, dt, direction, record bracket) per step. | t = 0 ↔ time_counter[0] decodes to 2013-10-01T12:00; t = 864000 ↔ 2013-10-11T12:00 |
| T2 | Seconds → record index + fraction | The fork computes the bracket (idx_a, idx_b, t_a, t_b) and the weight exactly as KELP's `_resolve_time_bracket` (tracking.py:2696): file_times = record times in s from the origin; on a snapshot a forward step uses [t_k, t_k+1], a backward step [t_k−1, t_k]; "stop" mode returns no bracket outside the records (the run is refused at setup, v1.12 S13); "cycle" mode wraps with period = t_last − t_first + (t_last − t_last−1), a single record with period dt (`_index_to_sim_time`, 2679-2690). Stage velocities inside a step use KELP's `_make_stage_vels(vel, vel_next, dt_to_next, dt, a)` weights, in the same float64 expression order. | fork bracket and weights == a KELP fixture (oracle-keeper) for 1000 times incl. every snapshot, both directions, the last record in stop mode and a wrap in cycle mode, bit for bit |
| T3 | Step size | On the KELP path dt is a positive integer number of seconds (all oracle runs: 1200 s, D-018) and record spacing is an integer number of seconds (86400). Then every clock value t_start + n·dt is an integer < 2^53 and exact in float64, so an accumulated clock (t += dt) and a multiplied one (t_start + n·dt) agree bit for bit. Non-integer dt is refused in v1 (OPEN-20). | 720 steps of 1200 s by accumulation == 720·1200.0 exactly; dt = 1200.5 is refused with a message |
| T4 | Step index | step_i = (t − t_run_start) / dt as an exact integer (T3), the global step counter of KELP (`global_step_i`); it keys the RNG (v1.15 G2) and the delayed release (KELP release_step); it is checkpointed (G3.3) and continues across restarts. | after a restart at t = 360·dt, step_i == 360 |
| T5 | Release times | A release time must fall on a step boundary: release_step = (t_release − t_run_start)/dt is an exact integer, else refused (OPEN-20). The particle is PENDING / NOT_RELEASED until step_i ≥ release_step (KELP semantics). | release at 3·dt is ACTIVE from step 3; release at 3.5·dt is refused |
| T6 | Output times and I6-1 | Output every 14400 s (D-021). Stock Parcels writes t = 0 and then every 4 h (61 records, 0..240 h); the KELP golden has **no t = 0 record** (60 records, 4..240 h). Comparisons with KELP output (G2.1, G3.2b) therefore **match by time value, never by record index**: fork time t ↔ the KELP record whose time equals t exactly; fork t = 0 ↔ KELP release_lon/lat/z. The fork's own output follows stock Parcels (t = 0 included, G3.2a). | the matcher pairs 60 KELP records with fork records 1..60 and t = 0 with the release positions; an unmatched time is a failure, not a skip |
| T7 | Calendar | Datetime ↔ seconds uses the forcing's time_counter units and calendar (CF), as stock Parcels; the KELP path adds no calendar logic. | the fork's output time attrs equal stock Parcels' for the same run |

### v1.17 GPU math mode (row 12)

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason D-026, ORCHESTRA row 12 (must be
decided before Phase 4 tests are frozen, MERGE_SPEC "Deferred to contract v1"); D-037, OPEN-14 resolved by the human:
option (A). Amended 2026-11-21 (P1-T1c, reason D-042): M4, M7, M8 state option (A) only; the alternatives (B) and (C)
are kept in the v1.11 OPEN table as history and are not part of the contract. Fact from the sources: KELP's CPU code uses Numba `@njit` with fastmath off everywhere and NumPy; the CPU references
(KELP oracle, fork CPU build) therefore evaluate every operation IEEE round-to-nearest, without contraction, in the
written order. "Parity path" below = every device or CPU function whose result is compared in G2.1, G4.1, G4.2 or a
W-field gate.

| # | Item | Contract (OPEN-14 (A), approved 2026-11-21, D-042) | Cell-level test idea |
|---|---|---|---|
| M1 | fastmath | **Off** on the parity path, CPU and GPU (`fastmath=False`, no subset of fast-math flags). fastmath permits reassociation, reciprocal division, no-NaN/no-inf assumptions (which would break v1.7 land checks) and contraction. | static check (G4.3 suite): every `cuda.jit` / `njit` decorator on the parity path passes fastmath False or nothing; a planted fastmath=True fails it |
| M2 | FMA contraction | **Off** on the parity path on the GPU. numba-cuda lets NVVM contract a·b + c into one fused multiply-add by default, even with fastmath off; the build must prevent it (mechanism is the numerics-engineer's choice, e.g. an NVVM option or the round-to-nearest intrinsics dmul_rn / dadd_rn, which CUDA never contracts) and prove it. CPU: Numba CPU without fastmath and NumPy do not contract; the same probe proves it. Allow-list of contracted operations in v1: empty. | (1) probe kernel returning a·b + c for a = 1 + 2^-30, b = 1 − 2^-30, c = −1: must return 0.0 (contracted: −2^-60), on CPU and GPU; (2) the PTX of every parity-path kernel has no `fma.rn.f64`, `fma.rn.f32` or `mad` instruction (G4.3 static check) |
| M3 | Division, sqrt, denormals | IEEE round-to-nearest division and sqrt in float64 (CUDA's default for double); float32 prec_div and prec_sqrt on, flush-to-zero off. No float32 arithmetic on the parity path: float32 forcing values are only widened exactly to float64 (v1.4 K2). | probe: 1.0/3.0 and sqrt(2.0) on the GPU equal the CPU bit for bit; a float32 denormal widened on the GPU is not 0 |
| M4 | Transcendental functions | Used on the parity path: **cos** (metres per degree of longitude in every RK stage, KELP `I._z0(lat)`, nemo_cgrid.py:466; the oracle-keeper lists any other libm call of the step, e.g. in wrap_lon / clamp_lat); **log, sqrt, cos, sin** in the RNG normals (v1.15 G4; not in G2.1/G4.1 trajectories, v1.15 G6). No exp. The GPU uses CUDA's standard (full-precision, float64) libdevice functions (`__nv_cos`, `__nv_log`, `__nv_sin`, which numba-cuda uses for `math.cos` etc. with fastmath off; sqrt is IEEE, M3); no fast intrinsics (`__cosf`, `__logf`, `__sinf`, `--use_fast_math`). The CPU builds (KELP oracle, fork CPU) use the platform libm / NumPy, so the fork CPU calls the same functions as KELP. libdevice functions are accurate to a few ulp but not correctly rounded, so GPU results may differ from the CPU in the last bits; this is accepted and covered by tolerances P4.G4.1 and P4.G4.2 rng_normals (M7). | probe: cos(x) for 10^6 x in the box's latitudes, GPU vs CPU: count of differing results and max ulp reported (informative, not gated); static check (G4.3): the PTX of every parity-path kernel calls no fast-math intrinsic (no `cos.approx`, `sin.approx`, `lg2.approx`, `ex2.approx`) |
| M5 | Order and reductions | Operation order is the KELP order written in the contract (v1.5 W2 for continuity W: elementwise sums, sequential reverse cumulative sum over k from the floor up, one division; v1.6 P3 for fluxes; RK4 combination d = b1·k1 + b2·k2 + b3·k3 + b4·k4 left to right, nemo_cgrid.py:467). No parallel reduction or scan over floating-point values on the parity path: one thread per column for the cumsum, one thread per particle for a step. Atomics only on integers (compaction counters, slot lists), never to accumulate floats. | GPU `w_from_continuity` == CPU bit for bit (tolerances P4.G4.1 w_field); a shuffled launch order gives bit-identical results (G4.2) |
| M6 | Consequence for the W field | With M1-M3 and M5, `w_from_continuity` (additions and one division) and `surface_fix` ((H − d)/H·w(0), then w − c: a contraction candidate) are **bit-identical** CPU vs GPU. With FMA contraction on, `surface_fix` (and inline flux sums u·e2u·e3u + v·e1v·e3v) would differ by an ulp. | tolerances P4.G4.1 w_field (abs 0) |
| M7 | Consequence for G4.1 / G4.2 | **G4.1 is a tolerance agreement**, because cos differs in the last bits from the first stage on and differences grow along trajectories; per-step tight, day-10 metric = plan item 1 (tolerances P4.G4.1). The transcendental-free parts are gated exactly: W field (M6), RNG hash and uniforms (v1.15 G1, G3). **G4.2 GPU-vs-GPU reruns are bit-identical per particle id** (math mode does not matter there; M5 and v1.14 make results independent of slot and launch order); "RNG draws identical on CPU and GPU": hash and uniforms abs 0, normals within tolerances P4.G4.2 rng_normals. The fork CPU build stays bit-compatible with KELP (same libm, same order), so G2.1 per-step is expected exact. | tolerances P4 entries |
| M8 | Decision and revisit | Decided at checkpoint 1 (human, 2026-11-21, D-042): M1-M7 as written are the contract for Phase 4 and later; the P4 entries of tolerances.yaml are final for this math mode. Revisit only in tuning (Phase 8): any change of M1-M4 needs a new DECISIONS entry, a contract amendment and new P4 tolerances before the changed build is gated (amended 2026-11-21, P1-T1c; was "Deadline"). | — |

### v1.18 Package identity (row 13)

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason D-026, ORCHESTRA row 13, G0.7 (import
isolation, passed in P0); D-041. Sources: _common.md (envs, orchestra/bin/run, run-oracle);
v1.8 path reason.

| # | Convention | Statement | Cell-level test idea |
|---|---|---|---|
| PK1 | Fork | The fork is the `parcels` package imported only from the checkout's (or worktree's) `src/`, run via `orchestra/bin/run`. Its KELP-derived code lives in `parcels.kelp` (data side) and `parcels.gpu` (numerics side). | in the fork env, `parcels.__file__` is under `<checkout>/src/parcels/` (G0.7 mechanism, re-run per phase) |
| PK2 | References | Stock Parcels and KELP are imported only in the `oracle` environment (E), via `orchestra/bin/run-oracle`. | in the oracle env, `parcels.__file__` is under E, never under `src/` |
| PK3 | No import of kelp | No fork module imports the top-level `kelp` package (not even optionally); KELP behaviour reaches the fork only as fixtures and as code copied with its constants (v1.4 K3). Absolute imports inside `parcels.kelp` that say `import kelp` resolve to the top-level package and must fail in the fork env. | in the fork env `import kelp` raises ModuleNotFoundError; a static scan of src/parcels finds no `import kelp` / `from kelp` (relative `.kelp` imports are fine) |
| PK4 | Provenance | Every fixture and golden records the KELP and stock Parcels versions (PROVENANCE.json, v1.9). Fork output carries the fork's git commit in one extra global attribute (`parcels_fork_commit`, Phase 3), which stock Parcels tooling ignores (G3.2a). | the attribute exists and stock Parcels opens the file |

### v1.19 Memory budget (row 14)

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason D-026, ORCHESTRA row 14 and plan item 2
(2.0 M peak, 20,000 per day, resolved 2026-11-20); D-041, OPEN-19 (as proposed). Numbers for the Peru crop
(ny = 390, nx = 373, K = 50; PHASE-P0 "Numbers"); 1 MB = 10^6 B.

| # | Item | Contract | Cell-level test idea |
|---|---|---|---|
| B1 | Particle capacity | capacity = 2.5 M slots = 2.0 M peak particles + 25 % margin (OPEN-19). The margin covers the RETIRED slots waiting for their final output write (v1.13) and one day of releases (20,000) in PENDING. Exceeding capacity at a release is an error naming the counts, never a silent drop. | a release into a full SoA raises; G4.4 run at capacity |
| B2 | Bytes per slot | SoA of v1.13: 8 (id) + 3×8 (lon, lat, z) + 8 (t_release) + 4 (elem) + 4 (state) + 3×1 (codes, slot_state) = 51 B, budget 56 B; output staging (double buffer of written fields) ≤ 68 B; index lists ≤ 16 B; total ≤ 140 B per slot → **≤ 350 MB** at 2.5 M slots. No per-particle float scratch in global memory (one thread holds one RK4 step in registers, v1.17 M5). | auto-sizing report lists bytes per slot by field; measured == formula ± 5 % |
| B3 | Record size | One forcing record on the device: u, v (K, ny, nx) and w (K+1, ny, nx), float32 (the stored values; widened in the kernel, v1.4 K2) = 29.1 + 29.1 + 29.7 ≈ **88 MB**; with T and S for sampling (float32) ≈ 146 MB. | report states the record bytes; equals 4·(2·K + K + 1)·ny·nx |
| B4 | Ring depth (G4.4, G5.1) | **4 records**: 2 in use (the bracket idx_a, idx_b of v1.16 T2), 1 loading, 1 spare against I/O jitter (G5.2 "GPU never waits on disk"); minimum allowed 3. Peru: 4 × 88 = 352 MB (584 MB with T, S). | G5.1 ring test at depth 4 and 3 |
| B5 | Statics | Mesh and geometry on the device (compact partial levels of v1.6 P2, face levels, areas, element search data) ≤ 500 MB; full 3-D e3t/e3u/e3v in float64 would be 3 × 58 MB and fit as well. | report lists each static array |
| B6 | Budget | **Peak VRAM ≤ 4.5 GB** on the 6 GB card (75 %; the rest for the CUDA context, the Numba JIT and the desktop under WSL). Expected about 1.5 GB plus context for the Peru crop. Auto-sizing picks the largest capacity ≤ the B1 target and the ring depth 4 (else 3) that fit, and reports its choice, the per-part bytes and the measured peak; it fails if 2.5 M slots and depth 3 do not fit within 4.5 GB. | G4.4: measured peak (CUDA memory info / Numba memory manager) ≤ 4.5 GB at capacity 2.5 M, depth 4 |

### v1.20 Plan items 1, 3, 4, 6

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason ORCHESTRA.md section 6 "Plan
inconsistencies"; D-037 (item 1 metric), D-038 (item 6), D-039 (item 3), D-040 (item 4). Item 2 is resolved in the
plan and used in v1.19; item 5 is part A (D-027).

| Item | Resolution (approved 2026-11-21, D-042) | Where it becomes a number or a gate |
|---|---|---|
| 1 GPU vs CPU target ("about 1 m after 10 days", resolved in the plan) | A metric on G4.1, main set, day 10 (t = 864000 s), horizontal separation in m: median ≤ 0.1, p95 ≤ 1.0 (the plan's number), max ≤ 10; vertical: median ≤ 0.01, p95 ≤ 0.1, max ≤ 1; per-particle codes identical; plus a per-step entry. Math mode: v1.17 (OPEN-14 (A), approved; M7). | tolerances P4.G4.1 per_step, day10 |
| 6 G2.1 "to float rounding" | Two numbers per metric and horizon. **Per step** (one RK4 step from identical states, KELP fixture): horizontal and vertical separation max ≤ 1e-6 m, codes identical, bit-identical count reported. **Trajectory** (W10 real days, 10k particles, matched by time, v1.16 T6): main set (9000 at 300 m, D-020/D-021) gated at day 1 and day 10: horizontal median ≤ 0.01 m, p95 ≤ 0.1 m, max ≤ 1.0 m; vertical median ≤ 0.001 m, p95 ≤ 0.01 m, max ≤ 0.1 m; codes identical at every matched time. Edge sets edge_surface (500 at 10 m) and edge_bottom (500 at 10 m above the floor): per step and codes gated, day-10 metrics reported (OPEN-15 (a), approved 2026-11-21, D-042: amends D-020 / D-021 "report-only" for per-step separation and codes only). The thresholds are one decade tighter than G4.1 at every statistic, so KELP → fork CPU → fork GPU stays within the plan's ~1 m. Context (KELP vs stock Parcels, a different W, not a fork number): day 10 main 52 m / 0.54 km, edge_surface 73 m / 0.20 km, edge_bottom 2.1 km / 12.6 km (median / p95): every threshold above is at least 3 decades below these, so a modelling difference cannot pass. ORCHESTRA's G2.1 text "10 looped days" is superseded by D-002 (amended): tests use W10 real days. | tolerances P2.G2.1 per_step, trajectory_main, trajectory_edge; P2.G2.2 status_mapping |
| 3 Phase 5 done-criterion (223-day season vs 30-day looped run) | (OPEN-17 (a), approved 2026-11-21, D-042) The Phase 5 gate is G5.1-G5.4 (P) and G5.2 (R) as in ORCHESTRA; G5.4 runs 30 days on M31 (real data, cycle mode beyond the last record only if a test needs it). G5.5 (the plan's 223-day season, ~24 GB of real cropped data) is **deferred to Phase 8** by this decision; in Phase 5 a G5.5-proxy R report runs 223 days on M31 in cycle mode **with records reloaded from disk** (so the I/O volume per simulated day equals the real season's), reporting slot reuse, memory over time and GPU idle time. (Not adopted: (b) keep G5.5 in Phase 5, which needs the human to supply the season's data before Phase 5 tests are frozen.) | Phase 5 contract step (gates.yaml P5); this part writes no P5 entry |
| 4 Ichthyop reference runs (plan: Phase 0; ORCHESTRA: Phase 6) | Deferred to Phase 6, confirmed: they need a JDK and Ichthyop configs and serve biology comparisons only; G0.2 holds no Ichthyop golden (consistent); no gate before Phase 6 references Ichthyop; Ichthyop source code stays out of scope (ORCHESTRA section 6). | Phase 6 contract step |

### v1.21 Tracer placement and what is left for the Phase 2 contract step

Written 2026-11-21 (P1-T1b); contract v1, approved 2026-11-21 (D-042); reason part A hand-over (v1.2 note 1, v1.10);
OPEN-18.

Tracer placement. `nemo_to_sgrid` renames only U's y and V's x; T, S and W keep (y, x), so stock Parcels samples them
as if they sat on the F-point nodes, half a cell NE of the T points. No G2 gate samples tracers (G2.1 and G2.2 compare
trajectories and codes only). OPEN-18: (a, approved 2026-11-21, D-042) the KELP path samples T and S as KELP does (the T-cell value
of the containing element, `sample_field_nemo_cgrid`; the exact rule and an oracle fixture come with the Phase 2
contract step) and uses W on the raster of v1.2; user kernels sampling `fieldset.T` through the Parcels API keep stock
behaviour, and the half-cell shift is recorded as a known stock-Parcels property (so a stock script stays unchanged,
G2.3). (Not adopted: (b) the fork's conversion re-registers T, S, W on (y_center, x_center), which also changes
user-kernel sampling and departs from stock `nemo_to_sgrid`.)

Left for the Phase 2 contract step (not decided in part B):
- gates.yaml P2 (G2.1-G2.3): suite name, test files, gpu false; the test file names in tolerances.yaml P2 are proposals.
- The KELP per-step fixture and edge-case fixture formats (oracle-keeper): states in float64 at t = 0, 24 h, ..., 240 h
  for the 10k set, one KELP `nemo_cgrid3d_step` each (dt 1200 s, RK4, bracket of v1.16 T2); designed G2.2 particles
  (v1.12 S1-S10) with KELP codes and positions per step; the time-bracket fixture of v1.16 T2. (The dtype of the
  KELP golden positions, OPEN-16, is resolved: float64 in ~/data/golden/p0/kelp/w10_10k/kelp_traj.nc, no new golden;
  amended 2026-11-21, P1-T1c, D-042.)
- Phase 2 interfaces (stubs): the KELP kernel's signature, the SoA container of v1.13, the status derivation of
  v1.12, the bracket function of v1.16 T2.
- What a user kernel writing x, y, z does on the KELP path under OPEN-13 (a) (part B's recommendation, still to
  be fixed in the Phase 2 contract step: writes go to the float64 state).
- R-006 (analytic-case tolerances from the interpolation scheme, spherical case) stays with the Phase 3 G3.2b
  contract; part B does not change it.
