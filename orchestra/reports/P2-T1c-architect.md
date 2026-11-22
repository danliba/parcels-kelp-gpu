# P2-T1c Phase 2 contract: fold in the human's approval — architect (opus, high)
Brief: briefs/P2-T1c-architect-phase2-approved.md · Main checkout (no worktree) · Commits: none (contract uncommitted until step 3)
Cost: 247,829 tokens, 172 tool uses, 798 s (conductor, from agent usage)
## Result
PARTIAL — edit 1 (approval marks) and edit 3 (OPEN-26 tracer room, TR1-TR5) done; edit 2 (OPEN-24 unset config) done
except the mesh path: with PARCELS_KELP_CONFIG unset nothing names the derived mesh (KelpRunConfig.mesh_path has no
default; the fieldset holds only glamf/gphif), so "an unmodified script runs without any config file" cannot be met
without a human decision -> OPEN-29 (MERGE_SPEC v1.23 :939). No number, metric, subset, horizon, test path, gate
membership, suite, signature, dataclass field or _CONTRACT_NAMES changed. DECISIONS.md not edited.
## What changed
MERGE_SPEC.md: status :3-10; change log :87-101; approval marks in OPEN-3 note, v1.1 + H8 (:341+), v1.5 (:417+; W7,
W8 :441, W9 OPEN-21 (a), W11), v1.7 (:483+; L3, L5), v1.8 (:501+), v1.17 (:777+; M3, M6), v1.21, v1.22 (:875+),
v1.23 (:916+), v1.24 :941, v1.25 :966, v1.26 :985, v1.27 :1003, v1.28 :1043 (F-E S10 OPEN-27 (a)), v1.29 :1098,
v1.30 :1113, v1.31 :1129; OPEN tables v1.22/v1.23 with a "Resolution (human, 2026-11-22, D-052)" column (all (a));
OPEN-29 table :939. Addition (1): W8 sentence; K3 (1) :957; C1 :978 (three cases); C3 :980 single defaults list; C6
:983; D4 :1110. Addition (2): M5 :797; K4 :958; K5 :959 (sampling pass between steps (4) and (5)); F5 :1000; R6 :1001;
v1.31 tracer paragraph + TR1-TR5 :1148-1159.
tolerances.yaml: header :1-2, change log :68-80; P2/P2a statuses -> approved (D-052); P1.G1.3 reason :561; P2 header
:712-716; per_step, trajectory_edge, status_mapping notes (OPEN-27 (a)); G2.3 comment :1006; user_script_runs
:1044-1048; run_config_resolver quantity :1068-1075, reason :1091-1093; P2a header :1252; seam_w_input_dtypes :1381,
:1401 (OPEN-21 (a)).
gates.yaml: header :1-2, change log :51-56, comments :60-74; notes G1.3, G1.4 :250, G1.5, P2a, G1.1a :282, G1.4a
:300, P2 :303, G2.1, G2.2 :347, G2.3 :366-369.
Stubs (docstrings/comments only): gpu/interfaces.py (marks; WSource/WSurface unset case); kelp/interfaces.py (marks);
kelp/run/interfaces.py (:1-3, :20-27, RUN_CONFIG_ENV :56, resolve_run_config :109 defaults table, load_run_config :130
three cases, KelpParticleSoA :170 TR2, build_record_velocity :297 TR3); gpu/step/interfaces.py (RecordVelocity :71
TR3, StepMesh :99 TR1, kelp_rk4_step :158 TR1/TR4).
Unset-config behaviour as written (v1.25 C1, load_run_config): (i) variable absent -> no file read, no error, defaults
per key: w_source continuity, w_surface fixw, w_file none, on_exhausted stop; mesh_path: OPEN-29. (ii) set, non-empty
-> TOML file, missing keys default per key, never falls back to defaults; ValueError naming PARCELS_KELP_CONFIG, the
path and the case ("does not exist" / "cannot be read" / "not valid TOML"). (iii) set to "" -> ValueError "set but
empty" (ARCHITECT'S OWN DECISION, not in D-052; for the human).
Tracer-room note (v1.31 TR1-TR5; not a gate; carried into the Phase 4 contract step, reviewed at the Phase 4 audit):
TR1 end element, level k, local coordinates (xi, eta, s) obtainable after every step (separate helpers for containment,
z->s, local coordinates, not only inlined in kelp_rk4_step); TR2 extra SoA columns as new arrays of length capacity, no
code depends on the exact field list; TR3 sibling per-record tracer object keyed by record index, same F5 cache,
RecordVelocity unchanged, Phase 4 ring slots can hold extra (K, ny, nx) arrays; TR4 sampling as a separate pass after
step + status derivation, before visible arrays, step signature not extended, GPU may fuse but must keep TR1 possible;
TR5 Phase 4 contract states how TR1-TR4 are met; if not, OPEN-26's condition fails and the human decides.
## Tests
None run by the architect. Conductor: gates.yaml / tolerances.yaml parse; all four interfaces modules import; only
OPEN-29 marks remain "pending human".
## Attempts
n/a.
## Contract issues
- OPEN-29 mesh path when PARCELS_KELP_CONFIG is unset: (a) K3 infers the mesh file from the source of the fieldset's
  lon/lat (glamf/gphif), the existing bitwise node check catches a wrong file, no signature change (RECOMMENDED if a
  probe shows the source is recoverable); (b) new unbound constant PARCELS_KELP_MESH (environment variable, no file);
  (c) no default, unset -> ValueError (contradicts D-052 addition 1). Affects test_g23_run_config (case i), possibly
  user_script_runs, P2-B2 (load_run_config / K3).
- Case (iii) empty string -> ValueError: architect's decision, for the human.
## Inputs changed for the test-engineer
run_config_resolver: (i) unset -> no error, (CONTINUITY, FIXW, w_file None, "stop"), mesh_path per OPEN-29; (ii)
missing path / directory / invalid TOML -> ValueError naming variable, path, case word; (iii) "" -> ValueError.
user_script_runs unchanged (mesh-only TOML); a run with the variable unset waits for OPEN-29. status_mapping S10
release_step 2. seam_w_input_dtypes expects refusal.
## Out of scope, noticed
- tolerances.yaml `version:` (~:118) still "approved 2026-11-21 (D-042)" (left; check.py does not read it — conductor grep).
- KELP sample_field_nemo_cgrid not read; TR1 keeps (xi, eta) available regardless.
