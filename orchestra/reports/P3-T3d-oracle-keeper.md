# P3-T3d F-A analytic_sphere under OPEN-47 option (2) — oracle-keeper (sonnet, medium)
Brief: briefs/P3-T3d-oracle-keeper-fa-option2.md · Worktree branch: none (main checkout) · Commits: conductor commit
Cost: 59,101 tokens, 20 tool uses, 242 s.
## Result
PASS. F-A rebuilt as D-078/D-079/D-081 specify. All six self-checks pass, and the golden manifest is frozen at 86 files (12 in F-A).
Attempt 2 of 2.
## What changed
- oracle/p3_analytic_sphere.py (b9788c54…):
  - K = 6 layout, with level 5 land and tmask[5] = 0;
  - e3t_0 = (10, 10, 10, 10, 6, 10);
  - level-5 vozocrtx NaN and vovecrtz 9.96921e36 (_FillValue);
  - vomecrty 0, T 15, S 35 (D-081);
  - closed_form lon (with fac), lon_m and fac;
  - self-check (6).
- oracle/p3_analytic_stock.py (e411a405…): pclass get_default_particle(np.float64) from parcels._core.particle.
- oracle/p3_common.py is unchanged (4274d19d…).
## Self-checks
(1) KELP vs SC5 (with fac): h max 5.36e-7 m, median 1.20e-7 m, v 0; every particle stays (1,0).
(2) Stock: 0 deletions, 61 writes × 60 rows.
(3) KELP loads the mesh; zps and the NEMO min rule pass; level 5 is land.
(4) Record 0: u == u0 at 9000 wet faces, and continuity W is bitwise 0.
(5) Minimum edge distance is 9 cells.
(6) Stock (float64) vs lon_m: h median 5.2e-8, p95 2.9e-7, max 3.3e-7 m; v 0.
Reported, not gated:
- stock vs lon (with fac): h max 61.37 m;
- KELP vs stock: h median 31.19, p95 58.35, max 61.37 m (= fac, R-010).
Runs: KELP 1.8 s, stock 14.9 s, both under the exclusive lock.
## Contract issues
None.
## Out of scope, noticed
The agent also wrote PROVENANCE.md (human-readable) next to PROVENANCE.json. It is harmless, is included in the golden manifest, and is kept.
The --finalize step first failed on a print key after writing PROVENANCE, and was re-run.
