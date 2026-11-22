# P2-T2 Phase 2 fixtures — oracle-keeper (sonnet, medium)
Brief: briefs/P2-T2-oracle-keeper-p2-fixtures.md · Main checkout (no worktree) · Commits: none
Cost: 119,313 tokens, 30 tool uses, 168 s (conductor, from agent usage)
## Result
BLOCKED — MERGE_SPEC v1.28 (F-S probes and F-E row S9) requires "the R-007 point x = -79.708336 with its P0-T6 latitude
(and depth)"; that latitude and depth are recorded nowhere. Stopped before running anything: no files, no
~/data/golden/p2, no freeze; tests/golden/MANIFEST.sha256 untouched.
## What changed
Nothing.
## Findings
- R-007 comes from P0-T6 run 2 (stock Parcels, old 30-point release set, hourly output; superseded by D-020/D-021):
  GridSearchingError at 7.3 h at x = -79.708336. No artifact stores its latitude or depth. ~/data/golden/p0/parcels/
  w10_10k/parcels_deletions.csv (run 3, 116 grid_search rows) has no lon within 0.04° of -79.708. The value occurs only
  in prose (RISKS R-007, D-022, P1-T1b report, MERGE_SPEC v1.12 S9 and v1.28, gates.yaml:343, tolerances.yaml:886, :956).
- Conductor check: -79.708336 is the printed form of glamf[:, 256] = -79.70833587646484 (float32 value, constant over
  all rows of the Peru crop mesh): the R-007 particle sat on an exact F-node column, i.e. a vertical element edge.
Proposed resolutions: (1) designed latitude on that column by rule (e.g. an interior wet F-row, 300 m) — exercises the
same exact-grid-line behaviour (RECOMMENDED by the oracle-keeper); (2) recover the original by re-running P0-T6 run 2
(old release set not found; out of brief); (3) drop the literal: "a point on a vertical element edge at x = glamf column
of -79.708336, latitude by rule".
## Contract and design observations (non-blocking)
- idx_vel / idx_vel_next for an interpolated bracket: KELP _build_vel_payload returns file_idx = idx_a and vel =
  LazyLerpField(a, b, alpha); forward vel_next = record b, backward vel_next = record a (dt_to_next = t - t_a). The
  contract ("record of vel") does not say idx_vel = idx_a for the lerped vel; planned: idx_vel = KELP's file_idx,
  idx_vel_next by object identity via an unmodified call with a tagging cache, recorded in `info`.
- Mesh setup for step fixtures must call set_exact_nearest(mesh, True) and apply_grid_hash_cell_rule(mesh, "occupancy")
  to match the golden (exact_nearest = 1, grid_hash_cell = 0.17682237452); the p1 reader fixture did not (fine for statics).
- F-P start states t = 24..240 h can be taken from the p0 golden by value (status and failure_reason stored every 4 h).
- A start point in no element is -1 from find_containing_elements.
## Tests
None run.
## Attempts
0 of 3 per script.
## Contract issues
1. v1.28 F-S / F-E S9: R-007 latitude and depth unrecorded (human, D-048).
2. Minor: meaning of idx_vel for an interpolated bracket not stated.
## Out of scope, noticed
- The brief named "orchestra/ORCHESTRA.md"; the file is /home/danliba/parcels-gpu/ORCHESTRA.md (conductor slip).
- New scripts should write PROVENANCE with the absolute script path as existing ones, plus the script sha256 (I5-1).
