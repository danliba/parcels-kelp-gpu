# P2-T1d Phase 2 contract amendment from D-053 — architect (opus, high)
Brief: briefs/P2-T1d-architect-d053.md · Main checkout (no worktree) · Commits: none (contract uncommitted until step 3)
Cost: 253,886 tokens, 140 tool uses, 916 s (conductor, from agent usage)
## Result
PASS — D-053 items 1-4 and the D-054 fixture notes written; no number, tolerance, metric, subset, horizon, test path,
gate membership, suite, signature, dataclass field or _CONTRACT_NAMES changed; DECISIONS.md not edited.
## What changed
MERGE_SPEC.md: status :3-12 (OPEN-29 resolved, nothing open); change log :104-125; v1.12 header :672-673, S9 :689,
new "R-007 edge point" :710-736; v1.16 header :815-819, new "Payload indices and the step velocity" :830-855; Phase 2
status :991-993; v1.23 :1001-1004, OPEN-24 cell :1009, OPEN-29 :1014-1022 (resolved D-053); v1.24 :1029-1031, K3
(1)-(2) :1043, K5 (2) :1045; v1.25 :1057-1061, C1 (i)(a)/(b)/(c), (ii), (iii) :1065, C3 :1067, C4 :1068, C6 :1070
(mesh_source= in the INFO line, reason line when (a) is rejected); v1.26 :1077-1078, F4 :1088, F5 :1089; v1.27
:1097-1099, MESH_ENV in "Not bound" :1102; v1.28 :1141-1145, :1155-1158, :1172-1174, :1179-1180, F-S :1184, F-P
:1185, F-E S9 :1186, F-B :1187, new "Mesh setup and start states" :1190-1200; v1.29 :1209-1213, D3 :1219, D4 :1220
(G2.3 run uses case (a), both variables unset).
tolerances.yaml: header :2-3, change log :82-93; per_step note :776-780 (F-P starts on snapshots, alpha = 0);
time_bracket :878-882; step_mesh :905-909 (R-007 edge point); status_mapping :978-981, note :999-1004 (blended vel at
t = 1200, 2400 s); G2.3 comment :1036-1038; user_script_runs :1068-1082 (case (i)(a), mesh_source=fieldset);
run_config_resolver :1102-1127, reason :1143-1148.
gates.yaml: header :2, change log :57-61, G2.2 note :348-351, G2.3 notes :370, :374-378.
src/parcels/kelp/run/interfaces.py: status :2-3, change log :28-37, RUN_CONFIG_ENV :63-65, new unbound constant
MESH_ENV = "PARCELS_KELP_MESH" :67-71, resolve_run_config :142-147, load_run_config :156-182, VelocityPayload
:274-288, velocity_payload :297-301, kelp_run_config :361-363, binding comment :376-377.
src/parcels/gpu/step/interfaces.py: change log :23-27, RecordVelocity :63-68 (carries the blended step velocity,
record = idx_a), kelp_rk4_step :148-153.
Latitude rule (v1.12 "R-007 edge point"; 0-based, ny 390, nx 373): x = float64(glamf[0, 256]) = -79.70833587646484
(bitwise equal in every row, else stop); a T point qualifies if mbathy >= 1 and zw[mbathy-1] + e3t_0[mbathy-1, j, i] >
300.0; j* = the j in 3..ny-2 with T(j-1,256), T(j-1,257), T(j,256), T(j,257) all qualifying and y(j) nearest -10.0°
(tie: smaller j); y = (gphif[j*-1,256] + gphif[j*,256]) / 2.0 (edge midpoint, shared by elements (j*,256), (j*,257));
z = 300.0 m. Node case: the lower node (x, gphif[j*-1,256], 300 m) is one of the existing >= 3 S9 node cases and one of
the >= 500 F-node probes; no new case. P0-T6 latitude/depth stated as never recorded.
## Clarifications (D-054) — approved by the conductor, for the human's ratification
1. Fixture mesh setup set_exact_nearest(mesh, True) then apply_grid_hash_cell_rule(mesh, "occupancy"), as the p0 golden
   run (exact_nearest = 1, grid_hash_cell = 0.17682237452), recorded in info.
2. F-P start states from the p0 golden by value: already in v1.28; pointer only.
3. Interpolated bracket: KELP's step vel is LazyLerpField(vel_a, vel_b, alpha) = (1-alpha) a + alpha b with KELP's
   1e-12 snaps (E/kelp/tracking.py:2876-2892, core/io.py:53-90); the old K5 (2) "vel = RecordVelocity of idx_vel"
   would miss KELP by >> 1e-6 m at t = 1200 s and make G2.2 / G2.1 trajectory unreachable. Now in v1.16, K5 (2), F4
   (blend passed as a RecordVelocity with record = idx_a), F5 (both bracket records needed, also backward), notes,
   stub docstrings. No signature or field change.
## Tests
None run by the architect. Conductor: YAML parses; four interfaces modules import (MESH_ENV = "PARCELS_KELP_MESH");
OPEN-29 probe: on golden_parcels.py's fieldset, FieldSet grid _ds["lon"/"lat"].encoding["source"] =
/home/danliba/data/derived/p0/mesh/PSY4V3R1_peru_mesh_mask.nc after nemo_to_sgrid and from_sgrid_conventions —
case (a) works with the stock script.
## Attempts
n/a.
## Contract issues
None open.
## Inputs changed for the oracle-keeper (P2-T2 rerun)
R-007 point by the rule (F-S probe (x, y) + lower node among node probes; F-E S9 (x, y, 300 m) + lower node as a node
case; j*, x, y in info). Mesh setup as clarification 1, both values in info. Payload columns: idx_vel = file_idx
(idx_a); idx_vel_next = idx_b forward, idx_a backward, -1 for None; dt_to_next = t_b - t forward, t - t_a backward,
0.0 for None; F-E info records KELP's alpha per step. No case/step/column count change.
## Inputs changed for the test-engineer (P2-T3)
run_config_resolver (both variables removed unless stated; through execute for 1 step): (a) stock fieldset -> derived
mesh (samefile), CONTINUITY, FIXW, None, "stop", mesh_source=fieldset; (b) source deleted + PARCELS_KELP_MESH ->
mesh_source=env; (b') source set to the W10 grid_U file + MESH -> (a) rejected with INFO reason, mesh_source=env; (c)
source deleted, no MESH -> ValueError naming both; MESH = "" -> "set but empty"; load_run_config(environ={}) raises
(c); load_run_config(environ={"PARCELS_KELP_MESH": p}) -> defaults with mesh_path p; a file's mesh_path wins over MESH;
keyless TOML logs mesh_source=file; CONFIG = "" approved. user_script_runs: subprocess with both variables removed
(case (i)(a)); log line contains mesh_source=fieldset. status_mapping: at t = 1200, 2400 s vel = (1 - alpha) rec0 +
alpha rec1, alpha = t/86400, as RecordVelocity(record=0); vel_next = record 1. per_step unchanged (alpha = 0).
time_bracket: payload semantics above.
## Out of scope, noticed
- OPEN-29 "Options" cell keeps the old wording of (a) as the record of the question; the Resolution cell rules.
- v1.31 gate map inputs for test_g23_run_config ("synthetic; p2/kelp_step start_h000") omit the derived mesh and W10
  crop its execute runs need (implied).
