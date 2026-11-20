# P0-T3 Crop scripts, renames, mesh adapter, looped day — integration-engineer (sonnet, medium), worktree
Goal: scripts in tools/ (no data written by you; data-clerk runs them in P0-T5):
- tools/crop_glorys.py: cut the Peru box from ~/data/raw {U,V,W,T}_2013-10.nc for a date range (`--start/--end`;
  default 2013-10-01..2013-10-11, records 0-10 (D-002); must also handle the full month for Phase 5) per the crop rule in MERGE_SPEC; output names KELP accepts (`*_grid_T.nc`, `*_grid_U.nc`, `*_grid_V.nc`, `*_grid_W.nc`);
  keep global 1-based x/y as coordinates; write provenance (inputs sha256, bounds, script commit).
- tools/make_kelp_mesh.py (mesh adapter): from PSY4V3R1_mesh_hgr.nc + _zgr.nc build ONE mesh file on exactly the crop's
  (ny, nx) with the variables in MERGE_SPEC (glamf, gphif, glamt, gphit, e1t, e2t, e2u, e1v, e3t_1d, 3-D e3t_0/e3u_0/
  e3v_0, tmask, bottom_level, top_level, zps marker) so that KELP's reader and `_check_zps_rule` accept it unmodified.
- tools/loop_day.py: looped multi-day forcing from ONE day, only for tests that need a frozen field on purpose
  (D-002); virtual where the reader allows it. Not used for golden runs or benchmarks.
- a test piece small enough for G0.1 (< 1 min suites), as defined in MERGE_SPEC.
Files to read: _common.md; orchestra/contracts/MERGE_SPEC.md; E/kelp/readers/nemo/{reader.py,_mesh.py,_vertical.py,_layout.py};
E/parcels/convert.py:1-420 (nemo_to_sgrid, to stay compatible); headers of the raw files.
Files you may write: tools/**. (Not src/, not interfaces.py.)
Contract sections: MERGE_SPEC "Derived mesh for KELP (Phase 0)"; tolerances G0.5/G0.5b.
Tests that must pass: suites `data` and `mesh` once data-clerk output exists; iterate on a run into a scratch dir.
Command: `orchestra/bin/run python tests/check.py suite data --task P0-T3 --budget 5` (and `mesh`).
Attempt budget: 5.  Dependencies: P0-T0, P0-T1 frozen and committed.
Out of scope: fork-side adapter in src/ (Phase 1); W from continuity; bench/ (P0-T4).
Risk to record: oracle and fork will share this adapter (common-mode, RISKS.md R-001; checked by G0.5b against Fix_W).
Report path: final message → orchestra/reports/P0-T3-integration-engineer.md.
