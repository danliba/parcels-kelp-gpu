# P0-T3 Crop scripts and mesh adapter — integration-engineer (sonnet, medium), worktree
Goal: scripts in tools/ that produce exactly the derived layout of MERGE_SPEC "Derived mesh for KELP (Phase 0)" section 6
(you write no data under ~/data/derived/; the data-clerk runs your scripts in P0-T5):
- tools/make_kelp_mesh.py (mesh adapter, D-003/D-006): from ~/data/raw/PSY4V3R1_mesh_hgr.nc + _zgr.nc build
  mesh/PSY4V3R1_peru_mesh_mask.nc with the schema of MERGE_SPEC section 4: crop slice by section 3 rules 1-4 (computed
  from the raw hgr, never hard-coded), rule 4 (wet T cells of the last column made land = set R; mbathy_raw kept;
  crop_rule4_* attributes), derivation on the slice extended by one row north and one column east, global attributes
  (VertCoord="zps", ln_zps, IsfCav, Iperio, Jperio, NFold; provenance attributes). KELP's reader and _check_zps_rule must
  accept it unmodified.
- tools/crop_glorys.py: forcing crops for windows M31 (records 0-30) and W10 (records 0-10, bit-equal subset of M31) from
  ~/data/raw/{U,V,W,T,S}_2013-10.nc, names and contents per section 6 (grid_T holds votemper + vosaline; keep raw
  variable names, dtypes, attributes, time_counter, depth coords, nav_lon/nav_lat, 1-based x/y; not modified by rule 4).
- tools/make_piece.py: the G0.1 test piece (section 7): sub-slice of the Peru mesh (adapter not re-run) and of W10
  records 0-2, chosen from the derived (rule-4) tmask; the piece contains no R cell.
- tools/p0_provenance.py (or inside the scripts): PROVENANCE.json and MANIFEST.sha256 per section 6, incl.
  "crop_rule4_landed" and the raw zgr dtypes.
- tools/loop_day.py only if a frozen-field test needs it (window F1 = W10 record 0); not needed for Phase 0 gates.
Every script takes --out <dir> and refuses to overwrite an existing file. Iterate by writing into a scratch dir and running
the suites against it: `ORCHESTRA_DERIVED=<abs scratch dir>/p0 orchestra/bin/run python tests/check.py suite data
--task P0-T3 --budget 5` (and `suite mesh`). The final gate run is on ~/data/derived/p0/ after P0-T5.
Guard note: literal absolute paths in Bash commands that write files; the guard does not expand shell variables.
Files to read: orchestra/briefs/_common.md; orchestra/contracts/MERGE_SPEC.md (sections 1-8), tolerances.yaml P0.G0.5 and
P0.G0.5b (what the tests check); DECISIONS.md D-002, D-003, D-005, D-006, D-008, D-011; E/kelp/readers/nemo/{reader.py,
_mesh.py,_vertical.py,_layout.py}; tests/contract/p0lib.py (read only: paths and helpers the tests use).
Files you may write: tools/**. Not src/, not tests/, not interfaces.py.
Tests that must pass: suites data and mesh against your scratch output: every G0.5 and G0.5b test except those that need
golden (G0.2) passes; harness unaffected.
Attempt budget: 5 per failure signature.  Dependencies: T1 tests frozen and committed; T2 (oracle/fixw_mesh.py) committed.
Out of scope: fork-side adapter in src/ (Phase 1); W from continuity; bench/ (deferred, D-012); golden runs (T6).
Risk: oracle and fork share this adapter (R-001); G0.5b checks it against oracle/fixw_mesh.py.
Report path: final message -> orchestra/reports/P0-T3-integration-engineer.md (conductor saves). Include the exact
commands the data-clerk must run (in order, with --out ~/data/derived/p0) for P0-T5.
