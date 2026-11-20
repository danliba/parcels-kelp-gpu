# P0-T6 Stock Parcels and pure KELP golden runs — oracle-keeper (sonnet, medium)
Goal: golden trajectories on the derived 10 REAL days, records 0-10 = 2013-10-01..10-11 (D-002; no looping): (a) pure KELP, cgrid zps path, using the derived mesh,
10k particles, 10 days, RK4, dt 5 min, fixed seed, output every hour; (b) stock Parcels v4 (6befcc70) on the
same release set via nemo_to_sgrid + FieldSet.from_sgrid_conventions with CGrid_Velocity; (c) a short 1-day,
1k-particle version of both for fast tests. Propose the 10k release set (30 release points incl. shelf, offshore,
near-bottom; depths stated) and record it as a golden input. Scripts in oracle/; outputs in ~/data/golden/p0/;
README per output (inputs sha256, env, commits, exact config); freeze golden manifest.
Files to read: _common.md; MERGE_SPEC.md; E/kelp/tracking.py (:1665, :2980), E/kelp/core/config.py;
E/parcels/convert.py:328-420, E/parcels/_core/fieldset.py:310, E/parcels/interpolators/_xinterpolators.py:194,
E/parcels/_core/particlefile.py; docs/user_guide/convert_nemo.ipynb (example).
Files you may write: oracle/**, ~/data/golden/p0/**, tests/golden/MANIFEST.sha256.
Tests that must pass: G0.2 tests in suite `harness`/`data` per gates.yaml (golden exists, manifest verifies).
Attempt budget: 5.  Dependencies: P0-T5 done. Human golden-approval checkpoint follows.
Out of scope: Ichthyop (Phase 6, ORCHESTRA.md section 6 item 4); W from file. Report: orchestra/reports/P0-T6-oracle-keeper.md.
