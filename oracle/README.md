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
