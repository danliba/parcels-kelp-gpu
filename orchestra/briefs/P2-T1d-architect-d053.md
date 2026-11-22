# P2-T1d Phase 2 contract amendment from D-053 — architect (opus, high, maxTurns 120), main checkout
The human answered the open points (orchestra/DECISIONS.md D-053). Write them into the contract (uncommitted approved
Phase 2 contract in the main checkout; keep everything else). Change-log line "P2-T1d, reason D-053" in every file.
1. OPEN-29 (MERGE_SPEC v1.23 table, v1.24 K3, v1.25 C1/C3/C6, D4; tolerances P2 run_config_resolver and
   user_script_runs; gates.yaml G2.3 note; src/parcels/kelp/run/interfaces.py load_run_config / resolve_run_config /
   RUN_CONFIG_ENV docstrings): with PARCELS_KELP_CONFIG unset, mesh_path is resolved in this order: (a) inferred from
   the source file of the fieldset's lon/lat (glamf/gphif) as xarray records it (encoding "source"), accepted only if
   the K3 bitwise node check passes; (b) else the environment variable PARCELS_KELP_MESH (a new unbound module constant
   next to RUN_CONFIG_ENV; a constant is not a signature change); (c) else ValueError naming both PARCELS_KELP_CONFIG
   and PARCELS_KELP_MESH. When PARCELS_KELP_CONFIG is set, its mesh_path rules as before. State what is recorded in the
   run metadata / INFO log (which of a, b, file). Add the unset cases to run_config_resolver's quantity so a test can
   check each (a passes with the stock script's fieldset; b with the source removed; c with neither); user_script_runs
   may now run with the variable unset (say which case it uses). Mark OPEN-29 resolved (D-053).
2. Empty-string rule (P2-T1c case iii, PARCELS_KELP_CONFIG = "" -> ValueError "set but empty"): approved (D-053); remove
   any "architect's decision / please confirm" wording. Same rule for PARCELS_KELP_MESH = "".
3. R-007 point (MERGE_SPEC v1.12 S9, v1.28 F-S probes and F-E S9; tolerances P2 entries at about :886, :956; gates.yaml
   :343): replace "with its P0-T6 latitude (and depth)" by x = glamf[:, 256] of ~/data/derived/p0/mesh/
   PSY4V3R1_peru_mesh_mask.nc (-79.70833587646484, float64, exact F-node column, constant over rows), latitude by a
   stated, reproducible rule (you choose it, e.g. the gphit of the interior wet T row nearest a stated latitude whose
   both neighbouring columns are wet to 300 m, or the midpoint between two gphif rows — so the point lies on the edge,
   not a node; and say whether a node case is also wanted), depth 300 m. Note that the P0-T6 values were never recorded.
   No case count, step count or tolerance changes.
4. idx_vel semantics (v1.16 / v1.28 F-P and F-B columns; velocity_payload / VelocityPayload docstrings in
   src/parcels/kelp/run/interfaces.py): for an interpolated bracket idx_vel = idx_a (KELP's _build_vel_payload
   file_idx); idx_vel_next = idx_b forward, idx_a backward (dt_to_next = t - t_a backward), as KELP.
5. Also add, as notes for the fixtures (clarifications following KELP / the golden run, D-054): step-fixture mesh setup
   uses set_exact_nearest(mesh, True) and apply_grid_hash_cell_rule(mesh, "occupancy") as the p0 golden run did
   (golden attributes exact_nearest = 1, grid_hash_cell = 0.17682237452); F-P start states for t = 24..240 h may be
   taken from the p0 golden by value. Only if the contract does not already say so; list each as "clarification (D-054)".
Rules: no change to any number, tolerance, metric, subset, horizon, test path, gate membership, suite, signature or
binding name list. If any item cannot be written without one, stop and report it. Do not edit DECISIONS.md. Under the
new standing rule D-054 you may resolve further pure clarifications you meet (no number/tolerance/gate/expected outcome
change; following KELP or an existing convention): list each separately in your report; anything else is an OPEN item.
Files to read: orchestra/DECISIONS.md D-052..D-054; orchestra/reports/P2-T1c-architect.md, P2-T2-oracle-keeper.md;
the contract sections and stubs named above (grep "OPEN-29", "R-007", "-79.708336", "idx_vel", "set but empty").
Files you may write: orchestra/contracts/{MERGE_SPEC.md,tolerances.yaml,gates.yaml}; src/parcels/**/interfaces.py.
Tests that must pass: none (no Bash); YAML valid; stubs importable. Attempt budget: one session.
Dependencies: P2-T1c. Out of scope: anything else.
Report: final message -> orchestra/reports/P2-T1d-architect.md (section 8 template): changes with file:line, the
latitude rule as written, clarifications (D-054) listed, inputs changed for the oracle-keeper and test-engineer.
