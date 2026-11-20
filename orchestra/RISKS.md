# RISKS

| Id | Risk | Kind (incl. common-mode) | Owner | Mitigation | Status |
|---|---|---|---|---|---|
| R-001 | Mesh adapter (tools/make_kelp_mesh.py) feeds both the KELP oracle and later the fork: a bug in it is invisible to G0.5/G1.x | common-mode | integration-engineer / conductor | G0.5b vs Fix_W.ipynb reimplementation (oracle/fixw_mesh.py), ocean-volume and hdept invariants, KELP _check_zps_rule | open |
| R-002 | OceanTracker has no native NEMO C-grid reader; baseline may need a converted grid, which weakens speed/accuracy comparability | benchmark validity | integration-engineer (P0-T4) | closed by D-004: OceanTracker dropped from the benchmark | closed 2026-11-20 |
| R-003 | Forcing box ends at 70.08°W; 7 coastal ocean cells (21.2-21.6°S) in the last column are made land in the derived mesh (D-005 option a), so the coast there is a wall one cell early | data coverage | conductor / human | Accepted permanently by the human 2026-11-20: the data end at the coast and the sliver lies south of the nursery zones (6-16°S); no data request (option c dropped); mask check reports the 7 cells | accepted |
| R-004 | G0.4 per-agent probes deferred (D-012) right after a guard identity bug was found and fixed (8b6f3998); a remaining hole in live-agent enforcement would go unnoticed until after Phase 2 | enforcement | conductor | verify_manifests branch + check before every merge and gate (layer 3); P0-T0 r2 architect writes act as a partial live test; guard.py --selftest in G0.4 automated part | open |
