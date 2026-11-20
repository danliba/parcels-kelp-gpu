# P0-T6 Stock Parcels and pure KELP golden runs (dt 20 min, D-018; release set D-020/D-021; output 4 h) — oracle-keeper (sonnet, medium)
Goal: golden trajectories on the derived Peru crop, window W10 (records 0-10 = 2013-10-01 12:00 .. 10-11 12:00, real days,
no looping; MERGE_SPEC section 2), for G0.2 and later G2.1:
(a) pure KELP (oracle env), cgrid zps path, derived mesh ~/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc and forcing
    ~/data/derived/p0/forcing/w10/; 10k particles, 10 days, RK4, dt 20 min (D-018; production step), fixed seed, output every 4 hours (D-021);
(b) stock Parcels v4 (6befcc70, oracle env) on the same release set and window: nemo_to_sgrid +
    FieldSet.from_sgrid_conventions with CGrid_Velocity, same dt and output interval;
(c) a short version of both (1k particles, 1 day) for fast tests.
Release set (golden input, recorded; D-020 supersedes the earlier 30-point set): 10k particles anywhere in the box's
open ocean where the seafloor is deeper than 350 m — eligible = wet T cells of the element region of the Peru crop inside
the target box (no frame row/column, no 12-cell west/north margins, no R cell; MERGE_SPEC section 3) with derived column
depth D = sum(e3t_0 * tmask) > 350 m, and at least 24 grid cells (~2°) from every edge of the Peru crop
(crop-local 24 <= jc <= ny-25 and 24 <= ic <= nx-25; D-021). Draw cells uniformly with replacement, uniform position within the cell, seed
20131001. Main set: 9000 particles at 300 m depth. Edge-case set (report-only, reported separately): 500 at 10 m depth
and 500 at D - 10 m (10 m above the seafloor). Short version: same rules, 900 / 50 / 50. Write the set (with a column
saying main / edge_surface / edge_bottom) into each output folder; same set for KELP and stock Parcels.
Outputs: ~/data/golden/p0/kelp/ and ~/data/golden/p0/parcels/, each with PROVENANCE.json (inputs with sha256 incl. the
derived MANIFEST, env versions, commits, exact config, seed, command). Scripts in oracle/. Then freeze golden
(`python3 -I orchestra/bin/verify_manifests.py freeze golden`) and `... check`.
Sanity checks to run and report (D-014; the conductor re-checks): no NaN positions for active particles; particle counts
conserved (active + each status = total) at every output; status counts per code at day 10; KELP and stock Parcels median
and p95 separation at day 1 and day 10 (reported only, no threshold); particles stay inside the crop or are flagged out.
Stock Parcels (D-019 addendum, human): report counts at day 1 and day 10 of particles that hit or cross the surface
and that go out of bounds; expected with raw GLORYS W (why Fix_W exists): report only, not a failure, do not correct W.
Guard note: literal absolute paths in Bash commands that write files.
Files to read: orchestra/briefs/_common.md; orchestra/contracts/MERGE_SPEC.md (sections 1-3, 6); DECISIONS.md D-002,
D-005, D-009, D-011, D-014; ~/data/derived/p0/PROVENANCE.json; E/kelp/tracking.py (run_single_realization :1665,
run_tracking :2980), E/kelp/core/config.py (MeshConfig :458, DataConfig :659, NumericsConfig :270); E/parcels/convert.py
:328-420, E/parcels/_core/fieldset.py:310, E/parcels/interpolators/_xinterpolators.py:194, E/parcels/_core/particlefile.py;
docs/user_guide/convert_nemo.ipynb (example).
Files you may write: oracle/**, ~/data/golden/p0/{kelp,parcels}/**, tests/golden/MANIFEST.sha256. Do not commit.
Tests that must pass: `orchestra/bin/run python tests/check.py suite data` G0.2 tests PASS.
Attempt budget: 5.  Dependencies: P0-T5 done (derived data and manifest).
Out of scope: Ichthyop (Phase 6); W from file; fork code. Report: final message -> orchestra/reports/P0-T6-oracle-keeper.md.
