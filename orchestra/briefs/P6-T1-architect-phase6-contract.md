# P6-T1 — architect: Phase 6 contract rows (DRAFT r1) and the Phase 6 ORCHESTRA section draft

Read orchestra/briefs/_phase6.md first (shared rules, guard rule incl. its one exception).

## Goal
Two deliverables, both marked "DRAFT r1, pending human":
(A) orchestra/drafts/ORCHESTRA-phase6-section.md: a self-contained Phase 6 section in the style of ORCHESTRA.md
    section 7 ("### Phase 6 — Larval biology"): agents; how the phase loop applies (incremental BUILD in the order
    below, one task merged before the next starts, a CPU vs GPU bitwise test in every task suite); gate table
    (P / R kinds); Ichthyop reference runs (clean-room, black box, installed via pixi with Java and the official
    release, no sudo, licence check, run on Wc); checkpoints CP1 contract, CP2 golden + test freeze, CP3 gate. The
    human inserts it into ORCHESTRA.md before "### Benchmark (at G0.3, G4.6 and at the end)" with one command, so
    write it as a block that stands alone there (no edits to other sections needed; mention any that would be).
(B) MERGE_SPEC.md: new section "Contract v1 (Phase 6 rows) — DRAFT r1 (P6-T1)" at the end, plus draft gate groups in
    gates.yaml and tolerance entries in tolerances.yaml (marked draft, same format as group P5c).

Rows hold EQUATION FORMS, variables, units, order of operations, setting names (run-config keys with units and
their validity form), SoA columns and dtypes, RNG component ids and output columns. NO biology parameter values:
every coefficient is a named setting (C1, C2, T_thres, stage lengths, day/night depths or age table, v_max, cold /
warm limits and their age or length classes, D, constant Kz, Kz file and variable, sub-step criterion constants,
temperature variable name). The only numbers allowed are tolerances and gate thresholds; bitwise CPU = GPU = abs 0.

## Decision input (binding)
orchestra/PHASE6-DECISIONS.md and D-267 (end of orchestra/DECISIONS.md). Every row cites the decision it implements
(e.g. "PD3", "D-267 (b)"). Every behaviour row names the setting that reproduces Ichthyop (ground rule 4: D = 0,
very large v_max, food off, etc.). Do not re-open anything those files settle. D-267's notes:
(a) sun times: astronomical formula incl. LATITUDE, longitude and date, computed on the host once per simulated day
    (per grid cell or per larva), same values to CPU and GPU paths; per cell vs per larva + interpolation -> OPEN-P6.
(b) bytes: minimise first; death position = last position (dead larvae do not move), death record = time + 1-byte
    cause; stage 1 byte; if still > the 24 B reservation, propose growing the slot within the 150 B cap (show the
    table against device/_device.py SLOT_BYTE_TABLE / SLOT_RESERVATIONS).
(c) Kz file: fill values = land (no mixing; boundary rule applies); negative values -> 0; constant Kz is the
    default; synthetic test files include fill and negative values; real NEMO file later (settings change only).
(d) temperature variable name is a setting (votemper for October 2013).
(e) Exp A/B: do not define; list it in OPEN-P6 as "defined by the human at CP1".
General rule: a formula that would break bitwise CPU = GPU is computed on the host and passed to both paths.

## Rows to draft
1. Biology state and hook: stage (0 dead, 1 egg, 2 yolk-sac, 3 feeding, 4 reserved; 1 byte), age, stage_age, length,
   hours outside the thermal range, death time, death cause (1 byte: lethal temperature, beached, left the domain).
   Every biology function starts with `if stage <= 0 or stage == 4: return`. Dead larvae keep their slot and their
   last position (= death position). Placement in the fused kernel via BH1-BH7 (existing hook), per-step order of
   all processes, host SoA + device SoA columns, byte table. Mapping of "beached" / "left the domain" to the existing
   KELP status codes / FailureReason (propose; OPEN-P6 if there is a choice).
2. Temperature sampling (OPEN-26 deferred here): rule, time interpolation, T as a prefetched tracer (TR1-TR5, BH6,
   plan_device_memory tracers), NaN / land handling, and its order relative to the BH hook vs FK12's post-step kernel
   (temperature must be known before growth / lethal).
3. Stage, age, length, growth: ΔL = [C1 + C2·max(T, T_thres)]·Δt, food off; stage transitions by length (length at
   hatch; yolk-sac -> feeding); which stages grow.
4. Lethal temperature: death after D consecutive hours outside [cold, warm]; counter resets in range; D = 0 instant;
   limits constant or by age / length class. Counter in steps × dt (state the form).
5. Diel migration: eggs and yolk-sac passive; feeding larvae swim toward the day or night target depth (fixed or age
   table) at v_max without overshoot; target below the floor -> stays where it is; surface / floor clipping; v_max = 0
   passive; large v_max = Ichthyop's instant move. Sun times per (a); GLORYS time is UTC.
6. Vertical random walk after migration: Visser (1997) with the dKz/dz correction (K evaluated at the offset
   position); existing counter-based RNG, component ids in 16-31 (BH5); draw distribution (OPEN-P6). Kz source
   setting: constant (default; correction exactly 0) or file (path, variable, W points); vertical + time
   interpolation of Kz and dKz/dz; fill -> land, negative -> 0 per (c). Sub-steps where Kz is large (design case
   up to 10 m²/s vs a 20-minute dt): criterion form and how sub-step RNG draws are keyed. Boundary rule: PROPOSE a
   reflection rule at the surface and the local seafloor, for the human's approval (OPEN-P6).
7. Wc everywhere: biology runs on continuity + fixw (WD2 refusal already exists); how Ichthyop gets Wc
   (PHASE6-NOTES item 7; options in OPEN-P6).
8. Output: biology columns in the Parquet output (the fork writes Parquet via pyarrow, not zarr), added like
   kelp_status / failure_reason; names, dtypes, attributes; what the recruitment script needs (PD5).
9. Recruitment: post-run script only (PD5): definition form (alive, L >= X or age >= Y, inside a nursery polygon at an
   output time), same script on Ichthyop output; output-time limitation stated.
10. Validation and gates: analytic / synthetic tests per process (growth closed form; lethal counter incl. reset and
    D = 0; host sun times vs a reference; migration bounds and no overshoot; Visser well-mixed test with synthetic
    Kz files on the mesh: constant, linear, a strong-curvature profile to exercise sub-steps, with fill and negative
    values); CPU vs GPU bitwise per process (P); October 2013 Exp A/B prototype (CPU vs GPU bitwise at each step);
    Ichthyop statistical comparison (dispersal, survival, depth distributions, connectivity, recruitment) — R gates
    unless you recommend thresholds (OPEN-P6). Propose gate group names.

## OPEN-P6 table (end of the section)
`| OPEN-P6-n | question | options (max 3) | architect recommendation | consequence |`. Only items the decision input
leaves open. Expected (not exhaustive): sun times per cell vs per larva + interpolation; beached / left-domain code
mapping; byte layout / slot growth; temperature sampling rule + order; Visser draw distribution; sub-step criterion;
Kz interpolation; boundary reflection rule (approval); Ichthyop Wc route; comparison metrics R vs P; gate group
names; Exp A/B (human defines at CP1). Never resolve an OPEN item in the rows.

## Files to read
orchestra/PHASE6-DECISIONS.md; orchestra/DECISIONS.md D-267 (end of file) and D-085, D-103, D-152, D-245, D-248;
orchestra/PHASE6-NOTES.md; ORCHESTRA.md sections 5-8 and 10 (format of section 7);
orchestra/contracts/MERGE_SPEC.md: TR1-TR5 (~2518-2548), RNG G1-G6 (~2033-2045), v1.52 (~3341), FK12 (~3238),
BH1-BH7 (~3595-3611), BL1-BL11 / PW10 (~4589-4646), WD1-WD7 (~4997-5003), OPEN-26 (~2269);
orchestra/contracts/gates.yaml (header, P5c as format model, no-op bio hook gate ~1146, byte cap ~1191);
orchestra/contracts/tolerances.yaml (P5c);
src/parcels/gpu/cuda/_kernels.py 287-391 (hooked kernel), src/parcels/gpu/cuda/_devrun.py 25-70 and 281-347,
src/parcels/gpu/cuda/interfaces.py (DeviceSoA 285-307, DeviceRecordSlot 361-380, device_step 422-456),
src/parcels/gpu/device/_device.py 50-145, src/parcels/gpu/rng/interfaces.py 49-60,
src/parcels/kelp/run/interfaces.py (config 124-208, SoA 211-246, read_tsw 341-355),
src/parcels/kelp/io/interfaces.py 226-256, src/parcels/_core/particlefile.py 201-216,
src/parcels/gpu/cuda/_nemo.py 819-1051 (search / interp / z<->s helpers).
Ichthyop: only its documentation (https://ichthyop.github.io/ichthyop/process.html) and the papers listed in
PHASE6-DECISIONS.md; never its Java source.

## Files you may write
orchestra/contracts/MERGE_SPEC.md (new section at the end + change-log line only; no edits to approved rows),
orchestra/contracts/gates.yaml, orchestra/contracts/tolerances.yaml (new draft groups only),
orchestra/drafts/ORCHESTRA-phase6-section.md (new), orchestra/DECISIONS.md (draft entries only, marked proposed).
NOT interfaces.py stubs in r1 (they come in r2 after CP1), not ORCHESTRA.md, not tests or golden.

## Contract sections
New "Contract v1 (Phase 6 rows)"; references to TR, FK12, BH, RNG G, BL/PW10, WD.

## Tests that must pass
None (contract draft). Note: editing MERGE_SPEC / gates / tolerances makes `verify_manifests check` fail on the
tests manifest until the step-3 refreeze; that is expected (STATUS).

## Attempt budget
One draft (r1). r2 only after the human's CP1 answers, for the items they return; at most 2 drafts per item.

## Dependencies
main at the commit that adds this brief (gate-P5X f323902c + a0dc4c7a PHASE6-DECISIONS + D-267).

## Out of scope
Ichthyop source; any parameter value; deciding any OPEN-P6 item; ORCHESTRA.md; interfaces stubs; tests; golden;
implementation code. Anything else noticed: "Out of scope, noticed".

## Report path
Final message; conductor saves orchestra/reports/P6-T1-architect.md. Include: summary; rows added (ids, one line
each); COVERAGE TABLE (each PHASE6-DECISIONS item and each D-267 note -> contract row id; "not covered" with reason
if any); byte table; OPEN-P6 table; gate / tolerance drafts listed; consistency notes against earlier rules (BH,
FK12, TR, WD, G6); guard-rule exception uses, if any.
