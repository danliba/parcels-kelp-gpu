# P3-T3c — oracle-keeper — F-M rebuild (D-077) and golden freeze of F-O + F-M

Context: P3-T3 built F-O (approved, D-076 (1); files in ~/data/golden/p3/parcels_schema, not yet in the golden
manifest). P3-T3b's first F-M build failed self-checks (3)/(4) only because KELP writes NaN lon/lat/z for NOT_RELEASED
rows (status 4); the conductor restated those checks (D-077) and approved a rebuild. That session ended (one-week
pause) before the rebuild ran. Failed build: /home/danliba/oracle-scratch/p3_kelp_multistep_failed_1/ and
/home/danliba/oracle-scratch/p3_kelp_multistep/ (checks_failed.json, kelp_traj_run2.nc). F-A is NOT in this task
(redesign under D-078 comes after the contract pass, as P3-T3d).

Goal:
 1. Update oracle/p3_kelp_multistep.py so self-check (3) = lon, lat, z finite at every (particle, record) with status
    != 4, and (4) = second identical KELP run bit-identical by bit pattern (e.g. compare .view(np.uint64) / int
    arrays), NaN included. codes.npz lon/lat/z at index >= 1 NaN where status is 4 (index 0 = release values). No
    other design change (D-076 (3) interpretations stay).
 2. Build F-M into ~/data/golden/p3/kelp_multistep/ exactly per MERGE_SPEC v1.43 F-M (files, dtypes, PROVENANCE with
    the script sha256 and the self-check results; info with per-day/group transition counts and the skipped list).
    Every KELP run through orchestra/bin/run-oracle under `orchestra/bin/lock.py machine --exclusive -- ...` (v1.37
    MP5); one heavy job at a time (8 GB RAM).
 3. If all six self-checks pass: freeze the golden manifest (`python3 -I orchestra/bin/verify_manifests.py freeze
    golden`) so it lists p3/parcels_schema and p3/kelp_multistep. Leave the failed scratch dirs as they are (no rm).
    If a self-check fails: stop, do not freeze, report.
Files to read: orchestra/briefs/_common.md; this brief; MERGE_SPEC.md v1.43 (:1735-1781; F-M row); DECISIONS D-076,
D-077; orchestra/reports/P3-T3-oracle-keeper.md; oracle/p3_kelp_multistep.py, oracle/p3_common.py,
oracle/golden_kelp.py, oracle/golden_provenance.py; ~/oracle-scratch/p3_kelp_multistep/checks_failed.json.
Files you may write: oracle/p3_kelp_multistep.py (and oracle/p3_common.py if needed), ~/data/golden/p3/kelp_multistep/**,
tests/golden/MANIFEST.sha256 (via verify_manifests freeze golden), scratch under /home/danliba/oracle-scratch/.
Do NOT write ~/data/golden/p3/analytic_sphere or ~/data/golden/p3/parcels_schema.
Contract sections: v1.43 F-M (self-checks as restated by D-077), v1.37 MP5.
Tests that must pass: the six F-M self-checks; after the freeze, `verify_manifests.py check` shows no GOLDEN mismatch
(tests-scope mismatches on orchestra/contracts/* are expected: the architect is editing the contract in parallel).
Attempt budget: 2 full builds with distinct failures (this is the F-M rebuild approved by D-077), then stop.
Dependencies: commit 11d2110f.
Out of scope: F-A, tests, src/, contract text (the architect writes D-077 into v1.43 in parallel, P3-T1f).
Report: final message (conductor saves orchestra/reports/P3-T3c-oracle-keeper.md): files with sizes and sha256,
self-check results (transition counts per day and group, (3,2) count, skipped list), run times, the freeze output.
Git: do not commit. No Co-Authored-By trailers anywhere (CLAUDE.md).
