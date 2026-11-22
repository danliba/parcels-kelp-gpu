# P2-T2 (rerun) Phase 2 fixtures — oracle-keeper (sonnet, medium)
Brief: briefs/P2-T2-oracle-keeper-p2-fixtures.md (RERUN header) · Main checkout · Commits: none (scripts untracked; sha256 is the link)
Cost: 145,678 tokens, 43 tool uses, 614 s (conductor, from agent usage)
## Result
PARTIAL — F-S, F-P, F-B produced from unmodified KELP (PR #6 e72e3b76, kelp-tracker 1.1.0) via run-oracle, all
self-checks pass; F-E NOT produced: three v1.28 F-E design rules do not apply to the data as written; golden NOT frozen
(verify_manifests check golden: only the 18 expected "not in manifest p2/..." lines; no p0/p1 mismatch).
## What changed
Scripts (sha256 in each PROVENANCE.json): oracle/p2_common.py e1d5103b9387a663b45ca1dcd0d4984ec17eff74d721dbb02c9de9dc3d79258e
(shared helper, not named in the brief; imports only KELP + stdlib); oracle/fixture_kelp_step.py
8d01fec52e047781843bc39a5726ff40097cfdfc1e21d57f6731be1f6475ddc4; oracle/fixture_kelp_bracket.py
d969b4af1be01f4d016599251e7c2c7823a9ea536f69bbb66bce5a06b7bdc8b8; oracle/README.md sections.
Fixtures /home/danliba/data/golden/p2/: kelp_step/static.npz 9,813,202 B (2208c8e8…3cb8); kelp_step/start_h000..h240.npz
(11, ~909 KB each; h000 efa06d44…9809, h240 b6428f7b…40b6; all in PROVENANCE `files`); kelp_step/PROVENANCE.json;
kelp_bracket/bracket.npz 233,616 B (8f44bde8…601c); kelp_bracket/PROVENANCE.json.
## Self-checks (all pass)
F-S/F-P: mesh setup exact_nearest 1, grid_hash_cell 0.1768223745202788 (bitwise = golden attribute); n_wet 121,243,
elements 121,954 (ring 711), wet rows of elem_ji and corners = p1 static bitwise; R-007 rule: glamf[:,256] constant
-79.70833587646484, 264 candidate rows, j* = 256, y = -10.031680583953857 (nodes -10.072710037231445 / -9.99065113067627),
H 2215-3040 m, KELP element (256, 256) for the edge point (probe_elem 87887), lower node probe in element 87612; probes
Q = 2082 (561 F nodes, 640 edge midpoints, 640 interior, 240 outside ring (all -1), 1 R-007); 11 start states = golden by
value (lon, lat, z bitwise; status, failure_reason equal); 12 steps from t = 0 reproduce golden record 0 (t = 14400 s)
bitwise for all 10000 particles (with and without carrying nearest_node); no NaN; dtypes/shapes per v1.28; payload
h000..h216 idx_vel k, idx_vel_next k+1, dt_to_next 86400; h240 collapsed (10, -1, 0.0).
F-B: Q = 2168 (w10 2150, one-record 18; cycle 1092, none 168, collapsed 25); every snapshot both directions/modes;
176 queries at ±1e-7 / ±1e-5 s from snapshots; none flags == stop and out of range; idx_vel = idx_a everywhere,
idx_vel_next idx_b fwd / idx_a bwd / -1 collapsed, dt_to_next bitwise; spot checks vs a real _VelCache (20 fwd, 20 bwd)
on all 8 fields; payload = F-P at all 11 start times. Bulk queries via KELP _VelCache/_build_vel_payload over a
documented reader shim (indices/identity only).
## Blocker: F-E rules (record 0, scratch exploration only)
1. S5 (z = 0.5, 2, 10 m in columns with w[0] < 0 and |w[0]|·dt > z): min w[0] = -4.77e-4 m/s, so |w[0]|·dt <= 0.57 m;
   qualifying columns: z = 0.5 -> 1 column (111, 371) [conductor: the cell west of the rule-4 land, the G1.3 test-crop
   artefact], z = 2 -> 0, z = 10 -> 0. In (111, 371) every start depth 0.02-0.5 m ends at z == 0.0; elsewhere tiny depths
   do not reach 0. "Particle at 10 m with upward w: z == 0.0" cannot occur in this data.
2. S2/S3/S8 N edge at 10 m: 0 of 256 wet N-edge faces have v > 0 at k = 7 (10 m); at 300 m 151 of 251 have outflow.
   S and W edges fine.
3. S3 (contract: "if KELP produces no S3 in the candidates, the oracle-keeper reports it and the conductor decides"):
   10,200 candidates (S, N, W edge elements, 10 and 300 m, 30 distances 0.05-1.5 × dt·|normal velocity|): step 1 gives
   (3, 1) [S2] for 6,765, ALIVE 3,435, (3, 2) never.
Other F-E rules (S1, S4, S6, S7, S9, S10, payload, per-step alpha) look applicable; S10 via build_release_state +
activate_released.
## Observations (clarification candidates)
- Backward query on a snapshot (22 in F-B): KELP's bracket is [t_k-1, t_k], alpha = 1; step vel = record idx_b, file_idx =
  idx_a = idx_vel, vel_next = record idx_a; a fork mapping (idx_vel, idx_vel_next) to the pair sees idx_a twice and must
  derive alpha / idx_b from its own bracket (as v1.16 T2 says). Forward F-P/F-E unaffected. Noted in PROVENANCE.
- v1.28 text says glamf float32; the derived mesh stores float64 (value exact).
- Start states use nearest_node = -1 as the contract says.
- Probe counts above minima (Q >= 2000 required).
## Tests
No pytest (out of scope).
## Attempts
fixture_kelp_step.py 3 runs (2 stopped on its own probe-count assert); fixture_kelp_bracket.py 5 runs (4 on its own
assertion bugs, not KELP) — over the 3-run budget if those count; fixture_kelp_edge.py 0 (not written).
## Contract issues
1. F-E S5 infeasible for 2 and 10 m, nearly so for 0.5 m (human, D-048). 2. F-E N edge at 10 m has no outflow (human).
3. No natural S3 in the scanned set (conductor decides per v1.28). 4. Minor: glamf dtype text. 5. Minor: idx_vel at
backward on-snapshot queries loses idx_b.
## Out of scope, noticed
Scratch scripts ex1.py..ex4.py in the session scratchpad (no fixture writes). p0/p1 golden untouched. p2 not frozen:
rerunning the two scripts would overwrite p2 files (safe only until the freeze).
