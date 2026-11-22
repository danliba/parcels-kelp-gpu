# P3-T3 — oracle-keeper — Phase 3 fixtures F-M, F-A, F-O
Goal: produce ~/data/golden/p3/{kelp_multistep, analytic_sphere, parcels_schema} exactly as contract v1.43 specifies
(files, dtypes, design rules, self-checks, PROVENANCE.json with the producing script's sha256), with scripts in
oracle/ (oracle/p3_kelp_multistep.py, oracle/p3_analytic_sphere.py, oracle/p3_analytic_stock.py,
oracle/p3_parcels_schema.py; reuse oracle/golden_kelp.py and oracle/golden_parcels.py logic), then freeze the
golden manifest. Order: F-O (small), F-A, F-M. If a self-check fails, stop and report (do not change the design or
fake a case; v1.43: "a group without one is reported, the conductor decides").
Files to read: orchestra/briefs/_common.md; MERGE_SPEC.md v1.43 (:1737-1781) and the rows it cites (v1.40 SC1-SC5,
v1.39 O11, v1.28 F-E S3/S5 for the in-element position formula and exclusion set, v1.1 H5, v1.5 W6/W8, section 4
derived-mesh schema); tools/make_kelp_mesh.py (schema); oracle/golden_kelp.py, oracle/golden_parcels.py,
oracle/fixture_kelp_edge.py (F-E builder), oracle/p2_common.py, oracle/golden_provenance.py, oracle/analytic_cases.py; E/kelp/tracking.py:3093-3100 (read_seeds_with_release); ~/data/golden/p0/kelp
and p0/parcels PROVENANCE.json (format); ~/data/golden/p2/kelp_edge/PROVENANCE.json.
Files you may write: oracle/p3_*.py, ~/data/golden/p3/**, tests/golden/MANIFEST.sha256 (via verify_manifests.py freeze golden), scratch in
/home/danliba/oracle-scratch/ or the scratchpad.
Contract sections: v1.43 F-M, F-A, F-O; v1.40 SC3-SC5; v1.39 O11; v1.37 MP5 (every KELP or stock run under
`orchestra/bin/lock.py machine --exclusive -- ...` via orchestra/bin/run-oracle).
Tests that must pass: the self-checks of v1.43 for each fixture (record them in PROVENANCE and info); total size
under 50 MB; `python3 -I orchestra/bin/verify_manifests.py check` clean for the golden manifest after your freeze.
Attempt budget: 2 full builds per fixture with distinct failures, then stop and report.
Dependencies: contract approved (D-073), commit after the re-freeze. Runs in parallel with P3-T2 (test-engineer,
check.py); share the machine through the lock only (8 GB RAM: never run two heavy jobs at once).
Out of scope: tests, src/, contract changes (report questions; the conductor decides test-data-only details, D-010).
Report: final message (conductor saves orchestra/reports/P3-T3-oracle-keeper.md): files with sizes and sha256,
self-check results per fixture (F-M per day/group transition counts and skipped (edge, depth) list; F-A KELP vs
closed form max h/v; stock vs closed form median/p95/max), run times, the golden freeze, open questions.
