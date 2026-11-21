# P1-T1a Contract v1 part A (Phase 1) — architect (opus, high)
Brief: briefs/P1-T1a-architect-contract-v1-phase1.md · Main checkout · Commits: none (draft uncommitted until step 3, ORCHESTRA.md section 5)
Cost: 151,279 tokens, 66 tool uses, 769 s (conductor, from agent usage)
## Result
PASS (draft) — all of part A written, marked "draft, pending human (checkpoint 1)"; D-027..D-032 pending.
Conductor checks: both YAML files parse; P0 and P2b gates unchanged; P1 = G1.1 P conversion, G1.2 P data, G1.3 R, G1.4 P
wfield, G1.5 R; P4b = G1.4b P wfield; stubs import (parcels.kelp.interfaces, parcels.gpu.interfaces); verify_manifests:
3 expected mismatches (MERGE_SPEC.md, gates.yaml, tolerances.yaml; re-freeze in step 3).
## OPEN items (architect's recommendation)
- OPEN-1 halo scope of G1.1: (a) regional layout only (pad_cols = pad_row = False, c0 = 0, ni = 0), refuse periodic/folded
  meshes and test the refusal; (b) KELP halo/fold copies (no Phase 1 data to test).
- OPEN-2 continuity W gated: (a) bit-exact P entry in G1.4 (test_g14_continuity_w.py) vs fixture w_cont; (b) G1.3 report only.
- OPEN-3 w_source/w_surface: keep all four (continuity+residual = KELP, file+fixw = human's W_YYYY-MMfc practice,
  continuity+fixw, file+residual = stock Parcels); tests and oracle parity use continuity+residual; production default
  chosen by the human after G1.3.
- OPEN-4 Fix_W depth coordinate and floor: reproduce with the W file's depthw (oracle-keeper confirms cell 13's z);
  compare only at wet W points k < mbathy_raw incl. R; floor values reported, not compared. Finding: with depthw and
  partial cells Fix_W's floor value is -((H - depthw[m])/H)·deta_dt, not 0, unless the notebook masks it.
- OPEN-5 decode fill 9.96921e36 -> NaN before Fix_W cell 12 (fillna(0) assumes NaN land): (a) yes.
- OPEN-6 G1.2: (a) re-run tests/contract/data/test_g05_mesh_kelp.py at the P1 commit; (b) n/a, gated in G0.
- OPEN-7 units in user kernels: (a) user kernels keep Parcels' degrees/s; KELP path SI inside.
- OPEN-8 owner of s: (a) s lives inside the kernel for one step (as KELP); state carries z in m, positive down; (b) s in state.
- OPEN-9 G1.5 "yes" thresholds: 1e-6 deg separability, 1e-4 relative spacing and scale factors.
- OPEN-10 river mouths in G1.3: (a) human's list if given before the G1.3 run; else (b) labelled proxy: coastal surface
  cells with vosaline < 34.0 PSU at record 0.
- OPEN-11 plan item 5 (D-027): one day now (G1.4), the month as G1.4b in new group P4b (after the Phase 4 gate, before
  Phase 5 tests are frozen).
## What changed
- MERGE_SPEC.md: change log; I1-3 text fix (1897 -> 1882, section 4); new part "Contract v1 (Phase 1 rows) -- DRAFT"
  v1.0 OPEN table, v1.1 horizontal grid H1-H7 (layout, nodes, element j = yi+1, i = xi+1, SGRID LOW padding = frame,
  dry ring, open edges, dtypes), v1.2 velocity location (mapping table, coded-field test), v1.3 vertical V1-V5, v1.4
  units K1-K4, v1.5 W W1-W8, v1.6 partial cells P1-P5 (no fork-side adapter; fork reads the derived mesh, D-003; R-001),
  v1.7 land decoding L1-L4 (I1-1), v1.8 interfaces, v1.9 fixtures, v1.10 left to part B.
- tolerances.yaml: change log; I1-3 text at the two G0.5b reasons; P1: G1.1 index_mapping, face_fluxes, cell_volumes,
  land_decoding, layout_refusal (all exact, full raster, subsets edges/coast/partial_bottom/interior/rule4 reported);
  G1.2 zps_checks -> G0.5; G1.3 report_contents; G1.4 continuity_w (abs 0), surface_and_floor_zero (abs 0),
  correction_linear (rel 8.9e-16 x |c[0]|), fixw_reproduction_day (abs 0, rel 2^-23 x max(|b|, |W_merc|), metric max, 0
  differing points expected); G1.5 report_contents (m1-m4, verdict rule); P4b G1.4b fixw_reproduction_month.
- gates.yaml: change log; suites conversion, wfield; P1 G1.1 (test_g11_{index_mapping,face_fluxes,cell_volumes,
  land_decoding,layout}.py), G1.2 (data test_g05_mesh_kelp.py), G1.3 R (orchestra/reports/P1-G1.3-w-comparison.md),
  G1.4 (test_g14_{continuity_w,surface_floor,linear,fixw_day}.py), G1.5 R (orchestra/reports/P1-G1.5-mercator.md);
  P4b G1.4b (test_g14b_fixw_month.py); all gpu false.
- src/parcels/kelp/interfaces.py (new, integration-engineer): KelpLayout, ConvertedMesh, detect_layout, convert_mesh,
  kelp_elem_to_sgrid_cell, sgrid_cell_to_kelp_elem, decode_land, face_velocities, face_velocities_from_sgrid,
  face_fluxes, cell_volumes, NC_FILL_FLOAT32 (stubs).
- src/parcels/gpu/interfaces.py (new, numerics-engineer): WSource, WSurface, KelpReaderFixture (fixture format),
  load_kelp_reader_fixture, w_from_continuity, column_depth, interface_depth, surface_fix, fixw_h_bottom,
  fixw_reproduce, w_at_seam (stubs).
- DECISIONS.md: D-027 plan item 5; D-028 W at the seam; D-029 index mapping + velocity location, regional only; D-030
  G1.2 already gated by G0.5/G0.5b; D-031 partial cells, land decoding, I1-3; D-032 s owned by the kernel, z in metres, SI
  at the kernel boundary. All "Approved by: pending (human)".
## Fixture list (~/data/golden/p1/, MERGE_SPEC v1.9; ~1 GB)
- kelp_reader/static.npz (e2u, e1v, area, nlev, face_levels_U/V, zw, e3b, kbu/kbv/e3u_c/e3v_c, e3u, e3v, e3t, volume,
  elem_ji, n_wet, F0..F3 lon/lat, shape, info JSON with layout, KELP version, METERS_PER_DEG_LAT, DEG2RAD);
  kelp_reader/rec000.npz, rec010.npz (u, v f8, flux_u, flux_v, w_cont f8 K+1, w_vd f4); np.savez uncompressed;
  PROVENANCE.json; built by repeating _read_nemo_cgrid_3d with KELP's own functions, asserting bit-equality with
  read_velocities after the dtype cast.
- fixw/fixw_20131001_peru.nc (raw W record 0 decoded, cells 10-14 and 18-19, Peru slice: W_fixed f4, W_merc, W_eta,
  deta_dt, H_bottom, depthw, mbathy_raw; PROVENANCE: z used, notebook output name).
- fixw/W_2013-10fc_peru.nc (31 records) after the Phase 4 gate (D-027).
## Inputs for the test-engineer brief
- suites conversion, wfield; expected ids tests/contract/expected_ids/{conversion,wfield}.json; G1.4b file must not
  exist before the Phase 4 gate; G1.1 samples via p0lib.sample_points on records {0, 10} but compares the full raster;
  pin which U indices stock CGrid_Velocity reads for node-cell (yi, xi) (expected U[yi+1, xi], U[yi+1, xi+1]; a
  different result is a finding); test_g11_cell_volumes proves the raw zgr file is never opened; test_g14_surface_floor
  first checks depthw[0] == 0; check that check.py treats top-level P4b like P2b.
## Inputs for the oracle-keeper brief
- Confirm Fix_W cell 13's z and whether the notebook masks the floor interface; record xarray's summation order for
  H_bottom; decode fill before cell 12; record KELP geometry constants in the fixture.
## Left for part B
Status codes (incl. dry ring H5, open edges H6); storage (holds z not s, OPEN-8); identity; RNG; time (I6-1); package
identity; memory budget; GPU math mode (CPU-vs-GPU bit-identity of w_from_continuity and surface_fix depends on it);
plan items 3, 4, 6 and G2.1 metrics; tracer placement for Phase 2 (nemo_to_sgrid leaves T, S, W on node dims).
## Out of scope, noticed
none reported.
