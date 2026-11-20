# P0-T2 Fix_W reference script and analytic golden — oracle-keeper (sonnet, medium)
Goal:
(1) oracle/fixw_mesh.py: Fix_W.ipynb cells 4-6 re-implemented verbatim with xarray (same formulas and operation order,
    chunks as the notebook opens them): e3t_full = where(z+1 <= mbathy-1, e3t_0, e3t_ps).where(z+1 <= mbathy);
    depthw_ps; H_bottom = e3t_full.sum("z"). Input: ~/data/raw/PSY4V3R1_mesh_zgr.nc (raw mbathy, NOT the rule-4
    modified one) and a global 0-based slice (ys, ye, xs, xe) given on the command line, extended by one row north and one
    column east as tolerances.yaml P0.G0.5b says; output: a NetCDF at a path given on the command line (e3t_full,
    depthw_ps, H_bottom, the slice as attributes, input sha256). It runs under orchestra/bin/run-oracle, imports neither
    the fork, nor kelp, nor tools/. The G0.5b tests call it; it writes no golden file (layout D-009 has no fixw/).
    Do not edit the notebook. Add oracle/README.md stating the provenance (notebook sha256 c5e58acd...).
(2) Analytic golden cases (G0.2): propose <= 3 C-grid cases with closed-form trajectories (e.g. uniform zonal flow,
    solid-body rotation, a vertical-shear column with a partial bottom cell); write fields and exact trajectories to
    ~/data/golden/p0/analytic/ with PROVENANCE.json (script, inputs sha256, env, commit); script in oracle/.
Then `python3 -I orchestra/bin/verify_manifests.py freeze golden` (updates tests/golden/MANIFEST.sha256).
Guard note: the guard resolves relative paths against the session's start directory and does not expand shell
variables; use literal absolute paths in Bash commands that write files.
Files to read: _common.md; ~/data/raw/Fix_W.ipynb (frozen copy); orchestra/contracts/{tolerances.yaml (P0.G0.5b),
MERGE_SPEC.md (sections 1-4, 6)}; DECISIONS.md D-005, D-009, D-013; header of ~/data/raw/PSY4V3R1_mesh_zgr.nc.
Files you may write: oracle/**, ~/data/golden/p0/analytic/**, tests/golden/MANIFEST.sha256. Do not commit.
Tests that must pass: `orchestra/bin/run-oracle python oracle/fixw_mesh.py --slice 1117 1553 2125 2604 --out <tmp>`
runs and H_bottom is float64; `orchestra/bin/run python tests/check.py suite data` shows the G0.2 analytic part present.
Attempt budget: 5.  Dependencies: contract v0 committed. Parallel with P0-T1 (disjoint files).
Out of scope: stock Parcels / KELP golden runs (P0-T6); W surface fix (Phase 1).
Report path: final message -> orchestra/reports/P0-T2-oracle-keeper.md. Human golden-approval checkpoint follows.
