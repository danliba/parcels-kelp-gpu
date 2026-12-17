# P6-T1 Phase 6 contract rows (DRAFT r1) + Phase 6 ORCHESTRA section draft — architect (opus, high)
Brief: briefs/P6-T1-architect-phase6-contract.md · Main checkout (no worktree) · Commits: conductor commit of the draft (CP1)

## Result
PASS (draft delivered) — MERGE_SPEC "Contract v1 (Phase 6 rows) — DRAFT r1 (P6-T1)" v1.82-v1.94, gates.yaml group P6
(G6.1-G6.9) + suites bio / biogpu, tolerances.yaml group P6, orchestra/drafts/ORCHESTRA-phase6-section.md, D-269
(PROPOSED). Pending human (CP1).

## Files written
- orchestra/contracts/MERGE_SPEC.md: Phase 6 part after the v1.81 end marker; one change-log entry after D-261.
- orchestra/contracts/gates.yaml: header change-log line; suites `bio`, `biogpu` (heavy); group P6 at the end.
- orchestra/contracts/tolerances.yaml: header change-log line; group P6 at the end (P5c format).
- orchestra/drafts/ORCHESTRA-phase6-section.md (new; text between BEGIN / END PHASE 6 SECTION markers).
- orchestra/DECISIONS.md: D-269 PROPOSED (D-268 already used by the conductor).
Conductor check: git diff --numstat = additions only (MERGE_SPEC +411, gates +162, tolerances +615, DECISIONS +41;
0 deletions): no approved row, number, tolerance, gate, suite or test changed.
Not checked by the agent (no shell): YAML parse of gates.yaml / tolerances.yaml (see the conductor's CP1 note).

## Rows added (MERGE_SPEC)
- v1.82 PI1-PI10 (plan inconsistencies), coverage table, MB1-MB7 biology GPU math mode: fastmath off, FMA off (_rn),
  IEEE div / dsqrt_rn, float64 (FK9); NO transcendental function in biology device code or its CPU twin (sun times,
  Kz cleaning, sub-step counts, day/hour -> step conversions on the host; uniform draws; reflection with fabs / fmod);
  CPU twin == GPU bitwise (abs 0) on identical inputs; whole CPU vs GPU runs still differ in position within P4.G4.1
  (M7 / MM5).
- v1.83 BS1-BS13 state and hook: stage codes, early exit, SoA columns, death record, KELP codes of a death, GPU
  placement (hooked variant), CPU twin placement, per-step order, beaching, byte table, release values,
  checkpoint / resume, RNG component 16.
- v1.84 BC1-BC3 `[biology]` run-config table (units, validity, Ichthyop-reproducing value; no default for any biology
  number).
- v1.85 TS1-TS6 temperature sampling (OPEN-26): source, spatial rule, time rule (FK4 form at t_end), land / NaN,
  order vs BH1 / FK12, end element.
- v1.86 GR1-GR6 growth: ΔL = [C1 + C2·max(T, T_thres)]·Δt_d with rounding order; stage by length; stage age in
  steps; monotone.
- v1.87 LT1-LT6 lethal: strict outside test; uint16 step counter reset in range; death at D_steps = ceil(D·3600/|dt|),
  D = 0 at the first outside step; limits by class; death; thermal-death-time model excluded.
- v1.88 SN1-SN5 (formula form from latitude, longitude, date; host table per T cell per UTC date, three solar days;
  is_day; clock mode only if OPEN-P6-4 (a)) and DV1-DV7 (stage 3 only; target fixed or by age table; below floor ->
  no move; exact no-overshoot; bounds; v_max limits 0 and instant).
- v1.89 RW1-RW8 (Visser with rounding order; constant Kz -> K' = 0 exactly; host sub-step criterion; keys component
  16 + SplitMix round on the sub-step index; fold reflection for approval; stages mixed; no horizontal diffusion) and
  KZ1-KZ9 (source; file checks; cleaning fill / NaN -> 0 as land, negative -> 0; column W points with K = 0 at the
  floor; z and time interpolation; ring members; CPU record object; real NEMO Kz later).
- v1.90 WB1-WB3 Wc: biology run is fixw; `[biology]` + parity = true refused; Ichthyop route open.
- v1.91 BO1-BO7 (five Parquet columns + metadata; `kelp_biology` schema key; Pclass `bio_*` refused; stock reader
  opens) and RC1-RC6 (tools/recruitment.py host only; definition; % by release day and area; Ichthyop adapter;
  output-time limit; point-in-polygon rule).
- v1.92 IR1-IR6 Ichthyop reference runs (install per D-268; licence and clean room; Wc probe; configuration
  equivalence table; golden with provenance; statistical comparison only).
- v1.93 VG1-VG10 validation (BUILD split, test map, tolerance table).
- v1.94 OPEN-P6-1..20.

## Coverage table (agent's)
| Decision / note | Rows |
|---|---|
| PD1 dead kept, stage 0, time / position / cause | BS1, BS2, BS4, BS5, BS8, LT5, BO1, OPEN-P6-5 |
| PD2 linear growth, food off | GR1-GR6, BC1 |
| PD3 passive eggs / yolk-sac; migration; floor; sun times | DV1-DV7, SN1-SN5, BC1, OPEN-P6-2/-3/-4 |
| PD4 lethal after D hours; D = 0; classes | LT1-LT6, BC1 |
| PD5 recruitment after the run; same script on Ichthyop; output-time limit | RC1-RC6, BO1-BO7 |
| PD6 Visser, Kz constant or file, sub-steps, boundary, synthetic tests | RW1-RW8, KZ1-KZ9, VG4, OPEN-P6-10..13 |
| Ground rules | IR2 / IR6; MB1-MB7, BS6, BS7, VG5; IR1-IR6, VG9; "Ichthyop" column of every behaviour row |
| Order (80/20) | VG10 |
| Still open (values, boundary rule) | BC1, OPEN-P6-13 |
| D-267 (a) host sun times incl. latitude | SN1-SN3, MB4, OPEN-P6-2 |
| D-267 (b) bytes; death record = time + 1-byte cause | BS3, BS4, BS10, OPEN-P6-6 |
| D-267 (c) Kz fill = land, negatives -> 0, constant default, synthetic files | KZ1-KZ3, VG4 |
| D-267 (d) temperature variable is a setting | TS1, BC1 |
| D-267 (e) + D-268 (2) Exp A/B parked | OPEN-P6-17, VG7, VG10 |
| D-267 (f) ORCHESTRA section | orchestra/drafts/ORCHESTRA-phase6-section.md |
| D-267 general rule | MB4 |
| D-267 latitude correction | PI4, SN1 |
| D-268 (1) Ichthyop installed, GPL, black box | IR1, IR2 |
| D-268 (3) no CP2 work before CP1 | VG10, ORCHESTRA draft |

## Byte table (BS10, OPEN-P6-6 (a))
bio_stage int8 1 · bio_cause int8 1 · bio_age_steps int32 4 · bio_stage_steps int32 4 · bio_length float64 8 ·
bio_out_steps uint16 2 = 20 B (within 24 B). With biology: 47 + 20 + 68 = 135 B (<= 140, <= 150); with the PW4 sort
key 51 + 20 + 60 = 131 B. Without biology: 139 B unchanged. Death time not stored: t_death = t_release +
age_steps·dt. Death position = last position; sampled T not stored.

## OPEN-P6 (recommendation)
1 "bitwise at each step" = (a) per-step replay (CPU twin on the GPU's captured state, bitwise) · 2 sun times (a) per
wet T cell, no interpolation · 3 formula (a) NOAA / Spencer, Meeus as test reference · 4 Ichthyop clock-hour mode (a)
add daynight_mode = "clock" · 5 KELP codes of a death (a) new DEAD 5 for lethal / beached; left-domain keeps
kinematic codes + death-record block (extends BH1) · 6 bytes (a) 20 B · 7 T sampling (a) KELP T-cell rule, linear in
time at t_end · 8 NaN T (a) no growth, counter unchanged, counted · 9 end element (a) recompute with FK6 search ·
10 draws (a) uniform (−1, 1), r = 1/3 · 11 sub-steps (a) host curvature + jump criterion with a cap; one SplitMix
round · 12 Kz interpolation (a) piecewise linear · 13 boundary (a) perfect reflection as a fold (approval) · 14
Ichthyop Wc (a) W file, probe-checked; fallback = human · 15 comparison (a) all R · 16 gate names (a) one group P6 ·
17 Exp A/B: human, parked to task 6 · 18 settings (a) `[biology]` table in PARCELS_KELP_CONFIG · 19 Ichthyop golden
approval (b) at CP3 · 20 extra output columns (a) none.

## Gate / tolerance drafts (group P6)
G6.1 P bio temperature (all abs 0) · G6.2 P bio growth / lethal / death (recursion abs 0; closed form rel 1.0e-12
over 2160 steps; transitions / counter / record exact) · G6.3 P bio sun / migration (sun_times abs 120 s, max over
5 points × 12 dates; migration exact) · G6.4 P bio random walk / Kz / well-mixed (exact items; rw_well_mixed rel 0.07
of N/20, N = 100,000, 20 bins, 2 days, ~5σ; naive scheme must exceed 0.07) · G6.5 P biogpu bitwise + kernel scan +
bytes + neutral identity (abs 0) · G6.6 P bio config / Wc / output / recruitment (exact) · G6.7 P biogpu prototype
replay, restart, permuted rerun (abs 0) · G6.8 R Exp A/B prototype report · G6.9 R Ichthyop comparison report (KS /
Hellinger distances, no thresholds).

## Consistency notes (agent's)
BH1 extended by the death-record block for slots that became OUTSIDE (OPEN-P6-5); BH2 / BH4: hooked variant gains a
biology argument block, production kernel unchanged; G4.3 scan extended to the hooked biology kernel (MB2); BH5:
component 16 + sub-step round (extends G2 for 16 only); BH6: ring members kz, kz_nsub in file mode (AS1,
_TRACER_NAMES); BH7: 20 B fits. The run path passes step_i = 0 to the kernel (_devrun.py); with biology it must pass
T4's global step index (PI9). FK12 unchanged (biology samples T in the same pass; second kernel stays the output
route, TS5). TR1-TR4 respected. WD1 holds; WD2 extended ([biology] + parity refused); WD5 / WD7 scan covers bio /
biogpu; Ichthyop on W_fixed = OPEN-P6-14. G6 (v1.15): biology is the first RNG user in runs, keyed by particle_id.
Extended on approval: v1.12 DEAD pairs in derive_parcels_state (S11 "BEACHED never set" stays true); O2, O7, O9, O12;
CK2, CK7, CK11. M7 / MM5 respected (whole runs not claimed bitwise).

## Contract issues
none beyond the OPEN-P6 table.
## Guard-rule exception uses
none (no refusals).
## Out of scope, noticed
Ichthyop egg buoyancy and horizontal dispersion switched off in the comparison (IR4), not modelled. A user
DeleteOnError recovery kernel would delete larvae that left the domain: Phase 6 runs must not use one. ORCHESTRA
section 6 still lists "biology" out of scope (suggested wording in the draft's notes; human's line). The Bash allow
list may need `pixi run -e ichthyop` (human). Real NEMO Kz "free" / time-coverage questions are the human's, later.
Cost: 149,995 tokens, 111 tool uses, 1,503.0 s (agent usage).
