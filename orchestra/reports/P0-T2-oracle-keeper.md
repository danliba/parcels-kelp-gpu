# P0-T2 Fix_W reference script and analytic golden — oracle-keeper (sonnet, medium)
Brief: briefs/P0-T2-oracle-keeper-fixw-analytic.md · Worktree branch: none (main checkout) · Commits: none (conductor commits)
Cost (conductor, from agent usage): 32,340 tokens · 9 tool uses · 209 s · model sonnet (oracle-keeper definition), effort medium

## Result
PASS — oracle/fixw_mesh.py and three analytic golden cases written; golden manifest frozen (7 files); verify_manifests check OK.
Golden approved under D-014 after the conductor's independent sanity check (below), no human stop.

## What changed
- oracle/fixw_mesh.py: Fix_W.ipynb cells 3-6 (cell 3 = mesh load) re-implemented with xarray on the RAW zgr mbathy; global
  0-based inclusive slice + one row north and one column east; outputs e3t_full(z,y,x), depthw_ps(depthw,y,x), H_bottom(y,x),
  attributes slice_*, slice_convention, input_zgr, input_zgr_sha256 (a4a08ad7...991dc7), notebook_sha256. Coordinates x/y are
  global 0-based. Opens with chunks={} as the notebook; slices after the coordinate set-up (all later ops are cell-local or
  along z, so the values equal slicing last). Only deviation: `.drop("depthw")` written `.drop_vars("depthw")` (same effect).
  run-oracle changes to $HOME, so --out/--zgr must be absolute; --zgr defaults to ~/data/raw/PSY4V3R1_mesh_zgr.nc.
- oracle/README.md: provenance (notebook sha256 c5e58acd39e73986f9494414a56dde71c538b0dfebcad5d6a45318587a537c4a).
- oracle/analytic_cases.py; ~/data/golden/p0/analytic/: uniform_fields.nc 24485 B, uniform_exact.nc 9592, rotation_fields.nc
  38723, rotation_exact.nc 9592, shear_partial_fields.nc 12420, shear_partial_exact.nc 9032, PROVENANCE.json 1125
  (script + sha256, repo commit, env, command, sha256 per file).
- tests/golden/MANIFEST.sha256 (7 files).

## Tests
1. `orchestra/bin/run-oracle python /mnt/t/Parcels-kelp/parcels-gpu/oracle/fixw_mesh.py --slice 1117 1553 2125 2604 --out <scratch>/fw.nc`:
   ~22 s, 170,246,736 B scratch output (not golden, D-013); 438 x 481 x 50; H_bottom float64, 0.0 .. 5957.885788535911 m,
   min non-zero 7.0077 m (zeros = land).
2. `orchestra/bin/run python oracle/analytic_cases.py --out /home/danliba/data/golden/p0/analytic`.
3. `verify_manifests.py freeze golden` -> froze 7 files; `verify_manifests.py check` -> manifests OK.
Did not run `check.py suite data` (tests/ owned by the test-engineer, still in progress).

### Analytic cases (planar, metres/seconds, z up, steady)
1. Uniform zonal: 40x20, 1 km; U=0.3 m/s, V=0; x=x0+0.3t; 3 particles; 86400 s, 3600 s output.
2. Solid-body rotation: 41x41, 1 km, centre (21 km, 21 km), Ω=2e-5 s^-1; U=-Ω(y-yc), V=Ω(x-xc); radii 5/8/10 km at 0/90/180°.
3. Shear column with partial bottom cell: 3x3, e3t=[10,10,10,10,6] m (H=46 m); U=a+bz (a=0.1, b=0.002), V=0, W=1e-3 m/s up;
   z=z0+w0 t, x=x0+(a+b z0)t+½ b w0 t²; z0=-40/-30 m; 0..20000 s, 1000 s output.

### Conductor's independent sanity check (D-014)
Script: scratchpad sanity2.py (reads golden only). 18/18 PASS: fields equal their formulas; rotation C-grid divergence 0.0;
uniform displacement error 0; rotation radius conserved and angle = Ωt (1e-12); shear z and x equal the closed forms;
all particles inside their domains (rotation max reach 31 km < 41 km; shear z in -40..-10 m within T centres -43..-5 m).

## Attempts
No check.py runs (none required for this task).

## Contract issues
none

## Out of scope, noticed
- (agent) Cases are planar Cartesian, not spherical NEMO geometry; offers one spherical case within the 3-case limit.
- (conductor) The agent's claim "bilinear C-grid interpolation reproduces the rotation field exactly" is doubtful: the
  C-grid flux scheme is piecewise constant across a face, so interpolation error is not zero. RISKS.md R-006.
- (conductor) Shear particles start at z0=-40 m (top face of the partial cell) and rise, so the partial bottom cell is only
  touched at its top face. R-006, for contract v1 / Phase 3.
