# P2-T1e F-E rules amendment (D-057, D-058) — architect (opus, high)
Brief: briefs/P2-T1e-architect-fe-rules.md · Main checkout (HEAD 80fde73d) · Commits: none (contract uncommitted until step 3)
Cost: 139,234 tokens, 69 tool uses, 522 s (conductor, from agent usage)
## Result
PASS — D-057 (1), (2), D-058 and two D-054 clarifications written; no number, tolerance, metric, horizon, test path,
gate membership, suite, signature or binding name list changed; case-count rules unchanged (>= 1 per row S1-S10, >= 1
S2 per open edge, >= 1 S3 overall). DECISIONS.md and tests/ untouched.
## What changed
MERGE_SPEC.md: status :13-16; change log :126-143; v1.12 header :695-697, S5 test idea :709 ("particle within one step
of the surface with upward w: z == 0.0 exactly, (1, 0, 0)"), S8 :712 (skip rule, info["skipped_edges"]), R-007 edge
point :739-743 (glamf/gphif float64 in the derived mesh); v1.16 header :845-846, backward on-snapshot bullet :880-886;
v1.28 header :1180-1183, listing :1212-1213 (info skipped_edges, s3_sweep), F-E row :1226 (rules + self-checks).
tolerances.yaml: header :3-4, change log :95-100, status_mapping quantity :985-987, note :1019-1036.
gates.yaml: header :2-3, change log :63-65, G2.2 note :359-363.
S5 rule: w[0] = KELP continuity + residual W of record 0 at interface 0, m/s positive down, upward = w[0] < 0;
candidates = wet elements with w[0] < 0 minus the exclusion set {(j, i): i >= nx-2 and |j - j_R| <= 1 for a rule-4
column (j_R, nx-1) of R} (contains (111, 371): self-check); N = 5 most negative w[0] (ties: smaller (j, i)); starts at
the T point, z0 = f·|w[0]|·dt, f = 0.25, 0.5, 0.9, dt = 1200 s (15 cases); row S5 iff KELP's z after step 3 == 0.0 with
(ALIVE, NONE) every step, else labelled by codes (S1 if ALIVE throughout); >= 1 S5.
Skip field: info["skipped_edges"] = [{"edge", "z_m", "n_edge_elements", "n_outflow": 0}] or []; expected on W10: N at
10 m; >= 1 S2 per open edge counted over both depths plus the sweep.
S3 candidate rule (= P2-T2c search.py, re-run, not hard-coded): wet elements of row 1 (S), row ny-1 (N), column 1 (W);
a in {0.1, 0.3, 0.5, 0.7, 0.9}; every wet level at mid-depth; probe at element fraction (a, 1e-4) / (a, 1-1e-4) /
(1e-4, a) by the bilinear corner formula; one rk4_step gives first-stage u, v; candidates where vn (-v S, v N, -u W) > 0;
starts d = f·dt·vn m inward, f = round(0.80 + 0.01 n, 2), n = 0..40; metres -> degrees with
kelp.core.geometry.METERS_PER_DEG_LAT (cos(lat) of the probe for W); labels by step-1 codes (3,2) S3, (3,1) S2, (1,0) S8;
margins margin_k4_m / margin_end_m in info["s3_sweep"] (signed distance to the open-edge line, positive inside;
information only). Notes R-009 and the D-057 (3) fallback.
Subset rule: every (3, 2) + its f ± 0.01 neighbours; per open edge the first 2 (3, 1) and first 2 ALIVE in sweep order;
rest counted per edge/outcome (about <= 15 sweep cases on W10).
## Clarifications (D-054)
1. glamf/gphif dtype: the derived mesh stores float64 (values exact) — in v1.12 "R-007 edge point".
2. Backward start exactly on a snapshot: KELP bracket [t_k-1, t_k], alpha = 1, step velocity = record idx_b, idx_vel =
   idx_vel_next = idx_a; the fork derives alpha and idx_b from its own bracket (T2); stored indices compared as they are.
Also (architect's choices under "labelled by KELP's outcome", conductor approved under D-054, D-059): S5 candidates not
reaching the surface -> S1; ALIVE sweep candidates -> S8; new self-checks without numbers (skips listed without cases;
replica (3, 2) set == rk4_step's with bitwise in-domain end points; a sweep not re-finding the P2-T2c case on W10 is
reported, not a stop if >= 1 S3 exists).
## Tests
None by the architect. Conductor: YAML parses; gphif float32-representable everywhere (the v1.12 :752 midpoint-exact
claim holds; edge midpoint -10.031680583953857 exact).
## Attempts
One session.
## Contract issues
None open.
## Inputs changed for others
Oracle-keeper: implement S5 rule, skip field, S3 sweep with subset rule and info["s3_sweep"], labels; port from the
scratch search.py (copy before the scratchpad is cleaned); expected on W10: N skipped at 10 m, S3 re-found (W edge,
element (127, 1), k = 4). Test-engineer: no test path changed; rows S1/S8 may hold S5/sweep candidates; S5 rows end at
z == 0.0; tests may read info["skipped_edges"]; time_bracket backward on-snapshot keeps idx_vel == idx_vel_next == idx_a
(use the bracket, not the index pair, for velocities).
## Out of scope, noticed
v1.28 still names scripts "proposed: oracle/p2_kelp_*.py"; actual oracle/fixture_kelp_*.py + p2_common.py (PROVENANCE
records the real paths/sha256).
