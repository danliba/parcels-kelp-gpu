# P2-T1b Contract v1 Phase 2 rows — architect (opus, high)
Brief: briefs/P2-T1b-architect-phase2-rows.md · Main checkout (no worktree) · Commits: none (draft, uncommitted until checkpoint 1, with P2-T1a)
Cost: 260,922 tokens, 72 tool uses, 1152 s (conductor, from agent usage)
## Result
PASS (draft) — all 8 brief items written as DRAFT "pending human (checkpoint 1, Phase 2)"; P2-T1a edits kept; no
P0/P1 number, metric, subset, horizon, test path or gate membership changed; no existing P2/P4 number changed (one P2
inconsistency raised as OPEN-27); Phase 1 interfaces files not edited (Phase 2 stubs in two new packages).
## What changed
orchestra/contracts/MERGE_SPEC.md (change log :75-85, status :5-8, v1.21 pointer :848-850, v1.22 note :876-879 settles
OPEN-22 (a) in the draft: Phase 2 gate = gates P2 and gates P2a both PASS). New part "Contract v1 (Phase 2 rows)" :881:
- v1.23 :888 OPEN-23..28 (:896-901).
- v1.24 :903 KELP kernel: K1 :915 name/export parcels.kernels.AdvectionRK4_3D_KELP; K2 detected by identity, first and
  once, no stock advection kernel in the same list; K3 setup (load_run_config -> convert_mesh -> glamf/gphif equal the
  fieldset's nodes -> d, H -> build_step_mesh; file_times, integer dt, run window S13, no clipped last step, releases on
  step boundaries, SoA from float64 positions); K4 statics and element search; K5 per-step sequence (activate_pending ->
  velocity_payload -> kelp_rk4_step in place -> derive_parcels_state -> visible arrays by particle_id -> user kernels ->
  write-back -> unhandled 51/60 reset to Success (OPEN-12 (a)) -> t += dt); K6-K9 user kernels, test accessors, float64
  release positions in ParticleSet, prohibitions; K10 :924 CPU math mode: fastmath off, no FMA, KELP's operation order,
  cos from the same implementation KELP uses at each call site (np.cos where KELP vectorises; GPU as v1.17).
- v1.25 :926 run config C1-C6: TOML file named by PARCELS_KELP_CONFIG; W8 defaults per key; unknown keys refused;
  parity runs set continuity + residual explicitly; resolved config logged at INFO.
- v1.26 :941 forcing per record F1-F5 (face_velocities_from_sgrid -> face_fluxes -> w_from_continuity -> w_at_seam;
  stock script's fillna(0) shown to change nothing the KELP path uses); R6 :956 read_tsw (T/S/W reader, v1.7 L3/L5).
- v1.27 :958 interfaces table, new packages, binding rules 1-6 (tests use plain import, never importorskip).
- v1.28 :997 fixture formats F-S, F-P, F-E, F-B, F-G (:1039-1043); PROVENANCE with script sha256 (audit I5-1).
- v1.29 :1052 G2.3 rows D1-D5; v1.30 :1066 user writes U1-U6; v1.31 :1082 tracer sampling deferred, R-006 stays
  Phase 3, gate map, BUILD split.
orchestra/contracts/gates.yaml: change log :44; P2 group :302 (G2.1 :304, G2.2 :327, G2.3 :342; P, kelpstep, gpu
false); P2a G1.1a gains test_g11a_tsw_refusal.py (:270).
orchestra/contracts/tolerances.yaml: P2 test names fixed (paths unchanged); notes on per_step and status_mapping
(OPEN-27) and trajectory mechanics (60 segments of 4 h via ParticleSet.execute, kelp_state). New entries: G2.1
golden_content (I2-6) :807, time_bracket :840, step_mesh :862, record_forcing :884, soa_layout :908; G2.2
state_derivation :962; G2.3 user_script_diff :988, user_script_runs :1011, run_config_resolver :1037, user_writes :1062;
P2a G1.1a tsw_wet_point_refusal :1280.
New stubs (v1.8 binding block; no kelp import; other interfaces only under TYPE_CHECKING):
- src/parcels/kelp/run/interfaces.py (integration-engineer; binds parcels.kelp.run._run; 20 names :290): KelpStatus,
  FailureReason, SlotState, KelpRunConfig, resolve_run_config, load_run_config (RUN_CONFIG_ENV), KelpParticleSoA,
  allocate_soa, release_into_soa, activate_pending, derive_parcels_state, TimeBracket, resolve_time_bracket,
  VelocityPayload, velocity_payload, read_tsw, build_record_velocity, AdvectionRK4_3D_KELP, kelp_state, kelp_run_config.
- src/parcels/gpu/step/interfaces.py (numerics-engineer; binds parcels.gpu.step._cpu; 5 names :153): RecordVelocity,
  StepMesh, build_step_mesh, find_elements, kelp_rk4_step (in place on the SoA, Numba allowed, RK4 only).
## Tests
None run by the architect. Conductor checks after return: gates.yaml / tolerances.yaml parse (keys P0, P1, P2, P2a,
P2b, P4b / P0, P1, P2, P2a, P4, P4b); P2 and P2a gate lists as above; both new stub modules import from this checkout's
src/ (namespace packages, no __init__.py), kelp not imported, resolve_run_config raises NotImplementedError.
## Attempts
n/a.
## Contract issues
- OPEN-23 kernel form/name: (a) plain kernel parcels.kernels.AdvectionRK4_3D_KELP detected by identity (RECOMMENDED);
  (b) separate entry point (breaks G2.3); (c) FieldSet switch (needs a non-kernel line).
- OPEN-24 run config to a user script: (a) TOML file named by PARCELS_KELP_CONFIG (RECOMMENDED); (b) one more allowed
  diff line; (c) infer the mesh from the coords file (fragile).
- OPEN-25 G2.3 stock script: (a) oracle/golden_parcels.py (RECOMMENDED); docs/paper-v4/usecase_run_script.py not read.
- OPEN-26 tracer sampling: (a) defer rule and fixture to Phase 6 (no G2-G5 gate samples tracers) (RECOMMENDED) — defers
  what D-042 assigned to the Phase 2 step; needs the human.
- OPEN-27 inconsistency: P2.G2.2 horizon 3 steps vs v1.12 S10 "release at step 3": (a) S10 uses release_step 2, no
  number changes (RECOMMENDED); (b) give S10 4 steps.
- OPEN-28 user writes to x/y/z on the KELP path: (a) change detection: a visible value that differs bitwise replaces the
  float64 state; dx/dy/dz added in float64; writes to t/dt refused; Delete retires the slot (RECOMMENDED); (b) read-only
  x/y/z; (c) re-widen every step (fails G2.1).
Settled without OPEN: KELP kernel first in the list; Delete supported in Phase 2 (stock DeleteOnError), Repeat/Stop in
Phase 3; ParticleSet keeps float64 copies of input positions (K8); G2.3 runs with the production default W
(continuity + fixw); R-006 stays Phase 3. Proposed DECISIONS text: D-051 (conductor's entry).
Oracle-keeper fixtures (v1.28): p2/kelp_step/static.npz (F-S: elements incl. dry ring, corners, >= 2000 probe points;
wet rows equal p1 static); p2/kelp_step/start_h000..h240.npz (F-P: 11 starting states, payload, KELP rk4_step outputs;
12 steps reproduce the golden at t = 14400 s bitwise); p2/kelp_edge/cases.npz (F-E: S1-S10, 3 steps each);
p2/kelp_bracket/bracket.npz (F-B: >= 1000 queries). Unmodified KELP via run-oracle; PROVENANCE with script sha256.
F-G (I2-6) is a test-engineer P entry.
Test-engineer inputs: suite kelpstep (expected_ids/kelpstep.json; plain import of interfaces). G2.1 test_g21_
{golden_content, bracket, step_mesh, forcing, soa, per_step, trajectory}; G2.2 test_g22_{status, derivation}; G2.3
test_g23_{user_script, run_config, user_writes} + tests/contract/kelpstep/scripts/golden_parcels_kelp.py; P2a G1.1a
conversion/test_g11a_tsw_refusal.py. Entry <-> file map: MERGE_SPEC v1.31.
BUILD split (v1.31): P2-B1 numerics gpu/step/_cpu.py (step_mesh, per_step; needs F-S/F-P/F-E; parallel with B2);
P2-B2 integration kelp/run/_run.py, kernel.py, particleset.py, kernels/__init__.py (bracket, forcing, soa (1)-(4),
derivation, run-config resolver, tsw; needs F-B); P2-B3 integration end-to-end wiring (trajectory, status, user_script,
run-config execute part, user_writes; after B1 + B2). P2a fixes merged before B2 wires w_at_seam into the run path.
## Out of scope, noticed
- Not read (outside the brief): KELP _build_vel_payload, _make_stage_vels, _nemo_cgrid_args, alive_mask, I._z0 (np.cos
  vs math.cos; fixtures pin behaviour, K10 covers either); kernel.py after :200 (placement of the 51/60 reset vs
  ErrorsToThrow left to integration); docs/paper-v4/usecase_run_script.py.
- Unknown whether the p0 golden stores failure_reason (F-P covers both).
- velocity_payload dt_to_next = 0.0 without vel_next is the fork's convention, not a KELP fact.
- Delayed release through the ParticleSet front end gated only at step level in Phase 2.
- (Conductor) New packages have no __init__.py (architect may write interfaces.py only); engineers add empty
  __init__.py as in Phase 1 if needed.
