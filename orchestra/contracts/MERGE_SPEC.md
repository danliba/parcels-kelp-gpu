# MERGE_SPEC — the contract between the Parcels fork and KELP

Status: contract v0 (Phase 0), written by the architect (P0-T0) under D-001. Contract v1 (Phase 1) adds the full
table of ORCHESTRA.md section 6. Every change is marked with date and reason.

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
stretched to the true bathymetry: e3t_ps == hdepw − gdepw_1d[48] exactly (0 m at all 1897 such Peru columns), up to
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
