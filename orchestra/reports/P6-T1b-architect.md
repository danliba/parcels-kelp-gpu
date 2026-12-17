# P6-T1b + P6-T1b2 Phase 6 contract DRAFT r2 (CP1 answers D-270) + interface stubs — architect (opus, high)
Briefs: briefs/P6-T1b-architect-phase6-contract-r2.md, briefs/P6-T1b2-architect-r2-finish.md · Main checkout · Commit: conductor (this commit)

## Result
PASS (draft r2 delivered, last draft per item) — pending the human's final OK. P6-T1b stopped at its 120-turn limit
without a report after writing the MERGE_SPEC r2 part and the stubs; P6-T1b2 (continuation, same draft) finished the
yaml groups, the ORCHESTRA draft, D-271 and this report (D-263 precedent).

## Files written
- MERGE_SPEC.md Phase 6 part -> "DRAFT r2 (P6-T1b), CP1 answered (D-270)"; v1.94 OPEN table updated (OPEN-P6-21, -22 new,
  open for the human); v1.95 IF1-IF6 (interfaces); one plain fix by T1b2 (v1.93 test map, G6.8 inputs "Exp A/B (CP1)" ->
  "defined by the human before BUILD task 6, D-268 (2)").
- gates.yaml: change-log line; suites bio / biogpu notes r2 (biogpu lists G6.10); group P6 header r2; new gate G6.10
  (P, biogpu, gpu, tests/contract/biogpu/test_g610_biology_off.py). No other group touched.
- tolerances.yaml: change-log line; P6 r2; sun_times abs 120 s, growth_closed_form rel 1.0e-12, rw_well_mixed rel 0.07 (+
  rw_well_mixed_detects_naive) marked "Approved 2026-12-16 (D-270 F4); set before data (D-270): never changed to make a
  result pass"; nan_rule of cpu_gpu_bitwise / prototype_replay -> NaN == NaN by bits (MB3); bytes_per_slot,
  output_schema, output_values updated (BO8, fixed dt); new G6.10 biology_off_identity (abs 0, rel 0; 72 steps of
  1200 s, outputs 4 h, checkpoint at 36 + resume; bitwise per particle_id; statuses ⊂ {1, 3, 4}). No other group touched.
- orchestra/drafts/ORCHESTRA-phase6-section.md r2: section updated for D-270 (no "DRAFT" inside the markers); three exact
  edit blocks after the END marker.
- DECISIONS.md: D-271 PROPOSED.
- Stubs (P6-T1b): new src/parcels/gpu/bio/interfaces.py (31 bound names), src/parcels/gpu/cuda/bio/interfaces.py (17);
  unbound constants / notes in src/parcels/gpu/{cuda,device,rng}/interfaces.py and src/parcels/kelp/io/interfaces.py.
Conductor checks: every contract hunk lies in the Phase 6 part / group P6 / header change logs (the only removed lines
are r1 text of the P6 part); src/parcels/kelp/run/interfaces.py holds only the P6-M1 change (not touched, as briefed);
stub import check (IF6): parcels.gpu.bio.interfaces imports without numba.cuda, parcels.gpu.cuda.bio.interfaces without
numba, `import parcels` OK.

## Per D-270 item (row ids)
- F1 per-step replay, whole runs statistical: PI3, MB5, VG7, VG8, test map G6.7 / G6.8, P6.G6.7 prototype_replay,
  P6.G6.8 prototype_report, BioCapture (IF3).
- F2 death time from the age needs fixed dt: BS4, BS12 (resume with another dt refused), check_fixed_dt (IF2), IF5 (3).
- F3: none (human parses the YAML).
- F4: v1.93 tolerance table + the tolerances.yaml entries above; KZ5 / OPEN-P6-12 (a failing test becomes a contract
  question, never a tolerance change).
- F5: BS5, PI8, BS14 (new), VG5 (neutral-settings identity), VG5a (new), VG10 (F-OFF; G6.10 in every merge set), G6.10,
  IF1 (GPU biology package imported only by a biology run), IF4, IF5.
- OPEN-P6-1..16, 18 (a), 19 (b): v1.94 rows; PI6, PI10, MB4, BS10, RW6 (approved), v1.93 header and test map, IR5.
- OPEN-P6-17 parked: VG7, VG8, test map G6.8 inputs, P6.G6.7 / G6.8 horizons.
- OPEN-P6-20: BO1, BO2, BO7 (bio_cause), BO8 (new, bio_temperature), BS8 (4), BS10, BS11, MB3, VG6; output_schema,
  output_values, bytes_per_slot.

## F5 rule (BS14) and G6.10
A run without a `[biology]` table gives exactly what the pre-Phase-6 build gives, CPU and GPU: statuses only ALIVE 1,
OUTSIDE 3, NOT_RELEASED 4 (BEACHED 2 and DEAD 5 never set; beaching as today), failure_reason, Parcels state, positions,
every SoA column, only the production kernel, no biology RNG draw, no bio_* column, kelp_status / schema metadata and
rows as today, no bio__ checkpoint member, device plan 47 B + {68, 24} = 139 B, the C6 INFO line; KELP parity and every
existing gate / test / tolerance / golden untouched. G6.10 (P, biogpu) checks it bitwise against F-OFF (oracle-keeper,
same scripts on main at the final-OK commit, CPU and GPU; W10 10k + F-E coastal / edge starts, 72 steps, outputs 4 h,
checkpoint at 36 + resume); in the merge set of every BUILD task from task 1.

## Questions for the human (new in r2)
- OPEN-P6-21 bio_temperature: T1 hook stores float64 T (8 B; 143 B > 140, within D-085's 150; B2 bound -> 150 for
  biology runs; T of the last step before its migration / mixing) · T2 output sampling pass (8 B, 143 B, same B2 change;
  one extra launch + search per larva per output time; T at the written position / time) · T1' float32 (4 B; 139 B <= 140,
  B2 unchanged; one FK9 exception cvt.rn.f32.f64; rounding ~1e-6 degC). All bitwise CPU = GPU. (T3 host sampling not cheap.)
- OPEN-P6-22 does B2's 68 B output-staging line count biology's host staging (112 B; 128 under T1 / T2, 120 under T1')?
  (a) no: stated in bytes_per_slot output and G6.8, not checked · (b) yes: amend B2 / AO3 -> 179 B > 150, needs a D-085
  cap decision.

## Three ORCHESTRA edits
In the section file after the END marker (EDIT 1 section 6 scope line; EDIT 2 plan inconsistency 4; EDIT 3 section 9
ichthyop paragraph after the run-oracle paragraph). Applied by orchestra/drafts/insert_phase6_section.py (conductor).

## Stub list
v1.95 IF1-IF6 (see MERGE_SPEC). IF3 `sample_temperature_output` exists only for T2 (removed if T1 / T1' chosen).

## For P6-T1c (src/parcels/kelp/run/interfaces.py, v1.95 IF5 (3))
KelpStatus.DEAD = 5; derive_parcels_state docstring pairs (ALIVE -> DEAD, NONE), (DEAD -> DEAD, NONE) -> Success 0;
KelpRunConfig last field `biology` (BiologySettings | None); resolve / load_run_config accept `[biology]` via
resolve_biology_table (refused with parity = true, WB1, and on the stock path); read_tsw `variable` widened (TS1); record
cache holds RecordTracer / KzRecord; CPU run path: bio_apply after kelp_rk4_step, bio_record_exit before
derive_parcels_state with T4's step_i (BS7, PI9); check_fixed_dt at every execute / resume of a biology set (BS4);
release_biology with release_into_soa (BS11); C6 INFO line " biology=on"; each a branch a non-biology run never reaches
(BS14). Caveat: KelpStatus is a bound enum: adding DEAD before _run implements it may break `import parcels` (D-205).

## Guard-rule exception uses
none.
Cost: P6-T1b 208,752 tokens, 222 tool uses, 1,335.4 s (stopped at 120 turns, no report); P6-T1b2 160,254 tokens,
85 tool uses, 441.1 s (agent usage).
