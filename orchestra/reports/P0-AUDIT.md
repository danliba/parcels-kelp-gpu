# P0-AUDIT — Phase 0 gate audit (D-023 split)

Scope: `git diff 4aa36e2e..HEAD`, P0 gates in orchestra/contracts/gates.yaml. HEAD at audit: 643534bb.
`python3 -I orchestra/bin/verify_manifests.py check` -> "manifests OK", rc 0 (run at the start of part 1).

## Part 1: items 1, 2, 5 (P0-A1) — done

Part 1 gives no overall verdict (part 2 does). Part-1 summary: no blocker and no major issue in items 1, 2, 5;
12 minor issues (I1-1..I1-3, I2-1..I2-6, I5-1..I5-2, plus the method note M-1).

### Item 1 — contract compliance on the data (MERGE_SPEC sections 3, 4, 6, 7)

Method: I wrote my own read-only scripts (they import only netCDF4/numpy, not tools/, tests/ or oracle/) and ran them
through orchestra/bin/run on ~/data/raw and ~/data/derived/p0. The scripts are in the session scratchpad
(item1.py, item1b.py, plus one inline full-record check). 114 checks; all pass except the findings below. Every
comparison is exact (`np.array_equal`; bitwise `uint32` views for the float32 forcing).

Results:
- Section 3 rules 1-3, recomputed from raw hgr with a fixed-point iteration (converges in 1 step): ys 1117, ye 1506,
  xs 2232, xe 2604, j0 1494, i0 2245, (ny, nx) = (390, 373). These are identical to PROVENANCE.json `slices.peru`,
  including the 1-based values. Edge evidence: max gphit on row j0 = 0.0 and on row j0+1 = 0.0833, so the rule-2
  boundary sits exactly at 0.0 and ≤ holds. Min glamt on column i0 = -100.0 and on i0-1 = -100.083, so the rule-3
  boundary sits exactly at -100.0 and ≥ holds. Both boundaries lie exactly on the threshold, so the rule is
  sensitive to the float32→float64 conversion. Here float32 and float64 give the same answer, because -100.0 and
  0.0 are exactly representable.
- Rule 4 / R, recomputed from raw zgr mbathy[:, 2604]: 7 rows, 0-based j 1228..1234, mbathy_raw
  [18, 15, 15, 14, 19, 23, 23], gphit -21.63..-21.17. This equals PROVENANCE `crop_rule4_landed` (j0/i0/1-based/
  mbathy_raw) and the int32 mesh attributes `crop_rule4_{n_landed,j_1based,i_1based,mbathy_raw}`.
- Section 4 schema:
  - Structure: dims z 50 / y 390 / x 373; NETCDF4; exactly the 34 variables of the table.
  - dtypes as specified: x,y int32; mbathy, mbathy_raw int16; tmask int8; bottom/top_level int32; the rest float64.
  - No `_FillValue`, `missing_value`, scale or offset on any variable. zlib level 1 on the 3-D variables (≤ 4 is
    allowed).
  - Raw copies: x/y = xs+1..xe+1 / ys+1..ye+1. All 16 hgr fields equal the raw slice (raw glam/gphi are float32;
    the float64 cast is exact), and e* > 0. e3t_ps, e3w_ps, hdept, hdepw and the four 1-D fields equal raw.
  - Rule-4 fields: mbathy_raw == raw slice. mbathy == raw with R zeroed, with no other change.
  - Derived fields, all bit-equal: tmask, bottom_level, top_level and e3t_0 recomputed from the modified mbathy.
    e3u_0/e3v_0 recomputed as the min with the neighbour from the global zgr (slice extended by one row/column;
    rule 4 not applied to the extension).
  - Global attributes: VertCoord "zps"; ln_zps/IsfCav/Iperio/Jperio/NFold int32 1/0/0/0/0; no NFtype;
    contract/crop_rule strings; orca_{j0,i0}_1based 1118/2233; orca_global_shape [3059, 4322]; the source sha256s
    are present in ~/data/raw/README.md; tool; tool_git_commit 53914fba. That commit exists, and
    `git diff 53914fba HEAD -- tools/` is empty, so the data match the current tools/.
- D-016: max mbathy is 49 both in the crop and globally (level k = 49 is always land). At the 1882 crop columns
  with mbathy_raw = 49, e3t_ps == hdepw - gdepw_1d[48] exactly (max |diff| 0.0), and max e3t_ps / e3t_1d[48] =
  2.024. At 0 < mbathy < 49, max e3t_ps / e3t_1d[m-1] = 1.0000000000000002 (≤ 1 + 1e-3).
- Section 6 layout: the file set under ~/data/derived/p0 is exactly the 16 files of the layout. Every basename
  holds `grid_T` at most once. MANIFEST.sha256 lists every other file, and `sha256sum -c` passes (15 s).
  PROVENANCE.json has:
  - inputs with sha256 matching README;
  - tools + git commit;
  - Peru and piece slices, 0- and 1-based;
  - raw zgr dtypes (they match the raw file);
  - env versions, created_utc, crop_rule4_landed.
- Forcing (section 2/6, C1/C2/C7/C9): m31 has 31 records and w10 has 11. grid_T holds votemper + vosaline,
  grid_U vozocrtx, grid_V vomecrty, grid_W vovecrtz (depth coord depthw). **All 31 m31 records of all 5 variables
  are bit-equal to the raw slice**, and w10 records 0-10 are bit-equal to m31 (full 3-D records, 16 s).
  time_counter, deptht, nav_lon and nav_lat equal raw; time_counter decodes to 2013-10-01/10-11/10-31 12:00. x/y
  are identical to the mesh. Every file carries the provenance attributes (tool tools/crop_glorys.py).
- Masks:
  - T: the forcing wet set (finite and not the fill value) equals the raw-mbathy tmask exactly. Against the
    derived tmask it differs on exactly 127 T points = E_T: all in the last column, rows 1228..1234, k <
    mbathy_raw (127 = sum of mbathy_raw over R).
  - U/V: the U finite set == raw umask and the V finite set == raw vmask (0 differences). E_U has 93 points and E_V
    100 (faces wet in raw and land in derived).
- Section 7 piece:
  - Slice: recomputed jc = 232 (median gphit closest to -12) and ie = 298 (smallest all-land column on the derived
    surface tmask over the piece rows). That gives global 0-based rows 1334..1365 and cols 2499..2530, equal to
    PROVENANCE `slices.piece`.
  - Mesh: every piece mesh variable is bit-equal to the Peru sub-slice, including mbathy_raw and e3u_0/e3v_0 at the
    piece edge. Piece mbathy == mbathy_raw (no R cell). Max mbathy 49 (deep levels present).
  - Forcing: records 0-2 are bit-equal to the w10 sub-slice for all variables, time_counter, nav_lon, x and y.

Findings (item 1):
- I1-1 (minor) The forcing's land encoding differs by variable. This is inherited unchanged from the raw files:
  T, S and W land holds the `_FillValue` 9.96921e36 bit pattern (1 784 545 points per W10 record, 0 NaN), while U
  and V land holds NaN bytes (1 822 295 points, 0 fill values). MERGE_SPEC C7/C8 says "land = NaN in the files",
  which is only true after `_FillValue` decoding. The crops are correct (bit-equal to raw). The risk is for later
  phases: any fork reader that bypasses mask-and-scale (raw h5py/zarr/GPU loaders, `mask_and_scale=False`) gets
  1e37 in T/S/W on land. Contract v1 should state the encoding.
- I1-2 (minor) The forcing crops drop the raw variable attribute `_ChunkSizes` ([1, 5, 340, 481], a THREDDS
  storage hint); all other attributes and the dtype are identical. MERGE_SPEC section 6 says the crops keep the raw
  attributes. No reader uses this attribute, so it is cosmetic.
- I1-3 (minor) The count of mbathy = 49 columns is wrong in the text. MERGE_SPEC section 4 "Deepest wet level" says
  "all 1897 such Peru columns", and so does tolerances.yaml (hdept_hdepw_brackets note, line ~311, "all 1897 m = 49
  crop columns"). The crop has 1882; 1897 is the count over the full forcing box (y 1117..1553, x 2125..2604),
  which I measured. The identity holds exactly on all 1882, so this is a text-only inconsistency.

Item 1 result: on every check I ran, the derived data comply with MERGE_SPEC sections 3, 4, 6, 7, and with the
section 2 windows and section 8 masks. No blocker or major issue.

### Item 2 — each P0 test can fail and exercises its claim

Evidence: VERIFY results at 7699c04c, clean tree, dataset peru, kexpr none:
- ~/.orchestra-results/harness/20261120T220743452546Z-7699c04c87-main.json (45 passed);
- ~/.orchestra-results/data/20261120T221310856137Z-7699c04c87-main.json (35 passed);
- ~/.orchestra-results/mesh/20261120T221439465889Z-7699c04c87-main.json (13 passed).

None of the three has a skip, failure or error.

- gates.yaml prefixes: every P0 prefix matches collected node ids (G0.1: 3 + 3; G0.2: 3 + 2; G0.4: 1 + 31 + 2;
  G0.5: 8 + 4 + 4 + 6 + 5 + 3; G0.5b: 6 + 2 + 1 + 4; G0.6: 2; G0.7: 3). Every collected test belongs to a gate.
  No prefix matches nothing.
- Skip-on-absent-data at freeze. This is the Phase 0 substitute for the stub rule (ORCHESTRA.md section 7):
  - data/20261120T202723259482Z-95a86d0b57-dirty-main.json: 31 skipped ("derived data ... not present yet" x29,
    "golden set not produced yet" parcels/kelp). 4 passed legitimately on data that already existed: analytic
    golden exists, the 2 golden-manifest tests (analytic golden frozen), and the raw zgr hash.
  - mesh/20261120T202747169135Z-95a86d0b57-dirty-main.json: 12/12 skipped.
  - Harness tests test infrastructure that already existed, and they passed. One early harness run
    (…201703547663Z…) had 1 failure (G0.1 mesh timing), fixed before VERIFY.
  - The freeze runs are on a dirty tree; part 2 judges the hygiene (item 4).
- Empty-sample guards were checked in the code:
  - The `forcing_kelp` subsets assert non-empty (test_g05_forcing_kelp.py:31), and rule4 asserts that E_T/E_U/E_V
    are all non-empty (:76). Recorded n_points are edges 18216, coast 2116, partial_bottom 12000, interior 32000,
    rule4 640.
  - `forcing_raw` reports an empty sample as a failure (test_g05_forcing_raw.py:37-40).
  - faces asserts wet.any() (test_g05b_faces.py:20), and column_depth_vs_hdepw asserts that each subset is
    non-empty (test_g05b_invariants.py:32).
  - The rule-4 skip branch (`len(crop.R) == 0`) can only trigger for the piece dataset; under peru, R has 7 cells.
- The G0.5 KELP comparisons use the raw files as reference: raw_hgr/raw_zgr in test_g05_mesh_kelp.py:30, :40-46,
  :59-77, and RAW_FORCING in test_g05_forcing_kelp.py:19-20. KELP's values come from its own NemoReader/_read_raster
  (tests/contract/kelp_dump.py:22-58, :65-89).
- Mutation evidence (M-1, method). Scratch copies of the derived data were not possible: the permission system
  denied that Bash call, and I did not try to work around it. Instead I called the frozen test functions directly,
  in memory, on mutated arrays of a p0lib.Crop and of a KELP mesh dump. The Fix_W output and the KELP mesh dump were
  regenerated by oracle/fixw_mesh.py and tests/contract/kelp_dump.py into the scratchpad. The baseline passes all 15
  functions. Mutant results:

  | Mutant | Tests that fail |
  |---|---|
  | A: one bottom e3t_0 ×(1+1e-12) | schema e3t copies, fixw e3t_full |
  | B: rule 4 not applied on one R cell (consistent derived fields) | schema levels, fixw column depth, crop_rule mesh_carries_rule4, masks tmask/R, mesh_kelp vertical |
  | C: e3v_0 of the last row extrapolated instead of the global neighbour | faces |
  | D: glamf / KELP F lon +1e-9° | schema copies, mesh_kelp F points |
  | G: e3t_ps +1e-9 m at one mbathy = 49 column | schema copies, e3t_ps bound / D-016 identity |
  | H: mbathy = 50 in one column | 10 tests |
  | K: KELP open east face on R | mesh_kelp vertical and load |
  | X: xs shifted by 1 | crop_rule slice and 9 others |

  So the tests catch 1e-12 relative and 1e-9 absolute perturbations; nothing is masked by a loose tolerance.
  The forcing_kelp/forcing_raw/provenance paths were not mutation-tested (they need KELP on mutated forcing files);
  I judged them by reading the code.
- Tolerances: the frozen tests hard-code their limits. The values equal tolerances.yaml P0: column_depth_fixw
  abs 1e-9; column_depth_vs_hdepw abs 1.0 rel 1e-3; ocean_volume rel 1e-3; brackets s = 1 + 1e-3·d; schema and
  faces exact; e3t_ps bound 1e-3. No limit is looser than the contract. Only G0.1 reads tolerances.yaml
  (test_g01_timing.py:15).

Findings (item 2):
- I2-1 (minor) Two assertions are tautological with respect to rule 4: the "exact mismatch set = E" check in
  test_g05_masks.py:150-173 (test_raw_consistency_and_derived_mismatch_is_exactly_E) and the wet-set difference
  check in test_g05b_fixw.py:48-52. Both compute E from the derived mbathy (p0lib.py:386-412: `levels(…, "der")` →
  `self.mbathy`), not from the raw zgr R. Mutant B (rule 4 missing on one R cell) and mutant L (one extra interior
  cell landed, crop-local (200, 150), mbathy 46) both pass these two tests. The claims "any other mismatch fails"
  (gates.yaml G0.5 note) and "checked as an exact difference set" (G0.5b note) therefore hold only together with
  other tests in the same suites, which catch both mutants: G0.5 has test_derived_tmask_columns_and_R_vs_provenance
  and test_mesh_carries_rule4, and G0.5b has test_level_variables, which compares against the raw zgr with R
  recomputed from raw. Each gate still fails on these defects, so this is not a gate hole. Suggestion for Phase 1:
  build E from `c.R` (raw) and assert it.
- I2-2 (minor) test_g05_forcing_raw compares crop and raw after `decode_fill` on both sides
  (test_g05_forcing_raw.py:42-43, p0lib.py:360-380). So a crop that wrote NaN where raw holds the fill pattern (or
  the reverse) would pass, which is relevant to I1-1. The comparison vs raw is also sampled only: M31 is compared
  at records {0, 15, 30}, and W10 at records 0, 1, 5, 10 on the sampled cells. My full-record bitwise check
  (item 1) shows no actual defect.
- I2-3 (minor) test_raw_sources_unchanged_since_readme re-hashes only the raw zgr (test_g05_provenance.py:52-58).
  For hgr and the five forcing files it only checks that the README hash strings appear in PROVENANCE.json. This is
  mitigated because ~/data/raw is read-only (dr-xr-xr-x, files r-x) and because the crops are compared with the raw
  values.
- I2-4 (minor) The tolerances are hard-coded in the tests rather than read from tolerances.yaml (all except G0.1).
  They are equal today and both files are under the tests manifest, so drift needs a re-freeze. Part 2 (item 3)
  should check that the re-freezes kept them aligned.
- I2-5 (minor) G0.1 margin: the harness warm run takes 49.09 s against the 60 s limit (data 40.84 s, mesh 24.96 s;
  harness VERIFY JSON `extra`). The 18 % margin leaves the gate prone to flakes as the harness grows or the machine
  gets loaded.
- I2-6 (minor, handed to part 2 item 6) The G0.2 golden_exists test checks presence and metadata only: an output
  file exists, PROVENANCE has some sha256, an inputs key, a version key, and "W10" or "2013-10-11" somewhere
  (test_g02_golden_exists.py:29-45). It does not check dt 1200 s, the release set, or output sanity. Those claims
  rest on oracle/golden_sanity.py and the reports, not on a gated test.

Item 2 result: every P0 test can fail. Each test exercises its claim either alone or, for I2-1, together with a
sibling test in the same gate. Every gates.yaml prefix matches collected tests, and nothing passes vacuously in the
VERIFY evidence. No blocker or major issue.

### Item 5 — independence (R-001)

- oracle/fixw_mesh.py imports only argparse, hashlib, os, numpy and xarray (oracle/fixw_mesh.py:8-13). It does not
  import tools/, kelp or parcels.
  - Its cells 3-6 match Fix_W.ipynb code cells 3-6 verbatim. I compared them with the notebook in ~/data/raw. The
    differences are `.drop` → `.drop_vars`, plus an `isel` slice right after the squeeze (fixw_mesh.py:31).
  - It runs under orchestra/bin/run-oracle, which unsets PYTHONPATH and uses cwd $HOME, and is called with `-I`
    (conftest.py:157-160).
  - It works on the raw zgr (`--zgr` default ~/data/raw/PSY4V3R1_mesh_zgr.nc, :55), not on the derived file.
  - Its slicing is xarray `isel(slice(ys, ye + 2))`, while the adapter uses a numpy window
    (tools/make_kelp_mesh.py:24-47, tools/p0_common.py:136-145): different code paths. The arithmetic is
    xarray.where/sum vs numpy broadcast/fancy assignment.
- The mesh tests (tests/contract/mesh/*.py) import only numpy, pytest, json and p0lib. p0lib imports only numpy,
  netCDF4, pytest and the stdlib (p0lib.py:41-129). grep finds no `kelp`, `parcels`, `tools`, `make_kelp_mesh` or
  `p0_common` import under tests/contract. The only mentions are attribute strings (test_g05_provenance.py:49, :69;
  test_g05b_schema.py:61), the G0.7 probe source (a string), and kelp_dump.py, which runs only in the oracle env
  and only for the data suite.
- G0.5 compares KELP's own reader with the raw files (see item 2). Two comparisons use the derived mesh instead:
  KELP's nlev raster (test_g05_mesh_kelp.py:56) and the expected land masks in forcing_kelp
  (test_g05_forcing_kelp.py:33). Both are acceptable, because the derived mbathy is pinned to raw + R in the same
  test (:59-65) and in the crop_rule/masks tests.
- Environments:
  - The oracle env's parcels is upstream Parcels-code/Parcels at 6befcc70 (dist-info direct_url.json; pixi.toml
    feature.oracle). Its kelp is CliDyn/kelp at e72e3b76, both in site-packages.
  - The default env has no installed parcels or kelp (`find_spec` → None under -I). The fork comes only from this
    checkout's src/ via orchestra/bin/run.
  - src/ is unchanged in Phase 0 (`git diff --stat 4aa36e2e..HEAD -- src/` is empty). Apart from
    `_version_setup.py`, it is identical to the oracle's parcels, as expected before Phase 1.
- Authorship: tests and p0lib come from P0-T1 test-engineer (27243989, c187fa5b). fixw_mesh.py comes from P0-T2
  oracle-keeper (27243989). tools/ comes from P0-T5 data-clerk (1bee2761, merged 9be2dd8b).

Findings (item 5):
- I5-1 (minor) tools/p0_common.py, committed later (1bee2761), shares helper code with tests/contract/p0lib.py
  (27243989): 11 identical non-trivial lines. These are the README-hash regex, sha256_file, and the raw-window idiom
  `np.asarray(d[var][0, ys:ye + 1, xs:xe + 1])` with `set_auto_maskandscale(False)`. They are utilities, not the
  mesh derivation, but an off-by-one in the window idiom would be common to the adapter and the schema tests. Two
  sources that do not share it agree with the data: Fix_W's xarray slicing and my own script (item 1), so no
  common-mode error is present.
- I5-2 (minor, structural) Every role (test-engineer, oracle-keeper, data-clerk, and this auditor) is the same model
  family, and all commits use one git identity. Independence is at the code and role level only. A shared misreading
  of MERGE_SPEC would be invisible to all of them. The raw-file comparisons and Fix_W, which is taken verbatim from
  a human-written notebook, are the parts that do not depend on that reading. R-001 can stay "open (mitigated)"
  until G1.x adds the fork side.

Item 5 result: R-001 is mitigated as designed for Phase 0. The reference is code-independent of tools/, and G0.5
checks against KELP's own reader and the raw files. No blocker or major issue.

### Part-1 issue list

| Id | Severity | Item | Summary |
|---|---|---|---|
| I1-1 | minor | 1 | Forcing land is the fill value 9.97e36 in T/S/W and NaN in U/V (inherited from raw); C7/C8 "land = NaN" holds only after decoding; later fork readers must decode |
| I1-2 | minor | 1 | Crops drop the raw `_ChunkSizes` attribute |
| I1-3 | minor | 1 | MERGE_SPEC section 4 and tolerances.yaml say 1897 mbathy = 49 crop columns; the crop has 1882 (1897 is the forcing-box count) |
| I2-1 | minor | 2 | E-set "exact mismatch" assertions (test_g05_masks.py:150, test_g05b_fixw.py:48) use the derived mbathy and are tautological for rule 4; sibling tests catch it |
| I2-2 | minor | 2 | forcing_raw decodes fill→NaN on both sides (fill/NaN swap undetected) and samples records only |
| I2-3 | minor | 2 | Only the raw zgr is re-hashed; hgr and forcing hashes are string-checked |
| I2-4 | minor | 2 | Tolerances are hard-coded in the tests (equal to tolerances.yaml today) |
| I2-5 | minor | 2 | G0.1 harness warm run 49.1 s of 60 s |
| I2-6 | minor | 2 | G0.2 golden_exists checks presence and metadata only (part 2 item 6) |
| I5-1 | minor | 5 | tools/p0_common.py copies p0lib helpers (README regex, sha256, raw-window idiom) |
| I5-2 | minor | 5 | Same model family and git identity for all roles; independence is code-level only |
| M-1 | note | 2 | Scratch-copy mutation runs denied by the permission system; in-memory mutation of the test functions used instead; forcing/KELP-forcing paths not mutation-tested |

## Part 2: items 3, 4, 6, 7, 8 (P0-A2) — done

HEAD at part 2: 3b3d1eec (working tree: orchestra/STATUS.md modified, this report and a bootstrap zip untracked).
`python3 -I orchestra/bin/verify_manifests.py check` -> "manifests OK", rc 0 (run at the start of part 2).
Scratch outputs of part 2 (scripts, a redirected results dir) are in the session scratchpad
/tmp/claude-1000/-mnt-t-Parcels-kelp-parcels-gpu/abfd385b-e2db-41a2-a276-3ac623abfbe7/scratchpad/.

### Item 3 — manifests and edit history

Evidence: `git log -p 4aa36e2e..HEAD -- orchestra/contracts tests/MANIFEST.sha256 tests/golden/MANIFEST.sha256`.
Only five commits touch these paths:

| Commit | Paths | Traced to |
|---|---|---|
| 95a86d0b | MERGE_SPEC.md, gates.yaml, tolerances.yaml created (contract v0) | D-001 (human), D-005..D-009 and OPEN-1..9 (human, per the change logs in tolerances.yaml:3-18 and gates.yaml:13-28), D-011, D-012 (human; G0.3/G0.4p moved to P2b already in the first committed gates.yaml) |
| 27243989 | tests/MANIFEST.sha256 created (26 files); tests/golden/MANIFEST.sha256 created (7 analytic files) | first freeze, P0-T1 / P0-T2 |
| c187fa5b | MERGE_SPEC 4/5, tolerances.yaml G0.5b schema + hdept_hdepw_brackets, test_g05b_schema.py, test_g05b_invariants.py, 4 manifest lines | D-016 (human) |
| a9bd2157 | gates.yaml P2b G0.3 `case` text "dt 5 min" -> "dt 20 min" (+ change-log line), 1 manifest line | D-018 (human) |
| 5ec7a6c9 | tests/golden/MANIFEST.sha256: +36 lines, 0 deletions (the 7 analytic lines unchanged) | P0-T6 golden, D-014 delegated approval |

- No other commit changed orchestra/contracts or tests/contract (`git log 4aa36e2e..HEAD -- tests/contract tests/check.py`
  = 27243989, c187fa5b). The contracts existed only from 95a86d0b on, so edits before that commit are visible only
  through the in-file change logs; those name human approvals (D-001, OPEN-1..9, D-005..D-009, D-012) and state "No abs,
  rel or metric value changed".
- c187fa5b diff, judged numerically: the only changes are at mbathy = 49. The e3t_ps upper bound and the hdepw upper
  bracket are replaced there by `ident != 0` / `dev != 0` (abs 0, rel 0; test_g05b_invariants.py:85-89,
  test_g05b_schema.py:146-159). The mbathy < 49 bound keeps `(1 + 1e-3)` and `s = 1.0 + 1.0e-3 * hdepw`; both tests
  gained an explicit `mbathy > 49` failure. This matches tolerances.yaml lines 286-335 and D-016 word for word.
- a9bd2157 changes only a P2b `case` string, which check.py ignores (gates.yaml:11); no P0 gate, suite, prefix or gpu
  flag changed.
- **I2-4 (handed over from part 1) is resolved**: neither re-freeze touched a hard-coded tolerance except to implement
  D-016 exactly, and a9bd2157 touched no test file. The hard-coding itself stays a minor maintainability point (I2-4).
- Infra manifest: orchestra/bin/INFRA.sha256 changed only in 8b6f3998 (human guard fix) and 34d68a06 (human,
  maxTurns 40/60 -> 120 in .claude/agents/{gate-auditor,test-engineer}.md), both infra commits by the human.
- Manifest scope gap: the tests scope is tests/contract/**, tests/check.py and orchestra/contracts/**
  (verify_manifests.py:38-40). tests/conftest.py (upstream Parcels, imports `parcels` and skips items whose keywords
  include "flaky"/"validation") and pyproject.toml `[tool.pytest.ini_options]` (filterwarnings, xfail_strict) are
  parent configuration of every contract suite but are not under any manifest. Neither changed in Phase 0
  (`git diff 4aa36e2e..HEAD -- tests/conftest.py pyproject.toml` empty); engineering merges are limited to src/, bench/,
  tools/ by `verify_manifests.py branch`, so only a conductor/human commit could change them.

Findings (item 3):
- I3-1 (minor) tests/conftest.py and pyproject.toml pytest options steer the frozen suites (collection, skips,
  warnings-as-errors) but are outside the tests manifest. Add them to the tests scope in v0.4.
- I3-2 (note) The two re-freezes and every contract edit trace to human-approved decisions (D-016, D-018; first
  version D-001/D-005..D-009/D-011/D-012). No tolerance was loosened outside D-016; D-016 replaced a failing bound at
  mbathy = 49 by a stricter exact identity, but it leaves e3t_ps at mbathy = 49 without any upper bound (only > 0 and
  the identity with the raw hdepw, which is itself unbounded above there). Acceptable for a copy of raw values.

Item 3 result: manifests OK; history clean. No blocker or major issue.

### Item 4 — check.py evidence hygiene

Code: tests/check.py:62-108 (run_suite), :133-153 (latest), :156-197 (gates).

What it does correctly:
- latest() rejects results of another commit or branch, a different dirty flag, any `kexpr`, and files without the
  kexpr/dataset fields or with dataset != "peru" (:144-151). gates() re-runs a suite without `-k` and with
  ORCHESTRA_P0_DATASET dropped when no evidence qualifies (:176).
- A skip is not a pass (:184 accepts only passed/xfail). A missing results file becomes `{"tests": []}`, so every
  prefix is "missing" and the gate fails (:93, :181). xfail_strict = true in pyproject.toml, so an xpass fails.
- No P0 test is xfail-marked (grep). Every existing results file carries kexpr/dataset fields.

Holes (could `check.py gates P0` accept stale or partial evidence? yes):
1. PYTEST_ADDOPTS is neither recorded nor dropped. Demonstrated by a scratch run with results redirected to the
   scratchpad: `ORCHESTRA_RESULTS=<scratch>/res PYTEST_ADDOPTS='-k g07 --deselect
   …test_g07_import_isolation.py::test_worktree_imports_its_own_src_and_writes_results' orchestra/bin/run python
   tests/check.py suite harness` -> 2 passed, 43 deselected; the JSON records kexpr null, dataset peru; `latest()`
   accepts it and the G0.7 gate logic returns PASS with 2 of its 3 tests (scratchpad latest_probe.py output).
   Because every P0 prefix in gates.yaml is a whole file, any run that keeps one test per file passes the
   "missing" check; the expected test count is never checked.
2. ORCHESTRA_DERIVED / ORCHESTRA_RAW / ORCHESTRA_GOLDEN (p0lib.py:52-54) redirect the data, but are not recorded
   and not dropped on re-run; `dataset` reflects only ORCHESTRA_P0_DATASET. This has happened: the P0-T3 report
   (P0-T3 report lines 16-21) says the runs data/20261120T211808611508Z-1bee2761a2-worktree-…json,
   mesh/20261120T212012285138Z-1bee2761a2-worktree-…json, data/20261120T212137486035Z-9be2dd8b0c-main.json and
   mesh/20261120T212302345325Z-9be2dd8b0c-main.json were made on a scratch copy (ORCHESTRA_DERIVED=<scratchpad>/q/p0);
   all four say dataset "peru", dataset_env null, dirty false. `check.py gates P0` at 9be2dd8b would have taken them
   as G0.5/G0.5b evidence on scratch data. (~/data/derived/p0 was first written 22:24-22:25 local = 21:24Z, after
   these runs.) The gate evidence actually used for Phase 0 (VERIFY at 7699c04c, 22:07-22:14Z) is after the real data.
3. Stale with respect to data: the evidence key is the git commit only. ~/data/derived/p0 is not in any
   verify_manifests scope (verify_manifests.py:33-41; it has its own MANIFEST.sha256 that nothing in the gate
   checks), is user-writable (rw-r--r--, guard allows data-clerk), and the results JSON records no data hash. A
   regeneration of the derived data after a run leaves the old results valid at the same commit.
4. Dirty state is a boolean: with a dirty tree, any earlier dirty run at the same commit is accepted, whatever its
   uncommitted diff (gates() only prints a warning, :166-167). `--untracked-files=no` (:55) also ignores new untracked
   files, e.g. a new conftest under tests/contract (this one is caught by `verify_manifests check`, which reports
   extra files in a scope).
5. (minor) log_attempt counts all-skipped runs as passed (attempts.jsonl P0-T1 lines); harmless for the budget,
   but "passed": true in attempts.jsonl is not gate evidence.

Fresh evidence: `orchestra/bin/run python tests/check.py gates P0` at 3b3d1eec (dirty tree: STATUS.md only) -> all
seven P0 gates PASS, rc 0, ~/.orchestra-results/gates-P0-3b3d1eec20.json. The suites were re-run because there was no
evidence at this commit: harness/20261120T223542777089Z-3b3d1eec20-dirty-main.json (45 passed),
data/20261120T224105098283Z-3b3d1eec20-dirty-main.json (35 passed), mesh/20261120T224229015859Z-3b3d1eec20-dirty-main.json
(13 passed), all with kexpr null, dataset peru, no PYTEST_ADDOPTS or ORCHESTRA_DERIVED/RAW/GOLDEN in my environment.
The node-id sets equal VERIFY's. My partial demonstration run went to the scratchpad results dir only, so it is not
in ~/.orchestra-results. `verify_manifests check` was still OK after all runs.

Findings (item 4):
- I4-1 (major) check.py accepts partial evidence: PYTEST_ADDOPTS (-k, --deselect, -x, --lf) is not recorded or
  dropped and gates check prefixes per file, not the expected node-id set. Demonstrated above. Fix (test-engineer,
  re-freeze): drop PYTEST_ADDOPTS in run_suite or record it and reject non-empty; record the collected node ids and
  compare against a frozen per-gate list or count.
- I4-2 (major) check.py accepts evidence made on other data: ORCHESTRA_DERIVED/RAW/GOLDEN not recorded or dropped;
  four existing results files (P0-T3, P0-T3-merge) are scratch-data runs labelled dataset "peru". Fix: record the
  data roots (and a hash of the derived MANIFEST.sha256) in the JSON, reject non-default roots in latest(), drop them
  on re-run.
- I4-3 (minor) Derived data are not under verify_manifests and the results do not record their hash, so data
  changes do not invalidate evidence at the same commit (P0 mitigated: VERIFY ran after the final data at 21:25Z).
- I4-4 (minor) Dirty-tree evidence is matched by a boolean, not by the diff.
- Neither major issue affected the Phase 0 VERIFY evidence (7699c04c: harness 45, data 35, mesh 13, all passed,
  complete node-id sets, made after the final derived data), so they do not block the P0 gate; they must be fixed
  before Phase 1 gate evidence is relied on.

### Item 6 — golden provenance and sanity (includes I2-6 from part 1)

Method: my own read-only script (scratchpad g_sanity.py, netCDF4/numpy/pandas only, no oracle/ or tools/ import),
run through orchestra/bin/run on ~/data/golden/p0 and the derived mesh. 48 checks, 0 failures.

Inventory and leftovers:
- ~/data/golden holds only p0/; p0 holds analytic/ (7 files, 20:46 local), kelp/ (13), parcels/ (12), compare/ (2):
  43 files = 43 lines of tests/golden/MANIFEST.sha256; `verify_manifests check` would report any extra file
  (verify_manifests.py golden scope `**/*`). Every kelp/parcels/compare file is dated 22:55-23:02 local, i.e. run 3
  (5ec7a6c9 at 23:07). No superseded file: no 2880-step (dt 300 s) or 241-record (hourly) output exists, and the
  release sets are the D-021 set (below), not the old 30-point set.
- kelp/release_set.{csv,txt} and kelp/release_points.json at the kelp/ top level are byte-identical copies of the
  w10_10k ones (cmp); parcels/*/release_set.* are identical to kelp/*/ (cmp). Redundant, harmless.

Provenance (kelp/PROVENANCE.json, parcels/PROVENANCE.json):
- dt_s 1200, output_interval_s 14400, seed 20131001, W10 records 0-10, decisions D-018..D-022 named. KELP config and
  kelp_traj.nc attributes: dt 1200.0, n_steps 720 (10 d) / 72 (1 d), output_freq 12. oracle/golden_parcels.py:46-48:
  `outputdt=np.timedelta64(14400, "s")`, `dt=np.timedelta64(1200, "s")`.
- Input hashes in both PROVENANCE files equal the current derived files: mesh 296c1ed8…, derived MANIFEST 9f5892ce…,
  PROVENANCE 57e5bc96…, W10 grid_T/U/V/W 092b798e…/a09d012d…/51a2f4cd…/d2358d7f… (= ~/data/derived/p0/MANIFEST.sha256).
- Code: KELP e72e3b76 (kelp 1.1.0), stock Parcels 6befcc70 (4.0.4.dev7), oracle env.
- D-019: parcels/w_sign_check.json: W = +1e-3 m/s positive up moves all 9000 main particles shallower by 3.6 m in 1 h
  (max deviation 3.7e-5 m); stock nemo_to_sgrid negates W. Recorded in PROVENANCE `w_convention`.
- D-022: parcels_deletions.csv has one row per deleted particle (ids unique): w10_10k 116, short 1, all
  type grid_search, StatusCode 52; 0 surface-hit/cross, 0 out-of-bounds. All 116 have last_lon exactly on a 1/12°
  face line (lon + 1/24 a multiple of 1/12), consistent with R-007. Deleted particles never reappear after their
  deletion time; every particle absent from an output is in the log.
- Analytic: script sha256 35bc0caa… equals the committed oracle/analytic_cases.py; all six file hashes equal
  analytic/PROVENANCE.json `files_sha256`.

Release set (D-020/D-021), checked from the rules against the derived mesh, both runs:
- 10000 = 9000 main / 500 edge_surface / 500 edge_bottom (short: 900/50/50); ids 0..N-1; txt == csv.
- jc in 24..365, ic in 24..348 for (ny, nx) = (390, 373): exactly 24 <= jc <= ny-25, 24 <= ic <= nx-25.
- Surface T cell wet; my column depth sum(e3t_0·tmask) equals the csv column_depth_m (max diff 5e-5 m) and is > 350 m
  (min 363.5 m); lat -28.24..-0.96 <= 0, lon -99.12..-72.04 >= -100; no particle in the last column (R); each
  position lies inside its T cell (between the U faces in lon and the V faces in lat).
- Depths: main 300 m, edge_surface 10 m, edge_bottom = column depth - 10 m.

Output sanity:
- KELP: 60 records at 4, 8, …, 240 h (no t = 0 record; release_lon/lat/z hold t = 0 and equal the release set);
  status 1 (alive) for all 10000 x 60; no NaN in alive particles; z 2.93..5434 m (within the deepest column); median
  displacement after 10 d 55.8 km, max 314 km.
- Parcels: 61 records 0, 4, …, 240 h; no duplicate (t, id); t = 0 equals the release set; no NaN; z 2.93..5447 m;
  9884 present at 240 h + 116 deleted.
- compare/sanity_w10_10k.json "total": 10001 at 7 outputs is a display artefact: those particles are written at an
  output instant and logged as deleted at the same instant; golden_sanity.py:60-63 counts them once, as intended.

Findings (item 6):
- I2-6 (minor, from part 1) confirmed as a gap in the gate only: G0.2 does not check dt, the release set or output
  sanity, but my independent check shows the frozen golden has them right. Before G2.1 compares against this golden,
  add a gated golden-content test (dt, time axis, release rules, counts, NaN).
- I6-1 (minor) KELP's golden time axis starts at 4 h (60 records), not at 0 h as D-021 states ("the time axis of
  every golden output is 0, 4, ..., 240 h"); Parcels has 61 records from 0 h. The t = 0 state is in KELP's release_*
  variables. G2.1 comparison code must align the axes by time value, not by index.
- I6-2 (note) Stock Parcels produced 0 surface-hit/cross and 0 out-of-bounds deletions, although the D-019 addendum
  expected some with raw W; all 116 deletions are grid-search errors on face lines (R-007). Not a defect of the golden.

Item 6 result: provenance complete and consistent with D-018..D-022; no superseded file can survive unnoticed (the
manifest scope is `**/*` and there is none now); sanity confirmed independently. No blocker or major issue.

### Item 7 — behaviour that only real data, the GPU or long horizons would expose (notes for later phases)

Phase 0 contains no fork code (`git diff --stat 4aa36e2e..HEAD -- src/` empty) and no GPU numerics: no P0 gate has
`gpu: true` (gates.yaml:43-111), and the GPU math mode is explicitly deferred to contract v1 "before Phase 4 tests are
frozen" (MERGE_SPEC.md:30). There is therefore no GPU math-mode mismatch, float64 leak or wrong-checkout import to
find in P0 code; G0.7 tests the import location (orchestra/bin/pytest_results.py:20-32). The items below are risks
the P0 evidence cannot see:

- L-1 Land encoding (I1-1): T/S/W land is the fill bit pattern 9.97e36, U/V land is NaN. Any GPU or zarr loader that
  bypasses mask-and-scale reads 1e37 m/s in W on land. Real forcing may use yet another encoding. Contract v1 should
  fix the encoding and a G1.x test should feed both. Severity for later: high if the fork reads W from file.
- L-2 Grid-edge search (R-007): all 116 stock Parcels deletions (1.16 % in 10 d, 11 by day 1) are grid-search errors
  with last_lon exactly on a 1/12° face line. The rate grows with the horizon: the full month (case 2, Phase 5) and
  the 2M-particle benchmark will hit it far more often. On the GPU, float32 positions change how often a particle
  lands on a representable face coordinate, so CPU-vs-GPU counts can differ. G2.2 needs an exact-face case in float32
  and float64.
- L-3 Deepest level (D-016): cells at mbathy = 49 are up to 2.02 x e3t_1d[48]. Any fork vertical search that assumes
  e3t_ps <= e3t_1d[k], or that builds depth from e3t_1d, misplaces particles near the deepest bottoms. The golden's
  particles only reach 5434-5447 m (z max), and only 500 edge_bottom particles start near the bottom, so the golden
  exercises this weakly. The same mesh is used for the real forcing.
- L-4 Time-axis alignment (I6-1): KELP golden records 4..240 h (60), Parcels 0..240 h (61). Index-based comparison in
  G2.1 would be off by one record (4 h). This only shows up when a long-horizon separation looks wrong.
- L-5 Output precision: the stock Parcels golden stores x/y/z as float32 (parquet dtypes), about 7.6e-6° in lon at
  -96°. KELP stores float64. The comparison floor for G2.1 is therefore float32 rounding, not 0. Contract v1
  tolerances should state this.
- L-6 Crop thresholds on exact values (part 1, item 1): the crop rule boundaries (-100.0°, 0.0°) sit exactly on grid
  values. A real-forcing crop with float32 coordinates that are not exactly representable could move a boundary by
  one row or column. The rule should be re-run, not reused, for the real data.
- L-7 Evidence keyed to the commit, not the data (I4-2, I4-3): switching to the real forcing (new ORCHESTRA_DERIVED
  root) at an unchanged commit leaves old results valid as gate evidence. This must be fixed before any data swap.
- L-8 tests/conftest.py imports `parcels` (the fork) in every contract session, including harness. Once the fork
  initialises numba.cuda at import, every suite opens a CUDA context outside the GPU lock (D-009 keeps the harness off
  the lock). Then the G0.6 serialisation guarantee holds only for suites marked `gpu: true`. The G0.1 timing margin
  (I2-5, 49 s of 60 s) will also shrink by the import cost.
- L-9 Horizon: the golden covers 10 days (W10). KELP kept 10000/10000 alive with 0 surface or bottom hits, and stock
  Parcels reported 0 surface crossings despite raw W (D-019 addendum). Behaviour over 31 days (M31) and with the real
  forcing has no reference yet. The golden says nothing about surface or bottom handling under strong W.
- L-10 D-019: the stock golden's W sign was verified by a uniform-W one-particle check
  (parcels/w_sign_check.json). The fork's w_source and sign convention are still open for v1 (G1.3).

### Item 8 — process deviations (judged, not fixed)

| Deviation | Evidence | Judgement |
|---|---|---|
| D-001 contract step in Phase 0 | DECISIONS D-001 (human); STATUS v0.4 item 3 | Justified: `gates P0` and G0.5/G0.5b need a contract. The architect wrote it and the human approved it before step 3 (tests frozen at 27243989, after 95a86d0b). No effect on evidence. |
| D-012 deferrals (G0.3, G0.4p -> P2b) | gates.yaml change log :23-28; D-012 (human); R-004 | Acceptable for the priority, but per-agent live enforcement stays unprobed through Phases 1-2, right after a real guard identity bug (8b6f3998). Layer 3 (manifests, `branch`) is the only probed protection. `check.py gates P2b` passes with zero P gates (STATUS architect r3 note), so P2b must be judged by hand. minor |
| D-014 no chattr, delegated golden approval | D-014 (human); ~/data/golden/p0 is drwxr-xr-x, user-writable; R-005 | Acceptable for test data. The golden is protected only by the manifest, and the manifest passes now. My independent sanity check (item 6) supports the delegated approval. The STATUS "Open tasks" line still says "human approves golden", so the text is inconsistent with D-014. minor |
| D-015 / D-024 | D-015, D-024 (human); 34d68a06 | D-015 was a workaround for maxTurns 60, applied to T1b/T1c and VERIFY. It is lifted now that maxTurns is 120. No effect on the frozen tests. none |
| D-023 audit split | D-023 + addendum; P0-A2 brief | Each brief lists files and items only, no conclusions. Part 1 kept its 40-turn limit and finished. Part 1's summary says "12 minor issues" while its own list has 11 minor issues + note M-1; STATUS also says 11. Cosmetic. none |
| test-engineer maxTurns hit (P0-T1 session 1) | STATUS "T1 log"; harness/…201703547663Z… has 1 failure | No report and nothing frozen in session 1. Session 2 froze 26 files in one commit (27243989). No partial freeze reached git. The limit is now 120 (34d68a06). none for evidence; process minor |
| Worktree base 6befcc70 instead of main (P0-T3) | P0-T3 report :42; 1bee2761 parent c187fa5b; merge 9be2dd8b diff = tools/ only | Harmless here, because the engineer fast-forwarded. In Phase 1 (worktree-heavy), a worktree at upstream 6befcc70 has no tests/contract, orchestra/bin or contract. It must be fixed before Phase 1 (v0.4 item 10). No report or STATUS records that `verify_manifests.py branch` was run before the merge; the merge diff shows it would have passed. The worktree branch worktree-agent-a249d608b22f8da81 is still checked out. minor |
| Guard heuristic findings | STATUS v0.4 items 5-8 | Over-blocking (relative paths after `cd`, shell variables, heredoc prose) is fail-safe. The missing selftest case for the 8b6f3998 fix (selftest still 48) is a regression-test gap. minor |
| P0-V spawned before its brief was committed | P0-V report :26-28; brief commit 7699c04c 23:07:39, first VERIFY run stamp 22:07:43Z | The agent saw the untracked brief and continued instead of stopping as its brief said. Evidence is unaffected: all three VERIFY runs are at 7699c04c with dirty false, and check.py ignores untracked files (--untracked-files=no). This is a stop-rule breach by the agent, accepted by the conductor. minor |
| (found) Scratch-data runs recorded as dataset "peru" | item 4, I4-2 | Process side of I4-2: the P0-T3 and conductor merge runs on a scratch copy sit in ~/.orchestra-results looking like gate evidence. major (counted once, as I4-2) |
| (found) Stale STATUS text | STATUS "Data": "~/data/derived, ~/data/golden: empty" | Outdated after T5/T6. minor |

Item 8 result: every listed deviation is documented in DECISIONS/STATUS. None invalidates the Phase 0 evidence. The
worktree-base and guard-probe items carry risk into Phase 1.

## Overall verdict (parts 1 and 2): PASS-WITH-ISSUES

- All seven P0 pass/fail gates pass: in VERIFY at 7699c04c (clean tree) and again at 3b3d1eec in this audit. G0.3 and
  G0.4p are deferred to P2b (D-012) and are not judged here.
- Manifests are OK. Every contract edit and re-freeze traces to a human-approved decision. No tolerance was loosened
  outside D-016, and D-016 replaced the bound with a stricter exact identity.
- The derived data comply with MERGE_SPEC (part 1). The golden is complete and sane by my own checks. R-001 is
  mitigated as designed.
- No blocker. Two major issues are in check.py's evidence selection (I4-1, I4-2). Neither affected the Phase 0
  evidence, but both must be fixed (test-engineer, re-freeze under a decision) before any Phase 1 gate relies on
  `check.py gates`. Until then the conductor should run `gates` with a clean environment (no PYTEST_ADDOPTS, no
  ORCHESTRA_DERIVED/RAW/GOLDEN) and check the test counts by hand (harness 45, data 35, mesh 13 at P0).

### Combined issue list

| Id | Severity | Item | Summary |
|---|---|---|---|
| I4-1 | major | 4 | check.py accepts partial evidence: PYTEST_ADDOPTS (-k/--deselect) is not recorded or dropped, and gates check only that each file prefix is present, not the expected node ids or count. Demonstrated: G0.7 PASS with 2 of 3 tests (scratch run). |
| I4-2 | major | 4, 8 | check.py accepts evidence made on other data: ORCHESTRA_DERIVED/RAW/GOLDEN are not recorded or dropped. Four existing results files (P0-T3 worktree, 9be2dd8b merge) were made on a scratch copy and are labelled dataset "peru". |
| I4-3 | minor | 4 | Derived data are under no verify_manifests scope and the results record no data hash, so a data change does not invalidate evidence at the same commit |
| I4-4 | minor | 4 | Dirty-tree evidence is matched by a boolean, not by the diff; untracked files are ignored |
| I3-1 | minor | 3 | tests/conftest.py and the pyproject.toml pytest options steer the frozen suites but are outside the tests manifest |
| I6-1 | minor | 6 | The KELP golden time axis is 4..240 h (60 records), not 0..240 h as D-021 states; Parcels has 61. G2.1 must align by time value |
| I2-6 | minor | 2, 6 | G0.2 checks golden presence and metadata only. Golden content is confirmed independently (item 6); add a gated content test before G2.1 |
| I1-1 | minor | 1, 7 | Forcing land is fill 9.97e36 in T/S/W and NaN in U/V; C7/C8 "land = NaN" holds only after decoding (L-1) |
| I1-2 | minor | 1 | Crops drop the raw `_ChunkSizes` attribute |
| I1-3 | minor | 1 | MERGE_SPEC section 4 and tolerances.yaml say 1897 mbathy = 49 crop columns; the crop has 1882 |
| I2-1 | minor | 2 | E-set "exact mismatch" assertions use the derived mbathy (tautological for rule 4); sibling tests catch the defects |
| I2-2 | minor | 2 | forcing_raw decodes fill->NaN on both sides and samples records only |
| I2-3 | minor | 2 | Only the raw zgr is re-hashed; hgr and forcing hashes are only string-checked |
| I2-4 | minor | 2, 3 | Tolerances are hard-coded in the tests. The re-freezes kept them aligned with tolerances.yaml (item 3); maintainability only |
| I2-5 | minor | 2 | G0.1 harness warm run takes 49.1 s of the 60 s limit |
| I5-1 | minor | 5 | tools/p0_common.py copies p0lib helpers (README regex, sha256, raw-window idiom) |
| I5-2 | minor | 5 | Same model family and git identity for all roles; independence is at the code level only |
| P-1 | minor | 8 | D-012: per-agent guard probes deferred (R-004); `gates P2b` passes vacuously with zero P gates |
| P-2 | minor | 8 | Worktrees start from upstream 6befcc70, not main; fix before Phase 1. No record of `verify_manifests branch` before the P0-T3 merge; its worktree is still present |
| P-3 | minor | 8 | P0-V continued despite an untracked brief (stop rule breached); evidence unaffected |
| P-4 | minor | 8 | Guard: no selftest case for the 8b6f3998 fix; heuristics over-block (fail-safe) |
| P-5 | minor | 8 | STATUS text is stale ("~/data/derived, ~/data/golden: empty"; "human approves golden" vs D-014) |
| I3-2 | note | 3 | D-016 leaves e3t_ps at mbathy = 49 with no upper bound (only > 0 and the identity with the raw hdepw) |
| I6-2 | note | 6 | Stock Parcels: 0 surface/out-of-bounds deletions; all 116 are grid-search errors on face lines (R-007) |
| M-1 | note | 2 | Part 1: scratch-copy mutation denied by the permission system; in-memory mutation used; forcing paths not mutation-tested |
| L-1..L-10 | note | 7 | Later-phase risks: land encoding, grid-edge search over long horizons and in float32, mbathy = 49 stretched cells, time-axis alignment, float32 golden output, crop thresholds on exact values, evidence vs data swap, fork import in every suite (CUDA outside the lock), 10-day horizon only, fork W convention |

Counts: 0 blocker, 2 major, 20 minor, 4 notes + L-1..L-10.
