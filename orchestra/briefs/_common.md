# Phase 0 — shared facts for every brief (conductor, 2026-11-20)

E = /mnt/t/Parcels-kelp/parcels-gpu/.pixi/envs/oracle/lib/python3.13/site-packages  (stock Parcels, KELP; OceanTracker installed but unused, D-004)
Run fork-side Python only via `orchestra/bin/run`; reference codes only via `orchestra/bin/run-oracle`.

Raw data (read-only, ~/data/raw/, placed by the human 2026-11-20; sha256 in ~/data/raw/README.md):
- PSY4V3R1_mesh_hgr.nc  (= Hgr_mesh.nc; global 3059x4322; glam*/gphi*, e1*/e2* float64; no masks)
- PSY4V3R1_mesh_zgr.nc  (= Zgr_mesh.nc; mbathy int16, e3t_ps/e3w_ps/hdept/hdepw 2-D; gdept_0/gdepw_0/e3t_0/e3w_0 1-D; no tmask, no 3-D e3*)
- {U,V,W,T,S}_2013-10.nc  (31 daily means stamped 12:00, 2013-10-01..10-31; 437x480 box, y=1118..1554, x=2126..2605 are 1-BASED global ORCA indices,
  i.e. 0-based y0=1117, x0=2125; lat -29.95..4.91, lon -110..-70; vozocrtx / vomecrty / vovecrtz / votemper;
  land already NaN; CF attributes stripped in place by the human's fix_fill_attrs.py)
- Fix_W.ipynb (human's notebook, frozen copy in ~/data/raw; paths point to Levante, uses x/y reset to 0-based aranges)
Time windows (D-002): golden runs, tests and benchmark case 1 use 10 REAL consecutive days, 2013-10-01..2013-10-11
(records 0-10, 2013-10-01..10-11 12:00 = a full 10-day run; D-002 amended). Benchmark case 2 and Phase 5 use the full month.
A looped single day is used only where a test needs a frozen field on purpose. Target box: Peru, 0–30°S, 100°W to coast.

Known KELP reader facts (E/kelp/readers/nemo/reader.py, _mesh.py, _vertical.py, _layout.py):
one mesh file (`mesh.meshpath`, mesh_mask.nc / domain_cfg.nc style); cgrid path needs glamf, gphif, glamt/gphit,
e1t, e2t, e2u, e1v, e3t_1d, tmask or (bottom_level, top_level), and for zps 3-D e3t_0, e3u_0, e3v_0 with
e3u_0/e3v_0 = min of neighbouring e3t_0 (`_check_zps_rule`, _vertical.py:44). Mesh and forcing must have the same
(ny, nx), positional (no use of x/y coordinate values). Forcing found via `*_grid_T.nc` and token swap to grid_U/grid_V
(reader.py:244). grid_W is never read (W from continuity). NaN -> 0 in `nemo_cgrid_to_canonical` (_layout.py:211).
Benchmark contenders (D-004): stock Parcels (1 core), KELP (all cores), fork CPU build, fork GPU build. No OceanTracker.

Retry budget: default 5 failing runs per failure signature (check.py --task <id> --budget <n>).
Engineers return their task report (ORCHESTRA.md section 8) as their final message; they do not write it to disk.
