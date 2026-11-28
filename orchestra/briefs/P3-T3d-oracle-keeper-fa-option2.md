# P3-T3d — oracle-keeper — F-A analytic_sphere under OPEN-47 option (2) (D-078), attempt 2 of 2

Goal: rebuild F-A into ~/data/golden/p3/analytic_sphere/ exactly as MERGE_SPEC v1.43 F-A and v1.40 SC5 now read
(amended by P3-T1f, D-078/D-079): K = 6 layout with level 5 land everywhere and fill values at level 5; closed form
with fac (gated `lon`) plus `lon_m` (fac = 1) and `fac` in closed_form.npz; stock run with
`parcels._core.particle.get_default_particle(np.float64)` and [AdvectionRK4_3D, DeleteOnError]; KELP run as before
(continuity + residual). Run all six self-checks, including the new (6) stock vs lon_m (h ≤ 1e-5 m, v ≤ 1e-6 m).
If all pass: write PROVENANCE.json (script sha256s, self-check results, info with stock vs closed form and fork-side
expectations as the contract lists) and freeze the golden manifest (`python3 -I orchestra/bin/verify_manifests.py
freeze golden`). If any self-check fails: stop, keep outputs in /home/danliba/oracle-scratch/p3_analytic_failed_attempt2/,
do not freeze, report the numbers (this is the last attempt of the budget).
Files to read: orchestra/briefs/_common.md; MERGE_SPEC.md v1.40 SC4/SC5 (grep "| SC5 |"), v1.43 F-A row, section 4
derived-mesh schema, the P3-T1f change marks; DECISIONS OPEN-47 "### P3-T1e analysis", D-078, D-079;
orchestra/reports/P3-T3-oracle-keeper.md; oracle/p3_analytic_sphere.py, oracle/p3_analytic_stock.py,
oracle/p3_common.py, oracle/golden_kelp.py, oracle/golden_parcels.py, oracle/golden_provenance.py;
tools/make_kelp_mesh.py (schema, read only); /home/danliba/oracle-scratch/p3_analytic_stock_probe/ (earlier probe).
Files you may write: oracle/p3_analytic_sphere.py, oracle/p3_analytic_stock.py, oracle/p3_common.py (no behaviour
change for F-O / F-M; their recorded script sha256 must stay valid — if p3_common.py must change, say so and do not
change it without reporting first), ~/data/golden/p3/analytic_sphere/**, tests/golden/MANIFEST.sha256 (freeze golden),
scratch under /home/danliba/oracle-scratch/.
Contract sections: v1.40 SC4, SC5; v1.43 F-A; v1.37 MP5 (every KELP / stock run through orchestra/bin/run-oracle under
`orchestra/bin/lock.py machine --exclusive -- ...`).
Tests that must pass: the six F-A self-checks; `verify_manifests.py check` without golden mismatch after the freeze
(tests-scope mismatches on orchestra/contracts and new tests are expected until P3-T4c).
Attempt budget: this is attempt 2 of 2 for F-A.
Dependencies: P3-T1f contract text (D-078) in the working tree; P3-T3c golden freeze done.
Out of scope: F-M, F-O, tests, src/, contract text.
Report: final message (conductor saves orchestra/reports/P3-T3d-oracle-keeper.md): files, sizes, sha256, each
self-check with numbers (KELP vs SC5 h/v max; stock vs lon_m h/v median/p95/max; stock deletions; KELP vs stock),
run times, freeze output, questions.
Git: do not commit. No Co-Authored-By trailers (CLAUDE.md). Literal absolute paths in Bash commands.
