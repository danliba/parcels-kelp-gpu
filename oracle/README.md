# oracle/

Independent reference code. Run only through `orchestra/bin/run-oracle` (stock packages, fork src/ not on path).
Nothing here imports the fork, kelp or tools/.

## fixw_mesh.py
Verbatim re-implementation of cells 3-6 of the human's `Fix_W.ipynb` (frozen copy `~/data/raw/Fix_W.ipynb`,
sha256 c5e58acd39e73986f9494414a56dde71c538b0dfebcad5d6a45318587a537c4a): same formulas and operation order, mesh
opened with `chunks={}`, on the RAW `PSY4V3R1_mesh_zgr.nc` mbathy (not the rule-4 modified one). Only deviations:
a global slice (inclusive 0-based ys ye xs xe, plus one row north and one column east) is taken after the
coordinate setup, and `.drop("depthw")` is written `.drop_vars("depthw")` (same effect, current xarray).
Writes no golden file (D-013); the G0.5b tests call it.

    orchestra/bin/run-oracle python /mnt/t/Parcels-kelp/parcels-gpu/oracle/fixw_mesh.py --slice 1117 1553 2125 2604 --out /abs/out.nc

## analytic_cases.py
Closed-form C-grid cases (G0.2 analytic golden), written to `~/data/golden/p0/analytic/` with PROVENANCE.json.

## fixture_kelp_reader.py
Phase 1 KELP fixtures (`~/data/golden/p1/kelp_reader/`, MERGE_SPEC v1.9): reproduces `_read_nemo_cgrid_3d` with KELP's own functions, asserts bit equality with `read_velocities` (records 0, 10). `orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/fixture_kelp_reader.py`

## fixture_fixw.py
Phase 1 Fix_W fixture (`~/data/golden/p1/fixw/fixw_20131001_peru.nc`): notebook cells 10-14, 18-19 on raw W record 0, decoded per v1.7 L2, H_bottom via fixw_mesh.py. `orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/fixture_fixw.py`

## p2_common.py
Shared helpers of the Phase 2 KELP fixtures (mesh/dataset setup as `run_tracking` for the p0 golden config, payload and step calls, R-007 edge-point rule v1.12, PROVENANCE writer); its sha256 is recorded next to each script's.

## fixture_kelp_step.py
Phase 2 step fixtures F-S, F-P (`~/data/golden/p2/kelp_step/`, MERGE_SPEC v1.28): static.npz + start_h000..h240.npz from unmodified KELP; self-check 12 steps == p0 golden at 14400 s bit for bit. `orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/fixture_kelp_step.py`

## fixture_kelp_bracket.py
Phase 2 time-bracket fixture F-B (`~/data/golden/p2/kelp_bracket/bracket.npz`): KELP `_resolve_time_bracket` + `_build_vel_payload` for 2168 queries. `orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/fixture_kelp_bracket.py`

## fixture_kelp_edge.py
Phase 2 edge-case fixture F-E (`~/data/golden/p2/kelp_edge/cases.npz`, MERGE_SPEC v1.28 as amended by P2-T1e, D-057 / D-058): S1-S10 cases, three steps each from unmodified KELP; S5 by the w[0] rule (rule-4 columns excluded), open-edge skip recorded in `info["skipped_edges"]`, S3 sweep re-run (not hard-coded) with a replica check against `rk4_step`, S4 twins of every S2/S3 case, S10 via `build_release_state` / `activate_released`. Deterministic (re-run gives a byte-identical cases.npz). `orchestra/bin/run-oracle python /home/danliba/parcels-gpu/oracle/fixture_kelp_edge.py`
